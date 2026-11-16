# InsightFlow AI — Implementation Progress

**Last updated:** 2026-11-16  
**Current focus:** Phase 4 — External DB connectors (or LangGraph CSV Q&A next)

Use this file as the single source of truth across chats. When a step is done, change `- [ ]` to `- [x]` and update **Current focus** + **Last updated**.

Related specs:
- `project-plan.md` — product + architecture
- `project-auth-plan.md` — auth / ownership / storage

---

## Status snapshot

| Area | Status |
|------|--------|
| Monorepo + uv FastAPI + Next.js | Done |
| Auth (API + UI + cookies) | Done (forgot/reset + Resend wired) |
| Document upload (Storage + APIs + UI picker) | Done |
| File ingestion / profiling | CSV done (Excel/PDF later) |
| DB connectors (user MySQL/Postgres) | Not started |
| LangGraph multi-agent | Not started |
| Charts / reports | Not started |
| Memory + AG-UI / CopilotKit | Not started |
| Deploy + polish | Not started |

---

## How to run (local)

```powershell
# API (defaults from .env → 127.0.0.1:8000)
cd insight-flow-server
uv run dev

# Web
cd insight-flow-client
npm run dev
```

Docs: http://127.0.0.1:8000/docs

---

## Phase 0 — Foundation

- [x] Monorepo layout (`insight-flow-client`, `insight-flow-server`)
- [x] Git at repo root; `.env` / `.env.example` gitignored correctly
- [x] Next.js + Tailwind + shadcn scaffold
- [x] FastAPI uv project (Python 3.13)
- [x] Supabase Postgres connection (split `DB_*` vars, special-char password support)
- [x] Alembic migrations (no lifespan `create_all`)
- [x] `uv run dev` defaults (`API_HOST` / `API_PORT`)
- [x] Health endpoint

---

## Phase 1 — Authentication & isolation

### Backend
- [x] Users / refresh_tokens / password_reset_tokens models + migration
- [x] Register / login / logout / refresh / `/auth/me`
- [x] Access JWT + DB-backed refresh tokens (rotation)
- [x] HTTP-only refresh cookie
- [x] `get_current_user` dependency
- [x] Password hashing (Argon2)
- [x] Forgot-password email via **Resend** (`RESEND_API_KEY` + `EMAIL_FROM` wired; test sender `onboarding@resend.dev`)
- [x] Reset-password API + session revoke after reset

### Frontend
- [x] Login / register UI calling FastAPI
- [x] Auth store + API client (Bearer + `withCredentials`)
- [x] Protected dashboard shell / session restore
- [x] Forgot-password page
- [x] Reset-password page
- [ ] Auth acceptance checklist fully ticked (see `project-auth-plan.md` §15)

---

## Phase 2 — Documents & Storage

- [x] Private Supabase Storage bucket wired (`SUPABASE_URL`, `SUPABASE_SECRET_KEY`, bucket name)
- [x] `documents` table + Alembic migration
- [x] Upload / list / get / download (signed URL) / delete APIs with ownership
- [x] User-scoped storage paths `{user_id}/{document_id}/{filename}`
- [x] Frontend document attachment picker + upload hooks
- [ ] Confirm isolation test: User B cannot access User A’s documents
- [ ] Optional: document list page (not only composer picker)

---

## Phase 3 — File ingestion & profiling  ← **CURRENT**

Goal: after upload, user can inspect dataset shape (columns, types, nulls, sample rows).

- [ ] Add server deps: `pandas`, `duckdb`, openpyxl/xlrd as needed, PDF lib (PyMuPDF or pdfplumber — pick one)
- [ ] `POST /documents/{id}/profile` (or auto-profile on upload) for CSV
- [ ] Excel profiling (`.xlsx` / `.xls`)
- [ ] Persist profile/metadata on document (new columns or `document_profiles` table + migration)
- [ ] PDF: extract text + tables where possible; store extract metadata
- [ ] Frontend: show profile summary after upload / on document select
- [ ] Reject/handle malformed files cleanly

**Done when:** upload CSV → see columns/types/row count in UI.

---

## Phase 4 — External DB connectors

Goal: user connects MySQL/Postgres and browses schema (read-only).

- [ ] `data_sources` model + migration (`user_id`, type, encrypted/config fields)
- [ ] APIs: create / list / get / delete / test connection / list schema
- [ ] MySQL connector (SQLAlchemy)
- [ ] Postgres connector (SQLAlchemy) for *user* DBs (separate from app Supabase DB)
- [ ] Schema discovery (tables, columns)
- [ ] Read-only SQL execution with limits/timeouts
- [ ] SQLGlot validation
- [ ] Frontend: Data Sources pages
- [ ] Ownership enforcement on all data-source routes

**Done when:** connect sample DB → see tables/columns in UI.

---

## Phase 5 — Model provider + LangGraph core

Goal: natural-language question runs a multi-agent graph for an owned document/source.

- [ ] Model provider abstraction (Gemini / Groq / OpenRouter)
- [ ] Env keys wired (`GOOGLE_API_KEY` etc.)
- [ ] LangGraph shared state
- [ ] Supervisor + Planner + Discovery nodes
- [ ] SQL Analyst and/or Data Analyst tools (DuckDB/Pandas on uploads; SQLAlchemy on connectors)
- [ ] Conversations table (`user_id`, `thread_id`) + APIs
- [ ] Authenticated user/thread isolation on every run
- [ ] Basic chat UI calling analyst API (REST first is OK)

**Done when:** ask “total rows?” on an uploaded CSV and get a correct answer.

---

## Phase 6 — Verification, viz, reports

- [ ] Verification / critic step
- [ ] Visualization agent → chart spec JSON
- [ ] Report writer summary
- [ ] Recharts on frontend
- [ ] `reports` table + user-owned CRUD
- [ ] Frontend reports view

**Done when:** question → answer + chart + short report.

---

## Phase 7 — Memory, AG-UI, HITL

- [ ] LangGraph checkpointer (prefer Postgres on Supabase)
- [ ] Thread continuity / follow-ups
- [ ] Long-term user preferences (`memories` / `user_settings`)
- [ ] AG-UI streaming endpoint
- [ ] CopilotKit (or AG-UI client) live agent timeline
- [ ] Human-in-the-loop approval for sensitive/expensive steps

**Done when:** follow-up questions keep context; UI shows live agent steps.

---

## Phase 8 — Harden, demo, deploy

- [ ] Auth + isolation automated/manual acceptance tests
- [ ] Synthetic demo dataset + scripted demo path
- [ ] Root README (setup, env, run, migrate)
- [ ] Deploy frontend (e.g. Vercel)
- [ ] Deploy backend (container free tier)
- [ ] Production env secrets (JWT, Supabase, Resend, LLM keys)
- [ ] CORS / cookie settings for production domains

**Done when:** public demo link works end-to-end on synthetic data.

---

## Suggested next 3 tasks (in order)

1. **Phase 3.1** — CSV profile API with Pandas/DuckDB  
2. **Phase 3.2** — Persist + show profile in UI  
3. **Phase 2 leftover** — Confirm document isolation (User B cannot access User A’s files)

---

## Resume prompt (paste into a new chat)

```text
Continue InsightFlow from PROJECT-PROGRESS.md.
Read that file first, respect Current focus, mark steps [x] as we complete them.
Do not assume — ask if a decision is open.
```
