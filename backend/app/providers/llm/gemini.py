from typing import AsyncIterator
import google.generativeai as genai
from app.core.config import get_settings
from .base import BaseLLMProvider

settings = get_settings()
genai.configure(api_key=settings.gemini_api_key)


class GeminiProvider(BaseLLMProvider):
    def __init__(self, model: str = "gemini-2.5-flash"):
        self.model_name = model
        self.model = genai.GenerativeModel(model)

    def _to_gemini_history(self, messages: list[dict]) -> tuple[list, str]:
        """Split messages into history + latest user turn."""
        history = []
        for m in messages[:-1]:
            role = "model" if m["role"] == "assistant" else "user"
            history.append({"role": role, "parts": [m["content"]]})
        last = messages[-1]["content"] if messages else ""
        return history, last

    async def chat(self, messages: list[dict], **kwargs) -> str:
        history, prompt = self._to_gemini_history(messages)
        chat = self.model.start_chat(history=history)
        response = chat.send_message(prompt)
        return response.text

    async def chat_stream(self, messages: list[dict], **kwargs) -> AsyncIterator[str]:
        history, prompt = self._to_gemini_history(messages)
        chat = self.model.start_chat(history=history)
        response = chat.send_message(prompt, stream=True)
        for chunk in response:
            if chunk.text:
                yield chunk.text


def get_llm_provider(model: str | None = None) -> BaseLLMProvider:
    m = model or settings.default_llm_model
    if "gemini" in m:
        model_id = m.split("/")[-1] if "/" in m else m
        return GeminiProvider(model=model_id)
    raise ValueError(f"Unknown LLM provider for model: {m}")
