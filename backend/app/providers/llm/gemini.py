from typing import AsyncIterator
from google import genai
from google.genai import types
from app.core.config import get_settings
from .base import BaseLLMProvider

settings = get_settings()

_client = None

def _get_client() -> genai.Client:
    global _client
    if _client is None:
        _client = genai.Client(api_key=settings.gemini_api_key)
    return _client


class GeminiProvider(BaseLLMProvider):
    def __init__(self, model: str = "gemini-2.5-flash"):
        self.model_name = model

    def _build_contents(self, messages: list[dict]) -> list[dict]:
        contents = []
        for m in messages:
            role = "model" if m["role"] == "assistant" else "user"
            contents.append({"role": role, "parts": [{"text": m["content"]}]})
        return contents

    async def chat(self, messages: list[dict], **kwargs) -> str:
        contents = self._build_contents(messages)
        response = _get_client().models.generate_content(
            model=self.model_name,
            contents=contents,
        )
        return response.text or ""

    async def chat_stream(self, messages: list[dict], **kwargs) -> AsyncIterator[str]:
        contents = self._build_contents(messages)
        for chunk in _get_client().models.generate_content_stream(
            model=self.model_name,
            contents=contents,
        ):
            if chunk.text:
                yield chunk.text


def get_llm_provider(model: str | None = None) -> BaseLLMProvider:
    m = model or settings.default_llm_model
    model_id = m.split("/")[-1] if "/" in m else m
    return GeminiProvider(model=model_id)
