"""API voix : transcription, synthèse, état des backends (Partie 5)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel

from gayb.audio.activity import speech_segments
from gayb.audio.stt import Transcriber, VoiceError
from gayb.audio.tts import Speaker, wav_amplitude_envelope
from gayb.runtime import get_runtime

router = APIRouter(prefix="/voice", tags=["voice"])

_transcriber = Transcriber()
_speaker = Speaker()


@router.get("/status")
async def voice_status():
    stt = _transcriber.status()
    tts = _speaker.status()
    return {
        "stt": stt,
        "tts": tts,
        "usable": stt["available"] or tts["available"],
        "audit": "chaque transcription/synthèse est journalisée",
    }


@router.post("/transcribe")
async def transcribe(request: Request, language: str | None = None):
    wav_bytes = await request.body()
    if len(wav_bytes) < 44:
        raise HTTPException(status_code=422, detail="Corps audio vide ou trop court.")
    if len(wav_bytes) > 25 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Audio trop volumineux (max 25 Mo).")
    try:
        result = _transcriber.transcribe(wav_bytes, language)
    except VoiceError as exc:
        raise HTTPException(status_code=503, detail={"message": str(exc), "remedy": exc.remedy}) from exc
    get_runtime().audit.log("voice_transcribe", f"langue={result.get('language')}")
    return result


class SpeakRequest(BaseModel):
    text: str
    rate: int | None = None


@router.post("/speak")
async def speak(request: SpeakRequest):
    try:
        wav_bytes = _speaker.synthesize(request.text, request.rate)
    except VoiceError as exc:
        raise HTTPException(status_code=503, detail={"message": str(exc), "remedy": exc.remedy}) from exc
    get_runtime().audit.log("voice_speak", f"{len(request.text)} caractères")
    envelope = wav_amplitude_envelope(wav_bytes)
    return Response(
        content=wav_bytes,
        media_type="audio/wav",
        headers={
            "X-Frame-Ms": str(envelope["frame_ms"]),
            "X-Envelope": ",".join(str(level) for level in envelope["envelope"]),
        },
    )


@router.post("/activity")
async def activity(request: Request, threshold: float = 0.06):
    wav_bytes = await request.body()
    try:
        return speech_segments(wav_bytes, threshold)
    except VoiceError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
