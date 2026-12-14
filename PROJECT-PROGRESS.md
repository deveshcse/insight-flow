# InsightFlow AI — Implementation Progress

**Last updated:** 2026-12-13  
**Current focus:** Local-only load test plan before scale fixes (see To fixes); next email digests / MySQL / chat-attach DB

Use this file as the single source of truth across chats. When a step is done, change `- [ ]` to `- [x]` and update **Current focus** + **Last updated**.

Related specs:

- `project-plan.md` — product + architecture
- `project-auth-plan.md` — auth / ownership / storage

---

## Status snapshot

| Area | Status |
|------|--------|
| Monorepo + uv FastAPI + Next.js | Done |
| Auth (API + UI + cookies) | Done (forgot/reset + Brevo SMTP wired) |
| Document upload (Storage + APIs + UI picker) | Done |
| File ingestion / profiling | CSV + PDF (OCR) done; Excel later |
| DB connectors (user Postgres) | Done (Postgres); MySQL deferred |
| Scheduled reports | Done (UTC daily/weekly/monthly → new Report; no email yet) |
| LangGraph multi-agent | Tool-loop CSV path; HITL only over threshold; multi-file frames + citations |
| Charts / reports | Chart specs + Recharts + user reports CRUD / Add to Report; scheduled items carry `answer_markdown` + data source |
| Memory + AG-UI / CopilotKit | AG-UI SSE + chat routes started (no CopilotKit UI) |
| Deploy + polish | Per-app Docker/env (no shared root stack); separate Vercel projects + `Dockerfile.vercel` — wire env + verify deploy |
| Marketing / legal pages | Outcome-oriented `/` landing + `/privacy` + `/terms` + SVG logo; `siteConfig.legal` filled; no GA / cookie banner yet |
| LLM BYOK / settings | `user_llm_credentials` migrated; settings shows server defaults; composer brain icon picks active model; Settings can replay product tour |
| Product tour | Done (zero-dep spotlight; `users.product_tour_completed` via PATCH preferences; Settings replay) |
| Terms acceptance | Done (`TERMS_VERSION` + DB version stamp; register checkbox; dashboard Accept/Reject gate) |
| Admin panel | MVP: `/admin` users + feedback inbox; `GET /api/admin/users` + `GET /api/admin/feedback` + `users.is_admin` |
| Answer feedback | Done: owned-chat Feedback button + `POST /api/feedback/responses` + `response_feedback` + admin list |

---

## Admin panel (MVP)

### Backend

- [x] `users.is_admin` column + Alembic migration
- [x] `admin/` feature package (`router` / `service` / `repository` / `schemas` / `dependencies`)
- [x] `GET /api/admin/users` gated by `get_current_admin` (DB re-check)
- [x] `GET /api/admin/feedback` gated by `get_current_admin`
- [x] `GET/PATCH /api/admin/feedback/{id}` + `GET /api/admin/conversations/{id}`
- [x] `UserPublic.is_admin` + JWT `is_admin` claim on login/refresh

### Frontend

- [x] Isolated `features/admin/` + `app/(admin)` route group (separate from dashboard)
- [x] shadcn `Sidebar` admin shell + shadcn `Table` users list
- [x] `/admin/feedback` list (no answer column) + `/admin/feedback/:id` detail + status menu
- [x] `RequireAdmin` redirect for non-admins
- [ ] Promote/demote admin from UI
- [ ] Additional admin sections (runs, ingestion, system health)

---

## Answer feedback (MVP)

### Backend

- [x] `response_feedback` table + Alembic migration
- [x] `status` column (`new` / `reviewed` / `ignored`)
- [x] `app/feedback/` package (`models` / `schemas` / `repository` / `service` / `router`)
- [x] `POST /api/feedback/responses` (JWT; owned assistant message; unique user+message)
- [x] Persist AG-UI stream `message_id` as `conversation_messages.id`
- [x] Admin conversation read bypass (`GET /api/admin/conversations/{id}`)

### Frontend

- [x] `features/feedback/` button + dialog (reason chips + Other free text + optional comment)
- [x] Wire on owned `ChatShell` only (`enableFeedback`; share page off)
- [x] Admin detail page with full Q/A + charts/verification code + full conversation thread + status control

---

## How to run (local)

```powershell
# API (defaults from insight-flow-server/.env → 127.0.0.1:8000)
cd insight-flow-server
uv run dev
# Or: docker compose up --build

# Web (separate; point NEXT_PUBLIC_API_URL at the API)
cd insight-flow-client
npm run dev
# Unit tests: npm test
# Or: docker compose up --build
```

Docs: http://127.0.0.1:8000/api/docs

---

## Phase 0 — Foundation

- [x] Monorepo layout (`insight-flow-client`, `insight-flow-server`)
- [x] Git at repo root; per-app `.env` / `.env.example` gitignored correctly
- [x] Next.js + Tailwind + shadcn scaffold
- [x] FastAPI uv project (Python 3.13)
- [x] Neon Postgres connection (`DATABASE_URL` direct + `DATABASE_URL_POOLED`)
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
- [x] Shared client single-flight refresh + AG-UI `ensureAccessToken` preflight
- [x] `get_current_user` dependency
- [x] Password hashing (Argon2)
- [x] Forgot-password email via **Brevo SMTP** (`SMTP_`* + `FROM_EMAIL`; stdlib `smtplib` in `email_service.py`)
- [x] Reset-password API + session revoke after reset

### Frontend

- [x] Login / register UI calling FastAPI
- [x] Auth store + API client (Bearer + `withCredentials` + shared refresh helper)
- [x] Protected dashboard shell / session restore
- [x] Forgot-password page
- [x] Reset-password page
- [ ] Auth acceptance checklist fully ticked (see `project-auth-plan.md` §15)

---

## Phase 2 — Documents & Storage

- [x] Private Neon Object Storage bucket wired (`AWS_*` S3 creds + `S3_BUCKET`)
- [x] `documents` table + Alembic migration
- [x] Upload / list / get / download (signed URL) / delete APIs with ownership
- [x] User-scoped storage paths `{user_id}/{document_id}/{filename}`
- [x] Frontend document attachment picker + upload hooks
- [ ] Confirm isolation test: User B cannot access User A’s documents
- [ ] Optional: document list page (not only composer picker)

---

## Phase 3 — File ingestion & profiling

Goal: after upload, user can inspect dataset shape (columns, types, nulls, sample rows).

- [x] Add server deps: `pandas` (+ PDF: `langchain-pymupdf4llm`, `pgvector`, `langchain-text-splitters`)
- [x] Auto-profile CSV on upload + `POST /documents/{id}/profile`
- [ ] Excel profiling (`.xlsx` / `.xls`) — later
- [x] Persist profile on `documents.profile` / `profiled_at` (JSONB + migration)
- [x] PDF native text: Markdown load → chunk → Gemini embeddings → `document_chunks` (pgvector); `rag_status` on profile; `POST /documents/{id}/reindex`
- [x] PDF OCR / scanned / mixed pages — Gemini multimodal on `needs_ocr` pages (PyMuPDF render; `PDF_OCR_*` + `GOOGLE_API_KEY`); blank pages still fail; `needs_ocr` only when OCR unavailable/fails
- [ ] PDF structured tables → analytics (pandas bridge) — later
- [x] Frontend: show CSV profile summary + PDF index status in document picker
- [x] Reject/handle malformed CSV cleanly (400 before storage)

**Done when:** upload CSV → see columns/types/row count in UI. ✅

---

## Phase 4 — External DB connectors + scheduled reports

Goal: user connects Postgres, schedules questions, gets a new in-app report on a UTC cadence.

- [x] `data_sources` model + migration (`user_id`, encrypted password, host/port/db)
- [x] APIs: create / list / get / patch / delete / test connection (`/{id}/test` + unsaved `POST /test-connection`) / list schema + lightweight table profile (`schema_cache`) / suggest-questions (uses profiles when cached)
- [ ] MySQL connector (SQLAlchemy) — deferred
- [x] Postgres connector (SQLAlchemy) for *user* DBs (separate from app Neon DB)
- [x] Schema discovery (tables, columns)
- [x] Read-only SQL execution with limits/timeouts + SQLGlot validation
- [x] Frontend: `/app/data-sources` + detail (schema, schedules)
- [x] Ownership enforcement on all data-source routes
- [x] `report_schedules` / questions / runs + UTC poller + run-now
- [x] Edit schedule UI (PATCH name / timing / questions; Suggest appends)
- [x] Each schedule run creates a **new** `Report` (+ `answer_markdown` / `data_source_*` on items)
- [x] Scheduled SQL Q&A emits bar/line/pie (or table fallback) via `sql_charts`; Decimals + intervals stay chartable (durations → hours)
- [x] Tool-loop CSV agent (`agent` chooses tools; HITL gate only when over threshold)
- [ ] Email digests — deferred

**Done when:** connect sample Postgres → schedule questions → run-now produces a report. ✅

---

## Phase 5 — Model provider + LangGraph core

Goal: natural-language question runs a multi-agent graph for an owned document/source.

- [x] Model provider abstraction (Gemini / Groq; OpenRouter stubbed)
- [x] Env keys wired (`GOOGLE_API_KEY` etc. — **set a real key in** `.env`)
- [x] LangGraph shared state (`CsvQAState`)
- [x] Discovery + Planner + **CSV Explorer (pandas)** + Synthesizer (SQL analyst removed from CSV path)
- [x] Data Analyst instructions: STEP 0 prep/profile + critical rules in agent prompts
- [x] Structure STEP 0 (detectors + ≤48-row sample LLM → `ready`/`partial`/`blocked`; graph short-circuit; fail closed)
- [x] STEP 0 runs at prepare-columns, cached on `documents.profile.file_profile`, reused on ask (no re-scan per question)
- [x] Structure STEP 0 never dumps the full CSV to an LLM; no per-row keep/ignore UI (Data tab removed)
- [x] LLM input TPM caps (`agents/llm_payloads.py`): slim `frames_catalog`, truncated code/result/DQ/asked denylist in planner/explorer/critic/synth/suggestions
- [x] Prepare sheet: per-file `user_context` textarea + read-only ignore summary
- [x] Per-column empty-fill policies (only when column has empties; categorical **Other**; `leave`/`constant`/`mean`/`median`/`mode`/`zero`/`empty_string`/`other`) applied at prep
- [x] STEP 0 marks exact duplicate rows + duplicate blocks as ignore (detector-only, no LLM)
- [x] STEP 0 marks type-violating rows as ignore (date/numeric definition vs wrong/empty/N/A/- cells; no LLM)
- [x] Blank/sparse rows ignored; mostly-empty columns (≥70% blank/N/A/-) auto-ignored at column review
- [x] Legacy heuristic quality pipeline kept opt-in (`RUN_LEGACY_QUALITY_PIPELINE`) for tests / fallback
- [x] Explorer sandbox self-repair (`EXPLORER_MAX_RETRIES`, default 1) + AST lint for DataFrame boolean context; critic revisions default off
- [x] Quality / empty-fill / structure unit tests (`app/connectors/tests/quality/`)
- [x] Restricted pandas execution for uploads (`pandas_explorer`; `pd`/`np`/`re`, no plotting)
- [x] Conversations table (`user_id`, `thread_id`) + `/analysis` APIs
- [x] Authenticated ownership checks on ask/conversation/AG-UI routes
- [x] Chat UI: `/app` + `/app/c/[id]`, sidebar conversation list, absolute composer
- [x] Multi-CSV attachments per conversation (`conversation_documents`) + `document_ids` on ask/AG-UI
- [x] Native PDF Q&A RAG: attach ready PDFs (no CSV mix yet); retrieve from pgvector; cited synthesizer (AG-UI + REST)
- [x] Column review auto-save after prepare; sequential attach → profile → ask-or-attach-next
- [x] Multi-frame pandas explorer (named aliases) + `used_documents` citation in answer meta
- [x] LangSmith observability (`LANGSMITH_*` env, `apply_langsmith_env`, `@traceable` on pipeline/prep/sandbox/synthesizer)
- [x] Per-ask LLM usage metering (`llm_usage_runs` / `llm_usage_events`; non-blocking AG-UI flush; server vs BYOK cost)
- [x] Admin Usage & COGS UI + APIs (`/admin/usage`; summary / users / runs)
- [x] Rotating file logs (`insight-flow-server/logs/insight-flow.log`, `LOG_*`; prepare-columns exceptions logged with traceback)
- [x] In-process API read cache for DB list/detail GETs (`api_read_cache` / `API_READ_CACHE_*`; invalidate on writes)
- [x] JWT-only `get_current_user` (`sub`/`email`/`name` claims; no DB) + `/auth/me` profile cache (`AUTH_USER_CACHE_TTL_SECONDS`)

**Done when:** ask “total rows?” on an uploaded CSV and get a correct answer.  
*(Needs a configured LLM key —* `GOOGLE_API_KEY` *or* `GROQ_API_KEY`*.)*

---

## Phase 6 — Verification, viz, reports

- [x] Verification / critic step (LangGraph `critic` node; one explorer revision max)
- [x] Visualization via synthesizer → chart spec JSON (no backend plotting)
- [x] Report writer answer text (synthesizer)
- [x] Recharts dynamic renderer (`AnalysisVisuals`)
- [x] `reports` / `report_items` tables + user-owned CRUD (`/reports`)
- [x] Frontend reports sidebar + `/app/reports/[id]` (no separate list page)
- [x] Add to Report on chat charts (create/pick → immediate add; question shown above chart title; duplicate `message_id`+`chart_id` → Already added toast; source `document_id`/`document_name` on items)
- [x] Sidebar report ⋯ menu (Delete with name confirm; Export dialog)
- [x] Report PDF export (`ExportChartFrame` + `html2canvas-pro` + `exportReportPdf`; more formats later)

**Done when:** question → answer + chart + short report.

---

## Phase 7 — Memory, AG-UI, HITL

- [x] LangGraph checkpointer (Postgres via `langgraph-checkpoint-postgres`, MemorySaver fallback)
- [x] Thread continuity via conversation routes + message history
- [ ] Long-term analytical preference memory (`memories`)
- [x] Per-user LLM API keys BYOK (`user_llm_credentials` + `/settings/llm-credentials` + `/app/settings`; major providers; user key wins over env)
- [x] AG-UI streaming endpoint (`POST /analysis/agui` SSE)
- [x] `@ag-ui/client` HttpAgent live agent timeline + streamed answer
- [x] Human-in-the-loop approval for large-scope runs (`approval_gate` + AG-UI interrupt/resume)
- [x] Intent routing: “suggest questions” etc. skip full STEP 0 / explorer pipeline
- [x] Conversational intent (`hi` / abuse / idk) → lightweight reply, no analysis
- [x] Exact repeated analysis question → reuse prior `query_result` evidence (re-critic + synth; fall through on redo; fresh `thread_id` per ask)
- [x] Follow-up denylist: add live ask without embedding self-compare (`current ~ current`)
- [x] STEP 0 `data_handling` preamble only on first analysis turn in a thread
- [x] Live `data_prep` + `step_progress` events so Discovery is not a black box during STEP 0
- [x] Stop agents control (composer) + server cancel on client disconnect
- [x] Retry last ask banner after analysis failure (same question + documents; no auto LLM retries)
- [x] Chat LLM model dropdown (`GET /analysis/llm-options` + per-ask `llm_provider`/`llm_model` override)
- [ ] CopilotKit UI kit (optional later; custom composer kept)

**Done when:** follow-up questions keep context; UI shows live agent steps.

---

## Phase 8 — Harden, demo, deploy

- [ ] Auth + isolation automated/manual acceptance tests
- [x] Zero-dep first-run product tour (`users.product_tour_completed` + Settings replay)
- [x] Terms acceptance (`TERMS_VERSION`, register checkbox, dashboard Accept/Reject)
- [ ] Synthetic demo dataset + scripted demo path
- [x] Conversation share links (owner Share → `/share/c/:token`; public view in app chrome with `AppSidebar mode="share"` (Reports/Conversations headings, share-scoped lists only) + follow-up ask + upload/attach docs + pin charts to owner reports; badge shows ask + add to report)
- [x] Feature-colocated server tests (`app/<feature>/tests/`; legacy root `tests/` removed)
- [x] Client Vitest unit tests (`npm test`; colocated `src/**/*.test.ts` for shared analysis helpers)
- [x] Root README (setup, env, run, migrate; OCR live path + production API checklist)
- [x] Frontend Dockerfile (Next standalone, Node 24) + per-app `docker-compose.yml`
- [x] Removed shared root `vercel.json` / root env — deploy each app as its own project
- [ ] Deploy separate Vercel projects (client + server Container); set Production/Preview env per project
- [x] Backend Dockerfile + per-app `docker-compose.yml` (uv Python 3.13 image; optional `RUN_MIGRATIONS`; no shared root compose)
- [ ] Optional: keep Docker host as alternate deploy path
- [ ] Production env secrets (JWT, Neon DB + Object Storage, Brevo SMTP, optional server LLM keys, `CREDENTIALS_ENCRYPTION_KEY`)
- [x] Refresh cookie always `SameSite=None; Secure` (SPA/API separate origins locally and on Vercel)
- [x] Documented production API checklist (`APP_ENV=production` + `PASSWORD_RESET_URL_BASE` live client origin) in README + `.env.example` — still confirm values on the live Vercel API project
- [x] Outcome-oriented marketing landing (`/`) with SVG logo + result-focused `HeroDemo` + outcome promises / before→after / job bento
- [x] Privacy Policy + Terms pages (`siteConfig.legal`: InsightFlow / privacy@insightflow.deveshcse.com / India)
- [ ] Cookie consent banner + GA4 (when Measurement ID exists)
- [x] Legal operator details in `siteConfig.legal` (adjust email/jurisdiction if the formal entity differs)

**Done when:** public demo link works end-to-end on synthetic data.

---

## To fixes — scale / growth

Problems that show up as concurrent users grow (single-worker FastAPI + in-process agents). Track here; mark `[x]` when fixed. Details live in `PROJECT-INTERNALS.md` §18 planned column.

### Critical (hits first)

- [ ] **Release DB session during AG-UI SSE** — see approach below; full write-up in `PROJECT-INTERNALS.md` §11 (DB sessions & pool).
- [ ] **Bound RAM per ask** — avoid full CSV → full DataFrame closed over the graph for huge files; PDF ask should not load all chunks+embeddings into `PdfCorpus` (query-only / ANN path); cap concurrent PDF index `create_task`s.
- [ ] **Global / per-user ask concurrency semaphore** — stop unbounded `run_in_executor` agent runs from starving the event loop and default thread pool.

#### Approach: release DB session during AG-UI SSE

**Problem:** `POST /analysis/agui` uses `Depends(get_db)`. FastAPI keeps that session open until the SSE generator finishes, so each multi-minute ask holds 1 of ~10 pool slots (`pool_size=5` + `max_overflow=5`) while LangGraph/LLM runs and rarely touches the app DB → ~8–15 concurrent asks can starve the pool (`database_unavailable`; hung chats while `/health` still looks fine).

**Fix pattern:** same as usage flush (`usage/flush.py`) — short-lived sessions around real queries only.

1. Stop injecting `get_db` into the SSE endpoint (JWT auth only; no DB on the Depends chain).
2. Open a short session for setup: BYOK resolve, load docs, `prepare_new_ask` / `prepare_resume`, commit user message — then **close** before graph/LLM streaming.
3. Detach what mid-run needs onto `AguiRunContext` as plain IDs / fields (`conversation_id`, `document_ids`, filenames). Do not keep ORM instances bound to a closed session.
4. Open a new short session for each later write (persist assistant, stop/cancel, interrupt finalize, suggest/reuse/chat short paths): `async with AsyncSessionLocal() as session:` → load by id → write → commit → exit.
5. Optionally drop `session` from `AguiRunContext`; graph/synth keep using zero app-DB connections (LangGraph checkpointer already has its own pool).

```text
agui_run (no get_db)
  └─ stream_agui_run
       ├─ async with session: resolve keys + prepare + commit   # seconds
       ├─ stream graph / synth / PDF RAG                       # minutes, 0 app pool
       └─ async with session: persist assistant + commit       # seconds
```

**Do not:** only bump `pool_size`; keep one idle session “just in case”; share one `AsyncSession` across thread-pool workers.

**Verify:** N concurrent long asks — pool checked-out count spikes only at prepare/persist; list/auth stay snappy.

### High

- [ ] **App rate limits + plan quotas** — SlowAPI/gateway + share-link ask limits; use usage metering for COGS quotas (shared server LLM keys).
- [ ] **Schedule poller not tied to every API replica** — dedicated worker / leader election; fix claim+commit so multi-replica does not duplicate runs (`data_sources/poller.py`).
- [ ] **Long SSE deploy limits** — confirm Fluid `maxDuration` / plan; keep Postgres checkpointer (no MemorySaver in prod); consider workers vs single uvicorn for non-stream routes.

### Medium (when scaling horizontally)

- [ ] **Shared cache (Redis or equivalent)** — replace process-local `TtlMemoryCache` / `api_read_cache` / `auth_user_cache` so multi-replica invalidation works.
- [ ] **Purge jobs** — LangGraph checkpoint TTL + expired/revoked refresh-token cleanup.
- [ ] **User Postgres connector pools** — raise/tune beyond `pool_size=1`; bound concurrent schema-profile fan-out.

### Product / lower priority

- [ ] Multi-run / multi-tab ask policy (UI serializes per `ChatShell`; server still accepts parallel).

### Load test plan (local only — protect free tiers)

**Goal:** Measure which wall hits first (DB pool, RAM, thread-pool crosstalk) **before** coding scale fixes. Re-run the same scenarios after each fix.

**Hard rule — do not burn free tiers during soak**

| Avoid | Use instead |
|-------|-------------|
| Neon `DATABASE_URL` / pooler (compute + storage) | Local Postgres (Docker) on `localhost:5432` |
| Neon Object Storage | Local MinIO **or** one small CSV uploaded once, then reuse `document_id`s (no re-upload storm) |
| Gemini / Groq / OpenRouter / BYOK live calls | Fake / delayed AG-UI path (see scenarios) — **zero provider tokens** |
| Vercel / Fluid production | `uv run` API on `127.0.0.1:8000` (one uvicorn process, same as prod Dockerfile) |
| LangSmith tracing on | Leave `LANGSMITH_*` unset |
| Brevo SMTP | Irrelevant; do not trigger password-reset loops |

Point a **separate** load-test `.env` (or override) at local Postgres; keep Neon credentials out of the shell that runs soak tests.

**Local stack (minimal)**

1. Docker Postgres (+ optional pgvector image if PDF RAG scenarios are needed later).
2. `alembic upgrade head` against local DB.
3. API: `cd insight-flow-server && uv run dev` (single process).
4. Optional: MinIO with local `AWS_ENDPOINT_URL_S3` / bucket `uploads`.
5. Client not required — drive `POST /api/analysis/agui` with a script (httpx / k6 / Locust).

**Seed once (cheap)**

- Register 1–2 users; login → access JWT.
- Upload **one** small CSV (~1–5k rows); note `document_id`.
- Do **not** re-upload per VU; reuse the same docs for concurrent asks.

**Watch (local)**

- App logs + Task Manager / `docker stats` (RSS, CPU).
- Postgres: `SELECT count(*) FROM pg_stat_activity` (or Neon-equivalent only if you ever slip onto cloud — don’t).
- API symptoms: `database_unavailable` / 503 on list+auth while SSE still open; `/api/health` still 200.
- Optional later: expose SQLAlchemy `pool.checkedout()` on a debug/admin gauge (not required for v1).

---

#### Scenario A — DB pool held by SSE (priority #1)

**Hypothesis:** ~8–15 concurrent long streams exhaust `pool_size=5` + `max_overflow=5`.

**How (no LLM spend):**

- Prefer a **load-test hold** path: after prepare, sleep / drip SSE heartbeats for 60–120s, then persist a stub answer (feature-flag or script-only hook — do **not** call the real LangGraph/LLM).
- If that hook is not ready yet: run real asks only with `N≤3` and a **tiny** question, and stop — do not ramp on live keys.

**Ramp:** `N = 1, 5, 10, 12, 15, 20` concurrent SSE clients; each holds ~90s.

**Parallel probe (same machine):** every 2s hit `GET /api/health` + `GET /api/auth/me` + `GET /api/analysis/conversations` with a valid JWT.

**Pass/fail:** At which `N` do non-stream routes fail or hang while health stays OK? Record that `N` as baseline before the session-release fix.

---

#### Scenario B — Thread-pool / event-loop crosstalk

**Hypothesis:** Concurrent `run_in_executor` agent work slows auth/list even when pool is fine.

**How:** After Scenario A baseline, either use the hold path with CPU busywork in a thread, or a **single** local mocked graph. Keep LLM mocked.

**Ramp:** `N = 5, 10` long runs; measure p95 of `/auth/me` during the window.

---

#### Scenario C — RAM (optional, still local)

**Hypothesis:** Multi-CSV / large frame loads spike RSS.

**How:** Local MinIO + 1–2 larger CSVs (under `MAX_UPLOAD_SIZE_MB`); `N = 2–4` concurrent asks with **mocked** LLM. Watch peak RSS / OOM. Skip if disk/RAM on the laptop is tight.

---

#### Scenario D — Explicitly out of scope for free-tier safety

- Production Vercel soak
- Live provider token burn / COGS soak
- Multi-replica schedule poller (needs ≥2 API processes; do later with local Docker Compose scale)
- Neon connection storms

---

#### After each scale fix

Re-run **Scenario A** with the same ramp and compare failing `N`. Mark the matching checkbox in To fixes when the wall moves.

**Checklist**

- [ ] Local Postgres (+ optional MinIO) wired; Neon/LLM keys **not** used in soak shell
- [ ] Seed user + one small CSV; script can auth + open SSE
- [ ] Scenario A baseline recorded (failing `N`, symptoms)
- [ ] (Optional) Scenario B / C baselines
- [ ] Re-run A after DB session-release fix

---

## Suggested next 3 tasks (in order)

1. **Local load test Scenario A** — baseline DB pool wall (no Neon / no live LLM)
2. **Fix** release DB session during AG-UI SSE (see approach above)
3. **Re-run Scenario A** — confirm failing `N` moves up

---

## Resume prompt (paste into a new chat)

```text
Continue InsightFlow from PROJECT-PROGRESS.md.
Read that file first, respect Current focus, mark steps [x] as we complete them.
Do not assume — ask if a decision is open.
```
