"""Module audio (phase 4) : reconnaissance vocale, synthèse, activité vocale."""

from gayb.audio.activity import speech_segments
from gayb.audio.stt import Transcriber, VoiceError
from gayb.audio.tts import Speaker, wav_amplitude_envelope

__all__ = ["Speaker", "Transcriber", "VoiceError", "speech_segments", "wav_amplitude_envelope"]
