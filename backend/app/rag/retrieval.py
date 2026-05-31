"""
Vector retrieval + reranking.

1. Embed the query locally via sentence-transformers (all-mpnet-base-v2).
2. ANN search via pgvector cosine distance, tenant-scoped.
3. Rerank with a cross-encoder (sentence-transformers) or fall back to
   cosine similarity order if the model is unavailable.
"""
from uuid import UUID
from dataclasses import dataclass
import asyncio

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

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

    # Format as pgvector literal string, passed as a plain text bind value.
    # Use CAST(:emb AS vector) — avoids the ::vector cast conflicting with
    # SQLAlchemy's :param syntax.
    embedding_str = "[" + ",".join(map(str, q_embedding)) + "]"

    raw = await db.execute(
        text(
            """
            SELECT id, content, metadata_json,
                   1 - (embedding <=> CAST(:emb AS vector)) AS score
            FROM chunks
            WHERE tenant_id = :tid
            ORDER BY embedding <=> CAST(:emb AS vector)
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

    return await _rerank(query, candidates, top_k)


async def _rerank(
    query: str,
    candidates: list[RetrievedChunk],
    top_k: int,
) -> list[RetrievedChunk]:
    if not candidates:
        return []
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
        return candidates[:top_k]
