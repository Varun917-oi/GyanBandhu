"""Public web app and server-side OpenRouter proxy."""
from collections import deque
import os
import threading
import time
from typing import Any

from flask import Flask, jsonify, request, send_from_directory
from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2 import id_token
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.middleware.proxy_fix import ProxyFix

from core.ai_engine import AIError, OpenRouterClient
from core.markdown_renderer import markdown_html
from core.response_engine import (
    DEPTH_OPTIONS,
    SUBJECT_OPTIONS,
    TEACHING_MODES,
    ResponseProfile,
)
from core.curriculum import CurriculumCatalog
from core.student_profile import ProfileValidationError, StudentProfile

app = Flask(__name__, static_folder="static", static_url_path="/static")
app.config["MAX_CONTENT_LENGTH"] = 512 * 1024
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

MAX_PROMPT_LENGTH = 4000
MAX_HISTORY_LENGTH = 24
MAX_MESSAGE_LENGTH = 12000
MAX_RENDER_MESSAGES = 24
RATE_LIMIT_REQUESTS = 8
RATE_LIMIT_WINDOW_SECONDS = 60

_rate_lock = threading.Lock()
_request_times: dict[str, deque[float]] = {}
_curriculum_catalog = CurriculumCatalog()


class GoogleAuthConfigurationError(Exception):
    """Google sign-in is missing its server-side client ID."""


class InvalidGoogleCredential(Exception):
    """The submitted Google ID token is invalid or expired."""


class GoogleAuthUnavailable(Exception):
    """Google's token verification service could not be reached."""


def _allowed_origins() -> set[str]:
    configured = os.getenv(
        "ALLOWED_ORIGINS",
        "https://varun917-oi.github.io,http://127.0.0.1:8000,http://localhost:8000",
    )
    origins = {origin.strip().rstrip("/") for origin in configured.split(",") if origin.strip()}
    render_url = os.getenv("RENDER_EXTERNAL_URL", "").strip().rstrip("/")
    if render_url:
        origins.add(render_url)
    return origins


def _origin_is_allowed(origin: str | None) -> bool:
    return (
        origin is None
        or origin == request.host_url.rstrip("/")
        or origin in _allowed_origins()
    )


def _verify_google_credential(credential: Any) -> dict[str, str]:
    client_id = os.getenv("GOOGLE_CLIENT_ID", "").strip()
    if not client_id:
        raise GoogleAuthConfigurationError
    if not isinstance(credential, str) or not credential or len(credential) > 8192:
        raise InvalidGoogleCredential
    try:
        claims = id_token.verify_oauth2_token(credential, GoogleRequest(), client_id)
    except GoogleAuthError as error:
        raise GoogleAuthUnavailable from error
    except ValueError as error:
        raise InvalidGoogleCredential from error
    subject = claims.get("sub") if isinstance(claims, dict) else None
    email = claims.get("email") if isinstance(claims, dict) else None
    if (
        not isinstance(subject, str)
        or not subject
        or not isinstance(email, str)
        or claims.get("email_verified") is not True
    ):
        raise InvalidGoogleCredential
    name = claims.get("name")
    return {
        "id": subject,
        "email": email,
        "name": name if isinstance(name, str) and name.strip() else email,
    }


def _google_auth_error_response(error: Exception):
    if isinstance(error, GoogleAuthConfigurationError):
        return jsonify(error="Google sign-in is not configured on this service."), 503
    if isinstance(error, GoogleAuthUnavailable):
        return jsonify(error="Google could not verify sign-in right now. Please try again."), 503
    return jsonify(error="Google sign-in could not be verified. Please sign in again."), 401


def _is_rate_limited(client_ip: str) -> bool:
    now = time.monotonic()
    with _rate_lock:
        timestamps = _request_times.setdefault(client_ip, deque())
        while timestamps and now - timestamps[0] >= RATE_LIMIT_WINDOW_SECONDS:
            timestamps.popleft()
        if len(timestamps) >= RATE_LIMIT_REQUESTS:
            return True
        timestamps.append(now)
        if len(_request_times) > 4096:
            expired = [
                ip for ip, values in _request_times.items()
                if not values or now - values[-1] >= RATE_LIMIT_WINDOW_SECONDS
            ]
            for ip in expired:
                _request_times.pop(ip, None)
        return False


def _validate_payload(payload: Any) -> tuple[str, list[dict[str, str]], ResponseProfile] | str:
    if not isinstance(payload, dict):
        return "Request body must be a JSON object."

    prompt = payload.get("prompt")
    if not isinstance(prompt, str) or not prompt.strip():
        return "A non-empty question is required."
    prompt = prompt.strip()
    if len(prompt) > MAX_PROMPT_LENGTH:
        return f"Questions must be {MAX_PROMPT_LENGTH} characters or fewer."

    history = payload.get("history", [])
    if not isinstance(history, list) or len(history) > MAX_HISTORY_LENGTH:
        return f"Conversation history must contain at most {MAX_HISTORY_LENGTH} messages."
    validated_history: list[dict[str, str]] = []
    for message in history:
        if not isinstance(message, dict):
            return "Each history item must contain a role and message."
        role = message.get("role")
        content = message.get("content")
        if role not in ("user", "assistant") or not isinstance(content, str) or not content.strip():
            return "History may contain only non-empty user and assistant messages."
        content = content.strip()
        if len(content) > MAX_MESSAGE_LENGTH:
            return f"Each history message must be {MAX_MESSAGE_LENGTH} characters or fewer."
        validated_history.append({"role": role, "content": content})

    profile = payload.get("profile", {})
    if not isinstance(profile, dict):
        return "Profile must be a JSON object."
    subject = profile.get("subject", "Auto Detect")
    depth = profile.get("depth", "Standard")
    teaching_mode = profile.get("teaching_mode", "Teach Me")
    if subject not in SUBJECT_OPTIONS:
        return "Select a valid subject."
    if depth not in DEPTH_OPTIONS:
        return "Select a valid answer depth."
    if teaching_mode not in TEACHING_MODES:
        return "Select a valid teaching mode."
    try:
        student = StudentProfile.from_dict(profile)
    except ProfileValidationError as error:
        return str(error)
    preferred_language = student.preferred_language
    if preferred_language not in ("Auto", "English", "Hindi"):
        return "Select Auto, English, or Hindi as the preferred language."
    board = student.board if student.board in ("General", "CBSE", "ICSE", "Other") else "General"

    return prompt, validated_history, ResponseProfile(
        subject=subject,
        depth=depth,
        education_level=student.class_level,
        goals=student.goals,
        board=board,
        language=preferred_language,
        student_profile=student,
        teaching_mode=teaching_mode,
    )


@app.get("/api/curriculum")
def curriculum_options():
    """Expose the catalog contract and explicitly report missing official syllabus data."""
    board = request.args.get("board", "")
    session = request.args.get("academic_session", "")
    class_level = request.args.get("class_level", "")
    if any(len(value) > limit for value, limit in ((board, 80), (session, 20), (class_level, 40))):
        return jsonify(error="Curriculum selection is too long."), 400
    if board or session or class_level:
        return jsonify(_curriculum_catalog.describe(board, session, class_level).to_dict())
    return jsonify(_curriculum_catalog.options())


@app.after_request
def add_api_headers(response):
    if request.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
        origin = request.headers.get("Origin")
        if origin and _origin_is_allowed(origin):
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
            response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
            response.headers.add("Vary", "Origin")
    return response


@app.before_request
def reject_untrusted_api_origins():
    if request.path.startswith("/api/") and not _origin_is_allowed(request.headers.get("Origin")):
        return jsonify(error="This website is not allowed to use the AI service."), 403
    return None


@app.errorhandler(RequestEntityTooLarge)
def request_too_large(error):
    return jsonify(error="The request is too large."), error.code or 413


@app.get("/")
def home():
    return send_from_directory(app.root_path, "index.html")


@app.get("/api/status")
def api_status():
    return jsonify(ready=bool(os.getenv("OPENROUTER_API_KEY", "").strip()))


@app.get("/api/auth/config")
def api_auth_config():
    return jsonify(google_client_id=os.getenv("GOOGLE_CLIENT_ID", "").strip())


@app.post("/api/auth/verify")
def api_auth_verify():
    if not request.is_json:
        return jsonify(error="Request must use application/json."), 400
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="Request body must be a JSON object."), 400
    try:
        user = _verify_google_credential(payload.get("credential"))
    except (GoogleAuthConfigurationError, GoogleAuthUnavailable, InvalidGoogleCredential) as error:
        return _google_auth_error_response(error)
    return jsonify(user=user)


@app.route("/api/chat", methods=["POST", "OPTIONS"])
def api_chat():
    if request.method == "OPTIONS":
        return "", 204
    authorization = request.headers.get("Authorization", "")
    scheme, separator, credential = authorization.partition(" ")
    if scheme.casefold() != "bearer" or not separator:
        return jsonify(error="Sign in with Google before sending a question."), 401
    try:
        _verify_google_credential(credential)
    except (GoogleAuthConfigurationError, GoogleAuthUnavailable, InvalidGoogleCredential) as error:
        return _google_auth_error_response(error)
    if not os.getenv("OPENROUTER_API_KEY", "").strip():
        return jsonify(error="The shared AI service is not configured yet."), 503
    if not request.is_json:
        return jsonify(error="Request must use application/json."), 400

    validated = _validate_payload(request.get_json(silent=True))
    if isinstance(validated, str):
        return jsonify(error=validated), 400
    prompt, history, profile = validated

    client_ip = request.remote_addr or "unknown"
    if _is_rate_limited(client_ip):
        return jsonify(error="Too many questions from this connection. Please try again in a minute."), 429

    client = OpenRouterClient(
        api_key=os.getenv("OPENROUTER_API_KEY", "").strip(),
        model=os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini").strip(),
    )
    try:
        answer = client.reply(history, prompt, profile)
    except AIError as error:
        return jsonify(error=str(error)), 502
    return jsonify(answer=answer, answer_html=markdown_html(answer))


@app.post("/api/render")
def api_render():
    if not request.is_json:
        return jsonify(error="Request must use application/json."), 400
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="Request body must be a JSON object."), 400
    answers = payload.get("answers")
    if not isinstance(answers, list) or not answers or len(answers) > MAX_RENDER_MESSAGES:
        return jsonify(error=f"Provide between 1 and {MAX_RENDER_MESSAGES} answers to format."), 400
    if any(
        not isinstance(answer, str) or len(answer) > MAX_MESSAGE_LENGTH
        for answer in answers
    ):
        return jsonify(error=f"Each answer must be text no longer than {MAX_MESSAGE_LENGTH} characters."), 400
    return jsonify(answers_html=[markdown_html(answer) for answer in answers])


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), debug=False)
