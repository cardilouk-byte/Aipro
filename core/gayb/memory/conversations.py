"""Mémoire conversationnelle persistante (Partie 4.1)."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from gayb.memory.database import Database


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class ConversationStore:
    def __init__(self, db: Database):
        self.db = db

    def create(self, title: str = "Nouvelle conversation") -> str:
        conv_id = uuid.uuid4().hex
        now = _now()
        self.db.execute(
            "INSERT INTO conversations (id, title, created_at, updated_at) VALUES (?,?,?,?)",
            (conv_id, title, now, now),
        )
        return conv_id

    def list(self, limit: int = 100) -> list[dict]:
        rows = self.db.query(
            "SELECT c.*, (SELECT COUNT(*) FROM messages m WHERE m.conversation_id = c.id) AS message_count,"
            " (SELECT content FROM messages m WHERE m.conversation_id = c.id AND m.role='user'"
            "  ORDER BY m.created_at DESC LIMIT 1) AS last_user_message"
            " FROM conversations c ORDER BY c.updated_at DESC LIMIT ?",
            (limit,),
        )
        return [dict(r) for r in rows]

    def get(self, conversation_id: str) -> dict | None:
        row = self.db.query_one("SELECT * FROM conversations WHERE id = ?", (conversation_id,))
        return dict(row) if row else None

    def messages(self, conversation_id: str, limit: int = 500) -> list[dict]:
        rows = self.db.query(
            "SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC LIMIT ?",
            (conversation_id, limit),
        )
        return [dict(r) for r in rows]

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        provider: str | None = None,
        model: str | None = None,
        task_type: str | None = None,
    ) -> str:
        msg_id = uuid.uuid4().hex
        self.db.execute(
            "INSERT INTO messages (id, conversation_id, role, content, provider, model, task_type, created_at)"
            " VALUES (?,?,?,?,?,?,?,?)",
            (msg_id, conversation_id, role, content, provider, model, task_type, _now()),
        )
        self.db.execute(
            "UPDATE conversations SET updated_at = ? WHERE id = ?", (_now(), conversation_id)
        )
        if role == "user" and self.get(conversation_id):
            conv = self.get(conversation_id)
            if conv and conv["title"] == "Nouvelle conversation":
                self.rename(conversation_id, content.strip()[:60] or "Nouvelle conversation")
        return msg_id

    def rename(self, conversation_id: str, title: str) -> None:
        self.db.execute(
            "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
            (title, _now(), conversation_id),
        )

    def set_summary(self, conversation_id: str, summary: str) -> None:
        self.db.execute(
            "UPDATE conversations SET summary = ?, updated_at = ? WHERE id = ?",
            (summary, _now(), conversation_id),
        )

    def delete(self, conversation_id: str) -> bool:
        cur = self.db.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
        return cur.rowcount > 0
