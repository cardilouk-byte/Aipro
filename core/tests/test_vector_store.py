"""Tests de la base vectorielle locale (Partie 4.2)."""

from __future__ import annotations

import asyncio

from gayb.memory.database import Database
from gayb.memory.vector_store import VectorStore, cosine, hash_embed


def test_hash_embedding_is_deterministic_and_normalized():
    a = hash_embed("Comptabilité générale : le journal comptable")
    b = hash_embed("Comptabilité générale : le journal comptable")
    assert a == b
    assert abs(sum(v * v for v in a) - 1.0) < 1e-9


def test_hash_embedding_differentiates_texts():
    a = hash_embed("recette de gâteau au chocolat")
    b = hash_embed("équation de Schrödinger en mécanique quantique")
    assert cosine(a, b) < 0.5


def test_semantic_search_ranks_relevant_first(tmp_path):
    db = Database(tmp_path / "test.db")
    store = VectorStore(db)
    docs = [
        ("doc1", "Le grand livre comptable enregistre toutes les écritures."),
        ("doc2", "La photosynthèse transforme la lumière en énergie chimique."),
        ("doc3", "La balance comptable vérifie l'équilibre débit crédit."),
    ]
    for ref_id, text in docs:
        asyncio.run(store.add("document", ref_id, text))

    results = asyncio.run(store.search("écritures comptables débit crédit", k=3))
    assert results[0]["ref_id"] in ("doc1", "doc3")
    assert results[0]["ref_id"] != "doc2"
    assert results[0]["score"] > results[-1]["score"] or len(results) == 1


def test_search_with_no_index_returns_empty(tmp_path):
    db = Database(tmp_path / "test.db")
    store = VectorStore(db)
    assert asyncio.run(store.search("n'importe quoi")) == []
