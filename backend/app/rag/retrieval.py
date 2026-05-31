"""
Vector retrieval + reranking.

1. Embed the query with Gemini text-embedding-004 (retrieval_query task).
2. ANN search via pgvector cosine distance, tenant-scoped.
3. Rerank with a cross-encoder (sentence-transformers) or fall back to
   LLM-judge rerank if the model is unavailable.
"""
from uuid import UUID
from dataclasses import dataclass
import asyncio

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text

from app.db.models import Chunk
from app.providers.embeddings import embed_query

TOP_K_RETRIEVE = 20
TOP_K_RERANK = 5


@dataclass
class RetrievedChunk:
    chunk_id: str
    content: str
    score: float
    metadata: dict


async def retrieve(
    query: str,
    tenant_id: UUID,
    db: AsyncSession,
    top_k: int = TOP_K_RERANK,
) -> list[RetrievedChunk]:
    loop = asyncio.get_event_loop()
    q_embedding = await loop.run_in_executor(None, embed_query, query)

    # pgvector cosine distance (<=> operator), tenant-scoped
    embedding_str = "[" + ",".join(map(str, q_embedding)) + "]"
    raw = await db.execute(
        text(
            """
            SELECT id, content, metadata_json,
                   1 - (embedding <=> :emb::vector) AS score
            FROM chunks
            WHERE tenant_id = :tid
            ORDER BY embedding <=> :emb::vector
            LIMIT :k
            """
        ),
        {"emb": embedding_str, "tid": str(tenant_id), "k": TOP_K_RETRIEVE},
    )
    rows = raw.fetchall()

    candidates = [
        RetrievedChunk(
            chunk_id=str(row.id),
            content=row.content,
            score=float(row.score),
            metadata=row.metadata_json or {},
        )
        for row in rows
    ]

    reranked = await _rerank(query, candidates, top_k)
    return reranked


async def _rerank(
    query: str,
    candidates: list[RetrievedChunk],
    top_k: int,
) -> list[RetrievedChunk]:
    try:
        from sentence_transformers import CrossEncoder

        loop = asyncio.get_event_loop()
        model = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
        pairs = [(query, c.content) for c in candidates]
        scores = await loop.run_in_executor(None, model.predict, pairs)
        for chunk, score in zip(candidates, scores):
            chunk.score = float(score)
        candidates.sort(key=lambda c: c.score, reverse=True)
        return candidates[:top_k]

    except Exception:
        # Fallback: return top-k by cosine similarity
        return candidates[:top_k]
