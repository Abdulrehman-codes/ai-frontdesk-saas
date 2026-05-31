import google.generativeai as genai
from app.core.config import get_settings

settings = get_settings()
genai.configure(api_key=settings.gemini_api_key)

EMBEDDING_MODEL = "models/text-embedding-004"
EMBEDDING_DIM = 768


def embed_text(text: str) -> list[float]:
    result = genai.embed_content(model=EMBEDDING_MODEL, content=text, task_type="retrieval_document")
    return result["embedding"]


def embed_query(text: str) -> list[float]:
    result = genai.embed_content(model=EMBEDDING_MODEL, content=text, task_type="retrieval_query")
    return result["embedding"]


def embed_batch(texts: list[str]) -> list[list[float]]:
    return [embed_text(t) for t in texts]
