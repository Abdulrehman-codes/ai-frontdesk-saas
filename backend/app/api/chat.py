from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID
from pydantic import BaseModel
from typing import Optional
import json

from app.db.session import get_db
from app.db.models import Conversation, Message
from app.core.auth import get_current_user, CurrentUser
from app.agent.graph import run_agent_stream

router = APIRouter(prefix="/chat", tags=["chat"])


class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[UUID] = None
    channel: str = "chat"


class ConversationOut(BaseModel):
    id: UUID
    channel: str
    status: str

    model_config = {"from_attributes": True}


@router.post("/start", response_model=ConversationOut)
async def start_conversation(
    channel: str = "chat",
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    conv = Conversation(tenant_id=current_user.tenant_id, channel=channel)
    db.add(conv)
    await db.commit()
    await db.refresh(conv)
    return conv


@router.post("/message")
async def send_message(
    payload: ChatRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Get or create conversation
    if payload.conversation_id:
        result = await db.execute(
            select(Conversation).where(
                Conversation.id == payload.conversation_id,
                Conversation.tenant_id == current_user.tenant_id,
            )
        )
        conv = result.scalar_one_or_none()
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found")
    else:
        conv = Conversation(tenant_id=current_user.tenant_id, channel=payload.channel)
        db.add(conv)
        await db.commit()
        await db.refresh(conv)

    # Persist user message
    user_msg = Message(conversation_id=conv.id, tenant_id=current_user.tenant_id, role="user", content=payload.message)
    db.add(user_msg)
    await db.commit()

    # Load conversation history
    history_result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conv.id)
        .order_by(Message.created_at)
    )
    history = [{"role": m.role, "content": m.content} for m in history_result.scalars().all()]

    async def event_stream():
        full_response = []
        tool_calls = []
        async for chunk in run_agent_stream(
            tenant_id=current_user.tenant_id,
            conversation_id=conv.id,
            history=history,
            db=db,
        ):
            if chunk["type"] == "token":
                full_response.append(chunk["content"])
                yield f"data: {json.dumps({'type': 'token', 'content': chunk['content'], 'conversation_id': str(conv.id)})}\n\n"
            elif chunk["type"] == "tool_call":
                tool_calls.append(chunk["content"])
                yield f"data: {json.dumps({'type': 'tool_call', 'content': chunk['content']})}\n\n"
            elif chunk["type"] == "done":
                # Persist assistant message
                assistant_msg = Message(
                    conversation_id=conv.id,
                    tenant_id=current_user.tenant_id,
                    role="assistant",
                    content="".join(full_response),
                    tool_calls_json=tool_calls if tool_calls else None,
                )
                db.add(assistant_msg)
                await db.commit()
                yield f"data: {json.dumps({'type': 'done', 'conversation_id': str(conv.id)})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.get("/{conversation_id}/messages")
async def get_messages(
    conversation_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.tenant_id == current_user.tenant_id,
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Conversation not found")

    msgs = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at)
    )
    return [{"id": str(m.id), "role": m.role, "content": m.content, "created_at": m.created_at.isoformat()} for m in msgs.scalars().all()]
