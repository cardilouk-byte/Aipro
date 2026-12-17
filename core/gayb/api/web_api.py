"""API recherche Internet : résultats horodatés avec sources (Partie 9)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from gayb.runtime import get_runtime
from gayb.web.search import WebError, WebSearch

router = APIRouter(prefix="/web", tags=["web"])

_search = WebSearch()


@router.get("/search")
async def web_search(q: str, max_results: int = 5):
    try:
        result = await _search.search(q, max_results)
    except WebError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    get_runtime().audit.log("web_search", q[:100])
    return result


class FetchRequest(BaseModel):
    url: str


@router.post("/fetch")
async def fetch_page(request: FetchRequest):
    try:
        result = await _search.fetch_page(request.url)
    except WebError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    get_runtime().audit.log("web_fetch", request.url[:100])
    return result
