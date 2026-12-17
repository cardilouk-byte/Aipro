"""Fournisseur cloud Groq, API compatible OpenAI (Partie 3.2)."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator

import httpx

from gayb.intelligence.providers.base import ChatMessage, Provider, ProviderHealth, TaskType


class GroqProvider(Provider):
    name = "groq"
    kind = "cloud"
    _BASE = "https://api.groq.com/openai/v1"

    def __init__(self, api_key: str, model: str = "llama-3.1-8b-instant"):
        self.api_key = api_key
        self.model = model

    async def health(self) -> ProviderHealth:
        if not self.api_key:
            return ProviderHealth(
                available=False,
                detail="Aucune clé API Groq configurée (Paramètres → Fournisseurs).",
            )
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(
                    f"{self._BASE}/models", headers={"Authorization": f"Bearer {self.api_key}"}
                )
                if resp.status_code in (401, 403):
                    return ProviderHealth(available=False, detail="Clé API Groq refusée.")
                resp.raise_for_status()
                models = [m["id"] for m in resp.json().get("data", [])]
                return ProviderHealth(True, "Clé Groq valide.", models)
        except httpx.HTTPError as exc:
            return ProviderHealth(available=False, detail=f"Groq injoignable : {exc}")

    def supports(self, task: TaskType) -> bool:
        return task is not TaskType.SYSTEM_ACTION

    async def stream(
        self, messages: list[ChatMessage], model: str | None = None
    ) -> AsyncIterator[str]:
        if not self.api_key:
            raise RuntimeError("Aucune clé API Groq configurée.")
        target = model or self.model
        payload = {
            "model": target,
            "stream": True,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
        }
        async with httpx.AsyncClient(timeout=120.0) as client, client.stream(
            "POST",
            f"{self._BASE}/chat/completions",
            json=payload,
            headers={"Authorization": f"Bearer {self.api_key}"},
        ) as resp:
            if resp.status_code != 200:
                body = (await resp.aread()).decode("utf-8", "replace")
                raise RuntimeError(f"Groq a répondu {resp.status_code} : {body[:300]}")
            async for line in resp.aiter_lines():
                if not line.startswith("data: "):
                    continue
                raw = line[len("data: ") :]
                if raw.strip() == "[DONE]":
                    break
                data = json.loads(raw)
                delta = data.get("choices", [{}])[0].get("delta", {})
                if delta.get("content"):
                    yield delta["content"]
