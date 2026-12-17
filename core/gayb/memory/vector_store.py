"""Base vectorielle locale pour la recherche sémantique (Partie 4.2).

Deux méthodes d'embedding, choisies automatiquement :
- `ollama:<model>` : embeddings via un modèle local Ollama (si installé) — qualité supérieure ;
- `hash` : embedding déterministe par hachage de trigrammes de caractères (aucune dépendance,
  fonctionne strictement hors ligne, qualité lexicale de base).

La méthode utilisée est enregistrée avec chaque vecteur : la recherche compare
uniquement des vecteurs de la même méthode, jamais deux espaces différents.
"""

from __future__ import annotations

import hashlib
import json
import math
import uuid
from datetime import datetime, timezone

from gayb.memory.database import Database

HASH_DIM = 384


def hash_embed(text: str, dim: int = HASH_DIM) -> list[float]:
    """Embedding déterministe hors ligne : trigrammes de caractères hachés."""
    normalized = " " + " ".join(text.lower().split()) + " "
    vec = [0.0] * dim
    for i in range(len(normalized) - 2):
        trigram = normalized[i : i + 3]
        digest = hashlib.md5(trigram.encode("utf-8")).digest()
        idx = int.from_bytes(digest[:4], "big") % dim
        sign = 1.0 if digest[4] % 2 == 0 else -1.0
        vec[idx] += sign
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def cosine(a: list[float], b: list[float]) -> float:
    if len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(x * x for x in b)) or 1.0
    return dot / (na * nb)


class VectorStore:
    def __init__(self, db: Database, embed_fn=None):
        self.db = db
        self._embed_fn = embed_fn

    def set_embed_fn(self, embed_fn) -> None:
        self._embed_fn = embed_fn

    async def embed(self, text: str) -> tuple[list[float], str]:
        if self._embed_fn is not None:
            vec, method = await self._embed_fn(text)
            if vec:
                return vec, method
        return hash_embed(text), "hash"

    async def add(self, ref_type: str, ref_id: str, text: str) -> str:
        vec, method = await self.embed(text)
        emb_id = uuid.uuid4().hex
        self.db.execute(
            "INSERT INTO embeddings (id, ref_type, ref_id, text, vector, dim, method, created_at)"
            " VALUES (?,?,?,?,?,?,?,?)",
            (
                emb_id,
                ref_type,
                ref_id,
                text,
                json.dumps(vec),
                len(vec),
                method,
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
            ),
        )
        return emb_id

    async def search(
        self, query: str, k: int = 5, ref_type: str | None = None
    ) -> list[dict]:
        qvec, method = await self.embed(query)
        if ref_type:
            rows = self.db.query(
                "SELECT * FROM embeddings WHERE method = ? AND ref_type = ?", (method, ref_type)
            )
        else:
            rows = self.db.query("SELECT * FROM embeddings WHERE method = ?", (method,))
        scored = []
        for row in rows:
            try:
                vec = json.loads(row["vector"])
            except json.JSONDecodeError:
                continue
            score = cosine(qvec, vec)
            scored.append(
                {
                    "id": row["id"],
                    "ref_type": row["ref_type"],
                    "ref_id": row["ref_id"],
                    "text": row["text"],
                    "score": round(score, 4),
                }
            )
        scored.sort(key=lambda item: item["score"], reverse=True)
        return scored[:k]
