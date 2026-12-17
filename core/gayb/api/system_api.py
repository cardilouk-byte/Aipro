"""API diagnostics, santé, paramètres et audit."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from gayb import __version__, config, diagnostics
from gayb.runtime import get_runtime

router = APIRouter(tags=["system"])


@router.get("/health")
async def health():
    rt = get_runtime()
    local_ok = (await rt.providers["ollama"].health()).available
    cloud_ok = False
    for provider in rt.providers.values():
        if provider.kind == "cloud" and (await provider.health()).available:
            cloud_ok = True
            break
    mode = "local" if local_ok else ("cloud" if cloud_ok else "none")
    return {"status": "ok", "mode": mode, "version": __version__}


@router.get("/diagnostics")
async def diagnostics_report():
    return await diagnostics.run_diagnostics(get_runtime().providers)


@router.get("/settings")
async def get_settings():
    return config.settings_summary()


class SettingsUpdate(BaseModel):
    settings: dict


@router.put("/settings")
async def update_settings(update: SettingsUpdate):
    config.save_settings(update.settings)
    rt = get_runtime()
    cfg = config.load_settings()
    rt.providers["ollama"].chat_model = cfg["providers"]["ollama"].get("chat_model", "")  # type: ignore[attr-defined]
    rt.providers["ollama"].base_url = cfg["providers"]["ollama"]["base_url"].rstrip("/")  # type: ignore[attr-defined]
    for name in ("gemini", "anthropic", "groq"):
        rt.providers[name].api_key = cfg["providers"][name]["api_key"]
        rt.providers[name].model = cfg["providers"][name]["model"]
    rt.audit.log("settings_update", "paramètres modifiés depuis l'interface")
    return config.settings_summary()


@router.get("/audit")
async def audit_log(limit: int = 200):
    if limit < 1 or limit > 1000:
        raise HTTPException(status_code=422, detail="limit doit être entre 1 et 1000.")
    return {"entries": get_runtime().audit.list(limit)}
