"""OpenRouter chat client. Uses urllib so the app has no extra HTTP dependency."""
import json
import os
import time
import urllib.error
import urllib.request
from core.math_verifier import verify_numeric_equalities
from core.response_engine import ResponseProfile, build_system_prompt, resolve_subject

ENDPOINT = "https://openrouter.ai/api/v1/chat/completions"


class AIError(Exception):
    """Safe, user-readable provider error."""


class OpenRouterClient:
    def __init__(self, api_key=None, model=None, temperature=0.7, max_tokens=1200, timeout=35):
        self.api_key = (api_key or os.getenv("OPENROUTER_API_KEY", "")).strip()
        self.model = (model or os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")).strip()
        self.temperature = float(temperature)
        self.max_tokens = int(max_tokens)
        self.timeout = timeout

    def _post(self, messages, max_tokens=None):
        if not self.api_key:
            raise AIError("No OpenRouter API key is configured. Add one in Settings.")
        if not self.api_key.isascii():
            raise AIError("The saved API key contains unsupported characters. Re-enter your OpenRouter API key in Settings.")
        body = json.dumps({"model": self.model, "messages": messages,
                           "temperature": self.temperature,
                           "max_tokens": max_tokens or self.max_tokens}).encode()
        req = urllib.request.Request(ENDPOINT, data=body, method="POST", headers={
            "Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost/gyanbandhu", "X-Title": "GYANBANDHU"})
        for attempt in range(2):
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                if not isinstance(payload, dict):
                    raise AIError("OpenRouter returned an invalid response.")
                if payload.get("error"):
                    error = payload["error"]
                    detail = error.get("message") if isinstance(error, dict) else str(error)
                    raise AIError(detail or "OpenRouter returned an API error.")
                choices = payload.get("choices")
                if not isinstance(choices, list) or not choices:
                    raise AIError("OpenRouter returned no completion choices.")
                message = choices[0].get("message") if isinstance(choices[0], dict) else None
                content = message.get("content") if isinstance(message, dict) else None
                if isinstance(content, list):
                    content = "".join(
                        part.get("text", "")
                        for part in content
                        if isinstance(part, dict) and isinstance(part.get("text"), str)
                    )
                if not isinstance(content, str) or not content.strip():
                    raise AIError("OpenRouter returned an empty response.")
                return content
            except urllib.error.HTTPError as exc:
                if exc.code in (401, 403):
                    raise AIError("Invalid API key or access denied by OpenRouter.") from None
                if exc.code == 429:
                    raise AIError("OpenRouter rate limit or account quota reached. Try again shortly.") from None
                if exc.code in (408, 500, 502, 503, 504) and attempt == 0:
                    time.sleep(.6)
                    continue
                raise AIError(f"OpenRouter request failed (HTTP {exc.code}).") from None
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                if attempt == 0:
                    time.sleep(.5)
                    continue
                reason = getattr(exc, "reason", exc)
                raise AIError(f"Could not reach OpenRouter: {reason}") from None
            except (ValueError, KeyError, TypeError):
                raise AIError("OpenRouter returned an invalid response.") from None

    def reply(self, history, user_text, profile=None):
        profile = profile or ResponseProfile()
        messages = [{"role": "system", "content": build_system_prompt(user_text, profile)}]
        messages.extend({"role": m["role"], "content": m["content"]} for m in history[-24:])
        messages.append({"role": "user", "content": user_text})
        answer = self._post(messages)
        if resolve_subject(user_text, profile.subject) != "Mathematics":
            return answer
        issues = verify_numeric_equalities(answer)
        if not issues:
            return answer
        issue_list = "\n".join(f"Line {issue.line}: {issue.equation}" for issue in issues)
        correction = (
            "A local arithmetic check found these incorrect numeric equalities in your draft:\n"
            f"{issue_list}\nRecalculate them and return a corrected, self-contained answer. "
            "Do not claim that the local checker verified unsupported symbolic or LaTeX expressions."
        )
        corrected = self._post(messages + [
            {"role": "assistant", "content": answer},
            {"role": "user", "content": correction},
        ])
        if verify_numeric_equalities(corrected):
            corrected += "\n\n> Verification note: a local arithmetic check still found a numeric equality that may be incorrect. Please review the calculation."
        return corrected

    def test_connection(self):
        self._post([{"role": "user", "content": "Reply with exactly: GYANBANDHU connection verified."}], max_tokens=30)
        return True
