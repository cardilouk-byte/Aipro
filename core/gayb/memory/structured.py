"""Mémoire structurée par catégories (Partie 4.3).

Catégories prévues : utilisateur, projets, competences, preferences, documents,
conversations, taches, actions, connaissances. L'utilisateur peut consulter,
modifier et supprimer chaque entrée ; la mémoire n'est jamais modifiée
silencieusement par une action externe (toute écriture passe par une intention
explicite ou une commande de l'utilisateur).
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from gayb.memory.database import Database

CATEGORIES = (
    "utilisateur",
    "projets",
    "competences",
    "preferences",
    "documents",
    "conversations",
    "taches",
    "actions",
    "connaissances",
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class StructuredMemory:
    def __init__(self, db: Database):
        self.db = db

    def upsert(self, category: str, key: str, value: str, source: str = "user") -> dict:
        if category not in CATEGORIES:
            raise ValueError(f"Catégorie inconnue : {category}. Autorisées : {', '.join(CATEGORIES)}")
        if not key.strip():
            raise ValueError("La clé de mémoire ne peut pas être vide.")
        now = _now()
        mem_id = uuid.uuid4().hex
        self.db.execute(
            "INSERT INTO memories (id, category, key, value, source, created_at, updated_at)"
            " VALUES (?,?,?,?,?,?,?)"
            " ON CONFLICT(category, key) DO UPDATE SET value = excluded.value,"
            " source = excluded.source, updated_at = excluded.updated_at",
            (mem_id, category, key.strip(), value, source, now, now),
        )
        row = self.db.query_one(
            "SELECT * FROM memories WHERE category = ? AND key = ?", (category, key.strip())
        )
        return dict(row) if row else {}

    def list(self, category: str | None = None) -> list[dict]:
        if category:
            rows = self.db.query(
                "SELECT * FROM memories WHERE category = ? ORDER BY updated_at DESC", (category,)
            )
        else:
            rows = self.db.query("SELECT * FROM memories ORDER BY updated_at DESC")
        return [dict(r) for r in rows]

    def get(self, memory_id: str) -> dict | None:
        row = self.db.query_one("SELECT * FROM memories WHERE id = ?", (memory_id,))
        return dict(row) if row else None

    def delete(self, memory_id: str) -> bool:
        cur = self.db.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
        return cur.rowcount > 0

    def export(self) -> dict:
        return {"exported_at": _now(), "memories": self.list()}
