"""
Tenancy middleware: ensures every DB query is scoped to the current tenant.
Usage: wrap every SQLAlchemy session with set_tenant_context(session, tenant_id).
The RLS policies on Supabase enforce the same isolation at the DB layer.
"""
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text


async def set_tenant_context(session: AsyncSession, tenant_id: UUID) -> None:
    """Set the app.current_tenant_id Postgres variable so RLS policies fire."""
    await session.execute(
        text("SET LOCAL app.current_tenant_id = :tid"),
        {"tid": str(tenant_id)},
    )
