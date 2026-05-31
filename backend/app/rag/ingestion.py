"""
Background ingestion pipeline:
  raw bytes (PDF | URL | plain text)
    → extract text
    → chunk
    → embed
    → upsert into chunks table
"""
import io
import asyncio
from uuid import UUID

import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader

from app.db.session import AsyncSessionLocal
from app.db.models import Document, Chunk
from app.rag.chunker import chunk_text
from app.providers.embeddings import embed_batch


def _extract_pdf(raw: bytes) -> str:
    reader = PdfReader(io.BytesIO(raw))
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(pages)


def _extract_url(url: str) -> str:
    resp = requests.get(url, timeout=15, headers={"User-Agent": "AIFrontDesk/1.0"})
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()
    return soup.get_text(separator=" ", strip=True)


def _extract_text(raw: bytes) -> str:
    return raw.decode("utf-8", errors="replace")


async def ingest_document(doc_id: UUID, tenant_id: UUID, source: str, raw: bytes) -> None:
    async with AsyncSessionLocal() as db:
        try:
            # Extract text
            if source == "pdf":
                text = _extract_pdf(raw)
            elif source == "url":
                text = _extract_url(raw.decode())
            else:
                text = _extract_text(raw)

            # Chunk
            chunks = chunk_text(text)
            if not chunks:
                raise ValueError("No content extracted")

            # Embed (synchronous Gemini API call, run in thread)
            loop = asyncio.get_event_loop()
            embeddings = await loop.run_in_executor(None, embed_batch, chunks)

            # Upsert chunks
            for idx, (content, embedding) in enumerate(zip(chunks, embeddings)):
                chunk = Chunk(
                    document_id=doc_id,
                    tenant_id=tenant_id,
                    content=content,
                    embedding=embedding,
                    chunk_index=idx,
                    metadata_json={"chunk_index": idx, "source": source},
                )
                db.add(chunk)

            # Mark document ready
            from sqlalchemy import select
            result = await db.execute(select(Document).where(Document.id == doc_id))
            doc = result.scalar_one_or_none()
            if doc:
                doc.status = "ready"

            await db.commit()

        except Exception as exc:
            # Mark document as errored
            from sqlalchemy import select
            result = await db.execute(select(Document).where(Document.id == doc_id))
            doc = result.scalar_one_or_none()
            if doc:
                doc.status = "error"
            await db.commit()
            raise exc
