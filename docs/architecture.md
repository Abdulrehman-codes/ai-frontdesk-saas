# Architecture — AI Front-Desk Platform

## System diagram

```
[Visitor browser]
  ├── Chat (text)  ──┐
  └── Voice (STT)  ──┤
                     │ SSE / REST
                     ▼
              [Next.js frontend]
                     │
                     │ REST  (JWT Bearer)
                     ▼
              [FastAPI backend]
                     │
    ┌────────────────┼────────────────────┐
    │                │                    │
[Ingestion]   [Agent: LangGraph]     [Scheduler]
    │                │                    │
chunk+embed     ReAct loop:          availability
  →pgvector     search_kb            +appointments
                check_availability   +GCal (opt)
                book_appointment
                capture_lead
                escalate
```

## Multi-tenant isolation

Every table carries a `tenant_id` UUID column. Postgres RLS policies enforce:
```sql
CREATE POLICY tenant_isolation ON <table>
USING (tenant_id = (current_setting('app.current_tenant_id', true))::uuid);
```
The backend sets `app.current_tenant_id` at the start of each request via
`SET LOCAL app.current_tenant_id = <uuid>`. Supabase Auth JWTs carry the
`tenant_id` in `app_metadata`, which the FastAPI auth middleware reads.

## RAG pipeline

```
PDF/URL/text
  → extract text  (pypdf / BeautifulSoup)
  → chunk          (~400 tokens, 50-token overlap)
  → embed          (Gemini text-embedding-004, 768-dim)
  → pgvector       (cosine distance index)

Query time:
  user message
  → embed query (retrieval_query task type)
  → ANN search   (ivfflat index, top-20)
  → rerank       (cross-encoder/ms-marco-MiniLM-L-6-v2, top-5)
  → inject into agent context
```

## Agent tool graph

```
user message
     │
     ▼
 retrieve_kb  ──→  build_prompt (system + context + history)
     │
     ▼
  LLM (Gemini 2.5 Flash)
     │
     ├── [direct answer]  ──→  stream to client
     │
     ├── <tool_call: search_kb>         ──→ pgvector search
     ├── <tool_call: check_availability> ──→ availability table
     ├── <tool_call: book_appointment>   ──→ appointments table
     ├── <tool_call: capture_lead>       ──→ leads table
     └── <tool_call: escalate>           ──→ mark conversation escalated
```

## Provider abstraction

```python
BaseLLMProvider
  └── GeminiProvider   (default: gemini-2.5-flash)
      # swap → GroqProvider / OpenRouterProvider per-call via agent_config_json

VoiceProvider
  └── WebSpeechProvider  (browser STT/TTS via Web Speech API)
      # swap → WhisperProvider / DeepgramProvider without changing callers
```

## Deployment

| Component  | Platform        | Notes                    |
|------------|-----------------|--------------------------|
| Frontend   | Vercel          | Next.js App Router       |
| Backend    | Render (free)   | Docker, auto-sleep       |
| Database   | Supabase (free) | Postgres + pgvector + RLS|
