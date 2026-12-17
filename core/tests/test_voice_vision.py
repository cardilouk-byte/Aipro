"""Tests voix et vision : contrats réels, échecs documentés (jamais simulés)."""

from __future__ import annotations

import io
import wave
from collections.abc import AsyncIterator

import pytest

from gayb.audio.stt import VoiceError
from gayb.audio.tts import wav_amplitude_envelope
from gayb.intelligence.providers.base import ProviderHealth
from gayb.vision.engine import VisionEngine, VisionError, detect_vision_model


def make_wav(samples: list[int], rate=16000) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(rate)
        frames = b"".join(
            sample.to_bytes(2, "little", signed=True) for sample in samples
        )
        writer.writeframes(frames)
    return buffer.getvalue()


def test_envelope_reflects_real_amplitude():
    silence = make_wav([0] * 16000)
    loud = make_wav([32767] * 16000)
    quiet = wav_amplitude_envelope(silence)["envelope"]
    strong = wav_amplitude_envelope(loud)["envelope"]
    assert max(quiet) == 0.0
    assert max(strong) == 1.0


def test_envelope_rejects_invalid_wav():
    with pytest.raises(VoiceError):
        wav_amplitude_envelope(b"not a wav file at all -----------------")


def test_transcriber_without_backend_is_explicit():
    from gayb.audio.stt import Transcriber

    transcriber = Transcriber()
    status = transcriber.status()
    if status["available"]:
        pytest.skip("faster-whisper installé dans cet environnement.")
    assert "faster-whisper" in status["remedy"] or "pip install" in status["remedy"]
    with pytest.raises(VoiceError, match="moteur de reconnaissance"):
        transcriber.transcribe(make_wav([0] * 16000))


def test_detect_vision_model():
    assert detect_vision_model(["qwen2.5:7b", "qwen2.5vl:7b"]) == "qwen2.5vl:7b"
    assert detect_vision_model(["llama3.1:8b", "qwen2.5:7b"]) is None


class FakeOllama:
    def __init__(self, available=True, models=()):
        self._health = ProviderHealth(available=available, models=list(models))

    async def health(self) -> ProviderHealth:
        return self._health

    def _stream_chat_vision(self, model, prompt, image_bytes) -> AsyncIterator[str]:
        async def generator() -> AsyncIterator[str]:
            yield "Analyse de l'image : un bureau avec un ordinateur."

        return generator()


@pytest.mark.anyio
async def test_vision_requires_installed_model():
    engine = VisionEngine(FakeOllama(available=True, models=["qwen2.5:7b"]))
    status = await engine.status()
    assert status["available"] is False
    assert "ollama pull" in status["remedy"]
    import base64

    fake_png = base64.b64encode(b"PNGDATA" * 40).decode()
    with pytest.raises(VisionError, match="ne peut pas être simulée"):
        await engine.analyze(fake_png, "Que vois-tu ?")


@pytest.mark.anyio
async def test_vision_analyzes_with_real_model():
    import base64

    engine = VisionEngine(FakeOllama(available=True, models=["llava:7b"]))
    result = await engine.analyze(base64.b64encode(b"PNGDATA" * 40).decode(), "Décris l'image")
    assert result["model"] == "llava:7b"
    assert "bureau" in result["analysis"]
    assert result["image_stored"] is False


@pytest.mark.anyio
async def test_vision_requires_ollama_online():
    engine = VisionEngine(FakeOllama(available=False))
    import base64

    with pytest.raises(VisionError, match="injoignable"):
        await engine.analyze(base64.b64encode(b"PNGDATA" * 40).decode(), "q")
