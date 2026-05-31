from fastapi import APIRouter, Depends, UploadFile, File, Form, BackgroundTasks, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID
from pydantic import BaseModel, HttpUrl
from typing import Optional

from app.db.session import get_db
from app.db.models import Document
from app.core.auth import get_current_user, CurrentUser
from app.rag.ingestion import ingest_document

router = APIRouter(prefix="/ingest", tags=["ingest"])


class DocumentOut(BaseModel):
    id: UUID
    title: str
    source: str
    status: str

    model_config = {"from_attributes": True}


class IngestURLRequest(BaseModel):
    url: str
    title: Optional[str] = None


class IngestTextRequest(BaseModel):
    title: str
    content: str


@router.post("/pdf", response_model=DocumentOut, status_code=202)
async def ingest_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: str = Form(...),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    raw = await file.read()
    doc = Document(tenant_id=current_user.tenant_id, source="pdf", title=title, status="processing")
    db.add(doc)
    await db.commit()
    await db.refresh(doc)
    background_tasks.add_task(ingest_document, doc_id=doc.id, tenant_id=current_user.tenant_id, source="pdf", raw=raw)
    return doc


@router.post("/url", response_model=DocumentOut, status_code=202)
async def ingest_url(
    payload: IngestURLRequest,
    background_tasks: BackgroundTasks,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    title = payload.title or payload.url
    doc = Document(tenant_id=current_user.tenant_id, source="url", title=title, status="processing")
    db.add(doc)
    await db.commit()
    await db.refresh(doc)
    background_tasks.add_task(ingest_document, doc_id=doc.id, tenant_id=current_user.tenant_id, source="url", raw=payload.url.encode())
    return doc


@router.post("/text", response_model=DocumentOut, status_code=202)
async def ingest_text(
    payload: IngestTextRequest,
    background_tasks: BackgroundTasks,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    doc = Document(tenant_id=current_user.tenant_id, source="text", title=payload.title, status="processing")
    db.add(doc)
    await db.commit()
    await db.refresh(doc)
    background_tasks.add_task(ingest_document, doc_id=doc.id, tenant_id=current_user.tenant_id, source="text", raw=payload.content.encode())
    return doc


@router.get("/documents", response_model=list[DocumentOut])
async def list_documents(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Document).where(Document.tenant_id == current_user.tenant_id).order_by(Document.created_at.desc())
    )
    return result.scalars().all()


@router.delete("/documents/{doc_id}", status_code=204)
async def delete_document(
    doc_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Document).where(Document.id == doc_id, Document.tenant_id == current_user.tenant_id)
    )
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    await db.delete(doc)
    await db.commit()
