"""
Seeds two demo tenants with realistic knowledge bases and availability.

Tenant 1: BrightSmile Dental Clinic
Tenant 2: HomeFixIt Handyman Services

Run: python scripts/seed_demo.py
Requires: DATABASE_URL and GEMINI_API_KEY set in .env
"""
import asyncio
import uuid
from datetime import time

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.core.config import get_settings
from app.db.models import Tenant, Availability
from app.rag.ingestion import ingest_document

settings = get_settings()

_db_url = settings.database_url
if _db_url.startswith("postgres://"):
    _db_url = _db_url.replace("postgres://", "postgresql+asyncpg://", 1)
elif _db_url.startswith("postgresql://"):
    _db_url = _db_url.replace("postgresql://", "postgresql+asyncpg://", 1)

engine = create_async_engine(_db_url, echo=False)
Session = async_sessionmaker(engine, expire_on_commit=False)

DENTAL_KB = """
BrightSmile Dental Clinic - FAQ

Services:
- Routine cleanings: $150 (covered by most insurance plans)
- Teeth whitening: $350 per session
- Fillings: $200–$400 depending on material
- Root canal: $800–$1,200
- Cosmetic veneers: $1,000 per tooth

Hours of operation:
Monday–Friday: 8:00 AM – 6:00 PM
Saturday: 9:00 AM – 2:00 PM
Sunday: Closed

Location: 1234 Oak Street, Suite 200, Springfield, IL

Insurance: We accept Delta Dental, Cigna, Aetna, Humana, and most PPO plans.
We do NOT accept Medicaid or HMO-only plans.

New patient special: Free X-rays with first cleaning (value $120).

To book: call (555) 123-4567 or use the online booking system.
Emergency appointments available same-day — call before 11 AM.

Cancellation policy: 24-hour notice required to avoid a $50 no-show fee.
"""

HANDYMAN_KB = """
HomeFixIt Handyman Services - FAQ

Services offered:
- General repairs: drywall, painting, caulking — $75/hour
- Plumbing: faucet replacement, pipe repairs — $90/hour
- Electrical: light fixtures, outlets, ceiling fans — $95/hour (licensed electricians)
- Carpentry: shelving, door repairs, deck work — $85/hour
- HVAC filter replacement & maintenance — $60 flat fee

Service areas: Springfield, Shelbyville, Capital City (within 30 miles)

Hours: Monday–Saturday 7:00 AM – 7:00 PM. No Sunday service.

Minimum charge: 1 hour. Travel fee: $20 for jobs over 15 miles.

Estimates: Free on-site estimates for jobs over $500.

To book a service call: answer a few quick questions (location, issue type, preferred time)
and we will confirm within 2 hours.

Emergency services: 24/7 for burst pipes, gas leaks, electrical hazards — $150/hour.

Reviews: 4.8/5 stars on Google (2,300+ reviews).
"""


async def seed():
    async with Session() as db:
        # Tenant 1 — Dental
        t1_id = uuid.uuid4()
        t1 = Tenant(
            id=t1_id,
            name="BrightSmile Dental Clinic",
            vertical="clinic",
            branding_json={"primary_color": "#0ea5e9", "logo_emoji": "🦷"},
            agent_config_json={"greeting": "Hi! I'm the BrightSmile AI assistant."},
        )
        db.add(t1)

        # Availability Mon–Fri 8–18, Sat 9–14
        for day in range(0, 5):  # Mon–Fri
            db.add(Availability(tenant_id=t1_id, weekday=day, start_time=time(8, 0), end_time=time(18, 0)))
        db.add(Availability(tenant_id=t1_id, weekday=5, start_time=time(9, 0), end_time=time(14, 0)))

        # Tenant 2 — Handyman
        t2_id = uuid.uuid4()
        t2 = Tenant(
            id=t2_id,
            name="HomeFixIt Handyman Services",
            vertical="home-services",
            branding_json={"primary_color": "#f59e0b", "logo_emoji": "🔧"},
            agent_config_json={"greeting": "Hi! I'm the HomeFixIt AI assistant."},
        )
        db.add(t2)

        for day in range(0, 6):  # Mon–Sat
            db.add(Availability(tenant_id=t2_id, weekday=day, start_time=time(7, 0), end_time=time(19, 0)))

        await db.commit()
        print(f"Created tenants:\n  {t1_id} — BrightSmile Dental\n  {t2_id} — HomeFixIt Handyman")

        # Ingest KBs
        from app.db.models import Document
        for tenant_id, kb_text, title in [
            (t1_id, DENTAL_KB, "BrightSmile FAQ"),
            (t2_id, HANDYMAN_KB, "HomeFixIt FAQ"),
        ]:
            doc = Document(tenant_id=tenant_id, source="text", title=title, status="processing")
            db.add(doc)
            await db.commit()
            await db.refresh(doc)
            await ingest_document(doc.id, tenant_id, "text", kb_text.encode())
            print(f"  Ingested KB: {title}")

    print("\nSeed complete.")
    await engine.dispose()


if __name__ == "__main__":
    import sys
    sys.path.insert(0, ".")
    asyncio.run(seed())
