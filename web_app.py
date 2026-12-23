"""Browser-based GYANBANDHU tutor."""
from collections.abc import Callable
import hmac
import os
from pathlib import Path
import secrets

from flask import Flask, Response, jsonify, render_template, request, session
from waitress import serve

from core.ai_engine import AIError, OpenRouterClient
from core.conversation_manager import ConversationManager
from core.markdown_renderer import markdown_html
from core.response_engine import DEPTH_OPTIONS, SUBJECT_OPTIONS, ResponseProfile


def create_app(
    config: dict | None = None,
    store: ConversationManager | None = None,
    client_factory: Callable[[str, str], OpenRouterClient] | None = None,
) -> Flask:
    app = Flask(__name__)
    app.config.from_mapping(
        WEB_PASSWORD=os.getenv("GYANBANDHU_WEB_PASSWORD", ""),
        WEB_SECRET=os.getenv("GYANBANDHU_WEB_SECRET", ""),
        OPENROUTER_MODEL=os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini"),
        DATA_DIRECTORY=os.getenv("GYANBANDHU_DATA_DIR", ""),
        MAX_CONTENT_LENGTH=64 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("HOST", "127.0.0.1").casefold()
        not in {"127.0.0.1", "localhost", "::1"},
    )
    if config:
        app.config.update(config)
    app.secret_key = app.config["WEB_SECRET"] or secrets.token_hex(32)

    conversation_store = store
    make_client = client_factory or (
        lambda api_key, model: OpenRouterClient(api_key=api_key, model=model)
    )

    def get_store() -> ConversationManager:
        nonlocal conversation_store
        if conversation_store is not None:
            return conversation_store
        session_id = session.get("conversation_namespace")
        if not isinstance(session_id, str) or len(session_id) != 32:
            session_id = secrets.token_hex(16)
            session["conversation_namespace"] = session_id
        root = app.config["DATA_DIRECTORY"]
        if not root:
            root = os.getenv("APPDATA") or str(Path.home() / ".gyanbandhu")
        database_path = Path(root) / "GYANBANDHU" / "web_sessions" / f"{session_id}.sqlite3"
        return ConversationManager(path=str(database_path))

    @app.before_request
    def protect_app():
        password = app.config["WEB_PASSWORD"]
        if password:
            auth = request.authorization
            supplied = auth.password if auth and auth.password else ""
            if not hmac.compare_digest(supplied, password):
                return Response(
                    "Authentication required.",
                    401,
                    {"WWW-Authenticate": 'Basic realm="GYANBANDHU"'},
                )
        if request.path.startswith("/api/") and request.method in {"POST", "PUT", "PATCH", "DELETE"}:
            if not request.is_json:
                return jsonify(error="Send this request as JSON."), 415
        return None

    @app.after_request
    def add_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "connect-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'"
        )
        if request.path == "/" or request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/api/settings")
    def get_settings():
        return jsonify(model=app.config["OPENROUTER_MODEL"])

    @app.get("/api/conversations")
    def list_conversations():
        return jsonify(conversations=get_store().list_conversations())

    @app.post("/api/conversations")
    def create_conversation():
        conversation_id = get_store().create()
        return jsonify(conversation_id=conversation_id), 201

    @app.get("/api/conversations/<conversation_id>/messages")
    def list_messages(conversation_id):
        db = get_store()
        if not any(row["id"] == conversation_id for row in db.list_conversations()):
            return jsonify(error="Conversation not found."), 404
        messages = db.messages(conversation_id)
        for message in messages:
            if message["role"] == "assistant":
                message["html"] = markdown_html(message["content"])
        return jsonify(messages=messages)

    @app.post("/api/chat")
    def chat():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify(error="Expected a JSON object."), 400

        prompt = data.get("prompt")
        conversation_id = data.get("conversation_id")
        subject = data.get("subject", "Auto Detect")
        depth = data.get("depth", "Standard")
        api_key = data.get("api_key")
        model = data.get("model", app.config["OPENROUTER_MODEL"])
        if not isinstance(prompt, str) or not prompt.strip():
            return jsonify(error="Enter a question first."), 400
        prompt = prompt.strip()
        if len(prompt) > 4000:
            return jsonify(error="Questions must be 4,000 characters or fewer."), 400
        if not isinstance(conversation_id, str) or not isinstance(subject, str) or subject not in SUBJECT_OPTIONS:
            return jsonify(error="Choose a valid conversation and subject."), 400
        if not isinstance(depth, str) or depth not in DEPTH_OPTIONS:
            return jsonify(error="Choose a valid response depth."), 400
        if not isinstance(api_key, str) or not api_key.strip():
            return jsonify(error="Enter your OpenRouter API key in Settings first."), 400
        api_key = api_key.strip()
        if len(api_key) > 512 or not api_key.isascii():
            return jsonify(error="Enter a valid ASCII API key."), 400
        if not isinstance(model, str) or not model.strip() or len(model.strip()) > 128:
            return jsonify(error="Model ID must be 1–128 characters."), 400

        db = get_store()
        if not any(row["id"] == conversation_id for row in db.list_conversations()):
            return jsonify(error="Conversation not found."), 404

        history = [
            {"role": message["role"], "content": message["content"]}
            for message in db.messages(conversation_id)
            if message["role"] in ("user", "assistant")
        ][-24:]
        db.add_message(conversation_id, "user", prompt)
        profile = ResponseProfile(subject=subject, depth=depth)
        try:
            answer = make_client(api_key, model.strip()).reply(history, prompt, profile)
        except AIError as exc:
            return jsonify(error=str(exc)), 502

        db.add_message(conversation_id, "assistant", answer)
        return jsonify(answer=answer, html=markdown_html(answer))

    return app


app = create_app()


def main() -> None:
    host = os.getenv("HOST", "127.0.0.1")
    if host.casefold() not in {"127.0.0.1", "localhost", "::1"} and not app.config["WEB_SECRET"]:
        raise SystemExit(
            "Set GYANBANDHU_WEB_SECRET before listening on a non-local address."
        )
    serve(app, host=host, port=int(os.getenv("PORT", "5000")))


if __name__ == "__main__":
    main()
