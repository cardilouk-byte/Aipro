"""Détection d'activité vocale (Partie 5.1 : silence, fin de phrase).

Détection par énergie : déterministe, sans dépendance, utilisable en continu.
Le frontend l'utilise via l'analyse locale du flux MediaRecorder.
"""

from __future__ import annotations

import audioop  # noqa: F401 — conservé pour compat ; implémentation : wav_amplitude_envelope

from gayb.audio.tts import wav_amplitude_envelope


def speech_segments(wav_bytes: bytes, threshold: float = 0.06, frame_ms: int = 30) -> dict:
    """Renvoie les segments [début, fin] en secondes où la voix est détectée."""
    info = wav_amplitude_envelope(wav_bytes, frame_ms)
    segments: list[list[float]] = []
    current_start: float | None = None
    for index, level in enumerate(info["envelope"]):
        speaking = level >= threshold
        time = index * info["frame_ms"] / 1000
        if speaking and current_start is None:
            current_start = time
        if not speaking and current_start is not None:
            segments.append([round(current_start, 2), round(time, 2)])
            current_start = None
    if current_start is not None:
        segments.append([round(current_start, 2), round(len(info["envelope"]) * info["frame_ms"] / 1000, 2)])
    return {
        "segments": segments,
        "speech_ratio": round(sum(b - a for a, b in segments) / max(len(info["envelope"]) * info["frame_ms"] / 1000, 0.001), 3),
        "threshold": threshold,
    }
