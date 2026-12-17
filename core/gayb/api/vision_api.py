"""API vision : analyse d'image réelle via modèle local, jamais simulée."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from gayb.runtime import get_runtime
from gayb.vision.engine import VisionEngine, VisionError

router = APIRouter(prefix="/vision", tags=["vision"])

_engine: VisionEngine | None = None


def get_engine() -> VisionEngine:
    global _engine
    if _engine is None:
        _engine = VisionEngine(get_runtime().providers["ollama"])
    return _engine


@router.get("/status")
async def vision_status():
    return await get_engine().status()


class AnalyzeRequest(BaseModel):
    image_base64: str = Field(min_length=50)
    question: str = ""


@router.post("/analyze")
async def analyze(request: AnalyzeRequest):
    try:
        result = await get_engine().analyze(request.image_base64, request.question)
    except VisionError as exc:
        raise HTTPException(status_code=503, detail={"message": str(exc), "remedy": exc.remedy}) from exc
    get_runtime().audit.log("vision_analyze", f"modèle={result['model']}")
    return result
