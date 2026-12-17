"""Vision artificielle (Partie 6) : analyse d'images via un modèle local.

Aucune analyse simulée : l'image est envoyée à un modèle de vision installé
dans Ollama (ex. : llava, qwen2.5vl). Les images ne sont jamais persistées et
ne quittent la machine que si le modèle local est injoignable (aucun envoi
cloud automatique — exigence 6.4).
"""

from __future__ import annotations

import base64
import binascii


class VisionError(Exception):
    def __init__(self, message: str, remedy: str = ""):
        super().__init__(message)
        self.remedy = remedy


_VISION_RECOMMENDATIONS = (
    "Installez un modèle de vision local, par exemple : `ollama pull qwen2.5vl:7b` "
    "ou `ollama pull llava:7b`, puis sélectionnez-le dans « Modèles IA »."
)

KNOWN_VISION_MODELS = ("qwen2.5vl", "qwen2-vl", "llava", "minicpm-v", "moondream", "bakllava")


def decode_image(image_base64: str) -> bytes:
    try:
        data = base64.b64decode(image_base64, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise VisionError(f"Image base64 invalide : {exc}") from exc
    if len(data) < 100:
        raise VisionError("Image trop petite pour être valide.")
    if len(data) > 10 * 1024 * 1024:
        raise VisionError("Image trop volumineuse (max 10 Mo).")
    return data


def detect_vision_model(installed: list[str]) -> str | None:
    """Trouve un modèle de vision installé (préfixes connus)."""
    for model in installed:
        lowered = model.lower()
        for known in KNOWN_VISION_MODELS:
            if lowered.startswith(known):
                return model
    return None


class VisionEngine:
    def __init__(self, ollama_provider):
        self.ollama = ollama_provider

    async def status(self) -> dict:
        health = await self.ollama.health()
        model = detect_vision_model(health.models) if health.available else None
        return {
            "available": model is not None,
            "model": model,
            "installed_models": health.models,
            "remedy": "" if model else _VISION_RECOMMENDATIONS,
        }

    async def analyze(self, image_base64: str, question: str) -> dict:
        data = decode_image(image_base64)
        health = await self.ollama.health()
        if not health.available:
            raise VisionError(
                "Ollama est injoignable : l'analyse d'image nécessite un modèle local.",
                "Lancez `ollama serve`. " + _VISION_RECOMMENDATIONS,
            )
        model = detect_vision_model(health.models)
        if model is None:
            raise VisionError(
                "Aucun modèle de vision installé : l'analyse ne peut pas être simulée.",
                _VISION_RECOMMENDATIONS,
            )
        prompt = question.strip() or (
            "Décris précisément cette image : objets, texte visible, contexte."
        )
        generator = self.ollama._stream_chat_vision(model, prompt, data)
        parts = ""
        async for chunk in generator:
            parts += chunk
        return {"model": model, "analysis": parts.strip(), "image_stored": False}
