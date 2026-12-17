"""API modèles IA : disponibilité réelle, téléchargement local avec progression."""

from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from gayb.runtime import get_runtime

router = APIRouter(prefix="/models", tags=["models"])


@router.get("")
async def list_models():
    rt = get_runtime()
    out = {}
    for name, provider in rt.providers.items():
        try:
            health = await provider.health()
            health_data = {
                "available": health.available,
                "detail": health.detail,
                "models": health.models,
            }
        except Exception as exc:  # noqa: BLE001 — un fournisseur défaillant ne bloque pas les autres
            health_data = {"available": False, "detail": str(exc), "models": []}
        out[name] = {"kind": provider.kind, **health_data}
    return {"providers": out}


@router.post("/pull")
async def pull_model(model: str):
    rt = get_runtime()
    provider = rt.providers.get("ollama")
    if provider is None or not hasattr(provider, "pull"):
        raise HTTPException(status_code=501, detail="Téléchargement local indisponible.")

    async def progress_stream():
        try:
            async for progress in provider.pull(model):  # type: ignore[attr-defined]
                yield f"data: {json.dumps(progress, ensure_ascii=False)}\n\n"
            yield f"data: {json.dumps({'status': 'done'})}\n\n"
        except Exception as exc:  # noqa: BLE001
            yield f"data: {json.dumps({'error': str(exc)}, ensure_ascii=False)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(progress_stream(), media_type="text/event-stream")


@router.post("/select")
async def select_model(provider_name: str, model: str):
    from gayb import config

    settings = config.load_settings()
    if provider_name not in settings["providers"]:
        raise HTTPException(status_code=404, detail="Fournisseur inconnu.")
    settings["providers"][provider_name]["chat_model" if provider_name == "ollama" else "model"] = model
    config.save_settings(settings)
    rt = get_runtime()
    ollama_cfg = config.load_settings()["providers"]["ollama"]
    rt.providers["ollama"].chat_model = ollama_cfg.get("chat_model", "")  # type: ignore[attr-defined]
    rt.audit.log("model_select", f"{provider_name}={model}")
    return {"ok": True, "provider": provider_name, "model": model}
