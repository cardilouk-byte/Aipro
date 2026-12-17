"""Fournisseur local Ollama (exigence 3.3 : fonctionnement hors ligne)."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator

import httpx

from gayb.intelligence.providers.base import ChatMessage, Provider, ProviderHealth, TaskType

_CONN_ERROR_REMEDY = (
    "Ollama ne répond pas. Installez Ollama (https://ollama.com), lancez-le "
    "(`ollama serve`), puis téléchargez un modèle, par exemple : `ollama pull qwen2.5:7b`."
)


class OllamaProvider(Provider):
    name = "ollama"
    kind = "local"

    def __init__(self, base_url: str, chat_model: str = "", timeout: float = 120.0):
        self.base_url = base_url.rstrip("/")
        self.chat_model = chat_model
        self._timeout = timeout

    async def health(self) -> ProviderHealth:
        try:
            async with httpx.AsyncClient(timeout=4.0) as client:
                resp = await client.get(f"{self.base_url}/api/tags")
                resp.raise_for_status()
                models = [m["name"] for m in resp.json().get("models", [])]
                detail = f"{len(models)} modèle(s) local(aux) détecté(s)."
                if not models:
                    detail = (
                        "Ollama est joignable mais aucun modèle n'est installé. "
                        "Téléchargez-en un : `ollama pull qwen2.5:7b` (ou via l'onglet Modèles IA)."
                    )
                return ProviderHealth(available=bool(models), detail=detail, models=models)
        except httpx.HTTPError as exc:
            return ProviderHealth(available=False, detail=f"{_CONN_ERROR_REMEDY} ({exc})")

    def supports(self, task: TaskType) -> bool:
        return task is not TaskType.RESEARCH

    async def stream(
        self, messages: list[ChatMessage], model: str | None = None
    ) -> AsyncIterator[str]:
        target = model or self.chat_model
        if not target:
            raise RuntimeError("Aucun modèle Ollama sélectionné. Configurez-en un dans Paramètres.")
        payload = {
            "model": target,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "stream": True,
        }
        async with httpx.AsyncClient(timeout=self._timeout) as client, client.stream(
            "POST", f"{self.base_url}/api/chat", json=payload
        ) as resp:
            if resp.status_code != 200:
                body = (await resp.aread()).decode("utf-8", "replace")
                raise RuntimeError(f"Ollama a répondu {resp.status_code} : {body[:300]}")
            async for line in resp.aiter_lines():
                if not line.strip():
                    continue
                data = json.loads(line)
                if data.get("error"):
                    raise RuntimeError(f"Erreur Ollama : {data['error']}")
                content = data.get("message", {}).get("content", "")
                if content:
                    yield content
                if data.get("done"):
                    break

    async def pull(self, model: str) -> AsyncIterator[dict]:
        """Télécharge un modèle et transmet la progression réelle d'Ollama."""
        async with httpx.AsyncClient(timeout=None) as client, client.stream(
            "POST", f"{self.base_url}/api/pull", json={"name": model, "stream": True}
        ) as resp:
            if resp.status_code != 200:
                body = (await resp.aread()).decode("utf-8", "replace")
                raise RuntimeError(f"Téléchargement refusé ({resp.status_code}) : {body[:300]}")
            async for line in resp.aiter_lines():
                if not line.strip():
                    continue
                data = json.loads(line)
                yield {
                    "status": data.get("status", ""),
                    "completed": data.get("completed"),
                    "total": data.get("total"),
                    "error": data.get("error"),
                }

    async def embed(self, text: str, model: str) -> list[float] | None:
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    f"{self.base_url}/api/embeddings",
                    json={"model": model, "prompt": text},
                )
                resp.raise_for_status()
                return resp.json().get("embedding")
        except httpx.HTTPError:
            return None

    def _stream_chat_vision(self, model: str, prompt: str, image_bytes: bytes):
        """Flux de chat avec image (base64) pour le moteur de vision."""
        import base64 as _base64

        payload = {
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt,
                    "images": [_base64.b64encode(image_bytes).decode("ascii")],
                }
            ],
            "stream": True,
        }

        async def _generator() -> AsyncIterator[str]:
            async with httpx.AsyncClient(timeout=180.0) as client, client.stream(
                "POST", f"{self.base_url}/api/chat", json=payload
            ) as resp:
                if resp.status_code != 200:
                    body = (await resp.aread()).decode("utf-8", "replace")
                    raise RuntimeError(f"Ollama a répondu {resp.status_code} : {body[:300]}")
                async for line in resp.aiter_lines():
                    if not line.strip():
                        continue
                    data = json.loads(line)
                    if data.get("error"):
                        raise RuntimeError(f"Erreur Ollama : {data['error']}")
                    content = data.get("message", {}).get("content", "")
                    if content:
                        yield content
                    if data.get("done"):
                        break

        return _generator()
