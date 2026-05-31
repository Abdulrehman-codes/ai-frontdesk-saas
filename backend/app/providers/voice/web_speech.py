"""
VoiceProvider stub for Web Speech API.
Actual STT/TTS runs in the browser — this module just defines the interface
so Whisper or Deepgram can drop in without changing callers.
"""
from abc import ABC, abstractmethod


class VoiceProvider(ABC):
    @abstractmethod
    async def transcribe(self, audio_bytes: bytes) -> str:
        ...

    @abstractmethod
    async def synthesize(self, text: str) -> bytes:
        ...


class WebSpeechProvider(VoiceProvider):
    """No-op server-side provider; browser handles STT/TTS via Web Speech API."""

    async def transcribe(self, audio_bytes: bytes) -> str:
        raise NotImplementedError("Transcription handled client-side via Web Speech API")

    async def synthesize(self, text: str) -> bytes:
        raise NotImplementedError("Synthesis handled client-side via Web Speech API")


def get_voice_provider() -> VoiceProvider:
    return WebSpeechProvider()
