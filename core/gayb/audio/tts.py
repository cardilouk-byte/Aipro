"""Synthèse vocale locale (Partie 5.3).

Backend : pyttsx3 (SAPI5 sur Windows, espeak ailleurs), installé en option.
La sortie est un flux WAV reproductible par l'interface ; la synchronisation
labiale est dérivée de l'amplitude réelle de ce WAV côté client.
"""

from __future__ import annotations

import io
import wave

from gayb.audio.stt import VoiceError

_INSTALL_TTS = (
    "pip install pyttsx3 (Windows : voix SAPI natives ; Linux : apt install espeak)."
)


class Speaker:
    def __init__(self, rate: int = 175):
        self.rate = rate
        self._engine = None
        self._checked = False

    def status(self) -> dict:
        available = self._ensure_engine()
        return {
            "backend": "pyttsx3" if available else None,
            "rate": self.rate,
            "available": available,
            "remedy": "" if available else _INSTALL_TTS,
        }

    def _ensure_engine(self) -> bool:
        if self._checked:
            return self._engine is not None
        self._checked = True
        try:
            import pyttsx3  # type: ignore

            self._engine = pyttsx3.init()
            self._engine.setProperty("rate", self.rate)
            return True
        except Exception:  # noqa: BLE001 — pyttsx3 échoue différemment selon la plateforme
            self._engine = None
            return False

    def synthesize(self, text: str, rate: int | None = None) -> bytes:
        if not text.strip():
            raise VoiceError("Texte vide : rien à synthétiser.")
        if not self._ensure_engine():
            raise VoiceError(
                "Aucun moteur de synthèse vocale local n'est installé.", _INSTALL_TTS
            )
        import tempfile
        from pathlib import Path

        assert self._engine is not None
        if rate:
            self._engine.setProperty("rate", rate)
        out_path = Path(tempfile.mkstemp(suffix=".wav")[1])
        try:
            self._engine.save_to_file(text, str(out_path))
            self._engine.runAndWait()
            if not out_path.exists():
                raise VoiceError(
                    "Le moteur TTS n'a produit aucun fichier audio.",
                    "Vérifiez qu'une voix système est installée (Paramètres Windows → Voix).",
                )
            return out_path.read_bytes()
        finally:
            out_path.unlink(missing_ok=True)


def wav_amplitude_envelope(wav_bytes: bytes, frame_ms: int = 50) -> dict:
    """Extrait l'enveloppe d'amplitude réelle du WAV (base du lipsync audio)."""
    try:
        with wave.open(io.BytesIO(wav_bytes), "rb") as reader:
            channels = reader.getnchannels()
            width = reader.getsampwidth()
            rate = reader.getframerate()
            frames = reader.readframes(reader.getnframes())
    except wave.Error as exc:
        raise VoiceError(f"Audio WAV invalide : {exc}") from exc
    if width != 2:
        raise VoiceError("Seul le WAV PCM 16 bits est pris en charge pour l'enveloppe.")
    step = max(1, int(rate * frame_ms / 1000) * channels)
    envelope: list[float] = []
    for index in range(0, len(frames) // 2, step):
        chunk = frames[index * 2 : (index + step) * 2]
        if not chunk:
            break
        peak = 0
        for offset in range(0, len(chunk) - 1, 2):
            sample = int.from_bytes(chunk[offset : offset + 2], "little", signed=True)
            peak = max(peak, abs(sample))
        envelope.append(round(min(1.0, peak / 32768), 3))
    return {"envelope": envelope, "frame_ms": frame_ms, "sample_rate": rate}
