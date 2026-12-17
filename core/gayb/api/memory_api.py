"""API mémoire : consultation, modification, suppression, export, recherche sémantique."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from gayb.runtime import get_runtime

router = APIRouter(prefix="/memory", tags=["memory"])


class MemoryUpsert(BaseModel):
    category: str
    key: str = Field(min_length=1)
    value: str
    source: str = "user"


@router.get("")
async def list_memories(category: str | None = None):
    return {"memories": get_runtime().memory.list(category)}


@router.post("")
async def upsert_memory(entry: MemoryUpsert):
    try:
        saved = get_runtime().memory.upsert(entry.category, entry.key, entry.value, entry.source)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    get_runtime().audit.log("memory_upsert", f"{entry.category}/{entry.key}")
    return saved


@router.delete("/{memory_id}")
async def delete_memory(memory_id: str):
    ok = get_runtime().memory.delete(memory_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Entrée de mémoire introuvable.")
    get_runtime().audit.log("memory_delete", memory_id)
    return {"ok": True}


@router.get("/export")
async def export_memory():
    get_runtime().audit.log("memory_export", "export JSON demandé")
    return get_runtime().memory.export()


@router.get("/search")
async def semantic_search(q: str, k: int = 5):
    results = await get_runtime().vectors.search(q, k)
    return {"query": q, "results": results}
