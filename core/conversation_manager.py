"""SQLite-backed conversation and message storage."""
from contextlib import contextmanager
import sqlite3
import uuid
import os
from collections.abc import Generator
from datetime import datetime, timezone
from pathlib import Path


class ConversationManager:
    def __init__(self, path=None):
        data_root = Path(os.getenv("GYANBANDHU_DATA_DIR", os.getenv("APPDATA", str(Path.home() / ".gyanbandhu"))))
        self.path = str(path or data_root / "GYANBANDHU" / "conversations.sqlite3")
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.execute("CREATE TABLE IF NOT EXISTS conversations (id TEXT PRIMARY KEY, title TEXT NOT NULL, created TEXT NOT NULL, updated TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY, conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE, role TEXT NOT NULL, content TEXT NOT NULL, created TEXT NOT NULL)")

    @contextmanager
    def _db(self) -> Generator[sqlite3.Connection, None, None]:
        db = sqlite3.connect(self.path)
        try:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys=ON")
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat()

    def create(self, title="New conversation"):
        cid, now = str(uuid.uuid4()), self._now()
        with self._db() as db:
            db.execute("INSERT INTO conversations VALUES (?, ?, ?, ?)", (cid, title, now, now))
        return cid

    def ensure(self, cid):
        with self._db() as db:
            row = db.execute("SELECT id FROM conversations WHERE id=?", (cid,)).fetchone()
        return cid if row else self.create()

    def add_message(self, cid, role, content):
        now = self._now()
        with self._db() as db:
            db.execute("INSERT INTO messages (conversation_id,role,content,created) VALUES (?,?,?,?)", (cid, role, content, now))
            db.execute("UPDATE conversations SET updated=? WHERE id=?", (now, cid))
            if role == "user":
                row = db.execute("SELECT title FROM conversations WHERE id=?", (cid,)).fetchone()
                if row and row["title"] == "New conversation":
                    db.execute("UPDATE conversations SET title=? WHERE id=?", (content[:55], cid))

    def messages(self, cid):
        with self._db() as db:
            return [dict(r) for r in db.execute("SELECT role,content,created FROM messages WHERE conversation_id=? ORDER BY id", (cid,))]

    def list_conversations(self):
        with self._db() as db:
            return [dict(r) for r in db.execute("SELECT id,title,created,updated FROM conversations ORDER BY updated DESC")]

    def delete(self, cid):
        with self._db() as db:
            db.execute("DELETE FROM messages WHERE conversation_id=?", (cid,))
            db.execute("DELETE FROM conversations WHERE id=?", (cid,))
