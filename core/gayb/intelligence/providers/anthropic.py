"""Fournisseur cloud Anthropic Claude (mode connecté, Partie 3.2)."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator

import httpx

from gayb.intelligence.providers.base import ChatMessage, Provider, ProviderHealth, TaskType


class AnthropicProvider(Provider):
    name = "anthropic"
    kind = "cloud"
    _BASE = "https://api.anthropic.com/v1"

    def __init__(self, api_key: str, model: str = "claude-3-5-haiku-latest"):
        self.api_key = api_key
        self.model = model

    async def health(self) -> ProviderHealth:
        if not self.api_key:
            return ProviderHealth(
                available=False,
                detail="Aucune clé API Anthropic configurée (Paramètres → Fournisseurs).",
            )
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(
                    f"{self._BASE}/models",
                    headers={"x-api-key": self.api_key, "anthropic-version": "2023-06-01"},
                )
                if resp.status_code in (401, 403):
                    return ProviderHealth(available=False, detail="Clé API Anthropic refusée.")
                resp.raise_for_status()
                models = [m["id"] for m in resp.json().get("data", [])]
                return ProviderHealth(True, "Clé Anthropic valide.", models)
        except httpx.HTTPError as exc:
            return ProviderHealth(available=False, detail=f"Anthropic injoignable : {exc}")

    def supports(self, task: TaskType) -> bool:
        return task is not TaskType.SYSTEM_ACTION

    async def stream(
        self, messages: list[ChatMessage], model: str | None = None
    ) -> AsyncIterator[str]:
        if not self.api_key:
            raise RuntimeError("Aucune clé API Anthropic configurée.")
        target = model or self.model
        system = "\n".join(m.content for m in messages if m.role == "system")
        payload = {
            "model": target,
            "max_tokens": 4096,
            "stream": True,
            "messages": [
                {"role": m.role, "content": m.content}
                for m in messages
                if m.role in ("user", "assistant")
            ],
        }
        if system:
            payload["system"] = system
        headers = {"x-api-key": self.api_key, "anthropic-version": "2023-06-01"}
        async with httpx.AsyncClient(timeout=120.0) as client, client.stream(
            "POST", f"{self._BASE}/messages", json=payload, headers=headers
        ) as resp:
            if resp.status_code != 200:
                body = (await resp.aread()).decode("utf-8", "replace")
                raise RuntimeError(f"Anthropic a répondu {resp.status_code} : {body[:300]}")
            async for line in resp.aiter_lines():
                if not line.startswith("data: "):
                    continue
                data = json.loads(line[len("data: ") :])
                if (
                    data.get("type") == "content_block_delta"
                    and data.get("delta", {}).get("type") == "text_delta"
                ):
                    yield data["delta"]["text"]
