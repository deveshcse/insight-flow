# InsightFlow AI

Agentic data analyst. Upload a CSV or native PDF, ask in natural language, and get a streamed answer with charts and live agent steps.

It is **not** a thin “chat with your file” wrapper — the goal is planning, tool execution, multi-agent coordination, and real-time agent visibility.

```mermaid
flowchart LR
  User -->|"Upload CSV + ask"| App
  App --> Agents
  Agents -->|"pandas sandbox"| CSV
  Agents -->|"answer + charts"| App
  App -->|"live steps + stream"| User
```

**Live paths:** CSV Q&A (LangGraph + pandas) and PDF RAG (Markdown → optional Gemini OCR for scans → pgvector). Excel and user MySQL/Postgres connectors are deferred.

```
insight-flow/
├── insight-flow-client/   # Next.js 16 App Router (UI)
└── insight-flow-server/   # FastAPI + LangGraph (API)
```

## Architecture

```mermaid
flowchart TB
  subgraph Client["insight-flow-client (Next.js)"]
    UI[Chat UI / Auth / Sidebar]
    Store[Zustand access token]
    RQ[TanStack Query]
    AGUIClient["@ag-ui/client HttpAgent"]
  end

  subgraph Server["insight-flow-server (FastAPI)"]
    Routes[API routes]
    Services[Services]
    Agents[LangGraph agents]
    Repos[Repositories]
  end

  subgraph Infra["External services"]
    PG[(Neon Postgres)]
    Storage[(Neon Object Storage)]
    LLM[Gemini / Groq]
    BrevoSmtp[Brevo SMTP email]
    LangSmith[LangSmith traces]
  end

  UI --> RQ
  UI --> Store
  UI --> AGUIClient
  RQ -->|"REST + Bearer → /api/*"| Routes
  AGUIClient -->|"SSE /api/analysis/agui"| Routes
  Routes --> Services
  Services --> Repos
  Services --> Agents
  Repos --> PG
  Services --> Storage
  Agents --> LLM
  Agents --> LangSmith
  Services --> BrevoSmtp
```

| Layer | Role |
|-------|------|
| **Next.js client** | Auth UI, dashboard chat, document picker, live agent timeline, Recharts |
| **FastAPI server** | Auth, documents, analysis APIs, LangGraph, AG-UI SSE under `/api` |
| **Neon Postgres** | Users, tokens, documents, conversations (+ pgvector for PDF chunks) |
| **Neon Object Storage** | Private blobs at `{user_id}/{document_id}/{filename}` |
| **LLM providers** | Planner / explorer / synthesizer / suggestions (+ BYOK) |
| **LangSmith** | Optional latency traces (`LANGSMITH_*`) |
| **Brevo SMTP** | Password-reset email |

Neon is used for **Postgres + Object Storage only**. Auth is **custom FastAPI** (JWT access + DB-backed refresh). Neon Auth is not used.

**Postgres:** FastAPI uses `DATABASE_URL_POOLED` (pooler). Alembic and the LangGraph checkpointer use `DATABASE_URL` (direct).

## How analysis works

### CSV path

1. Upload → Object Storage + `documents` row  
2. Prepare sheet runs **STEP 0** (structure detectors + sample LLM) + column drafts → cached `file_profile`  
3. Ask → LangGraph: `discovery → planner → approval_gate → csv_explorer → critic → synthesizer`  
4. Explorer writes sandboxed pandas against in-memory frames (LLM never sees the full CSV)  
5. AG-UI streams steps, tokens, and chart specs to the UI  

HITL: `approval_gate` interrupts when row estimate exceeds threshold; UI resume continues the thread.

### PDF path

1. Upload → `rag_status=indexing`  
2. PyMuPDF4LLM Markdown → Gemini OCR for scanned/`needs_ocr` pages (when `GOOGLE_API_KEY` + `PDF_OCR_*`) → chunk → Gemini embeddings → `document_chunks` (pgvector)  
3. Ask → top-k retrieve → cited synthesizer over AG-UI / REST  

CSV and PDF attachments are not mixed in one ask (v1).

## Stack

| Layer | Tech |
|-------|------|
| Client | Next.js 16, React 19, TanStack Query, Zustand, AG-UI client, Recharts, shadcn/Tailwind |
| Server | FastAPI, SQLAlchemy async, Alembic, LangGraph, pandas, AG-UI protocol |
| Data | Neon Postgres (+ pgvector), Neon Object Storage (S3 API) |
| Auth | Custom JWT access + DB-backed refresh |
| LLM | Google / Groq / OpenAI / Anthropic / OpenRouter / Mistral (+ BYOK in Settings) |

## Prerequisites

- **Node.js** 20+ (client)
- **Python** 3.13 + [uv](https://docs.astral.sh/uv/) (server)
- Neon Postgres + Object Storage credentials
- At least one LLM API key (or BYOK after login)

## Quick start

### 1. API

```bash
cd insight-flow-server
cp .env.example .env   # fill secrets (see below)
uv sync
uv run alembic upgrade head
uv run dev
```

- API: http://127.0.0.1:8000/api  
- OpenAPI: http://127.0.0.1:8000/api/docs  
- Health: http://127.0.0.1:8000/api/health  

### 2. Web

```bash
cd insight-flow-client
cp .env.example .env.local
npm install
npm run dev
```

- App: http://localhost:3000  

Point `NEXT_PUBLIC_API_URL` at the API (`http://localhost:8000/api`). Each app owns its Docker Compose; there is no shared root stack.

### Test credentials (dev DB)

- **Email:** `test@insightflow.com`
- **Password:** `TestUser123!`

## Environment

### Server (minimum)

Copy `insight-flow-server/.env.example` → `.env`:

| Variable | Purpose |
|----------|---------|
| `JWT_SECRET` | Access token signing |
| `DATABASE_URL` | Direct Neon URL (Alembic + LangGraph checkpointer) |
| `DATABASE_URL_POOLED` | Pooler URL (FastAPI SQLAlchemy) |
| `S3_ACCESS_KEY_ID` / `S3_SECRET_ACCESS_KEY` | Object Storage |
| `AWS_ENDPOINT_URL_S3` / `AWS_REGION` / `S3_BUCKET` | Object Storage endpoint + bucket |
| `CREDENTIALS_ENCRYPTION_KEY` | Encrypt BYOK keys at rest |
| One of `GOOGLE_API_KEY`, `GROQ_API_KEY`, … | Server-default LLM (or Settings BYOK) |

Optional: Brevo `SMTP_*` / `FROM_EMAIL` / `PASSWORD_RESET_URL_BASE`, `LANGSMITH_*`, `PDF_OCR_*`. CORS allowlist is APP_ENV-dependent in `app/core/cors_origins.py` (no localhost when `APP_ENV=production`).

**Production API deploy checklist:** set `APP_ENV=production` (CORS drops localhost) and `PASSWORD_RESET_URL_BASE` to the live client origin + `/reset-password` (e.g. `https://insightflow.deveshcse.com/reset-password`).

### Client

```bash
NEXT_PUBLIC_APP_URL=http://localhost:3000
NEXT_PUBLIC_API_URL=http://localhost:8000/api
```

## Built vs deferred

| Built | Deferred |
|-------|----------|
| Custom auth + refresh cookies + Brevo reset | Full auth acceptance polish |
| CSV upload, profile, STEP 0 prep, multi-CSV chat | Excel deep ingestion |
| PDF → Markdown → Gemini OCR for scans → pgvector RAG | PDF table→analytics; CSV+PDF mix |
| LangGraph CSV path + HITL + critic + sandbox | Live DuckDB / user DB connectors |
| Chart specs + Recharts; reports CRUD + PDF export | More export formats; item reorder |
| AG-UI SSE + conversations + stop/cancel | Cross-question result cache beyond exact reuse |
| Per-user LLM BYOK + settings | Vertex SA / Azure Entra OAuth BYOK |
| Per-app Docker (+ `Dockerfile.vercel`) | Wire/verify production secrets per deploy |

## License

Private / unlicensed unless otherwise stated.
