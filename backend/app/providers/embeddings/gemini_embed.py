"""
Local embeddings via sentence-transformers (HuggingFace).
Model: all-mpnet-base-v2 — 768 dims, matches pgvector column.
Runs fully in-process, no API key or network call needed.
"""
from sentence_transformers import SentenceTransformer

EMBEDDING_MODEL = "all-mpnet-base-v2"
EMBEDDING_DIM = 768

_model: SentenceTransformer | None = None


def _get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer(EMBEDDING_MODEL)
    return _model


def embed_text(text: str) -> list[float]:
    return _get_model().encode(text, convert_to_numpy=True).tolist()


def embed_query(text: str) -> list[float]:
    return _get_model().encode(text, convert_to_numpy=True).tolist()


def embed_batch(texts: list[str]) -> list[list[float]]:
    return _get_model().encode(texts, convert_to_numpy=True).tolist()
