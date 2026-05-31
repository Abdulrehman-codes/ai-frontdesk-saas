<div align="center">

# 🤖 AI Front-Desk Platform

**A production-grade, multi-tenant AI SaaS that gives any service business an intelligent front-desk agent.**

[Live Demo](#) · [Architecture](#architecture) · [Quick Start](#quick-start) · [Deploy](#deploy)

<br/>

![Tech Stack](https://img.shields.io/badge/FastAPI-0.115-009688?style=flat-square&logo=fastapi)
![Next.js](https://img.shields.io/badge/Next.js-14-black?style=flat-square&logo=next.js)
![LangGraph](https://img.shields.io/badge/LangGraph-1.2-orange?style=flat-square)
![Supabase](https://img.shields.io/badge/Supabase-pgvector-3ECF8E?style=flat-square&logo=supabase)
![Gemini](https://img.shields.io/badge/Gemini-2.5_Flash-4285F4?style=flat-square&logo=google)

</div>

---

## What it does

Drop an AI agent into any service business — clinic, law firm, home-services company — that:

- 💬 **Answers questions** grounded in the business's own knowledge base (RAG, never hallucinates)
- 📅 **Books appointments** with real availability checks and double-booking prevention
- 👤 **Captures leads** with structured contact data per business type
- 🎙️ **Speaks and listens** via browser-native Web Speech API (zero infra cost)
- 📊 **Shows analytics** — deflection rate, bookings, leads, escalations

Each business is a fully isolated **tenant** with its own KB, agent config, branding, and dashboard.

---

## Demo

Two pre-seeded tenants are available in the live demo widget:

| Tenant | Vertical | Try asking |
|--------|----------|------------|
| 🦷 BrightSmile Dental | Clinic | *"Do you accept Cigna insurance?"* · *"Book me a cleaning for Monday"* |
| 🔧 HomeFixIt Handyman | Home services | *"What does plumbing work cost?"* · *"Are you available Saturday morning?"* |

> The demo widget requires no login — open it and start chatting or click the microphone.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│  Browser                                                         │
│  ┌──────────────┐   ┌──────────────────────────────────────┐    │
│  │  Chat Widget  │   │  Tenant Dashboard                    │    │
│  │  + Voice STT  │   │  KB · Leads · Appointments · Stats  │    │
│  └──────┬───────┘   └────────────────────┬─────────────────┘    │
└─────────┼──────────────────────────────  │ ────────────────────-┘
          │ SSE stream                     │ REST
          ▼                                ▼
┌─────────────────────────────────────────────────────────────────┐
│  Next.js 14  (Vercel)                                            │
└──────────────────────────────┬──────────────────────────────────┘
                                │ Bearer JWT
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│  FastAPI  (Render)                                               │
│                                                                  │
│  ┌─────────────┐  ┌──────────────────────┐  ┌───────────────┐  │
│  │  Ingestion   │  │  LangGraph Agent     │  │  Scheduler    │  │
│  │  PDF·URL·txt │  │                      │  │               │  │
│  │  → chunk     │  │  search_kb           │  │  availability │  │
│  │  → embed     │  │  check_availability  │  │  appointments │  │
│  │  → pgvector  │  │  book_appointment    │  │  GCal (opt)   │  │
│  └─────────────┘  │  capture_lead        │  └───────────────┘  │
│                   │  escalate            │                      │
│  ┌─────────────┐  └──────────────────────┘  ┌───────────────┐  │
│  │  Retrieval   │                            │  Analytics    │  │
│  │  HNSW index  │                            │  deflection   │  │
│  │  + reranking │                            │  bookings     │  │
│  └─────────────┘                            └───────────────┘  │
└──────────────────────────────┬──────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│  Supabase  (Postgres + pgvector + RLS)                           │
│  tenants · users · documents · chunks · conversations            │
│  messages · leads · appointments · availability                  │
└─────────────────────────────────────────────────────────────────┘
```

### Multi-tenant isolation

Every table carries `tenant_id`. Postgres RLS policies enforce row-level isolation at the database layer — a compromised application token cannot read another tenant's data:

```sql
CREATE POLICY tenant_isolation ON <table>
USING (tenant_id = (current_setting('app.current_tenant_id', true))::uuid);
```

The FastAPI middleware reads `tenant_id` from the Supabase JWT `app_metadata` and sets the Postgres session variable on every request.

### RAG pipeline

```
Document (PDF / URL / text)
  └─▶ extract text   (pypdf / BeautifulSoup)
  └─▶ chunk          ~400 tokens, 50-token overlap
  └─▶ embed          all-mpnet-base-v2  →  768-dim vector
  └─▶ store          pgvector  (HNSW cosine index)

Query time
  └─▶ embed query    same model
  └─▶ ANN search     top-20 candidates
  └─▶ rerank         cross-encoder/ms-marco-MiniLM-L-6-v2
  └─▶ top-5 chunks   injected into agent context
```

### Agent tool graph

```
User message
  └─▶ retrieve KB context  (always)
  └─▶ LLM  (Gemini 2.5 Flash)
        ├─▶ direct answer          → stream to client
        ├─▶ search_kb              → vector search
        ├─▶ check_availability     → availability table
        ├─▶ book_appointment       → appointments table + conflict check
        ├─▶ capture_lead           → leads table
        └─▶ escalate               → mark conversation escalated
```

Guardrails enforced in the system prompt: the agent **refuses** to answer outside retrieved context and **never invents** prices, hours, or policies.

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 14 App Router · Tailwind CSS |
| Backend | Python 3.11 · FastAPI · SQLAlchemy 2 · Alembic |
| Agent | LangGraph 1.2 (ReAct-style streaming) |
| LLM | Google Gemini 2.5 Flash |
| Embeddings | `all-mpnet-base-v2` via sentence-transformers (local) |
| Reranker | `cross-encoder/ms-marco-MiniLM-L-6-v2` (local) |
| Database | Supabase Postgres · pgvector · Row-Level Security |
| Auth | Supabase Auth (JWT HS256) |
| Voice | Web Speech API (browser-native, zero cost) |
| Deploy | Vercel · Render · Supabase (all free tiers) |

---

## Project Structure

```
/backend
  main.py                       # FastAPI app + CORS
  requirements.txt
  /app
    /api                        # tenants · ingest · chat · voice
    /api                        # bookings · analytics · demo · onboard
    /agent                      # LangGraph graph · tools · prompts · guardrails
    /rag                        # ingestion · chunker · retrieval · reranker
    /db                         # SQLAlchemy models · session · Alembic migrations
    /providers
      /llm                      # GeminiProvider (swappable)
      /embeddings               # sentence-transformers (swappable)
      /voice                    # VoiceProvider interface
    /core                       # config · JWT auth · tenancy middleware
  /scripts
    seed_demo.py                # seeds 2 demo tenants with realistic KBs
  /tests
    test_tenancy.py             # tenant isolation + double-booking tests

/frontend
  /app
    /auth                       # login · signup · callback
    /dashboard                  # overview · KB manager · leads · appointments
    /widget/demo                # public demo chat widget (no login needed)
    /onboard                    # first-run tenant setup flow
  /components
    /chat                       # ChatWidget · VoiceButton
    /dashboard                  # DashboardNav
  /lib
    api.ts                      # typed API client
    /supabase                   # browser + server Supabase clients

/infra
  render.yaml                   # Render deploy config
  vercel.json                   # Vercel deploy config
  docker-compose.yml            # local full-stack

/docs
  architecture.md
  demo-script.md
```

---

## Quick Start

### Prerequisites
- Node 20+, Python 3.11+
- [Supabase](https://supabase.com) project with `pgvector` enabled
- [Google AI Studio](https://aistudio.google.com) API key

### 1 · Supabase setup

In the Supabase SQL Editor:
```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

### 2 · Backend

```bash
cd backend
cp .env.example .env          # fill in your keys
python -m venv venv
source venv/bin/activate      # Windows: .\venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head           # creates all tables + RLS policies
python scripts/seed_demo.py    # seeds BrightSmile Dental + HomeFixIt Handyman
uvicorn main:app --reload
```

### 3 · Frontend

```bash
cd frontend
cp .env.example .env.local    # fill in NEXT_PUBLIC_ vars
npm install
npm run dev
```

**Visit [http://localhost:3000](http://localhost:3000)**

- Landing page → sign up → onboard → dashboard
- Public demo widget (no login): [http://localhost:3000/widget/demo](http://localhost:3000/widget/demo)

---

## Deploy

### Supabase
Already set up — your existing project works.

### Backend → Render
1. Connect this GitHub repo in [render.com](https://render.com)
2. Set **Root Directory** → `backend`
3. Add environment variables from `backend/.env.example`
4. After first deploy: open the Render shell → `alembic upgrade head`

### Frontend → Vercel
1. Import this repo in [vercel.com](https://vercel.com)
2. Set **Root Directory** → `frontend`
3. Add `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, `NEXT_PUBLIC_API_URL`

---

## Environment Variables

### `backend/.env`

```env
DATABASE_URL=postgresql://...       # Supabase connection string (Transaction pooler)
SUPABASE_URL=https://xxx.supabase.co
SUPABASE_ANON_KEY=eyJ...
SUPABASE_SERVICE_ROLE_KEY=eyJ...
SUPABASE_JWT_SECRET=...
GEMINI_API_KEY=AIza...
ENVIRONMENT=development
CORS_ORIGINS=["http://localhost:3000"]
```

### `frontend/.env.local`

```env
NEXT_PUBLIC_SUPABASE_URL=https://xxx.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=eyJ...
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
```

---

## What this demonstrates

| Skill | Where |
|-------|-------|
| Multi-tenant SaaS architecture | RLS policies · JWT claim propagation · tenancy middleware |
| Production RAG | Chunking · local embeddings · HNSW index · cross-encoder reranking |
| Agentic orchestration | LangGraph ReAct loop · 5 tool nodes · streaming · guardrails |
| Voice I/O | Web Speech API behind `VoiceProvider` abstraction |
| Full-stack deployment | Vercel + Render + Supabase on free tiers |
| Auth & security | Supabase JWT · row-level security · tenant isolation test |

---

<div align="center">

Built with Next.js · FastAPI · LangGraph · pgvector · Gemini 2.5 Flash

</div>
