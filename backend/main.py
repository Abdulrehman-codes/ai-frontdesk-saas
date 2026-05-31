from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.api import tenants, ingest, chat, voice, bookings, analytics, onboard, demo

settings = get_settings()

app = FastAPI(
    title="AI Front-Desk Platform",
    description="Multi-tenant AI front-desk SaaS — chat, voice, RAG, bookings.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(onboard.router, prefix="/api/v1")
app.include_router(demo.router, prefix="/api/v1")
app.include_router(tenants.router, prefix="/api/v1")
app.include_router(ingest.router, prefix="/api/v1")
app.include_router(chat.router, prefix="/api/v1")
app.include_router(voice.router, prefix="/api/v1")
app.include_router(bookings.router, prefix="/api/v1")
app.include_router(analytics.router, prefix="/api/v1")


@app.get("/health")
async def health():
    return {"status": "ok"}
