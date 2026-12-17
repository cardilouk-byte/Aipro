"""Tests du routage multi-fournisseurs (Parties 3.2 et 3.4)."""

from __future__ import annotations

from gayb.intelligence.providers.base import TaskType
from gayb.intelligence.router import build_provider_order, classify


def test_classify_accounting():
    assert classify("Prépare l'écriture comptable pour un achat de fournitures") == TaskType.ACCOUNTING


def test_classify_code():
    assert classify("il y a un bug python dans ma fonction") == TaskType.CODE


def test_classify_default_conversation():
    assert classify("Bonjour, comment vas-tu ?") == TaskType.CONVERSATION


class FakeProvider:
    def __init__(self, name: str, kind: str):
        self.name = name
        self.kind = kind


def test_local_preferred_when_available():
    providers = {
        "ollama": FakeProvider("ollama", "local"),
        "gemini": FakeProvider("gemini", "cloud"),
    }
    decision = build_provider_order(
        TaskType.CONVERSATION, providers, {"ollama": True, "gemini": True}, prefer_local=True
    )
    assert decision.provider_order[0] == "ollama"


def test_falls_back_to_cloud_when_local_offline():
    providers = {
        "ollama": FakeProvider("ollama", "local"),
        "gemini": FakeProvider("gemini", "cloud"),
        "groq": FakeProvider("groq", "cloud"),
    }
    decision = build_provider_order(
        TaskType.CODE,
        providers,
        {"ollama": False, "gemini": True, "groq": True},
        prefer_local=True,
    )
    assert decision.provider_order[0] in ("groq", "gemini")


def test_no_provider_available_still_returns_order_with_warning():
    providers = {"ollama": FakeProvider("ollama", "local")}
    decision = build_provider_order(TaskType.CONVERSATION, providers, {"ollama": False})
    assert decision.provider_order == ["ollama"]
    assert any("diagnostic" in reason for reason in decision.reasons)
