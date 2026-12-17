"""Tests des diagnostics et des API système (exigences 3.3 et 14)."""

from __future__ import annotations

from collections.abc import AsyncIterator

from fastapi.testclient import TestClient

from gayb import diagnostics
from gayb.intelligence.providers.base import ChatMessage, Provider, ProviderHealth, TaskType


class OfflineProvider(Provider):
    name = "ollama"
    kind = "local"

    async def health(self) -> ProviderHealth:
        return ProviderHealth(
            available=False,
            detail="Ollama ne répond pas. Installez Ollama puis lancez `ollama serve`.",
        )

    def supports(self, task: TaskType) -> bool:
        return True

    async def stream(self, messages: list[ChatMessage], model=None) -> AsyncIterator[str]:
        yield ""


def test_diagnostics_reports_remedy_for_offline_provider():
    import asyncio

    report = asyncio.run(diagnostics.run_diagnostics({"ollama": OfflineProvider()}))
    checks = {c["name"]: c for c in report["checks"]}
    assert checks["provider:ollama"]["ok"] is False
    assert "ollama serve" in checks["provider:ollama"]["detail"]
    assert "internet" in checks
    assert "ram" in checks
    assert "disk" in checks


def test_recommended_models_filtered_by_ram():
    assert diagnostics.recommended_models(16.0)
    assert diagnostics.recommended_models(2.0) == []


def test_health_endpoint_reports_mode(app_client: TestClient):
    response = app_client.get("/health")
    assert response.status_code == 200
    assert response.json()["mode"] in ("local", "cloud", "none")


def test_audit_log_records_actions(app_client: TestClient):
    app_client.post("/chat/conversations")
    entries = app_client.get("/audit").json()["entries"]
    assert entries, "L'audit doit enregistrer les actions importantes."


def test_settings_roundtrip_masks_api_key(app_client: TestClient):
    app_client.put("/settings", json={"settings": {"providers": {"gemini": {"api_key": "AIzaSyD-SECRET123456"}}}})
    summary = app_client.get("/settings").json()
    assert summary["providers"]["gemini"]["api_key"].startswith("AIza")
    assert "SECRET123456" not in summary["providers"]["gemini"]["api_key"]
