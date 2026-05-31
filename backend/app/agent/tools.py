"""
Agent tool implementations.
Each function is registered as a LangGraph tool node.
"""
from datetime import datetime, timedelta
from uuid import UUID
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.db.models import Appointment, Availability, Lead, Conversation
from app.rag.retrieval import retrieve, RetrievedChunk


# ---------------------------------------------------------------------------
# search_kb
# ---------------------------------------------------------------------------

async def search_kb(
    query: str,
    tenant_id: UUID,
    db: AsyncSession,
) -> dict[str, Any]:
    chunks = await retrieve(query=query, tenant_id=tenant_id, db=db)
    return {
        "chunks": [
            {"content": c.content, "score": round(c.score, 4), "chunk_id": c.chunk_id}
            for c in chunks
        ]
    }


# ---------------------------------------------------------------------------
# check_availability
# ---------------------------------------------------------------------------

async def check_availability(
    date_str: str,           # "YYYY-MM-DD"
    tenant_id: UUID,
    db: AsyncSession,
) -> dict[str, Any]:
    try:
        target = datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        return {"error": f"Invalid date format: {date_str}. Use YYYY-MM-DD."}

    weekday = target.weekday()  # 0=Mon

    avail_result = await db.execute(
        select(Availability).where(
            Availability.tenant_id == tenant_id,
            Availability.weekday == weekday,
        )
    )
    avail_slots = avail_result.scalars().all()
    if not avail_slots:
        return {"available_slots": [], "message": "No availability configured for that day."}

    # Build slots (1-hour blocks)
    slots = []
    for avail in avail_slots:
        start = datetime.combine(target.date(), avail.start_time)
        end = datetime.combine(target.date(), avail.end_time)
        current = start
        while current + timedelta(hours=1) <= end:
            slot_end = current + timedelta(hours=1)

            # Check for existing appointments
            conflict = await db.execute(
                select(Appointment).where(
                    and_(
                        Appointment.tenant_id == tenant_id,
                        Appointment.status == "confirmed",
                        Appointment.slot_start < slot_end,
                        Appointment.slot_end > current,
                    )
                )
            )
            if not conflict.scalar_one_or_none():
                slots.append({
                    "start": current.isoformat(),
                    "end": slot_end.isoformat(),
                })
            current = slot_end

    return {"available_slots": slots}


# ---------------------------------------------------------------------------
# book_appointment
# ---------------------------------------------------------------------------

async def book_appointment(
    slot_start: str,     # ISO datetime
    slot_end: str,
    lead_id: str | None,
    tenant_id: UUID,
    db: AsyncSession,
) -> dict[str, Any]:
    try:
        start_dt = datetime.fromisoformat(slot_start)
        end_dt = datetime.fromisoformat(slot_end)
    except ValueError as e:
        return {"error": str(e)}

    # Double-booking check
    conflict = await db.execute(
        select(Appointment).where(
            and_(
                Appointment.tenant_id == tenant_id,
                Appointment.status == "confirmed",
                Appointment.slot_start < end_dt,
                Appointment.slot_end > start_dt,
            )
        )
    )
    if conflict.scalar_one_or_none():
        return {"error": "That slot is already booked. Please choose another time."}

    appt = Appointment(
        tenant_id=tenant_id,
        lead_id=UUID(lead_id) if lead_id else None,
        slot_start=start_dt,
        slot_end=end_dt,
        status="confirmed",
    )
    db.add(appt)
    await db.commit()
    await db.refresh(appt)

    return {
        "appointment_id": str(appt.id),
        "slot_start": appt.slot_start.isoformat(),
        "slot_end": appt.slot_end.isoformat(),
        "status": appt.status,
        "message": f"Appointment confirmed for {start_dt.strftime('%B %d, %Y at %I:%M %p')}.",
    }


# ---------------------------------------------------------------------------
# capture_lead
# ---------------------------------------------------------------------------

async def capture_lead(
    fields: dict[str, Any],
    conversation_id: str,
    tenant_id: UUID,
    db: AsyncSession,
) -> dict[str, Any]:
    lead = Lead(
        tenant_id=tenant_id,
        conversation_id=UUID(conversation_id),
        fields_json=fields,
    )
    db.add(lead)
    await db.commit()
    await db.refresh(lead)
    return {"lead_id": str(lead.id), "message": "Lead captured successfully."}


# ---------------------------------------------------------------------------
# escalate
# ---------------------------------------------------------------------------

async def escalate(
    reason: str,
    conversation_id: str,
    tenant_id: UUID,
    db: AsyncSession,
) -> dict[str, Any]:
    result = await db.execute(
        select(Conversation).where(Conversation.id == UUID(conversation_id))
    )
    conv = result.scalar_one_or_none()
    if conv:
        conv.status = "escalated"
        await db.commit()

    return {
        "escalated": True,
        "reason": reason,
        "message": "I've flagged this conversation for our team. Someone will follow up with you shortly.",
    }
