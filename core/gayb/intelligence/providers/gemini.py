"""Fournisseur cloud Google Gemini (mode connecté, Partie 3.2)."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator

import httpx

from gayb.intelligence.providers.base import ChatMessage, Provider, ProviderHealth, TaskType


class GeminiProvider(Provider):
    name = "gemini"
    kind = "cloud"
    _BASE = "https://generativelanguage.googleapis.com/v1beta"

    def __init__(self, api_key: str, model: str = "gemini-2.0-flash"):
        self.api_key = api_key
        self.model = model

    async def health(self) -> ProviderHealth:
        if not self.api_key:
            return ProviderHealth(
                available=False,
                detail="Aucune clé API Gemini configurée (Paramètres → Fournisseurs).",
            )
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(
                    f"{self._BASE}/models", params={"key": self.api_key}
                )
                if resp.status_code in (400, 403):
                    return ProviderHealth(available=False, detail="Clé API Gemini refusée.")
                resp.raise_for_status()
                models = [
                    m["name"].removeprefix("models/")
                    for m in resp.json().get("models", [])
                    if "generateContent" in str(m.get("supportedGenerationMethods", []))
                ]
                return ProviderHealth(True, "Clé Gemini valide.", models)
        except httpx.HTTPError as exc:
            return ProviderHealth(available=False, detail=f"Gemini injoignable : {exc}")

    def supports(self, task: TaskType) -> bool:
        return task is not TaskType.SYSTEM_ACTION

    async def stream(
        self, messages: list[ChatMessage], model: str | None = None
    ) -> AsyncIterator[str]:
        if not self.api_key:
            raise RuntimeError("Aucune clé API Gemini configurée.")
        target = model or self.model
        system = "\n".join(m.content for m in messages if m.role == "system")
        contents = [
            {"role": "model" if m.role == "assistant" else "user", "parts": [{"text": m.content}]}
            for m in messages
            if m.role in ("user", "assistant")
        ]
        payload: dict = {"contents": contents}
        if system:
            payload["systemInstruction"] = {"parts": [{"text": system}]}
        async with httpx.AsyncClient(timeout=120.0) as client, client.stream(
            "POST",
            f"{self._BASE}/models/{target}:streamGenerateContent",
            params={"alt": "sse", "key": self.api_key},
            json=payload,
        ) as resp:
            if resp.status_code != 200:
                body = (await resp.aread()).decode("utf-8", "replace")
                raise RuntimeError(f"Gemini a répondu {resp.status_code} : {body[:300]}")
            async for line in resp.aiter_lines():
                if not line.startswith("data: "):
                    continue
                data = json.loads(line[len("data: ") :])
                for candidate in data.get("candidates", []):
                    for part in candidate.get("content", {}).get("parts", []):
                        if part.get("text"):
                            yield part["text"]
