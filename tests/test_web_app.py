from base64 import b64encode
import tempfile
import unittest
from pathlib import Path

from core.ai_engine import OpenRouterClient
from core.conversation_manager import ConversationManager
from web_app import create_app


class FakeClient(OpenRouterClient):
    def __init__(self, api_key, model):
        self.api_key = api_key
        self.model = model

    def reply(self, history, prompt, profile):
        return f"**Answer:** {prompt} ({profile.subject}, {profile.depth}; {len(history)} prior messages)"


class WebAppTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.store = ConversationManager(path=str(Path(self.temp_dir.name) / "chat.sqlite3"))
        self.conversation_id = self.store.create()
        self.app = create_app(
            {
                "TESTING": True,
                "OPENROUTER_MODEL": "test/model",
            },
            store=self.store,
            client_factory=self.make_fake_client,
        )
        self.client = self.app.test_client()
        self.created_clients = []

    def make_fake_client(self, api_key, model):
        client = FakeClient(api_key, model)
        self.created_clients.append(client)
        return client

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_chat_saves_history_and_returns_rendered_markdown(self):
        page = self.client.get("/")
        self.assertEqual(page.status_code, 200)
        self.assertIn("GYANBANDHU", page.get_data(as_text=True))
        self.assertEqual(page.headers["X-Frame-Options"], "DENY")

        response = self.client.post(
            "/api/chat",
            json={
                "conversation_id": self.conversation_id,
                "prompt": "Explain photosynthesis",
                "subject": "Biology",
                "depth": "Detailed",
                "api_key": "browser-key",
                "model": "test/model",
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertIn("<strong>Answer:</strong>", payload["html"])
        self.assertIn("(Biology, Detailed; 0 prior messages)", payload["answer"])
        self.assertEqual(self.created_clients[0].api_key, "browser-key")
        self.assertNotIn("browser-key", response.get_data(as_text=True))
        messages = self.store.messages(self.conversation_id)
        self.assertEqual([message["role"] for message in messages], ["user", "assistant"])
        self.assertEqual(messages[0]["content"], "Explain photosynthesis")

    def test_chat_requires_each_visitors_key(self):
        response = self.client.post(
            "/api/chat",
            json={
                "conversation_id": self.conversation_id,
                "prompt": "Hello",
                "subject": "Auto Detect",
                "depth": "Standard",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("your OpenRouter API key", response.get_json()["error"])
        self.assertEqual(self.created_clients, [])

    def test_invalid_subject_and_missing_conversation_are_rejected(self):
        response = self.client.post(
            "/api/chat",
            json={
                "conversation_id": self.conversation_id,
                "prompt": "Hello",
                "subject": "Unknown",
                "depth": "Standard",
                "api_key": "browser-key",
            },
        )
        self.assertEqual(response.status_code, 400)

        response = self.client.post(
            "/api/chat",
            json={
                "conversation_id": "not-a-conversation",
                "prompt": "Hello",
                "subject": "Auto Detect",
                "depth": "Standard",
                "api_key": "browser-key",
            },
        )
        self.assertEqual(response.status_code, 404)

    def test_password_protects_page_and_settings_without_exposing_key(self):
        protected_app = create_app(
            {
                "TESTING": True,
                "WEB_PASSWORD": "correct horse battery staple",
            },
            store=self.store,
            client_factory=self.make_fake_client,
        )
        client = protected_app.test_client()
        self.assertEqual(client.get("/").status_code, 401)

        response = client.get(
            "/api/settings",
            headers={
                "Authorization": "Basic "
                + b64encode(b"user:correct horse battery staple").decode("ascii")
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["model"], "openai/gpt-4o-mini")

    def test_sessions_have_separate_conversations(self):
        isolated_app = create_app(
            {
                "TESTING": True,
                "WEB_SECRET": "test-session-secret",
                "DATA_DIRECTORY": self.temp_dir.name,
            }
        )
        first_client = isolated_app.test_client()
        second_client = isolated_app.test_client()
        first_id = first_client.post("/api/conversations", json={}).get_json()["conversation_id"]
        second_id = second_client.post("/api/conversations", json={}).get_json()["conversation_id"]

        self.assertNotEqual(first_id, second_id)
        self.assertEqual(
            first_client.get(f"/api/conversations/{second_id}/messages").status_code,
            404,
        )


if __name__ == "__main__":
    unittest.main()
