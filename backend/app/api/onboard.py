"""
Onboarding endpoint — called once after a user's first sign-up.

Flow:
  1. User signs up via Supabase Auth (JWT exists, but no tenant_id in it yet).
  2. Frontend calls POST /api/v1/onboard with the raw JWT.
  3. We decode the JWT, create a Tenant + User row, then patch the Supabase
     user's app_metadata so all future JWTs carry tenant_id automatically.
  4. Frontend signs the user out and back in to refresh the JWT, or we
     return the tenant so the frontend can retry without re-login.
"""
import uuid
from datetime import time

import httpx
from fastapi import APIRouter, Depends, HTTPException
from jose import jwt, JWTError
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.config import get_settings
from app.db.session import get_db
from app.db.models import Tenant, User, Availability
from app.core.auth import bearer_scheme
from fastapi.security import HTTPAuthorizationCredentials

router = APIRouter(prefix="/onboard", tags=["onboard"])
settings = get_settings()


class OnboardRequest(BaseModel):
    business_name: str
    vertical: str = "frontdesk"


class OnboardResponse(BaseModel):
    tenant_id: str
    tenant_name: str
    message: str


def _decode_jwt_unsafe(token: str) -> dict:
    """Decode without verifying signature — we only need the sub/email claims."""
    try:
        return jwt.decode(
            token,
            settings.supabase_jwt_secret,
            algorithms=["HS256"],
            options={"verify_aud": False},
        )
    except JWTError as e:
        raise HTTPException(status_code=401, detail=f"Invalid token: {e}")


async def _patch_supabase_app_metadata(user_id: str, tenant_id: str, role: str = "owner") -> None:
    """Call Supabase Admin API to set tenant_id + role in app_metadata."""
    url = f"{settings.supabase_url}/auth/v1/admin/users/{user_id}"
    async with httpx.AsyncClient() as client:
        resp = await client.put(
            url,
            json={"app_metadata": {"tenant_id": tenant_id, "role": role}},
            headers={
                "apikey": settings.supabase_service_role_key,
                "Authorization": f"Bearer {settings.supabase_service_role_key}",
                "Content-Type": "application/json",
            },
            timeout=10,
        )
    if resp.status_code not in (200, 204):
        raise HTTPException(
            status_code=500,
            detail=f"Failed to update Supabase user metadata: {resp.text}",
        )


@router.post("", response_model=OnboardResponse, status_code=201)
async def onboard(
    payload: OnboardRequest,
    creds: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
):
    claims = _decode_jwt_unsafe(creds.credentials)
    user_id = claims.get("sub")
    email = claims.get("email", "")

    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token — missing sub")

    # Idempotent: if user already has a tenant, return it
    existing = await db.execute(select(User).where(User.id == uuid.UUID(user_id)))
    existing_user = existing.scalar_one_or_none()
    if existing_user:
        tenant_result = await db.execute(
            select(Tenant).where(Tenant.id == existing_user.tenant_id)
        )
        tenant = tenant_result.scalar_one_or_none()
        if tenant:
            return OnboardResponse(
                tenant_id=str(tenant.id),
                tenant_name=tenant.name,
                message="Already onboarded",
            )

    # Create tenant
    tenant_id = uuid.uuid4()
    tenant = Tenant(
        id=tenant_id,
        name=payload.business_name,
        vertical=payload.vertical,
        branding_json={},
        agent_config_json={},
    )
    db.add(tenant)

    # Default Mon–Fri 9–17 availability
    for day in range(0, 5):
        db.add(Availability(
            tenant_id=tenant_id,
            weekday=day,
            start_time=time(9, 0),
            end_time=time(17, 0),
        ))

    # Create user row
    user = User(
        id=uuid.UUID(user_id),
        tenant_id=tenant_id,
        email=email,
        role="owner",
    )
    db.add(user)
    await db.commit()

    # Patch Supabase app_metadata so the next JWT carries tenant_id
    await _patch_supabase_app_metadata(user_id, str(tenant_id), role="owner")

    return OnboardResponse(
        tenant_id=str(tenant_id),
        tenant_name=payload.business_name,
        message="Onboarded successfully — please sign out and back in to refresh your session.",
    )
