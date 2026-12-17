"""API conversation et chat en streaming SSE."""

from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from gayb.runtime import get_runtime

router = APIRouter(prefix="/chat", tags=["chat"])


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    conversation_id: str | None = None


def _sse(event: dict) -> str:
    return f"data: {json.dumps(event, ensure_ascii=False)}\n\n"


@router.post("")
async def chat(request: ChatRequest):
    rt = get_runtime()
    conversation_id = request.conversation_id or rt.conversations.create()
    if not rt.conversations.get(conversation_id):
        raise HTTPException(status_code=404, detail="Conversation introuvable.")

    async def event_stream():
        yield _sse({"type": "start", "conversation_id": conversation_id})
        try:
            async for event in rt.orchestrator.respond(conversation_id, request.message):
                yield _sse(event)
        except Exception as exc:  # noqa: BLE001 — une erreur réseau ne doit jamais couper sans diagnostic
            yield _sse({"type": "error", "failures": [str(exc)], "remedy": str(exc)})
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/conversations")
async def list_conversations(limit: int = 100):
    return {"conversations": get_runtime().conversations.list(limit)}


@router.post("/conversations")
async def create_conversation(title: str = "Nouvelle conversation"):
    rt = get_runtime()
    conv_id = rt.conversations.create(title)
    rt.audit.log("conversation_create", conv_id)
    return {"conversation_id": conv_id, **rt.conversations.get(conv_id)}


@router.get("/conversations/{conversation_id}")
async def get_conversation(conversation_id: str):
    rt = get_runtime()
    conv = rt.conversations.get(conversation_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation introuvable.")
    return {**conv, "messages": rt.conversations.messages(conversation_id)}


@router.patch("/conversations/{conversation_id}")
async def rename_conversation(conversation_id: str, title: str):
    rt = get_runtime()
    if not rt.conversations.get(conversation_id):
        raise HTTPException(status_code=404, detail="Conversation introuvable.")
    rt.conversations.rename(conversation_id, title)
    return {"ok": True}


@router.post("/conversations/{conversation_id}/summary")
async def summarize_conversation(conversation_id: str):
    rt = get_runtime()
    conv = rt.conversations.get(conversation_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation introuvable.")
    messages = rt.conversations.messages(conversation_id)
    transcript = "\n".join(
        f"{'Utilisateur' if m['role'] == 'user' else 'GAYB'} : {m['content']}"
        for m in messages
        if m["role"] in ("user", "assistant")
    )
    if len(transcript.strip()) < 40:
        raise HTTPException(status_code=422, detail="Conversation trop courte pour être résumée.")
    try:
        summary, provider = await rt.orchestrator.summarize_text(transcript[:20_000])
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    rt.conversations.set_summary(conversation_id, summary)
    rt.audit.log("conversation_summary", conversation_id)
    return {"conversation_id": conversation_id, "summary": summary, "provider": provider}


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(conversation_id: str):
    ok = get_runtime().conversations.delete(conversation_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Conversation introuvable.")
    return {"ok": True}
