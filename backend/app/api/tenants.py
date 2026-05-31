from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID
from pydantic import BaseModel
from typing import Any

from app.db.session import get_db
from app.db.models import Tenant, Availability
from app.core.auth import get_current_user, require_admin, CurrentUser

router = APIRouter(prefix="/tenants", tags=["tenants"])


class TenantCreate(BaseModel):
    name: str
    vertical: str = "frontdesk"
    branding_json: dict[str, Any] = {}
    agent_config_json: dict[str, Any] = {}


class TenantOut(BaseModel):
    id: UUID
    name: str
    vertical: str
    branding_json: dict[str, Any]
    agent_config_json: dict[str, Any]

    model_config = {"from_attributes": True}


@router.get("/me", response_model=TenantOut)
async def get_my_tenant(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Tenant).where(Tenant.id == current_user.tenant_id))
    tenant = result.scalar_one_or_none()
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    return tenant


@router.patch("/me", response_model=TenantOut)
async def update_my_tenant(
    payload: dict[str, Any],
    current_user: CurrentUser = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Tenant).where(Tenant.id == current_user.tenant_id))
    tenant = result.scalar_one_or_none()
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    allowed = {"name", "vertical", "branding_json", "agent_config_json"}
    for key, value in payload.items():
        if key in allowed:
            setattr(tenant, key, value)

    await db.commit()
    await db.refresh(tenant)
    return tenant
