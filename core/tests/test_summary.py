"""Tests du résumé automatique des conversations (Partie 4.1)."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_summary_generated_and_stored(app_client: TestClient, runtime_with_fake):
    created = app_client.post("/chat/conversations").json()
    app_client.post("/chat", json={"message": "Bonjour", "conversation_id": created["conversation_id"]})
    response = app_client.post(f"/chat/conversations/{created['conversation_id']}/summary")
    assert response.status_code == 200
    body = response.json()
    assert body["provider"] == "fake"
    assert body["summary"].strip()
    detail = app_client.get(f"/chat/conversations/{created['conversation_id']}").json()
    assert detail["summary"] == body["summary"]


def test_summary_too_short_conversation(app_client: TestClient, runtime_with_fake):
    created = app_client.post("/chat/conversations").json()
    response = app_client.post(f"/chat/conversations/{created['conversation_id']}/summary")
    assert response.status_code == 422


def test_summary_without_provider_is_explicit(app_client: TestClient, runtime_with_fake):
    from tests.conftest import FakeProvider

    created = app_client.post("/chat/conversations").json()
    app_client.post("/chat", json={"message": "Bonjour", "conversation_id": created["conversation_id"]})
    for name in list(runtime_with_fake.providers):
        runtime_with_fake.providers[name] = FakeProvider(available=False)
    response = app_client.post(f"/chat/conversations/{created['conversation_id']}/summary")
    assert response.status_code == 503
    assert "moteur" in response.json()["detail"].lower()
