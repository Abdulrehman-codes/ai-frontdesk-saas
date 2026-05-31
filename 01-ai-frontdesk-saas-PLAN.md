# Project 1 — AI Front-Desk Platform (Vertical AI SaaS)

> **How to use this file:** Hand it to Claude Code as the project spec. The stack
> is already decided — do not re-evaluate alternatives. Build phase by phase,
> and treat each phase's "Acceptance" block as the definition of done before moving on.

---

## 1. What it is
A multi-tenant SaaS that gives a service business (clinic, law firm, home-services
company, agency) an AI "front desk" agent. The agent:
- answers inbound questions from the business's own knowledge base (RAG),
- books / reschedules appointments,
- captures structured lead data,
- escalates when it can't help.

Each business is a **tenant** with its own knowledge base, branding, agent config,
and dashboard.

> **Niche is a parameter.** The default vertical is "front desk for service
> businesses." It can be re-targeted (legal intake, clinic intake, real-estate)
> by changing prompt templates + the lead schema only — the architecture stays.

## 2. Why it's a portfolio centerpiece
Demonstrates, in one deployed product: multi-tenant SaaS architecture, agentic
orchestration with tool use, production RAG with reranking, voice I/O, auth, and a
real dashboard. It is 100% original IP — fully shareable, no client confidentiality.

## 3. Goals / Non-goals
**Goals:** working multi-tenant demo with ≥2 seeded demo tenants; chat + voice;
real bookings; lead capture; analytics dashboard; deployed on free infra.
**Non-goals (v1):** billing/payments, SMS/telephony (PSTN) integration, mobile
apps, human-agent live handoff. Stub these as "coming soon" in the UI.

## 4. Tech stack (decided)
- **Backend:** Python 3.11, FastAPI, SQLAlchemy 2.x, Pydantic v2.
- **DB:** Postgres on **Supabase** (free) with **pgvector** for embeddings.
- **Auth + tenancy:** Supabase Auth (JWT). Row-level tenant isolation via
  `tenant_id` on every table + RLS policies.
- **Agent orchestration:** LangGraph (ReAct-style with explicit tool nodes).
- **LLM:** Google Gemini 2.5 Flash (primary, 1M context) with a provider
  abstraction so Groq/OpenRouter can be swapped per-call. Never hardcode one vendor.
- **Embeddings:** Gemini `text-embedding-004` (free) → pgvector.
- **Retrieval:** vector search + lightweight reranking (cross-encoder via
  `sentence-transformers` running in-process, or LLM-judge rerank as fallback).
- **Voice:** browser **Web Speech API** for STT/TTS in the demo (zero-cost,
  no infra). Abstract behind a `VoiceProvider` interface so Whisper/Deepgram can
  drop in later.
- **Frontend:** Next.js (App Router) + Tailwind. Chat widget + tenant dashboard.
- **Scheduling:** internal availability table + Google Calendar API (free) as an
  optional connector.
- **Deploy:** backend on Render free / HF Spaces; frontend on Vercel; DB on Supabase.

## 5. Architecture
```
[Tenant browser] --chat/voice--> [Next.js widget]
        |                              |
        v                              v
[Next.js dashboard] <----REST/SSE----> [FastAPI]
                                          |
        +---------------------------------+----------------------+
        |                |                |                       |
   [Ingestion]      [Agent (LangGraph)]  [Scheduler]        [Analytics]
        |                |
   chunk+embed       tools: search_kb, book_appointment,
   -> pgvector             capture_lead, check_availability, escalate
```
Agent loop: receive message → retrieve context → reason → call tool(s) →
respond. Guardrails: refuse out-of-scope, never invent prices/policies, always
ground answers in retrieved KB chunks with citations.

## 6. Core data model
- `tenants(id, name, vertical, branding_json, agent_config_json, created_at)`
- `users(id, tenant_id, email, role)`
- `documents(id, tenant_id, source, title, status)`
- `chunks(id, document_id, tenant_id, content, embedding vector, metadata_json)`
- `conversations(id, tenant_id, channel, started_at, status)`
- `messages(id, conversation_id, role, content, tool_calls_json, created_at)`
- `leads(id, tenant_id, conversation_id, fields_json, score, created_at)`
- `appointments(id, tenant_id, lead_id, slot_start, slot_end, status)`
- `availability(id, tenant_id, weekday, start, end)`

## 7. Repo structure
```
/backend
  /app
    /api          # routers: tenants, ingest, chat, voice, bookings, analytics
    /agent        # LangGraph graph, tools, prompts, guardrails
    /rag          # ingestion, chunking, embeddings, retrieval, rerank
    /db           # models, session, migrations (alembic)
    /providers    # llm/, voice/, embeddings/ abstractions
    /core         # config, auth, tenancy middleware
  tests/
/frontend
  /app            # Next.js routes: /(marketing), /dashboard, /widget
  /components
  /lib            # api client, supabase client
/infra            # docker, render.yaml, vercel.json, env templates
/docs             # architecture.md, demo-script.md
README.md
```

## 8. Build plan (phased, ordered)

### Phase 0 — Scaffold & tenancy
- [ ] FastAPI + SQLAlchemy + Alembic skeleton; Supabase project; pgvector enabled.
- [ ] Tenant + user models; auth middleware that resolves `tenant_id` from JWT.
- [ ] Next.js skeleton with Supabase auth; protected dashboard route.
- **Acceptance:** two tenants exist; a user logging into tenant A cannot read
  tenant B's rows (verified by test).

### Phase 1 — Knowledge base + RAG chat
- [ ] Document upload (PDF/URL/text) → ingestion → chunk → embed → pgvector.
- [ ] Retrieval endpoint with reranking; returns chunks + scores.
- [ ] Chat endpoint (SSE streaming) that answers grounded in KB with citations.
- **Acceptance:** ask a question answerable from an uploaded doc → grounded,
  cited answer; ask something out-of-KB → honest "I don't have that" response.

### Phase 2 — Agent + tools + booking
- [ ] LangGraph agent with tools: `search_kb`, `check_availability`,
      `book_appointment`, `capture_lead`, `escalate`.
- [ ] Internal scheduler (availability + appointments); optional GCal connector.
- [ ] Lead capture writes structured `leads.fields_json` per tenant schema.
- **Acceptance:** a full booking conversation creates an `appointment` row and a
  `lead` row; double-booking a taken slot is rejected.

### Phase 3 — Voice
- [ ] Web Speech API STT/TTS in the widget behind `VoiceProvider`.
- [ ] Push-to-talk + live transcript; same agent backend as chat.
- **Acceptance:** a spoken booking completes end-to-end with a visible transcript.

### Phase 4 — Dashboard & analytics
- [ ] Tenant dashboard: conversations, leads, appointments, KB manager.
- [ ] Analytics: deflection rate, bookings, top questions, escalations.
- **Acceptance:** dashboard reflects real data from a demo session.

### Phase 5 — Deploy & polish
- [ ] Dockerize backend; deploy backend (Render/HF) + frontend (Vercel).
- [ ] Seed 2 demo tenants with realistic KBs; record a demo GIF.
- [ ] README with architecture diagram, live demo link, demo credentials.
- **Acceptance:** a stranger can open the live URL and complete a booking.

## 9. Stretch goals
Per-tenant prompt/branding editor; multi-language; Slack/email escalation;
basic per-tenant usage metering.

## 10. README / portfolio framing
Lead with a 20-second demo GIF and a one-line value prop. Document the agent's
tool graph, the multi-tenant isolation model, and the RAG grounding/eval approach
— those three are what signal senior work.
