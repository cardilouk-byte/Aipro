"""Gestion des tâches et projets (Parties 4.3 et 8.3)."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from gayb.memory.database import Database

ALLOWED_STATUS = ("open", "in_progress", "blocked", "done", "cancelled")


class TaskError(Exception):
    pass


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class TaskStore:
    def __init__(self, db: Database):
        self.db = db

    def create(self, title: str, conversation_id: str | None = None, due_at: str | None = None) -> dict:
        if not title.strip():
            raise TaskError("Le titre d'une tâche ne peut pas être vide.")
        task_id = uuid.uuid4().hex
        now = _now()
        self.db.execute(
            "INSERT INTO tasks (id, conversation_id, title, status, due_at, created_at, updated_at)"
            " VALUES (?,?,?,?,?,?,?)",
            (task_id, conversation_id, title.strip(), "open", due_at, now, now),
        )
        return self.get(task_id)  # type: ignore[return-value]

    def list(self, status: str | None = None) -> list[dict]:
        if status is not None and status not in ALLOWED_STATUS:
            raise TaskError(f"Statut inconnu : {status}. Autorisés : {', '.join(ALLOWED_STATUS)}")
        if status:
            rows = self.db.query("SELECT * FROM tasks WHERE status = ? ORDER BY updated_at DESC", (status,))
        else:
            rows = self.db.query("SELECT * FROM tasks ORDER BY updated_at DESC")
        return [dict(row) for row in rows]

    def get(self, task_id: str) -> dict | None:
        row = self.db.query_one("SELECT * FROM tasks WHERE id = ?", (task_id,))
        return dict(row) if row else None

    def set_status(self, task_id: str, status: str) -> dict:
        if status not in ALLOWED_STATUS:
            raise TaskError(f"Statut inconnu : {status}. Autorisés : {', '.join(ALLOWED_STATUS)}")
        if not self.get(task_id):
            raise TaskError("Tâche introuvable.")
        self.db.execute(
            "UPDATE tasks SET status = ?, updated_at = ? WHERE id = ?", (status, _now(), task_id)
        )
        return self.get(task_id)  # type: ignore[return-value]

    def set_due(self, task_id: str, due_at: str | None) -> dict:
        if not self.get(task_id):
            raise TaskError("Tâche introuvable.")
        self.db.execute(
            "UPDATE tasks SET due_at = ?, updated_at = ? WHERE id = ?", (due_at, _now(), task_id)
        )
        return self.get(task_id)  # type: ignore[return-value]

    def delete(self, task_id: str) -> bool:
        cur = self.db.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        return cur.rowcount > 0
