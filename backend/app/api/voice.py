"""
Voice endpoint — the browser uses Web Speech API for STT/TTS.
This endpoint receives the transcribed text and routes it through the same agent.
"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Optional
from uuid import UUID

from app.core.auth import get_current_user, CurrentUser
from app.api.chat import ChatRequest, send_message
from app.db.session import get_db
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/voice", tags=["voice"])


class VoiceMessageRequest(BaseModel):
    transcript: str
    conversation_id: Optional[UUID] = None


@router.post("/message")
async def voice_message(
    payload: VoiceMessageRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Proxy voice transcripts through the same agent pipeline as chat."""
    chat_req = ChatRequest(
        message=payload.transcript,
        conversation_id=payload.conversation_id,
        channel="voice",
    )
    return await send_message(chat_req, current_user=current_user, db=db)
