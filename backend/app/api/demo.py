"""
Public demo endpoint — no auth required.
Uses a fixed demo tenant stored in the DB (created by seed_demo.py or
auto-created on first call if the DEMO_TENANT_NAME env var is set).
"""
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
import json

from app.db.session import get_db
from app.db.models import Tenant, Conversation, Message
from app.agent.graph import run_agent_stream
from app.core.config import get_settings

router = APIRouter(prefix="/demo", tags=["demo"])
settings = get_settings()


class DemoMessageRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None
    tenant_name: str = "BrightSmile Dental Clinic"


async def _get_or_create_demo_tenant(name: str, db: AsyncSession) -> Tenant:
    result = await db.execute(select(Tenant).where(Tenant.name == name))
    tenant = result.scalar_one_or_none()
    if tenant:
        return tenant

    # Auto-create a demo tenant if it doesn't exist yet
    from datetime import time
    from app.db.models import Availability
    tenant = Tenant(
        id=uuid.uuid4(),
        name=name,
        vertical="frontdesk",
        branding_json={},
        agent_config_json={},
    )
    db.add(tenant)
    for day in range(0, 5):
        db.add(Availability(
            tenant_id=tenant.id,
            weekday=day,
            start_time=time(9, 0),
            end_time=time(17, 0),
        ))
    await db.commit()
    await db.refresh(tenant)
    return tenant


@router.get("/tenants")
async def list_demo_tenants(db: AsyncSession = Depends(get_db)):
    """Return available demo tenant names for the widget selector."""
    result = await db.execute(select(Tenant.id, Tenant.name, Tenant.vertical))
    rows = result.fetchall()
    return [{"id": str(r.id), "name": r.name, "vertical": r.vertical} for r in rows]


@router.post("/chat")
async def demo_chat(
    payload: DemoMessageRequest,
    db: AsyncSession = Depends(get_db),
):
    tenant = await _get_or_create_demo_tenant(payload.tenant_name, db)

    # Get or create conversation
    conv_id = None
    if payload.conversation_id:
        try:
            conv_id = uuid.UUID(payload.conversation_id)
            result = await db.execute(
                select(Conversation).where(
                    Conversation.id == conv_id,
                    Conversation.tenant_id == tenant.id,
                )
            )
            if not result.scalar_one_or_none():
                conv_id = None
        except (ValueError, TypeError):
            conv_id = None

    if not conv_id:
        conv = Conversation(tenant_id=tenant.id, channel="chat")
        db.add(conv)
        await db.commit()
        await db.refresh(conv)
        conv_id = conv.id
    else:
        result = await db.execute(select(Conversation).where(Conversation.id == conv_id))
        conv = result.scalar_one()

    # Save user message
    user_msg = Message(
        conversation_id=conv_id,
        tenant_id=tenant.id,
        role="user",
        content=payload.message,
    )
    db.add(user_msg)
    await db.commit()

    # Load history
    history_result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conv_id)
        .order_by(Message.created_at)
    )
    history = [{"role": m.role, "content": m.content} for m in history_result.scalars().all()]

    async def event_stream():
        full_response = []
        async for chunk in run_agent_stream(
            tenant_id=tenant.id,
            conversation_id=conv_id,
            history=history,
            db=db,
        ):
            if chunk["type"] == "token":
                full_response.append(chunk["content"])
                yield f"data: {json.dumps({'type': 'token', 'content': chunk['content'], 'conversation_id': str(conv_id)})}\n\n"
            elif chunk["type"] == "done":
                assistant_msg = Message(
                    conversation_id=conv_id,
                    tenant_id=tenant.id,
                    role="assistant",
                    content="".join(full_response),
                )
                db.add(assistant_msg)
                await db.commit()
                yield f"data: {json.dumps({'type': 'done', 'conversation_id': str(conv_id)})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
