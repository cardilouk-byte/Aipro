"""Journal d'audit des actions importantes (Partie 14 : journaliser les actions)."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from gayb.memory.database import Database


class AuditLog:
    def __init__(self, db: Database):
        self.db = db

    def log(self, action: str, detail: str = "") -> str:
        entry_id = uuid.uuid4().hex
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        self.db.execute(
            "INSERT INTO audit_log (id, action, detail, created_at) VALUES (?,?,?,?)",
            (entry_id, action, detail, now),
        )
        return entry_id

    def list(self, limit: int = 200) -> list[dict]:
        rows = self.db.query(
            "SELECT * FROM audit_log ORDER BY created_at DESC LIMIT ?", (limit,)
        )
        return [dict(r) for r in rows]
