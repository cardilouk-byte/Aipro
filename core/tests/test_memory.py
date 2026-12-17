"""Tests de la couche mémoire (Partie 4)."""

from __future__ import annotations

from gayb.memory.conversations import ConversationStore
from gayb.memory.database import Database
from gayb.memory.structured import StructuredMemory


def make_store(tmp_path):
    db = Database(tmp_path / "test.db")
    return ConversationStore(db), StructuredMemory(db), db


def test_conversation_persistence(tmp_path):
    convs, _, _ = make_store(tmp_path)
    conv_id = convs.create()
    convs.add_message(conv_id, "user", "Bonjour GAYB")
    convs.add_message(conv_id, "assistant", "Bonjour ! Comment puis-je aider ?")
    convs.add_message(conv_id, "user", "Souviens-toi du projet Alpha")

    messages = convs.messages(conv_id)
    assert [m["role"] for m in messages] == ["user", "assistant", "user"]
    conv = convs.get(conv_id)
    assert conv["title"].startswith("Bonjour GAYB")


def test_structured_memory_categories(tmp_path):
    _, memory, _ = make_store(tmp_path)
    saved = memory.upsert("projets", "alpha", "Refonte du site, échéance mars.")
    assert saved["category"] == "projets"
    memory.upsert("projets", "alpha", "Refonte du site, échéance avril.")
    entries = memory.list("projets")
    assert len(entries) == 1
    assert entries[0]["value"].endswith("avril.")


def test_structured_memory_rejects_unknown_category(tmp_path):
    _, memory, _ = make_store(tmp_path)
    try:
        memory.upsert("inconnu", "clé", "valeur")
        raised = False
    except ValueError:
        raised = True
    assert raised


def test_delete_memory(tmp_path):
    _, memory, _ = make_store(tmp_path)
    saved = memory.upsert("preferences", "langue", "fr")
    assert memory.delete(saved["id"])
    assert memory.get(saved["id"]) is None
