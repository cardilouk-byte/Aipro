"""Reconnaissance vocale locale (Partie 5.1).

Backend : faster-whisper (installé en option). Si le backend est absent, la
capacité est signalée indisponible avec la procédure d'installation exacte —
jamais de transcription simulée.
"""

from __future__ import annotations


class VoiceError(Exception):
    def __init__(self, message: str, remedy: str = ""):
        super().__init__(message)
        self.remedy = remedy


_INSTALL_STT = (
    "pip install 'gayb-core[voice]' puis pip install faster-whisper ; "
    "le premier téléchargement du modèle (ex. : tiny, base) se fait hors session."
)


class Transcriber:
    def __init__(self, model_size: str = "base"):
        self.model_size = model_size
        self._model = None
        self._checked = False

    def status(self) -> dict:
        available = self._ensure_backend()
        return {
            "backend": "faster-whisper" if available else None,
            "model": self.model_size,
            "available": available,
            "remedy": "" if available else _INSTALL_STT,
        }

    def _ensure_backend(self) -> bool:
        if self._checked:
            return self._model is not None
        self._checked = True
        try:
            from faster_whisper import WhisperModel  # type: ignore
        except ImportError:
            return False
        self._model = WhisperModel(self.model_size, device="cpu", compute_type="int8")
        return True

    def transcribe(self, wav_bytes: bytes, language: str | None = None) -> dict:
        if not self._ensure_backend():
            raise VoiceError(
                "Aucun moteur de reconnaissance vocale local n'est installé.", _INSTALL_STT
            )
        import io
        import wave

        buffer = io.BytesIO(wav_bytes)
        try:
            with wave.open(buffer, "rb") as reader:
                sample_rate = reader.getframerate()
        except wave.Error as exc:
            raise VoiceError(f"Audio WAV invalide : {exc}") from exc
        import tempfile
        from pathlib import Path

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp.write(wav_bytes)
            tmp_path = Path(tmp.name)
        try:
            assert self._model is not None
            segments, info = self._model.transcribe(str(tmp_path), language=language)
            text = " ".join(segment.text.strip() for segment in segments).strip()
            return {
                "text": text,
                "language": info.language,
                "duration_s": round(info.duration, 2),
                "sample_rate": sample_rate,
            }
        finally:
            tmp_path.unlink(missing_ok=True)
