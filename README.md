# AI Front-Desk Platform

> Multi-tenant AI SaaS that gives any service business — clinic, law firm,
> home-services company — an AI front-desk agent that answers questions,
> books appointments, and captures leads.

---

## Architecture at a glance

```
[Browser: chat + voice (Web Speech API)]
        │
        ▼ SSE / REST + JWT
[Next.js App Router] ← Vercel
        │
        ▼ Bearer token
[FastAPI + LangGraph agent] ← Render
     │         │         │
  [RAG]    [Scheduler] [Analytics]
  pgvector  availability  summary
  reranking appointments   counts
        │
[Supabase Postgres + pgvector + RLS]
```

Key design decisions worth reading in [docs/architecture.md](docs/architecture.md):

1. **Multi-tenant isolation** — every table has `tenant_id`; Postgres RLS
   enforces row-level access; JWT carries the `tenant_id` claim.

2. **RAG pipeline** — Gemini `text-embedding-004` (768-dim) → ivfflat index →
   cross-encoder rerank (ms-marco-MiniLM). Grounding enforced in the system
   prompt; agent refuses to answer outside retrieved context.

3. **Agent tool graph** — LangGraph ReAct loop with 5 explicit tool nodes:
   `search_kb`, `check_availability`, `book_appointment`, `capture_lead`,
   `escalate`. Provider abstraction lets any LLM vendor drop in.

---

## Stack

| Layer      | Technology |
|------------|------------|
| Frontend   | Next.js 14 App Router + Tailwind |
| Backend    | Python 3.11 · FastAPI · SQLAlchemy 2 · Alembic |
| Agent      | LangGraph (ReAct-style) |
| LLM        | Google Gemini 2.5 Flash (swappable via provider abstraction) |
| Embeddings | Gemini `text-embedding-004` |
| DB         | Supabase Postgres + pgvector |
| Auth       | Supabase Auth (JWT HS256) |
| Voice      | Web Speech API (browser-native, zero cost) |
| Deploy     | Vercel (frontend) · Render free (backend) · Supabase (DB) |

---

## Quick start (local)

### 1 · Prerequisites
- Node 20+, Python 3.11+
- A Supabase project with **pgvector** enabled (`CREATE EXTENSION IF NOT EXISTS vector;`)
- A [Google AI Studio](https://makersuite.google.com) API key

### 2 · Backend

```bash
cd backend
cp .env.example .env      # fill in your keys
pip install -r requirements.txt
alembic upgrade head       # creates all tables + RLS policies
uvicorn main:app --reload
```

### 3 · Frontend

```bash
cd frontend
cp .env.example .env.local   # fill in NEXT_PUBLIC_ vars
npm install
npm run dev
```

### 4 · Seed demo data

```bash
cd backend
python scripts/seed_demo.py
```

This creates two tenants (BrightSmile Dental, HomeFixIt Handyman) with realistic
knowledge bases and weekly availability configured.

---

## Project structure

```
/backend
  main.py                   # FastAPI app entry point
  /app
    /api                    # routers: tenants, ingest, chat, voice, bookings, analytics
    /agent                  # LangGraph graph, tools, prompts, guardrails
    /rag                    # ingestion, chunking, retrieval, reranking
    /db                     # SQLAlchemy models, session, Alembic migrations
    /providers              # LLM / voice / embeddings abstractions
    /core                   # config, JWT auth, tenancy middleware
  /tests
  /scripts                  # seed_demo.py

/frontend
  /app                      # Next.js routes
    /auth                   # login, signup, callback
    /dashboard              # protected: overview, KB, leads, appointments
    /widget/demo            # public chat widget
  /components
    /chat                   # ChatWidget, VoiceButton
    /dashboard              # DashboardNav
  /lib                      # api.ts, supabase client/server

/infra
  render.yaml               # Render deploy config
  vercel.json               # Vercel deploy config
  docker-compose.yml        # local full-stack

/docs
  architecture.md
  demo-script.md
```

---

## Deploy to production

### Supabase
1. Create project → Settings → Database → copy connection string.
2. Enable pgvector: SQL editor → `CREATE EXTENSION IF NOT EXISTS vector;`
3. Copy JWT secret from Settings → API.

### Backend on Render
1. Connect your GitHub repo.
2. Set `Root Directory` to `backend`.
3. Add all env vars from `.env.example`.
4. Deploy — Render detects the Dockerfile automatically.
5. After first deploy, open shell and run `alembic upgrade head`.

### Frontend on Vercel
1. Import repo → set `Root Directory` to `frontend`.
2. Add env vars (`NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`,
   `NEXT_PUBLIC_API_URL` pointing to your Render URL).
3. Deploy.

---

## Demo credentials

| Tenant | Email | Password |
|--------|-------|----------|
| BrightSmile Dental | demo-dental@example.com | Demo1234! |
| HomeFixIt Handyman | demo-handyman@example.com | Demo1234! |

See [docs/demo-script.md](docs/demo-script.md) for a full walkthrough.

---

## What this demonstrates

- **Multi-tenant SaaS architecture** with row-level security
- **Production RAG** with embedding, vector search, and cross-encoder reranking
- **Agentic orchestration** (LangGraph) with explicit tool use + guardrails
- **Voice I/O** abstracted behind a provider interface
- **Full-stack deployment** on free infrastructure (Supabase + Render + Vercel)
