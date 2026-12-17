"""Tests de bout en bout de l'orchestrateur avec fournisseurs simulés (Partie 19, règle 6)."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator

import pytest
from fastapi.testclient import TestClient

from gayb.intelligence.providers.base import ChatMessage, Provider, ProviderHealth, TaskType


class FakeProvider(Provider):
    name = "fake"
    kind = "local"

    def __init__(self, available: bool = True, reply: str = "Réponse générée."):
        self.available = available
        self.reply = reply

    async def health(self) -> ProviderHealth:
        return ProviderHealth(available=self.available, detail="ok" if self.available else "hors service")

    def supports(self, task: TaskType) -> bool:
        return True

    async def stream(self, messages: list[ChatMessage], model=None) -> AsyncIterator[str]:
        for word in self.reply.split(" "):
            yield word + " "


@pytest.fixture()
def runtime_with_fake(app_client: TestClient):
    from gayb.runtime import get_runtime

    rt = get_runtime()
    original = dict(rt.providers)
    rt.providers["fake"] = FakeProvider()
    yield rt
    rt.providers.clear()
    rt.providers.update(original)


def _read_sse(response) -> list[dict]:
    events = []
    for line in response.text.splitlines():
        if line.startswith("data: ") and line.strip() != "data: [DONE]":
            events.append(json.loads(line[len("data: ") :]))
    return events


def test_chat_streams_real_generation(app_client: TestClient, runtime_with_fake):
    created = app_client.post("/chat/conversations").json()
    response = app_client.post(
        "/chat",
        json={"message": "Bonjour GAYB", "conversation_id": created["conversation_id"]},
    )
    assert response.status_code == 200
    events = _read_sse(response)
    kinds = [e["type"] for e in events]
    assert "chunk" in kinds
    assert kinds[-1] == "done"
    text = "".join(e["text"] for e in events if e["type"] == "chunk")
    assert "Réponse générée." in text


def test_chat_persists_memory_of_conversation(app_client: TestClient, runtime_with_fake):
    created = app_client.post("/chat/conversations").json()
    conv_id = created["conversation_id"]
    app_client.post("/chat", json={"message": "Bonjour GAYB", "conversation_id": conv_id})
    detail = app_client.get(f"/chat/conversations/{conv_id}").json()
    roles = [m["role"] for m in detail["messages"]]
    assert roles == ["user", "assistant"]
    assert detail["messages"][1]["provider"] == "fake"


def test_chat_without_any_provider_gives_remedy(app_client: TestClient, runtime_with_fake):
    rt = runtime_with_fake
    for name in list(rt.providers):
        rt.providers[name] = FakeProvider(available=False)
    created = app_client.post("/chat/conversations").json()
    response = app_client.post(
        "/chat",
        json={"message": "Salut", "conversation_id": created["conversation_id"]},
    )
    events = _read_sse(response)
    errors = [e for e in events if e["type"] == "error"]
    assert errors, "Une erreur diagnostiquée doit être émise."
    assert "Ollama" in errors[0]["remedy"]
    assert "ollama pull" in errors[0]["remedy"]


def test_semantic_search_endpoint(app_client: TestClient):
    import asyncio

    from gayb.runtime import get_runtime

    rt = get_runtime()
    asyncio.run(rt.vectors.add("document", "doc1", "Le bilan comptable présente l'actif et le passif."))
    result = app_client.get("/memory/search", params={"q": "bilan actif passif"}).json()
    assert result["results"]
    assert result["results"][0]["ref_id"] == "doc1"
