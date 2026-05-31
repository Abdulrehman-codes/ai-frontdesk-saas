from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, case
from datetime import datetime, timedelta

from app.db.session import get_db
from app.db.models import Conversation, Message, Lead, Appointment
from app.core.auth import get_current_user, CurrentUser

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/summary")
async def get_summary(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    tid = current_user.tenant_id

    total_conversations = await db.scalar(
        select(func.count()).where(Conversation.tenant_id == tid)
    )
    escalated = await db.scalar(
        select(func.count()).where(Conversation.tenant_id == tid, Conversation.status == "escalated")
    )
    total_leads = await db.scalar(select(func.count()).where(Lead.tenant_id == tid))
    total_bookings = await db.scalar(
        select(func.count()).where(Appointment.tenant_id == tid, Appointment.status == "confirmed")
    )

    deflection_rate = (
        round((total_conversations - escalated) / total_conversations * 100, 1)
        if total_conversations
        else 0.0
    )

    return {
        "total_conversations": total_conversations,
        "escalated_conversations": escalated,
        "deflection_rate_pct": deflection_rate,
        "total_leads": total_leads,
        "total_bookings": total_bookings,
    }


@router.get("/conversations/recent")
async def recent_conversations(
    limit: int = 20,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Conversation)
        .where(Conversation.tenant_id == current_user.tenant_id)
        .order_by(Conversation.started_at.desc())
        .limit(limit)
    )
    convs = result.scalars().all()
    return [
        {
            "id": str(c.id),
            "channel": c.channel,
            "status": c.status,
            "started_at": c.started_at.isoformat(),
        }
        for c in convs
    ]


@router.get("/leads/recent")
async def recent_leads(
    limit: int = 20,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Lead)
        .where(Lead.tenant_id == current_user.tenant_id)
        .order_by(Lead.created_at.desc())
        .limit(limit)
    )
    leads = result.scalars().all()
    return [
        {
            "id": str(l.id),
            "fields": l.fields_json,
            "score": l.score,
            "created_at": l.created_at.isoformat(),
        }
        for l in leads
    ]
