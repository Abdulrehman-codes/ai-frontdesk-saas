from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from uuid import UUID
from pydantic import BaseModel
from datetime import datetime
from typing import Optional

from app.db.session import get_db
from app.db.models import Appointment, Availability, Lead
from app.core.auth import get_current_user, CurrentUser

router = APIRouter(prefix="/bookings", tags=["bookings"])


class AvailabilitySlot(BaseModel):
    weekday: int
    start_time: str  # "HH:MM"
    end_time: str


class AppointmentCreate(BaseModel):
    lead_id: Optional[UUID] = None
    slot_start: datetime
    slot_end: datetime


class AppointmentOut(BaseModel):
    id: UUID
    slot_start: datetime
    slot_end: datetime
    status: str
    lead_id: Optional[UUID]

    model_config = {"from_attributes": True}


@router.get("/availability", response_model=list[AvailabilitySlot])
async def get_availability(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Availability)
        .where(Availability.tenant_id == current_user.tenant_id)
        .order_by(Availability.weekday, Availability.start_time)
    )
    slots = result.scalars().all()
    return [
        AvailabilitySlot(
            weekday=s.weekday,
            start_time=s.start_time.strftime("%H:%M"),
            end_time=s.end_time.strftime("%H:%M"),
        )
        for s in slots
    ]


@router.post("/availability", status_code=201)
async def set_availability(
    slots: list[AvailabilitySlot],
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from sqlalchemy import delete
    from datetime import time

    await db.execute(
        delete(Availability).where(Availability.tenant_id == current_user.tenant_id)
    )
    for slot in slots:
        h_s, m_s = map(int, slot.start_time.split(":"))
        h_e, m_e = map(int, slot.end_time.split(":"))
        db.add(Availability(
            tenant_id=current_user.tenant_id,
            weekday=slot.weekday,
            start_time=time(h_s, m_s),
            end_time=time(h_e, m_e),
        ))
    await db.commit()
    return {"status": "ok"}


@router.post("/appointments", response_model=AppointmentOut, status_code=201)
async def create_appointment(
    payload: AppointmentCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Check for double-booking
    conflict = await db.execute(
        select(Appointment).where(
            and_(
                Appointment.tenant_id == current_user.tenant_id,
                Appointment.status == "confirmed",
                Appointment.slot_start < payload.slot_end,
                Appointment.slot_end > payload.slot_start,
            )
        )
    )
    if conflict.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Time slot already booked")

    appt = Appointment(
        tenant_id=current_user.tenant_id,
        lead_id=payload.lead_id,
        slot_start=payload.slot_start,
        slot_end=payload.slot_end,
        status="confirmed",
    )
    db.add(appt)
    await db.commit()
    await db.refresh(appt)
    return appt


@router.get("/appointments", response_model=list[AppointmentOut])
async def list_appointments(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Appointment)
        .where(Appointment.tenant_id == current_user.tenant_id)
        .order_by(Appointment.slot_start.desc())
    )
    return result.scalars().all()


@router.patch("/appointments/{appt_id}/cancel", response_model=AppointmentOut)
async def cancel_appointment(
    appt_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Appointment).where(
            Appointment.id == appt_id,
            Appointment.tenant_id == current_user.tenant_id,
        )
    )
    appt = result.scalar_one_or_none()
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")
    appt.status = "cancelled"
    await db.commit()
    await db.refresh(appt)
    return appt
