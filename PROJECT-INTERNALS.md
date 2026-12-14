# InsightFlow AI — Project Internals (0 → 1)

Use this document to understand and explain the project end-to-end: what it is, how every piece works alone, and how they work together.

Related docs:

- `project-plan.md` — original product/architecture vision
- `project-auth-plan.md` — auth design details
- `PROJECT-PROGRESS.md` — what’s done vs deferred

---

## Maintenance rule (mandatory)

**Every time a project feature, subsystem, API, data model, agent node, UI flow, or integration is added, changed, removed, or deferred, update this file in the same change** — do not leave internals docs for a later pass.

| If you change… | Update these sections (and any diagrams / tables that mention them) |
|----------------|----------------------------------------------------------------------|
| Product purpose / scope | §1, §18, §19 |
| Architecture / infra / providers | §2, §4, §17, §20 |
| Folder / package layout | §3 |
| Backend layering / boot / deps | §5 |
| Frontend routes / hooks / chat shell | §6, §11, §16 |
| Auth / tokens / cookies / reset | §7, §14, §15, §16 |
| Documents / storage / upload | §8, §14, §15 |
| PDF RAG / pgvector | §8, §14, §15, §18 |
| CSV profile / prep / connectors | §9, §18 |
| LangGraph nodes / state / prompts | §10, §17, §19 |
| AG-UI / streaming events / load-test plan | §11, §16 (+ `PROJECT-PROGRESS.md` To fixes) |
| Conversations / message `meta` / memory / share links | §12, §14, §15, §16 |
| Answer feedback (≠ user reports) | §6, §14, §15, §16, §18 |
| LLM usage / per-ask COGS metering | §3, §10, §14, §18 |
| Charts / suggestions | §13 |
| DB models / migrations | §14 |
| HTTP routes / request shapes | §15 |
| User journeys / E2E flow | §16, §17 |
| Built vs planned status | §18 (+ keep `PROJECT-PROGRESS.md` in sync) |
| How you explain the project | §19 |
| Env vars / run commands | §20 + glossary if new terms appear |

**Rules of thumb:**

1. Edit the **matching section(s)** above — do not only append a changelog at the bottom.
2. Keep Mermaid diagrams, sequence flows, tables, and the interview script **accurate** with the code that shipped.
3. If a piece moves from planned → built (or is removed), update **§18** and the related deep-dive section.
4. Prefer precise names (routes, files, hooks, nodes) so this stays interview-ready.
5. Agents and humans both follow this rule on every feature PR / coding session that touches behavior.

Also enforced for Cursor agents via `.cursor/rules/update-project-internals.mdc`.

---

## Table of contents

0. [Maintenance rule (mandatory)](#maintenance-rule-mandatory)
1. [What is InsightFlow?](#1-what-is-insightflow)
2. [Big picture architecture](#2-big-picture-architecture)
3. [Monorepo layout](#3-monorepo-layout)
4. [Tech stack](#4-tech-stack)
5. [How the backend is layered](#5-how-the-backend-is-layered)
6. [How the frontend is layered](#6-how-the-frontend-is-layered)
7. [Authentication (custom JWT)](#7-authentication-custom-jwt)
8. [Documents & storage](#8-documents--storage)
9. [CSV profiling & prep](#9-csv-profiling--prep)
10. [LangGraph agent pipeline](#10-langgraph-agent-pipeline)
11. [AG-UI streaming](#11-ag-ui-streaming)
12. [Conversations & memory](#12-conversations--memory)
13. [Charts & suggestions](#13-charts--suggestions)
14. [Database models](#14-database-models)
15. [API map](#15-api-map)
16. [End-to-end user journeys](#16-end-to-end-user-journeys)
17. [How pieces work together](#17-how-pieces-work-together)
18. [What is built vs planned](#18-what-is-built-vs-planned)
19. [Interview / explanation script (0 → 1)](#19-interview--explanation-script-0--1)
20. [Local run cheatsheet](#20-local-run-cheatsheet)

---

## 1. What is InsightFlow?

**InsightFlow AI** is an agentic data analyst. A user uploads a CSV (tabular Q&A) or a native PDF (RAG Q&A), asks a natural-language question, and — for CSVs — a multi-agent LangGraph workflow:

1. Discovers the dataset shape  
2. Plans analysis steps  
3. Writes and runs sandboxed pandas code  
4. Synthesizes a prose answer + chart specs  
5. Streams all of that live to the UI via AG-UI (SSE)

It is **not** a thin “chat with your file” wrapper. The demo goal is to show **planning, tool execution, multi-agent coordination, and real-time agent visibility**.

```mermaid
flowchart LR
  User -->|"Upload CSV + ask"| App
  App --> Agents
  Agents -->|"pandas sandbox"| CSV
  Agents -->|"answer + charts"| App
  App -->|"live steps + stream"| User
```

**Current live paths:** CSV Q&A (tool-loop LangGraph + pandas), PDF Q&A RAG (Markdown → optional Gemini OCR for scans → pgvector), and **Postgres data sources** with **UTC scheduled reports** (each run creates a new in-app `Report`). Excel upload shell and MySQL connectors remain deferred. Email digests are deferred.

---

## 2. Big picture architecture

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
|--------|------|
| **Next.js client** | Auth UI, dashboard chat, document picker, live agent timeline, Recharts |
| **FastAPI server** | Auth, documents, analysis APIs, LangGraph, AG-UI SSE under `/api` (local `uv run`, Docker, Vercel Service, or separate Vercel Container via `Dockerfile.vercel`) |
| **Neon Postgres** | Users, tokens, documents metadata, conversations (app DB) |
| **Neon Object Storage** | Private file blobs via S3 API (`{user_id}/{document_id}/{sanitized_filename}`) |
| **LLM providers** | Planner / explorer / synthesizer / suggestions |
| **LangSmith** | Optional latency waterfall for LangGraph nodes + LLM calls (`LANGSMITH_*`) |
| **Brevo (SMTP)** | Password-reset emails (`smtplib` → `smtp-relay.brevo.com`) |

**Important design choice:** Neon is used for **Postgres + Object Storage only**. Auth is **custom FastAPI** (JWT access + DB-backed refresh). Neon Auth is not used.

**Postgres connections:** the FastAPI SQLAlchemy pool uses **`DATABASE_URL_POOLED`** (Neon `*-pooler.*`) with asyncpg `statement_cache_size=0`. **Alembic** and the **LangGraph `PostgresSaver` checkpointer** use **`DATABASE_URL`** (direct / non-pooler). If only a pooled URL is set, helpers strip `-pooler` for the direct path. Helpers live in `app/core/db_url.py`. After deploy, run **`alembic upgrade head`** against the same Neon DB the API uses.

**API error responses (RFC 9457–style):** every error returns `Content-Type: application/problem+json` with a stable JSON body: `type` (`urn:insightflow:problem:{code}` or `about:blank`), `title`, `status`, human `detail`, machine `code`, and optional `errors[]` for validation. Handlers in `core/errors.py` wrap `HTTPException`, `RequestValidationError`, SQLAlchemy/DB connectivity, and unhandled exceptions. Connectivity → `503` + `code=database_unavailable`; schema/SQL bugs and unexpected failures → `500` + `code=internal_error` with a generic `detail` (no stack traces). Client toasts use `lib/api-error-message.ts` (prefers `detail`, then validation `errors`, then `title`).

---

## 3. Monorepo layout

```
insight-flow/
├── project-plan.md
├── project-auth-plan.md
├── PROJECT-PROGRESS.md
├── PROJECT-INTERNALS.md         # this file
├── insight-flow-client/         # Next.js 16 App Router
│   ├── .env / .env.local        # NEXT_PUBLIC_* only (Compose build args / Next dev)
│   ├── .env.example
│   ├── docker-compose.yml       # web only (does not start API)
│   ├── Dockerfile               # standalone Next.js image (Node 24)
│   └── .dockerignore
└── insight-flow-server/         # FastAPI + LangGraph (uv, Python ≥3.13)
    ├── .env                     # server secrets (Settings loads this file only)
    ├── .env.example
    ├── docker-compose.yml       # api only
    ├── Dockerfile               # conventional Docker / Compose (multi-stage, port 8000)
    ├── Dockerfile.vercel        # Vercel Container Runtime (same image; listens on $PORT)
    ├── docker-entrypoint.sh     # optional RUN_MIGRATIONS=true → alembic upgrade
    ├── scripts/                 # ops helpers (e.g. seed_test_postgres.sql for demo PG)
    └── .dockerignore
```

### Server packages (`insight-flow-server/app/`)

Feature packages co-locate `router` / `service` / `repository` / `schemas` / `models` (and feature-owned helpers). Shared infra stays outside features.

| Package | Responsibility |
|---------|----------------|
| `health/` | Liveness + DB ping (`/api/health`) |
| `tenants/` | Reserved stub for future multi-tenancy (no runtime wiring yet) |
| `auth/` | Register/login/refresh/logout/password reset + preferences (tour/terms) + user/token models (`is_admin`) |
| `admin/` | Staff-only ops (`/api/admin/*`); DB-checked `get_current_admin`; users list + usage/COGS + feedback inbox |
| `documents/` | Upload/list/profile/columns/reindex + storage + CSV profilers + `pdf_rag/` |
| `analysis/` | Chat/ask REST + AG-UI SSE (`agui/`) + conversations/memory + **share** (`share_*`, public token view/ask) + `analysis/tests/` |
| `reports/` | User-owned reports and chart items (pin charts — not answer quality feedback) |
| `feedback/` | Per-answer user feedback (`response_feedback`); owned-chat submit + admin list |
| `usage/` | Non-blocking per-ask LLM COGS (`llm_usage_runs` + `llm_usage_events`); factory meters + AG-UI flush + admin aggregations |
| `settings/` | BYOK LLM credentials (`/api/settings/llm-credentials`) |
| `agents/` | LangGraph tool-loop graph, nodes, HITL helpers, state, prompts, charts, suggestions |
| `data_sources/` | Postgres connectors CRUD, schema browse + table profile cache, schedules, UTC poller, SQL Q&A for scheduled reports (`sql_charts` + `decide_chart_type` + color tokens; Decimal/interval numeric; durations → hours) |
| `connectors/` | CSV prep (`csv_prep` + `empty_fill` + structure STEP 0), optional legacy **llm_file_profile** / **quality/**, pandas sandbox, Postgres connector + **table profiler** (`postgres_table_profiler`), (unused live) DuckDB SQL connector |
| `llm/` | Chat model factory + BYOK runtime (Google / OpenAI / Anthropic / Groq / OpenRouter / Mistral / Azure); meters via `usage/` wrappers |
| `core/` | Settings, JWT/password, cookies, deps, Neon S3 object-storage client, **file logging** (`logging_setup` → `logs/insight-flow.log`), **API read cache** (`ttl_memory_cache` + `api_read_cache` + `auth_user_cache`), **API errors** (`problem_details.py` + `errors.py` + `db_connectivity.py`: RFC 9457–style envelope) |
| `db/` | Async engine + session |
| `models/` | Thin re-export registry for Alembic / SQLAlchemy metadata imports |
| Feature tests | Colocated under `app/<feature>/tests/` (pytest `testpaths = ["app"]`). Examples: `analysis/tests/`, `documents/tests/`, `agents/tests/`, `connectors/tests/quality/`, `core/tests/`, `usage/tests/` |

### Client features (`insight-flow-client/src/`)

| Area | Path | Responsibility |
|------|------|----------------|
| Auth | `features/auth/` | Login/register/forgot/reset (**react-hook-form + Zod** via `schemas.ts`), Zustand store, bootstrap |
| Admin | `features/admin/` | Isolated `/admin` shell: sidebar, users table, **Usage & COGS** (`/admin/usage`), feedback inbox + detail (`/admin/feedback`, `/admin/feedback/:id`), `RequireAdmin` gate |
| Documents | `features/documents/` | Upload/list/profile/delete + picker UI (CSV ready + PDF rag_status) |
| Analysis | `features/analysis/` | Chat shell, AG-UI hook (`hooks/use-agui-run` + `hooks/agui/*`), charts, suggestions, conversations, **share link** (`ConversationShareMenu` + public `SharedChatShell` / `SharedChatLinkExpired` at `/share/c/:token` inside app chrome); share URL helper `lib/absolute-share-url`; owned-chat **Feedback** on assistant answers |
| Feedback | `features/feedback/` | Answer feedback button + dialog (RHF + Zod `schemas.ts`; reason chips + Other free text + optional comment); `POST /feedback/responses` |
| Client unit tests | colocated `*.test.ts(x)` under `src/` | Vitest + jsdom + Testing Library; `npm test` / `npm run test:watch`; prefer pure helpers / query keys / parsers (not e2e) |
| Settings | `features/settings/` | BYOK at `/app/settings`: chat-style header; LLM key forms use **RHF + Zod** (`schemas.ts` / `useLlmProviderKeyForm`); server defaults listed read-only; **Replay walkthrough** (`ReplayTourCard`) |
| Product tour | `features/product-tour/` | Zero-dependency first-run spotlight tour (`ProductTourHost` in dashboard layout); steps + `data-tour` anchors; Zustand active state; Skip/Done optimistically sets `product_tour_completed` on auth store + session query before `PATCH /auth/preferences` (prevents auto-start reopen) |
| Reports | `features/reports/` | User reports CRUD hooks, Add to Report menu (always available; duplicate message/chart → Already added toast; stores source document name/id), report detail UI (`ReportShell` page/slide via `useReportUiStore`; slide collapses sidebar); sidebar `NavReportItem` ⋯ menu (Export → `ExportReportDialog` PDF via `ExportChartFrame` + `html2canvas-pro` + `exportReportPdf`; Delete → `DeleteReportDialog` name confirm via RHF + Zod); create-report title form also RHF + Zod (`schemas.ts`) |
| Data sources | `features/data-sources/` | Postgres connect + schedule UI at `/app/data-sources` (full-width; `min-w-0` / `overflow-x-hidden` page shells; mobile stacked cards + `md+` shadcn `DataSourcesTable` + skeleton rows; detail scrolls via `h-full min-h-0 overflow-y-auto`; `useDashboardHeader` crumbs; **Connect** via `DashboardHeaderActions` portal + empty-state CTA); shared **loading / empty / query-error**; destructive deletes via AlertDialog; last-test `Badge`; detail **Connection / Schema & profile / Schedules** tabs synced to `?tab=` (`useDataSourceDetailTab`; Suspense on detail page for `useSearchParams`) — **Load schema** runs read-only table profiling (row counts, null %, distinct, min/max, samples) via `GET .../schema` + `postgres_table_profiler`, cached on `schema_cache`, shown in `SchemaTableCard`; suggest-questions prefers cached profiles; **Connect** dialog (RHF+Zod; SSL mode `Select` over libpq enum; successful create seeds detail cache + navigates to `/app/data-sources/:id`); **New / Edit schedule** dialogs (RHF+Zod, shadcn Select, per-question inputs; Suggest **appends** questions; Edit uses `PATCH /data-sources/schedules/{id}`; probe `POST /test-connection`); schedule cards show next-run / run `started_at` via `formatScheduleInstantUtc` (explicit UTC); run history lazy via **Show runs** (`useScheduleRuns(..., enabled)`); per-row Edit / run-now / Delete; run history → reports |
| Marketing | `features/marketing/` | Outcome-oriented landing (`MarketingHeader` / `HeroDemo` / `OutcomePromises` / `BeforeAfterStrip` / `ProductOutcomes` + `ProductOutcomeTiles` / `MarketingFooter`), shared `LegalDoc` for Privacy + Terms; header CTAs include `ThemeToggle` |
| App routes | `app/(auth)`, `app/(dashboard)`, `app/(admin)`, `app/(marketing)`, `app/(share)` | Marketing: `/`, `/privacy`, `/terms`; auth: `/login`, `/register`, …; app: `/app`, `/app/c/:id`, `/app/settings`, `/app/reports/:id`, `/app/data-sources`, `/app/data-sources/:id`; admin: `/admin`, `/admin/usage`, `/admin/feedback`, `/admin/feedback/:id`; **share**: `/share/c/:token` (same app chrome, no login redirect) |
| Dashboard shell | `(dashboard)/layout` + `DashboardHeader` | SSR `AppSidebar` + SSR `DashboardHeader` shell (`DashboardHeaderTitle` client leaf; optional clickable `crumbs` from `useDashboardHeader` for parent navigation, e.g. Data sources → source name); `SidebarInset` + content wrappers use `min-w-0` so wide tables/strings do not force page horizontal scroll on mobile; renderless `CloseMobileSidebarOnNavigate` closes the mobile Sheet on route change and on `a[href]` taps while open; renderless `RestoreSession` leaf restores session without blocking layout/pages; `TermsAcceptanceGate` when `needs_terms_acceptance`; client `ProductTourHost` auto-starts the first-run tour; pages call `useDashboardHeader`; optional trailing actions via `DashboardHeaderActions` portal |
| Share shell | `(share)/layout` | Same inset chrome as dashboard (`AppSidebar mode="share"` + `DashboardHeader` + `CloseMobileSidebarOnNavigate`); share mode keeps **Reports** / **Conversations** headings, lists owner reports via share token + the current shared chat only (no private lists, no New report / New chat); `BootstrapSession` soft-restores cookie for footer user/guest CTAs (no redirect); `SharedChatShell` uses `useDashboardHeader` + fixed `SharedChatAccessBadge` (“Ask and Add to report allowed”) |
| Admin shell | `(admin)/layout` + `AdminSidebar` | Isolated from dashboard: `RequireAdmin` + shadcn `Sidebar` + `CloseMobileSidebarOnNavigate` + users + feedback tables; non-admins redirected to `/app` |
| Shared UI | `components/` | `SiteLogo`, `ThemeToggle` (next-themes light/dark icon; used on marketing header), SSR `DashboardHeader` + CSR `DashboardHeaderTitle` (path fallbacks include `/app/data-sources`), SSR `AppSidebar` shell (`mode="app"|"share"`) + CSR `CloseMobileSidebarOnNavigate` / `NavDataSources` (pathname `isActive` for list + detail) / `NavReports` / `NavConversations` / `NavSharedReportItems` / shared `SidebarNavLoading` (spinner + label for report+chat lists) / `User`→`NavUser` (or `SidebarGuestFooter` when logged out), prompt composer, shadcn primitives (`table`, `sidebar`, …) |

Pattern on both sides: **Route → Service/Hook → Repository/API → Model/DTO**.

---

## 4. Tech stack

### Backend

| Tech | Why |
|------|-----|
| FastAPI + Uvicorn | Async API, OpenAPI docs |
| SQLAlchemy 2 async + asyncpg | App DB access |
| Alembic + psycopg | Migrations (sync) |
| Docker (uv Python 3.13 multi-stage) | Backend container (`Dockerfile` for Compose; `Dockerfile.vercel` for Vercel Container Runtime + `$PORT`) |
| PyJWT + Argon2 | Access JWT + password hashing |
| pandas | Profiling + analysis |
| LangGraph + langchain-* | Multi-agent orchestration |
| ag-ui-protocol | SSE event encoding for the agent UI |
| DuckDB + sqlglot | Ready alternate SQL path (not on live CSV Q&A graph) |

### Frontend

| Tech | Why |
|------|-----|
| Next.js 16 + React 19 | App Router UI (`output: "standalone"` for Docker) |
| Docker (Node 24 Alpine) | Frontend container (`insight-flow-client/Dockerfile` + per-app `docker-compose.yml`) |
| TanStack Query | Server-state cache |
| Axios (`withCredentials`) | REST + cookie refresh |
| Zustand | In-memory access token |
| `@ag-ui/client` | Live agent streaming |
| Recharts | Chart rendering from JSON specs |
| shadcn / Radix / Tailwind 4 | UI system |
| next-themes | Class-based light/dark (`ThemeProvider` + `d` hotkey; marketing `ThemeToggle` icon) |
| Vitest + Testing Library + jsdom | Frontend unit tests (`vitest.config.ts`, colocated `src/**/*.test.ts(x)`) |

---

## 5. How the backend is layered

Backend layout is **feature-based**: each domain package owns its router + service + repository + schemas + models. Cross-cutting code stays in `core/`, `db/`, `llm/`, `agents/`, `connectors/`.

```mermaid
flowchart LR
  HTTP[HTTP request] --> FeatureRouter["feature/router.py"]
  FeatureRouter --> Deps["Depends(get_current_user, get_db)"]
  Deps --> FeatureService["feature/service.py"]
  FeatureService --> ReadCache["api_read_cache (TTL)"]
  FeatureService --> FeatureRepo["feature/repository.py"]
  FeatureService --> Shared["Agents / LLM / Connectors"]
  FeatureRepo --> DB[(Postgres)]
  FeatureRepo --> ReadCache
```

**API read cache (DB-backed GETs):** in-process TTL store (`core/ttl_memory_cache.py` + `core/api_read_cache.py`) keyed by `user_id` + resource namespace. Caches list/detail for documents, conversations, reports, and LLM credential/provider lookups. Writes invalidate via service helpers or conversation repository mutations (`create_conversation` / `attach_document` / `add_message` / `set_last_active_document`). Not used for SSE, signed download URLs, or `/health`. Toggle/TTL: `API_READ_CACHE_*`.

**JWT identity (no DB on protected routes):** access tokens carry `sub` (user id), `email`, optional `name`, `is_admin`, `type=access`, `iat`, `exp`. `get_current_user` verifies the signature and builds a detached `User` from claims — **no Postgres**. `is_active` is enforced at login/refresh (inactive users never get tokens); a stolen/disabled access token remains valid until `exp` (~15m). **Admin routes** re-load the user from Postgres via `get_current_admin` so demotion applies immediately. `GET /auth/me` still loads the profile from DB (warmed via `auth_user_cache`, TTL `AUTH_USER_CACHE_TTL_SECONDS`), invalidated on password reset / preference writes. `UserPublic` includes `is_admin`, `product_tour_completed`, and terms fields (`needs_terms_acceptance` vs Settings `TERMS_VERSION`) for client gating.

**Example — ask a question (REST):**

1. `POST /analysis/ask` in `analysis/router.py`
2. Auth via `get_current_user`
3. `analysis/service` creates/loads conversation, downloads CSV
4. `run_csv_qa` in `agents/graph.py` runs the full graph
5. Assistant message persisted with rich `meta`
6. `AskResponse` returned

**Example — ask via UI (streaming):**

Same ownership/conversation logic, but `analysis/agui` streams AG-UI events and runs the synthesizer outside the graph so tokens can stream.

Boot (`main.py`):

- Load settings  
- Create FastAPI app  
- CORS (credentials allowed)  
- Register global exception handlers (`register_exception_handlers`) so all failures share the problem-details envelope  
- Mount feature routers under `/api`: health, auth, admin, documents, analysis, reports, feedback, settings  
- No global auth middleware — each protected route uses `Depends`
- Admin routes use `get_current_admin` (DB re-check of `users.is_admin`)
- `tenants/` exists as a reserved stub (not mounted)

---

## 6. How the frontend is layered

```mermaid
flowchart TB
  Page["app/(dashboard)/app/..."] --> ChatShell
  Page --> ReportPage["/app/reports/:id"]
  ReportPage --> ReportShell
  ChatShell --> Composer[PromptComposer]
  ChatShell --> Thread[ChatThread / ChatEmptyState]
  ChatShell --> useChatAsk
  ChatShell --> useChatAttachments
  ChatShell --> useMergeChatMessages
  useChatAsk --> useAguiRun
  useChatAttachments --> useConversation
  useChatAttachments --> useDocuments
  Thread --> Trace[AgentTrace]
  Thread --> Messages[User/AssistantMessage]
  Messages --> AssistantMarkdown["AssistantMarkdown (react-markdown + GFM)"]
  Messages --> AddToReport[AddToReportMenu]
  Messages --> FeedbackBtn[AnswerFeedbackButton]
  AddToReport --> ReportsAPI["REST /reports"]
  FeedbackBtn --> FeedbackAPI["REST /feedback/responses"]
  ReportShell --> ReportsAPI
  useAguiRun --> EnsureToken["ensureAccessToken()"]
  EnsureToken --> SharedRefresh["refreshAccessToken single-flight"]
  useAguiRun --> HttpAgent["HttpAgent → /analysis/agui"]
  useConversation --> apiClient["Axios → REST"]
  useDocuments --> apiClient
  apiClient --> AuthInterceptor["401 → shared refresh"]
  AuthInterceptor --> SharedRefresh
```

| Concern | Mechanism |
|---------|-----------|
| Access token | Zustand only (memory) — never localStorage |
| Refresh token | HTTP-only cookie from API |
| Session restore | `AuthBootstrap` + renderless dashboard `RestoreSession` (redirect on failure) or share `BootstrapSession` (no redirect) → shared `refreshAccessToken`; `useAuthenticatedQuery` waits only while bootstrap is pending, then fires with token or stays idle for guests |
| Token renewal | Shared single-flight refresh (`features/auth/lib/refresh-access-token.ts`); axios 401 + AG-UI preflight + bootstrap all use it |
| Shell SSR | `AppSidebar` and `DashboardHeader` are Server Components; only dynamic leaves (`DashboardHeaderTitle`, `NavReports`, `NavConversations`, `User`, `RestoreSession`, `ProductTourHost`, `CloseMobileSidebarOnNavigate`) are Client Components; mobile sidebar Sheet closes on navigate / link tap so actions don’t look stuck behind the drawer |
| Route protection | Client-side gate (not edge middleware). `proxy.ts` is currently a passthrough |
| Chat path | **AG-UI streaming** via `useChatAsk` → `useAguiRun` (REST `ask` exists but UI doesn’t use it) |
| Chat shell split | `useChatAttachments`, `useMergeChatMessages`, `ChatThread` / `ChatThreadSkeleton` / `ChatEmptyState` keep `chat-shell.tsx` thin |
| AG-UI client split | `useAguiRun` orchestrates state; `hooks/agui/` owns ask/resume, SSE subscriber pieces, cache seed (≤200 lines each) |
| Product tour | Zero-dep spotlight (`features/product-tour/`): attach step force-opens document picker (`attach-uploader`); prepare step shows `TourPreparePreviewSheet`; also composer / Add to Report / Reports anchors; target box via `useSyncExternalStore` (`useTourTargetRect`); Skip/Done syncs `product_tour_completed` locally (Zustand + session query) then `PATCH /auth/preferences`; Settings **Start tour** replays |
| Terms acceptance | `users.terms_accepted_version` / `terms_accepted_at` vs Settings `TERMS_VERSION`; register requires `accept_terms`; dashboard `TermsAcceptanceGate` accept/reject; reject clears acceptance + revokes refresh tokens |
| Unit tests | Vitest only (no Playwright/Cypress yet). Colocate next to pure modules (`query-keys`, `chart-spec`, `conversation-documents`, `absolute-share-url`, `tour-card-position`). Scope: regression on shared logic — not full UI/e2e |
| Reports | Sidebar `NavReports` (collapsible; **+** creates and opens `/app/reports/:id`; permanent ⋯ → Export dialog (format Select, PDF default + download) or Delete with name confirm); no separate list page; chat **Add to Report** creates only when none exist, otherwise picks from the list (duplicate message+chart → toast Already added) |
| Answer feedback | Owned `ChatShell` only (`enableFeedback`); `MessageFooter` **Feedback** → reason chips (+ Other free text) + optional comment → `POST /api/feedback/responses`; admin list at `/admin/feedback` (no truncated answer column) → detail `/admin/feedback/:id` with full Q/A/comment, charts + verification/`explorer_code` from flagged message `meta`, full conversation read (`GET /api/admin/conversations/{id}`), status menu (`new`/`reviewed`/`ignored`). Distinct from **Add to Report**. AG-UI stream `message_id` is persisted as `conversation_messages.id` so live + history ids match. |
| Marketing | `app/(marketing)` layout wraps header/footer; home is outcome-oriented: hero (clear answers / pin charts copy, CTAs, Tailwind-only animated `HeroDemo` as question→answer→pinned report with real `ChartBody`) + `OutcomePromises` (trust / keep / share) + `BeforeAfterStrip` + job-focused `ProductOutcomes` bento (`ProductOutcomeTiles`: ask data, PDF citations, charts & reports, prep once, optional BYOK); auth-aware CTAs via `useIsLoggedIn` (`MarketingHeaderActions` / `MarketingHeroCtas` / `MarketingFooterLinks`) show **Continue → `/app`** when logged in (hide Log in / Get started / Sign up); `MarketingHeaderActions` always shows `ThemeToggle` (Sun/Moon) beside auth CTAs; `/privacy` + `/terms` use `config/site.ts` `legal.*` (`operatorName` InsightFlow, `contactEmail` privacy@insightflow.deveshcse.com, `jurisdiction` India). No cookie consent banner yet (no GA). `SiteLogo` also used on auth pages and dashboard sidebar |

---

## 7. Authentication (custom JWT)

### Token model

| Token | Form | Where stored | Lifetime (defaults) |
|-------|------|--------------|---------------------|
| Access | JWT (`sub`, `email`, optional `name`, `type=access`) — trusted for identity without DB | Client memory (Zustand) | ~15 minutes |
| Refresh | Opaque random string | HTTP-only cookie; **hash** in DB | ~14 days |
| Password reset | Opaque token | Email link; **hash** in DB | ~1 hour |

```mermaid
sequenceDiagram
  participant U as User
  participant C as Next.js
  participant A as FastAPI
  participant DB as Postgres

  U->>C: email + password
  C->>A: POST /auth/login
  A->>DB: verify Argon2 hash
  A->>DB: store refresh token hash
  A-->>C: access_token + Set-Cookie(refresh)
  C->>C: Zustand.setAuth(access, user)

  Note over C,A: Later API calls
  C->>A: Authorization: Bearer access
  A->>A: verify JWT + load user

  Note over C,A: Access expired / near expiry
  C->>A: POST /auth/refresh (cookie) — client single-flight
  A->>DB: rotate refresh (revoke old, issue new)
  A-->>C: new access_token + new cookie
```

### Key building blocks

| Piece | File / symbol | Job |
|-------|---------------|-----|
| Password hash | `core/security.py` | Argon2 hash/verify |
| JWT | `core/security.py` | Create/verify access tokens |
| Opaque tokens | `core/token_utils.py` | Generate + SHA-256 hash for refresh/reset |
| Cookies | `core/cookies.py` | Set/clear httponly refresh cookie (`SameSite=None; Secure` — SPA/API always separate origins) |
| Deps | `core/dependencies.py` | `get_current_user` from Bearer JWT claims only (no DB) |
| Access JWT | `core/security.py` | `sub` + `email` + optional `name`; `user_from_access_payload` |
| `/auth/me` | `auth_service.get_me` | DB profile + prefs + `auth_user_cache` (`UserPublic` includes tour/terms fields) |
| `/auth/preferences` | `auth/preferences.py` + `UserPreferencesUpdate` | `PATCH` tour/terms; empty body rejected by schema `model_validator` (422); service applies side effects + **`await session.refresh(user)` after commit** (avoids async `MissingGreenlet` on `updated_at`) |
| `TERMS_VERSION` | Settings | Bump to force re-accept (`needs_terms_acceptance`) |
| Service | `auth/service.py` + `registration.py` + `password_reset.py` | login/refresh/logout; register (+ terms); forgot/reset |
| Routes | `auth/router.py` | `/auth/*` |
| Client refresh | `features/auth/lib/refresh-access-token.ts` | `refreshAccessToken` / `ensureAccessToken` (JWT exp skew ~60s) |

### Password reset

1. `POST /auth/forgot-password` → invalidate old reset tokens → create new → Brevo SMTP email with `{PASSWORD_RESET_URL_BASE}?token=...`  
2. User opens `/reset-password?token=`  
3. `POST /auth/reset-password` → update password, mark token used, **revoke all refresh tokens**

### Frontend auth UX

- Forms call `useLogin` / `useRegister` → store token → redirect `/app`
- Auth / documents / settings toasts use shared `apiErrorMessage` (`lib/api-error-message.ts`): problem-details `detail` (string), else validation `errors[].msg`, else `title`; network/CORS (no response) surfaces a reachability/CORS hint instead of a hardcoded credentials message
- `RedirectIfAuthenticated` wraps `/login` and `/register` forms: waits for bootstrap, then `replace`s to `/app` (or `?next=`) when a session exists — register/login UI is not shown while logged in
- Marketing surfaces use `useIsLoggedIn` so a signed-in visitor sees **Continue** instead of Log in / register CTAs, with a visible spinner button while session bootstrap is pending
- Shared `refreshAccessToken`: axios 401 retry, bootstrap, and `useAguiRun` preflight (HttpAgent does not use axios)
- `ensureAccessToken` refreshes when the JWT is missing or within ~60s of `exp` so long AG-UI runs start with a live Bearer token
- Failed refresh clears auth only if no still-valid access token remains (avoids race wiping a successful sibling refresh)
- Logout clears cookie server-side + clears Zustand + redirects `/login`

---

## 8. Documents & storage

```mermaid
flowchart LR
  Upload["POST /documents multipart"] --> Validate[ext + size]
  Validate --> Storage["Neon Object Storage path"]
  Storage --> Row["documents row + profile JSONB"]
  Row --> PdfIdx["PDF: async Markdown→chunk→embed→pgvector"]
  Row --> CsvPrep["CSV: prepare-columns later"]
```

**Storage path:** `{user_id}/{document_id}/{sanitized_filename}` in a private Neon bucket (S3 via boto3). `storage_service.sanitize_storage_filename` ASCII-normalizes the object key (strips non-ASCII like em dashes, collapses spaces/punctuation) for predictable keys/URLs. The original upload name is still stored on `documents.filename` for UI/download.

| Operation | Behavior |
|-----------|----------|
| Upload | Validate → storage → DB row (rollback storage if DB fails). PDF starts with `profile.rag_status=indexing` and schedules background index |
| List / get | Owner-scoped only |
| Download | Short-lived signed URL (~60s) |
| CSV prepare | `POST /documents/{id}/prepare-columns` + `PUT /columns` |
| PDF reindex | `POST /documents/{id}/reindex` (sync re-run of Markdown→pgvector) |
| Delete | DB delete (cascades `document_chunks`) + storage remove |

### PDF RAG (native text + scanned pages)

1. **Load:** `PyMuPDF4LLMParser` on in-memory PDF bytes (`mode=page`) → Markdown pages (`app/documents/pdf_rag/load_markdown.py`). No temp file (avoids Windows WinError 32 file locks). PyMuPDF inspects pages under `MIN_PAGE_CHARS` (40) for embedded images or large drawings to classify each page as `ok`, `empty`, or `needs_ocr`.
1b. **OCR (scanned / image-only pages):** For `needs_ocr` pages, render PNG via PyMuPDF (`page_images.py`) and extract Markdown with Gemini multimodal (`ocr.py`, `PDF_OCR_ENABLED` / `PDF_OCR_MODEL` / `PDF_OCR_MAX_PAGES`). Requires server `GOOGLE_API_KEY` (no extra OCR vendor or Tesseract). Successful text flips the page to `ok`; then chunk/embed as usual. If OCR is disabled, uncapped key missing, or all OCR fails on a scan-only PDF, `rag_status` stays `needs_ocr` with a clear warning.
2. **Chunk:** LangChain `MarkdownHeaderTextSplitter` (carrying heading hierarchy across pages) → table-aware splitting (`table_chunks.py`, whole-row splits repeating header + separator, `chunk_type="table"`) and `RecursiveCharacterTextSplitter.from_language(Language.MARKDOWN)` (`CHUNK_SIZE=1200`, `CHUNK_OVERLAP=200`, `chunk_type="text"`).
3. **Embed:** Gemini `EMBEDDING_MODEL` at `EMBEDDING_DIMENSIONS` (default **768**) via `get_embeddings`, optionally prepending `Section: <heading_path>` to embedded text only (`INCLUDE_HEADING_IN_EMBEDDING`).
4. **Store:** `document_chunks` (with `chunk_type` column) + pgvector HNSW cosine index (no in-memory vector store).
5. **Ask (AG-UI, tool-assisted):** `pdf_rag_path` loads recent chat history (`query_rewrite.py`), rewrites follow-up queries into standalone retrieval queries when history exists (logging original/rewritten at `DEBUG`, falling back to original on failure), loads all owned chunks + embeddings (`chunk_repo.load_chunks_with_embeddings`) into an in-memory `PdfCorpus` (`corpus.py`, cosine search), seeds top-k excerpts, then runs a bounded LLM tool loop (`tool_loop.py`, `PDF_RAG_MAX_TOOL_ROUNDS`, default 4) with the server's current ISO date + timezone injected into the system prompt and prior turns passed to answer generation. LangChain `@tool` functions (`tools.py`): `search_document_chunks`, `get_page_text`, `get_section_text`, `list_table_chunks`, `read_table`, `compute_over_tables` (pandas sandbox over parsed tables, `table_parse.py`), and `calculate_date_ranges` (general-purpose stdlib duration math in `date_ranges.py` with overlap merging, `"Present"` counted to today, per-category totals, and optional category exclusion). Citations = chunks the model actually saw. Falls back to the single-shot answer (`answer.py`) if tool calling fails before any text. **REST `ask_rest` still single-shot** (also uses follow-up query rewriting, current-date prompt, and chat history). CSV+PDF mix rejected in v1.
6. **Status:** `profile.rag_status` = `indexing` \| `ready` \| `failed` \| `needs_ocr` (`needs_ocr` = OCR unavailable or failed on a scan, not “feature missing”); profile also tracks `ocr_pages_succeeded` / `ocr_pages_failed`; picker polls while indexing.

**Frontend:** Paperclip picker attaches ready CSV **or** ready PDF (not mixed). CSV still uses column-review sheet; PDFs show index status. Composer placeholder covers both. Live streaming in `ChatLivePane`; `PromptComposer` unchanged structurally. Assistant replies render via `AssistantMarkdown` (`react-markdown` + `remark-gfm`) so bold/lists/citations are not shown as raw `**` asterisks. While a reply streams (`animateWords`), `rehypeWordFade` (`features/analysis/lib/rehype-word-fade.ts`) wraps prose words in spans and `.assistant-word-fade` (globals.css) fades each new word in with a blur-to-sharp reveal; code blocks are left verbatim and settled replies are not wrapped. Reduced motion disables the fade.

**Column review sheet:** CSV only. On open for an unconfigured CSV, `prepare-columns` runs STEP 0 + column drafts then **auto-saves** defaults (`PUT /columns`, including `profile.file_profile`).

Ownership is enforced on every document and analysis route: User B cannot read User A’s docs/conversations by ID (isolation tests still listed as a progress checklist item).

---

## 9. CSV profiling & prep

**Core rule:** The LLM never receives the full CSV. It sees profile JSON, optional `user_context`, column metadata, and small samples; agents emit pandas/numpy against in-memory frames. Quality uses detectors + samples + human prep choices — not a spreadsheet browser.

Column-review **structure STEP 0** is cached on the document; ask-time reuses it. There is **no full-file Data tab** and **no per-row user keep/ignore UI**.

### A) Upload-time / column-review profile (`prepare-columns`)

`POST /documents/{id}/prepare-columns` (Prepare data sheet) runs **both**:

1. **STEP 0** `structure_profile.profile_file_structure` — detectors on the full frame (exact duplicates, duplicate blocks, type-violating rows; no LLM required) + optional LLM on ≤48 sample rows (over `FILE_PROFILE_MAX_PROMPT_CHARS` drops rows only, then skips LLM; may include prior `user_context`) → **rules** → `usable`/`ignored` ranges, cached as `documents.profile.file_profile`
2. **Column drafts** `column_profiler.profile_csv_for_columns` (sample rows + LLM descriptions + optional `user_context`; auto-ignores Unnamed / entirely empty / **mostly empty ≥70% blank/N/A/-** columns)

Auto-save via `PUT /columns` persists `file_profile`, `user_context`, and per-column empty-fill policies. The sheet shows a **read-only** structure summary (ignored-row count / findings) — not a row grid. Plain decimals (`1.00`) count as numeric, not dates, for type-violation ignores. Ask-time analysis **reuses** the cache.

Lightweight summary stored on `documents.profile`:

- row/column counts, dtypes, nulls, uniques, sample values / sample rows  
- `user_context` — analyst notes from the Prepare sheet (business meaning, join keys, quirks)  
- `file_profile` — cached STEP 0 usable/ignored ranges  

Used for UI summary, agent prompts, and starter suggestions. (Live upload may still set `profile=None` until prepare-columns / re-profile.)

### B) Column configure (prepare + save)

`POST /documents/{id}/prepare-columns` drafts columns; `PUT /documents/{id}/columns` persists them and sets `columns_configured_at`. Editable fields: display name, description, ignore, and (only when `null_count > 0`) **`empty_fill_strategy`** (`leave` | `constant` | `mean` | `median` | `mode` | `zero` | `empty_string` | `other`) + optional `empty_fill_value`. Categorical/text columns offer **Other (new category)** → fill blanks with `"Other"`. Re-run keep prior `user_context` and fill policies. The sheet auto-saves after prepare so the file is immediately attachable.

**Multi-file:** each CSV is prepared independently (own STEP 0, notes, fills). On ask, frames stay separate (`df`, `df_orders`, …); the explorer may join/merge in code. Review remains one file at a time.

### C) Analysis-time STEP 0 (`csv_prep.prepare_csv_bytes`)

Preferentially uses **`documents.profile.file_profile`** from column review. If missing, runs `profile_file_structure` (detectors + optional sample LLM + `user_context`). Ask path downloads CSV bytes only to **slice/prep**. **No DataFrames in `CsvQAState`**.

Order of work:

1. Resolve verdict: cached `file_profile` if present, else `structure_profile` (detectors + optional ≤48-row sample LLM → `ready` | `partial` | `blocked`)
2. Deterministically slice to usable ranges (empty frame when `blocked`)
3. Light prep: column config (drop ignored / rename), strip, optional numeric/date coerce, then **`empty_fill` policies** — **only if not blocked**
4. Build `prep_profile` / `profile_text` (includes `USER CONTEXT`) + `data_quality_report` mapped from the verdict

Legacy `connectors/quality/` detect→diagnose→act remains in-tree for tests / opt-in via `RUN_LEGACY_QUALITY_PIPELINE=true` — **off by default**.

```mermaid
flowchart TB
  Bytes[CSV bytes from Storage] --> Text[Parse all rows as text]
  Text --> Detectors[Fast detectors on full frame]
  Detectors --> Sample["Sample ≤48 rows (full cells)"]
  Sample --> Budget{Prompt ≤ MAX_PROMPT_CHARS?}
  Budget -->|yes| LLM[Sample LLM rules]
  Budget -->|no / API fail| DetOnly[Detector ranges only]
  LLM --> Merge[Merge ignore rules]
  DetOnly --> Merge
  Merge -->|ready / partial| Slice[Slice usable ranges]
  Merge -->|blocked| Empty[Empty frame + data_handling]
  Slice --> Prep[Light prep + profile]
  Empty --> Prep
  Prep --> PrepProfile["prep_profile + analysis_status"]
```

**Gate policy**

| `analysis_status` | Graph behavior |
|-------------------|----------------|
| `ready` | discovery → planner → … normal path |
| `partial` | Same, but only usable rows in `df`; synthesizer leads with `data_handling` |
| `blocked` | discovery → **synthesizer / end** (no planner, explorer, critic). Prefer a clear fail over retry loops |

If the sample LLM is over budget or errors, STEP 0 keeps **detector ranges** (does not block the whole file).

**`prep_profile` additions:** `analysis_status`, `data_handling`, `usable_row_ranges`, `ignored_row_ranges`, `needs_user_confirm`, `assumptions`, `file_profile_findings`. `data_quality_report` still nested for agent compatibility (`summary` / `implicit_filters` / `excluded_by_default` derived from the verdict).

**Pandas sandbox (`pandas_explorer`):** LLM-written code runs with restricted builtins against named frames. Explorer self-repair capped at `EXPLORER_MAX_RETRIES` (default **1**). Critic does **not** bounce the explorer on hard failures by default (`CRITIC_MAX_REVISIONS=0`) — no structural re-profile / retry theater. AST lint still rejects DataFrame boolean context. Result previews go through `connectors/jsonable.to_jsonable` so numpy scalars (`np.float64`, etc.) become Python builtins before PostgresSaver msgpack checkpointing.

**DuckDB `CsvConnector`:** Implemented with sqlglot validation for read-only SQL, but **not wired into the live LangGraph CSV path**. Live analysis uses the pandas explorer.

---

## 10. LangGraph agent pipeline

### How agents work (mental model)

InsightFlow does **not** run one giant “chat with CSV” prompt. It runs a **tool-loop** of specialized nodes orchestrated by LangGraph: after discovery, an `agent` node chooses the next tool (`planner`, `csv_explorer`, optional `critic`, or `done`). `approval_gate` runs **only** when HITL is required for large scope.

What “agent” means here:

- An **agent** is a LangGraph **node** with one job (discover schema, plan, code, or write the answer).
- Agents are **not** free-roaming peers that talk to each other. They run **in order**, each reading a shared state bag and writing back only the fields it owns.
- Coordination is the **graph + `CsvQAState` + checkpointer**, not a debate or a router that picks agents dynamically (CSV path is linear with an optional critic→explorer revision and a HITL interrupt).

Why multiple agents instead of one LLM call:

1. **Separation of concerns** — planning text ≠ executable pandas ≠ prose answer.
2. **Structured outputs where it matters** — planner and explorer return Pydantic schemas (`AnalysisPlan`, `PandasAnalysis`) so the next step gets reliable fields, not free-form markdown.
3. **Tool boundary** — only the explorer is allowed to touch data, and only through a **sandboxed** `execute_pandas_code` (AST-validated, restricted builtins). The LLM never sees raw file bytes after prep; it sees profile JSON + column names and writes code against `df`.
4. **Visibility** — every node appends an `AgentStep` (`agent`, `status`, `detail`) into `steps[]`, which AG-UI maps to the live timeline.

Lifecycle of one question:

```text
CSV bytes
  → STEP 0 prepare_csv_bytes
       (full-file markdown → LLM verdict → slice → prep_profile)
  → initial CsvQAState (question, ids, profiles, asked_questions, steps=[])
  → LangGraph: discovery → agent ⇄ {planner | approval_gate? | csv_explorer | critic} → synthesizer
       ↺ (optional one revision) → [synthesizer]
  → answer + charts + next_question (+ steps for UI/meta)
```

Entry points in `agents/graph.py`:

| Function | Used by | Behavior |
|----------|---------|----------|
| `run_csv_qa` | `analysis_service` (`POST /analysis/ask`) | `invoke` full graph **including** synthesizer; **auto-approves HITL**; checkpointer + unique `thread_id` |
| `stream_csv_qa` | `analysis/agui` (`POST /analysis/agui`) | `stream(mode="updates")` with checkpointer; may yield `__interrupt__` for HITL; usually `include_synthesizer=False` so AG-UI token-streams synthesizer via `iter_synthesizer_answer`; resume via `Command(resume=…)` |

Important implementation details:

- Cleaned DataFrame(s) are **closed over** into the `csv_explorer` node at graph build time (`lambda state: csv_explorer_node(state, dfs=dfs)`). Frames are **not** stuffed into LangGraph state (state stays JSON-friendly for streaming/logging); `frames` meta carries aliases/filenames/profiles only. On HITL **resume**, CSVs are re-downloaded and the graph is recompiled against the same checkpointer `thread_id`.
- Each node returns a **partial** dict; LangGraph merges it into `CsvQAState`.
- Prompts live in `agents/prompts.py`: shared `ANALYST_CORE` (trust STEP 0 `analysis_status` / `data_handling`; never re-profile structure in explorer) plus `FILE_PROFILE_SYSTEM`, optional `QUALITY_DIAGNOSIS_SYSTEM`, and role systems for planner / explorer / **critic** / synthesizer / charts / suggestions.
- Checkpointer: `agents/checkpointer.py` — prefers **PostgresSaver** (`LANGGRAPH_CHECKPOINT=postgres`, same DB as the app) and falls back to **MemorySaver**.
- LLM: `llm/provider.py` → `get_chat_model()` from `DEFAULT_LLM_PROVIDER` / `DEFAULT_LLM_MODEL` plus request-scoped BYOK (`llm/runtime` ContextVars). Providers: Google, OpenAI, Anthropic, Groq, OpenRouter, Mistral, Azure (key + endpoint). User stored key wins over server env for that provider.
- **LangSmith (optional):** with `LANGSMITH_TRACING=true` + `LANGSMITH_API_KEY` (prefer Tracing Only `lsv2_tr_…`), LangGraph/LangChain auto-trace node + LLM spans. Extra `@traceable` spans: `csv_qa_pipeline` / `csv_qa_invoke` (`agents/graph.py`), `data_prep_load_frames`, `pandas_sandbox` (`connectors/pandas_explorer.py`), `synthesizer_stream` (`agents/nodes.py`). Boot calls `apply_langsmith_env()` so Settings `.env` values reach `os.environ` for the SDK. Inputs redact CSV bytes / DataFrames via `observability/tracing.py`.
- **Per-ask usage metering (product COGS):** `app/usage/` buffers chat/embed calls in a ContextVar during AG-UI (`begin_usage_run` in `analysis/agui/run.py`). `get_chat_model` / `get_embeddings` return thin proxies that append token/cost drafts only when a run is bound (no-op otherwise; never raises into generation). AG-UI thread-pool workers (`graph_stream` / `synthesizer` / `pdf_rag_path`) re-bind the same buffer via `agui_thread_scopes` — ContextVars do not cross `run_in_executor`. On run end, `schedule_usage_flush` fire-and-forgets into a **new** DB session (`llm_usage_runs` rollup + `llm_usage_events` rows). Assistant `message_id` is linked from `analysis.repository.add_message` when role is assistant. Failures are logged and dropped — answer SSE is never blocked.

### Shared state (`CsvQAState`)

Key fields flowing through the graph (`agents/state.py`):

| Field | Meaning |
|-------|---------|
| `question`, `document_id`, `filename` | Input (primary / last-active file) |
| `frames` | Per-file meta: `document_id`, `filename`, `alias`, profiles |
| `profile`, `prep_profile`, `schema_columns` | Primary dataset context (+ combined schema). `analysis_status` / `data_handling` from STEP 0 LLM file profile; `data_quality_report` nested for compatibility |
| `analysis_status`, `data_handling` | Graph-level gate (`ready` / `partial` / `blocked`) + disclosure text |
| `plan_steps` | Planner output |
| `auto_approve_hitl`, `hitl_required`, `hitl_approved`, `hitl_request` | Approval gate (request may include `data_quality_warnings`) |
| `explorer_code`, `filters_used`, `query_result` | Explorer output (`filters_used` must list user filters; DQ `implicit_filters` are the only silent exclusions) |
| `critic_ok`, `critic_issues`, `critic_notes`, `critic_revision_hint`, `critic_pass` | Verifier output / revision loop |
| `used_documents` | Citation: which file(s) + columns the explorer used |
| `answer`, `charts`, `next_question` | Synthesizer output |
| `asked_questions` | Prior questions (follow-up / suggestion dedupe) |
| `steps[]` | Timeline log for UI/meta (explorer retries logged as `status=retry`) |
| `error` | Failure detail (explorer sandbox / LLM / cancel) |

### Graph topology

```mermaid
flowchart LR
  START --> discovery
  discovery -->|"blocked"| synthesizer
  discovery -->|"ready / partial"| planner
  planner --> approval_gate
  approval_gate --> csv_explorer
  csv_explorer --> critic
  critic -->|"optional rare revision"| csv_explorer
  critic --> synthesizer
  synthesizer --> END
```

For **AG-UI streaming**, the graph is built with `include_synthesizer=False`:

```mermaid
flowchart LR
  START --> discovery
  discovery -->|"blocked"| END
  discovery -->|"ready / partial"| planner
  planner --> approval_gate
  approval_gate -->|"interrupt if large"| HITL[Human approve]
  HITL --> csv_explorer
  csv_explorer --> critic
  critic --> END
  END -.->|"outside graph, token-streamed"| synthesizer
```

### What each node does

| Node | LLM? | Individual job |
|------|------|----------------|
| **discovery** | No | Publish schema + STEP 0 `analysis_status` / `data_handling`; set graph gate |
| **agent** | Yes (structured `AgentDecision`) | Silent orchestrator — chooses next tool; not shown as a timeline step |
| **planner** | Yes (structured `AnalysisPlan`) | Optional plan tool when the agent requests it |
| **approval_gate** | No | Entered **only** when `needs_hitl_interrupt`; otherwise never visited (no Approval step) |
| **csv_explorer** | Yes (structured `PandasAnalysis`) | Pandas sandbox tool; quietly marks HITL approved when gate was skipped |
| **critic** | Yes (structured `CriticVerdict`) | Optional verify tool; agent may skip for simple questions |
| **synthesizer** | Yes (prose stream) | Final answer + charts (AG-UI still streams this outside the graph) |

Node-by-node handoff:

1. **discovery** — Reads `prep_profile` / `profile`, publishes `schema_columns` for the AG-UI timeline.
2. **agent** — LLM picks `plan_analysis` / `pandas_explore` / `critique_result` / `done` (`agents/agent_decision.py`). **Hard guard:** `done` is rejected until `has_usable_query_result` (non-empty nested `query_result.result`) or a hard explore `error` — prevents synthesizer inventing “tool output missing” after premature `done`. Repeated asks reuse **stored evidence** (`query_result` + explorer meta) via `find_reusable_answer` → `reuse_path` (re-critic + fresh synthesizer); never paste prior failure prose. Critic redo / bad seed falls through to a full CSV run.
3. **planner** (optional) — LLM + `AnalysisPlan` when chosen.
4. **approval_gate** (conditional) — Only if rows ≥ `HITL_ROW_THRESHOLD`; LangGraph `interrupt`; AG-UI resume via `resume[]`.
5. **csv_explorer** — LLM + `PandasAnalysis` sandbox; returns to agent.
6. **critic** (optional) — May request explorer redo via `critic_revision_hint`; returns to agent.
7. **synthesizer** — Streams prose + charts when agent chooses `done`.

```mermaid
sequenceDiagram
  participant D as discovery
  participant P as planner
  participant A as approval_gate
  participant E as csv_explorer
  participant C as critic
  participant S as synthesizer
  participant Sandbox as pandas_explorer

  D->>D: schema from prep_profile
  D->>P: state
  P->>P: LLM plan_steps
  P->>A: state
  alt rows >= threshold
    A-->>A: interrupt (HITL)
    Note over A: resume with approved/cancelled
  end
  A->>E: state
  E->>E: LLM pandas code
  E->>Sandbox: execute_pandas_code(df, code)
  Sandbox-->>E: query_result
  E->>C: state
  alt needs revision
    C->>E: critic_revision_hint
  end
  C->>S: state
  S->>S: prose answer + charts + next_question
```

Side modules (not separate graph nodes, but part of the agent system):

| Module | Role |
|--------|------|
| `agents/checkpointer.py` | PostgresSaver / MemorySaver singleton for interrupt resume |
| `agents/chart_rules.py` | Prefer rule-based chart specs from tabular `query_result` |
| `agents/chart_rules_util.py` | Chart type helpers (pie for small categorical totals) |
| `agents/llm_payloads.py` | Truncate/slim catalog, DQ, code, `query_result`, asked denylist before LLM calls (input TPM) |
| `agents/frames.py` `frames_catalog` | Builds the capped multi-file prompt catalog (not full profiles) |
| `agents/suggestions.py` | Starter / follow-up question suggestions from a profile (slim profile + capped `already_asked`) |
| `agents/intent.py` | Deterministic chat intent (`suggest_questions` / `conversational` / `analysis`) |
| `agents/question_similarity.py` | Help suggestions avoid near-duplicate asks (candidates only — never self-compare the live ask) |
| `analysis/memory.py` | Asked denylist (skips chitchat), evidence reuse lookup (`query_result`), STEP 0 preamble flag |
| `connectors/pandas_explorer.py` | Load DF + sandboxed exec + boolean-context AST lint |
| `connectors/jsonable.py` | Coerce numpy/pandas scalars → builtins for checkpoint/JSON safety |
| `connectors/llm_file_profile.py` | Full-file markdown Documents → LLM usability verdict |
| `connectors/quality/` | Legacy DQ detect → diagnose → act (opt-in / tests) |

Not on the live path yet: DuckDB SQL explorer (connector exists, unused by this graph), long-term user preference memory.

---

## 11. AG-UI streaming

**AG-UI** is the protocol that turns agent execution into a stream of typed events the frontend can render as a live timeline + tokenized answer.

**Endpoint:** `POST /analysis/agui` → `text/event-stream`

**Client:** `useAguiRun` (thin React orchestrator) calls into `hooks/agui/run-ask` / `run-resume`, which call `ensureAccessToken()` (refresh if JWT near expiry), then build `HttpAgent` with Bearer auth and `forwardedProps: { document_id, document_ids[], conversation_id?, llm_provider?, llm_model? }`. SSE event → UI mirroring lives in `build-agui-subscriber` (+ step/tool, custom, lifecycle handlers). Conversation React Query seeding is `seed-conversation-cache`.

```mermaid
sequenceDiagram
  participant UI as ChatShell / useAguiRun
  participant AG as analysis_agui
  participant G as LangGraph
  participant Syn as synthesizer stream

  UI->>AG: RunAgentInput + Bearer
  AG-->>UI: RunStarted
  alt conversational intent
    AG-->>UI: short synthesizer reply (no prep / pandas)
  else suggest_questions intent
    AG-->>UI: discovery + synthesizer (lightweight, saved profiles)
  else repeated analysis question
    AG-->>UI: reuse evidence → critic → synthesizer (or fall through)
  else analysis intent
    AG-->>UI: StepStarted(data_prep) + step_progress
    AG->>G: stream_csv_qa (STEP 0 then nodes)
    G-->>AG: __prep__ / node updates
    AG-->>UI: StepFinished / StepStarted + step_progress
    Note over AG,UI: approval_gate may interrupt (HITL)
    Note over AG,UI: Stop aborts SSE; server cancel_event stops producer
    AG-->>UI: TextMessageStart
    AG->>Syn: iter_synthesizer_answer
    Syn-->>UI: TextMessageContent deltas
  end
  AG-->>UI: CustomEvent(charts/suggestions)
  AG-->>UI: TextMessageEnd
  AG->>AG: persist assistant message
  AG-->>UI: RunFinished(conversation_id, ...)
```

| Event family | UI effect |
|--------------|-----------|
| `StepStarted` / `StepFinished` | Agent timeline rows (`AgentTrace`) |
| `CustomEvent("step_progress")` | Live detail on the running step + composer status line (what is happening now) |
| `ToolCall*` | Collapsible pandas tool call + code, rendered **under CSV Explorer** (not after Synthesizer) |
| `CustomEvent("hitl_approval")` + `RunFinished` interrupt outcome | Approve / Cancel card under Approval step; resume via `runAgent({ resume })` |
| `TextMessageContent` | Streaming assistant text |
| `CustomEvent("charts")` | Attach charts to the live message |
| `CustomEvent("suggestions")` | “Ask next” / suggestion chips |
| `RunFinished` | Seed conversation cache, navigate to `/app/c/:id` if new |

**Timeline order in `AgentTrace` (analysis path):** `data_prep` (apply cached STEP 0 `file_profile`, or live scan if missing) → discovery → (stop if blocked) → planner → approval_gate → csv_explorer → `pandas_analyze` tool row(s) → critic → synthesizer.

**Prepare data sheet:** `document-column-review-sheet` + `useColumnReview` / `ColumnReviewFileContext` / `ColumnReviewColumnCard` — structure STEP 0 + column descriptions, **About this file** (`user_context`), per-column empty-fill policies, read-only ignore summary (no Data tab / no per-row toggles).

**Package layout (`app/analysis/agui/`):** split so no module exceeds ~200 lines — `run.py` (orchestrator), `prepare.py`, `parse.py`, `steps.py` (`StepTracker`), `chat_path.py` (conversational), `suggest_path.py`, `reuse_path.py` (evidence re-verify + rewrite), `graph_stream.py`, `stopped.py`, `finalize.py` (HITL interrupt / gate cancel), `synthesizer.py`, `persist.py`, `context.py`. Public import stays `from app.analysis.agui import stream_agui_run`.

**Client package layout (`features/analysis/hooks/agui/`):** same ≤200-line rule — `types.ts`, `helpers.ts`, `create-http-agent.ts`, `run-ask.ts` / `settle-ask-result.ts`, `run-resume.ts`, `seed-conversation-cache.ts`, `build-agui-subscriber.ts` + `subscriber-steps-tools.ts` / `subscriber-custom.ts` / `subscriber-lifecycle.ts`. Public import stays `useAguiRun` from `hooks/use-agui-run`.

**STEP pairing (`steps.StepTracker`):** `@ag-ui/client` `verifyEvents` rejects `STEP_FINISHED` for a step that was never started (and a second `STEP_STARTED` while still open). The server tracks open steps, auto-opens before finish when needed, re-opens `csv_explorer` on critic revision loops (`route_after_critic` → `csv_explorer` instead of blindly advancing `PIPELINE_STEPS`), and starts `synthesizer` immediately before the external token stream if critic did not already open it. Open steps are closed on interrupt / cancel / error before `RunFinished` / `RunError`.

**Client reset:** `useChatAsk` resets the live timeline only when `conversationId` changes (HITL pending kept via ref). Clearing `pendingApproval` at resume start must not wipe in-flight steps.

**Intent routing (`agents/intent.py` → `run.py`):**
- **`conversational`** — greetings, abuse, “idk”, short non-data blurbs → `chat_path` (fixed short reply; no STEP 0 / planner / explorer).
- **`suggest_questions`** — “suggest questions” / “what should I ask” → `suggest_path` (saved profiles → starter list; no full graph).
- **`analysis`** — default. Before the graph, `find_reusable_answer` loads a prior usable `query_result` when the user repeats the same analytical question; `reuse_path` re-runs critic + synthesizer (sets `meta.reused`). If verification requests redo, dispatch falls through to full CSV prep + LangGraph.
- Follow-up denylist adds the live ask by exact text only; embedding duplicate checks apply to **suggested candidates**, not `current ~ current`.
- Synthesizer STEP 0 `data_handling` preamble runs on the **first** analysis answer in a thread (`include_data_handling`); later ready-status answers skip it (blocked/partial still disclose).

**Stop agents:** Composer shows a Stop control while a run is live (`useAguiRun.abort` → `HttpAgent.abortRun`). Server watches `request.is_disconnected` and a `cancel_event` to halt `stream_csv_qa` between prep/nodes and persist a short “Stopped” assistant note.

**Retry last ask:** On `RunError` / failed ask, `useChatAsk` keeps the last question + documents and shows `AskRetryBanner` above the composer (`Retry` re-runs the same ask; dismiss clears the banner). No automatic LLM provider retries. AG-UI emits early `CustomEvent(run_meta)` with `conversation_id` after prepare so failures still surface the real provider error (not “No conversation id”).

**LLM model dropdown + BYOK:** `GET /analysis/llm-options` returns catalog models when **user or server** has that provider’s API key (Google / OpenAI / Anthropic / Groq / OpenRouter / Mistral / Azure). Without BYOK, env keys (`GOOGLE_API_KEY`, etc.) + `DEFAULT_LLM_*` still populate the dropdown. Users may paste keys at `/app/settings` → encrypted `user_llm_credentials` (Fernet via required `CREDENTIALS_ENCRYPTION_KEY`). `GET /settings/llm-credentials` returns per-provider `configured` (user), `server_configured` (env), and `default_models` labels for server defaults (plaintext never returned). Composer `LlmModelSelect` is the brain icon; menu shows active model + available options only (Settings stays in the sidebar). Preference persists in `localStorage` (`insightflow.llm`). ChatShell sends `llm_provider` / `llm_model` in AG-UI `forwardedProps` (keys never in forwardedProps). Server loads decrypted BYOK into `llm_override_scope` (re-set inside thread-pool graph/synth workers). Azure requires `base_url`; OpenAI/Anthropic optional org/project/workspace fields.

Blocking LangGraph/LLM work runs in a thread pool; asyncio queues feed the SSE generator so the event loop stays responsive.

### DB sessions & pool (current vs planned fix)

**Today:** `POST /analysis/agui` injects `Depends(get_db)` and `stream_agui_run` keeps that `AsyncSession` on `AguiRunContext` for the whole SSE lifetime (`prepare` → graph/synth → `persist`). SQLAlchemy pool is `pool_size=5` + `max_overflow=5` (~10 conns/process in `db/session.py`). Concurrent long asks therefore check out a pool slot for minutes even when the app session is idle → pool exhaustion / `database_unavailable` while `/api/health` can still pass. (LangGraph `PostgresSaver` uses a **separate** direct-URL pool; usage metering already opens a **new** short session in `usage/flush.py`.)

**Planned fix** (unchecked in `PROJECT-PROGRESS.md` → To fixes):

1. Remove `get_db` from the AG-UI route Depends chain (JWT-only).
2. Short session for setup only (BYOK + docs + prepare + user message commit), then close.
3. Carry plain IDs/fields on `AguiRunContext` for the stream; do not hold live ORM on a closed session.
4. Short session per later write (`persist`, stop/cancel, interrupt finalize, suggest/reuse/chat paths) via `async with AsyncSessionLocal()`.
5. Prefer no long-lived `ctx.session`; never share one `AsyncSession` across `run_in_executor` workers.

```text
agui_run (no get_db)
  └─ stream_agui_run
       ├─ async with session: keys + prepare + commit
       ├─ stream graph / synth / PDF RAG          # 0 app pool
       └─ async with session: persist + commit
```

Do **not** “fix” this by only raising `pool_size`. After the change, pool checkout duration should track prepare/persist seconds, not full ask minutes.

### Load testing (local only)

Before implementing scale fixes, baseline with a **local-only** soak so Neon compute, object-storage ops, Gemini/Groq tokens, LangSmith, and Vercel Fluid minutes are not consumed. Full scenario ladder, free-tier avoid table, and pass/fail notes live in `PROJECT-PROGRESS.md` → **To fixes → Load test plan**.

**Rules of thumb:** local Docker Postgres (not Neon URLs); optional local MinIO; single `uv run` API process; **no live LLM** for ramp tests (stub/hold SSE after prepare, or cap real asks at `N≤3`); seed one small CSV and reuse `document_id`s; probe `/api/health` + auth/list during concurrent AG-UI streams. Re-run Scenario A after the DB session-release fix to prove the wall moved.

---

## 12. Conversations & memory

### Models

- **Conversation:** `user_id`, optional `document_id` (denormalized **last-active** file), `title`, unique `thread_id`, timestamps  
- **ConversationDocument:** junction `(conversation_id, document_id, position, attached_at)` — many CSVs per chat  
- **ConversationMessage:** `role` (`user` | `assistant`), `content`, JSONB `meta`
- **ConversationShare:** opaque share link (`token_hash`, `allow_ask`, optional `expires_at`, `revoked_at`) — multiple active links per conversation allowed; minting a new link does **not** revoke prior ones; raw token only returned on create; inactive links resolve as **410** (`Share link revoked` / `Share link expired`) so the public UI can show expiry copy instead of a generic unavailable state

### Share links (view + follow-up ask)

1. Owner opens a conversation → header **Share** → create / **New link & copy** mints `/share/c/{token}` (previous active links stay valid)  
2. Reviewer opens `/share/c/{token}` in app chrome (`AppSidebar mode="share"` + header; soft auth; Reports/Conversations headings with share-scoped lists only) → `GET /analysis/share/{token}` loads history + attached doc names (`rag_status` on links for PDF readiness); expired/revoked tokens surface via `SharedChatLinkExpired`  
3. Follow-ups: `POST /analysis/share/{token}/agui` (no Bearer) resolves the share, runs AG-UI as the **owner** (owner LLM keys / docs), clamps `document_ids` to attachments already on that conversation  
4. Guests with `allow_ask` may **upload/attach new docs** via `/analysis/share/{token}/documents` (+ prepare/save columns); uploads are stored as the **owner’s** documents and auto-attached to the shared conversation  
5. **Add to Report** on the share page uses public report routes under the same token and writes into the **owner’s** reports (list/create/add item)  
6. Revoke all: `DELETE /analysis/conversations/{id}/share` (sets `revoked_at` on every active share for that conversation)  

Guest or logged-in visitor sees the same sidebar chrome — `AppSidebar mode="share"` shows Reports (owner list via share APIs, titles only) + Conversations (this shared thread only); no private chats, New report, or New chat. Footer shows guest CTAs or the signed-in user menu. Composer attachment picker uses share document APIs (no delete). Shared asks append to the **same** conversation thread. Header shows fixed `SharedChatAccessBadge` (“Shared Chat: Ask and Add to report allowed”); owner UI has no permission toggles yet.

### Persistence on ask / AG-UI

1. Resolve or create conversation; **auto-attach** all selected `document_ids` via junction; set last-active `document_id`  
2. Commit + insert user message (`meta.document_ids` / `filenames`)  
3. Run multi-frame analysis  
4. Insert assistant message with `meta` containing plan, code, query result, charts, steps, `used_documents`, next question, etc.

### Frontend continuity

- Sidebar: `GET /analysis/conversations` (includes `documents[]`)  
- Open chat: `GET /analysis/conversations/{id}` → hydrate messages + charts from `meta` + attachment chips from `documents`  
- Composer holds **multiple** attachment chips (no single-file lock); each ask sends configured `document_ids`  
- After AG-UI finish: optimistic cache seed so navigation doesn’t wait on refetch  

**Short-term graph memory:** LangGraph checkpointer keyed by `conversation.thread_id` (Postgres preferred; MemorySaver fallback). Powers HITL interrupt/resume across the AG-UI round-trip. **`prepare_new_ask` rotates `conversation.thread_id` on every new ask** (resume keeps the current id) so prior checkpoint channels cannot leak into the next question; `_initial_state` also clears analysis channels defensively.

**Thread memory helpers (`analysis/memory.py`):**
- `list_asked_questions` — denylist for follow-up chips; **excludes** conversational user turns
- `find_reusable_answer` — exact normalized match → prior evidence (`query_result` + meta); skips lightweight / `reused` / failed turns; `reuse_path` re-verifies + rewrites (does not paste old prose)
- `has_prior_analysis` — drives `include_data_handling` so STEP 0 caveats are not repeated every turn

**Not yet built:** long-term analytical preference memory (`memories`); cross-question result caching beyond exact-question evidence reuse. Per-user LLM API keys (BYOK) are built — see Settings + `user_llm_credentials`.

---

## 13. Charts & suggestions

### Charts

Backend never draws matplotlib images. It emits **chart specs** (JSON):

```ts
{
  type: "bar" | "horizontal_bar" | "stacked_bar" | "line" | "area" | "pie"
     | "scatter" | "histogram" | "waterfall" | "table",
  title?, x_key?, y_keys?, name_key?, value_key?,
  series_colors?: Record<string, "positive"|"negative"|"warning"|"info"|"chart-1"…|"chart-5">,
  data: Record<string, unknown>[]
}
```

Resolution order (`resolve_charts`):

1. Prefer deterministic extraction from explorer `query_result` / `chart_spec(...)`  
2. Else, if the question/result warrants viz → LLM structured `ChartsPayload` fallback  
3. Normalize type via **`decide_chart_type`** (`app/agents/chart_type_decision.py`) — situation matrix (waterfall → histogram → line/area → scatter-only-with-language → horizontal_bar/ranking → pie → stacked_bar → bar); honor explicit supported types; `grouped_bar` → `bar`. Hints are word-bounded (no bare `from…to` / substring `bin`).  
4. LLM **`assign_chart_colors`** attaches allowlisted Tailwind theme tokens (`series_colors`); client paints Recharts with `var(--chart-*)` (never class strings / hex from the model)

Sandbox exposes `chart_spec` + `decide_chart_type` (`pandas_chart_spec.py`). `chart_spec("auto", …)` uses the decision tool.

**Scheduled Postgres reports** use `data_sources/sql_charts.chart_from_sql_rows` (not the CSV synthesizer): numeric columns (Postgres `Decimal` → `float`; `INTERVAL`/`timedelta` → seconds in `postgres_connector._jsonable`) become charts via the same decision tool; duration-named / interval-string columns are rewritten to `*_hours` via `sql_chart_durations`; long/categorical or non-numeric results stay `table`. Month×segment-style results (2 categorical + 1 numeric) are wide-pivoted so each segment is a line series. Colors are assigned after build.

Frontend `AnalysisVisuals` maps specs → Recharts (horizontal/stacked bar, scatter, histogram-as-bar, waterfall via stacked invisible base + rise/fall) or HTML table. Plot geometry is centralized in `chart-plot-layout.ts` + `useChartPlotSize` (ResizeObserver): desktop width = card width; mobile uses a min plot width + `overflow-auto` shell (≈55vh) so X/Y scroll instead of crushing labels; pie stays a centered square. No aspect-ratio + fixed-height combos (those shrink width). Chart cards expose **Add to Report** (when not streaming): snapshots `ChartSpec` (with stable `id` from `stamp_chart_ids` / client legacy fallback) + explainable title + associated user question + explorer `explorer_code` + source `document_id` / `document_name` into a user-owned report. Dedupe key is **`message_id` + `chart_id`**: **Add to Report** always stays available and every report stays selectable; if that pair is already on the chosen report, the client (via list `chart_refs`) or API **409** shows a toast “Already added to …” instead of inserting a duplicate. Report page (`ReportShell`) defaults to **page view** (scrollable stack). **Slide view** (`ReportSlideView`) presents one `ReportItemCard` at a time with footer controls and arrow-key navigation. View mode + slide index live in `useReportUiStore` (Zustand). `ReportViewPanels` keeps page + slide trees mounted (absolute stack + opacity crossfade) so mode switches do not remount Recharts. Mode changes call `withInstantSidebar` (`data-sidebar-instant` disables the sidebar width tween for one paint) then `setOpen(false|true)`. Slide mode hides **Remove**. Each item shows the question (larger/darker) above the chart title, optional **From {document_name}** / **From {data_source_name}**, then the chart, with collapsible **Verification code** labeled `sql` for data-source items and `pandas` for CSV chat pins.

### Suggestions

| Kind | When | API / path |
|------|------|------------|
| Starter questions | Empty chat + document selected | `POST /analysis/suggestions` |
| Follow-up “Ask next” | After an answer | synthesizer / AG-UI custom event |

---

## 14. Database models

```mermaid
erDiagram
  users ||--o{ refresh_tokens : has
  users ||--o{ password_reset_tokens : has
  users ||--o{ documents : owns
  users ||--o{ conversations : owns
  users ||--o{ reports : owns
  users ||--o{ data_sources : owns
  users ||--o{ report_schedules : owns
  users ||--o{ user_llm_credentials : byok
  users ||--o{ document_chunks : owns
  documents ||--o{ document_chunks : chunks
  documents ||--o{ conversations : "last_active"
  conversations ||--o{ conversation_documents : attaches
  documents ||--o{ conversation_documents : attached_to
  conversations ||--o{ conversation_messages : contains
  conversations ||--o{ conversation_shares : shares
  users ||--o{ conversation_shares : creates
  users ||--o{ response_feedback : submits
  conversations ||--o{ response_feedback : about
  conversation_messages ||--o{ response_feedback : targets
  users ||--o{ llm_usage_runs : incurs
  conversations ||--o{ llm_usage_runs : about
  conversation_messages ||--o{ llm_usage_runs : answers
  llm_usage_runs ||--o{ llm_usage_events : details
  users ||--o{ llm_usage_events : incurs
  reports ||--o{ report_items : contains
  data_sources ||--o{ report_schedules : schedules
  report_schedules ||--o{ report_schedule_questions : asks
  report_schedules ||--o{ report_schedule_runs : runs
  data_sources ||--o{ report_items : sourced

  users {
    uuid id PK
    string email UK
    string name
    string password_hash
    bool is_active
    bool is_admin
    bool product_tour_completed
    string terms_accepted_version
    datetime terms_accepted_at
  }

  user_llm_credentials {
    uuid id PK
    uuid user_id FK
    string provider UK
    text api_key_ciphertext
    text extras_ciphertext
    string key_last4
  }

  documents {
    uuid id PK
    uuid user_id FK
    string filename
    string file_type
    int size_bytes
    jsonb profile
    datetime profiled_at
  }

  document_chunks {
    uuid id PK
    uuid document_id FK
    uuid user_id FK
    int chunk_index
    int page_number
    text content
    string heading_path
    vector embedding
  }

  conversations {
    uuid id PK
    uuid user_id FK
    uuid document_id FK
    string title
    string thread_id UK
  }

  conversation_documents {
    uuid conversation_id PK_FK
    uuid document_id PK_FK
    int position
  }

  conversation_messages {
    uuid id PK
    uuid conversation_id FK
    string role
    text content
    jsonb meta
  }

  conversation_shares {
    uuid id PK
    uuid conversation_id FK
    uuid created_by FK
    string token_hash UK
    bool allow_ask
    datetime expires_at
    datetime revoked_at
  }

  reports {
    uuid id PK
    uuid user_id FK
    string title
  }

  report_items {
    uuid id PK
    uuid report_id FK
    int position
    string title
    text question
    bool show_question
    jsonb chart
    string chart_id
    uuid document_id FK
    string document_name
    text explorer_code
    uuid conversation_id FK
    uuid message_id FK
  }

  response_feedback {
    uuid id PK
    uuid user_id FK
    uuid conversation_id FK
    uuid message_id FK
    string reason
    text reason_text
    text comment
    text answer_snapshot
    text question_snapshot
    string status
  }

  llm_usage_runs {
    uuid id PK
    string run_id
    uuid user_id FK
    uuid conversation_id FK
    uuid message_id FK
    string ask_path
    string primary_provider
    string primary_model
    int chat_call_count
    int embed_call_count
    int input_tokens
    int output_tokens
    int total_tokens
    numeric estimated_cost_usd
    numeric server_cost_usd
    numeric byok_cost_usd
  }

  llm_usage_events {
    uuid id PK
    uuid usage_run_id FK
    string run_id
    uuid user_id FK
    uuid conversation_id FK
    uuid message_id FK
    string call_kind
    string provider
    string model
    string key_source
    int input_tokens
    int output_tokens
    int total_tokens
    numeric estimated_cost_usd
    int latency_ms
  }
```

**Usage tables (subscription COGS):** `llm_usage_runs` = one rollup row per AG-UI ask segment (`ask_path`: `csv` \| `pdf` \| `chat` \| `reuse` \| `suggest`; `server_cost_usd` vs `byok_cost_usd`). `llm_usage_events` = one row per chat/embedding call for drill-down. Approximate USD from `usage/pricing.py` (not an invoice). Query examples: `AVG/PERCENTILE server_cost_usd GROUP BY ask_path`; per-user monthly `SUM(server_cost_usd)`.

Alembic migration chain (high level):

1. users + refresh + password reset  
2. documents  
3. documents.profile / profiled_at  
4. conversations + conversation_messages  
5. document_columns + columns_configured_at  
6. conversation_documents (multi-CSV attachments)  
7. document_columns.empty_fill_strategy / empty_fill_value  
8. reports + report_items  
9. report_items.explorer_code  
10. user_llm_credentials (BYOK)  
11. `document_chunks` + `CREATE EXTENSION vector` (pgvector, dim 768)
12. `document_chunks.chunk_type` (`text` \| `table`)
13. `users.is_admin` (admin panel gate)
14. `users.product_tour_completed` + `terms_accepted_version` / `terms_accepted_at` (prefs / legal)
15. `conversation_shares` (opaque public conversation links)
16. `report_items.chart_id` + `document_id` / `document_name` (dedupe + source file label; unique on report+message+chart when set)
17. `response_feedback` (per-answer user feedback; unique user+message; `status` new/reviewed/ignored)
18. `llm_usage_runs` + `llm_usage_events` (per-ask COGS rollup + per-call detail; non-blocking flush)


---

## 15. API map

| Area | Method | Path | Auth |
|------|--------|------|------|
| Health | GET | `/api/health` | No |
| Auth | POST | `/api/auth/register`, `/login`, `/refresh`, `/logout`, `/forgot-password`, `/reset-password` | Mixed |
| Auth | GET | `/api/auth/me` | Bearer |
| Auth | PATCH | `/api/auth/preferences` | Bearer (tour completed + terms accept/reject) |
| Admin | GET | `/api/admin/users` | Bearer + `is_admin` (DB) |
| Admin | GET | `/api/admin/usage/summary` | Bearer + `is_admin` (DB); COGS totals + p50/p90 + by path/model |
| Admin | GET | `/api/admin/usage/users` | Bearer + `is_admin` (DB); per-user ask/cost rollup |
| Admin | GET | `/api/admin/usage/runs` | Bearer + `is_admin` (DB); per-ask rows (`user_id`, `ask_path`, `limit`) |
| Admin | GET | `/api/admin/feedback` | Bearer + `is_admin` (DB) |
| Admin | GET/PATCH | `/api/admin/feedback/{id}` | Bearer + `is_admin` (DB); PATCH body `{ status }` |
| Admin | GET | `/api/admin/conversations/{id}` | Bearer + `is_admin` (DB); read any conversation |
| Feedback | POST | `/api/feedback/responses` | Bearer (owned conversation message) |
| Docs | POST/GET/DELETE | `/api/documents`, `/api/documents/{id}`, `.../download` | Bearer |
| Docs | POST/PUT/GET | `/api/documents/{id}/prepare-columns`, `.../columns` | Bearer |
| Docs | POST | `/api/documents/{id}/reindex` (PDF RAG re-index) | Bearer |
| Analysis | POST | `/api/analysis/ask` | Bearer |
| Analysis | POST | `/api/analysis/agui` (SSE) | Bearer |
| Analysis | GET | `/api/analysis/llm-options` | Bearer |
| Analysis | POST | `/api/analysis/suggestions` | Bearer |
| Analysis | GET | `/api/analysis/conversations`, `/api/analysis/conversations/{id}` | Bearer |
| Analysis share | POST/GET/DELETE | `/api/analysis/conversations/{id}/share` | Bearer (owner create/status/revoke) |
| Analysis share | GET | `/api/analysis/share/{token}` | No (public view) |
| Analysis share | POST | `/api/analysis/share/{token}/agui` (SSE) | No (public ask; token is the secret) |
| Analysis share | GET/POST | `/api/analysis/share/{token}/documents`, `.../documents/{id}`, prepare-columns / columns | No (ask-enabled share: list/upload/column review as owner) |
| Analysis share | GET/POST | `/api/analysis/share/{token}/reports`, `.../reports/{id}/items` | No (pin charts to owner reports) |
| Settings | GET/PUT/DELETE | `/api/settings/llm-credentials`, `/api/settings/llm-credentials/{provider}` | Bearer |
| Settings | POST | `/api/settings/llm-credentials/{provider}/validate` | Bearer |
| Reports | GET/POST | `/api/reports` | Bearer |
| Reports | GET/DELETE | `/api/reports/{id}` | Bearer |
| Reports | POST | `/api/reports/{id}/items` | Bearer |
| Reports | PATCH/DELETE | `/api/reports/{id}/items/{item_id}` | Bearer |
| Data sources | GET/POST | `/api/data-sources` | Bearer |
| Data sources | POST | `/api/data-sources/test-connection` | Bearer (unsaved credential probe) |
| Data sources | GET/PATCH/DELETE | `/api/data-sources/{id}` | Bearer |
| Data sources | POST/GET | `/api/data-sources/{id}/test`, `.../schema` (list + lightweight table profile → `schema_cache`), `.../suggest-questions` | Bearer |
| Schedules | GET/POST | `/api/data-sources/{id}/schedules` | Bearer |
| Schedules | GET/PATCH/DELETE | `/api/data-sources/schedules/{id}` | Bearer |
| Schedules | GET/POST | `/api/data-sources/schedules/{id}/runs`, `.../run-now` | Bearer |

**Read caching:** `GET /api/documents`, `GET /api/documents/{id}` (+ columns via detail), `GET /api/analysis/conversations`, `GET /api/analysis/conversations/{id}`, `GET /api/reports`, `GET /api/reports/{id}`, `GET /api/settings/llm-credentials`, and credential provider lookups for `GET /api/analysis/llm-options` are served from `api_read_cache` when warm. Mutations on those resources invalidate the matching user keys. Not cached: uploads/downloads, ask/AG-UI/SSE, suggestions, health, or public share GET/AG-UI.

Interactive docs: `http://127.0.0.1:8000/api/docs`

---

## 16. End-to-end user journeys

### Journey A0 — Marketing → sign up

1. Visit `/` → header (logo, Log in / Get started), hero (CSV + PDF agent copy), Upload → Ask → Keep strip, capability strip, footer (Privacy / Terms)  
2. Open Privacy / Terms as needed (`siteConfig.legal` operator / contact / jurisdiction)  
3. **Get started** → `/register` (or **Log in** → `/login`); both show `SiteLogo` linking home  

### Journey Admin — Staff users list

1. Account has `users.is_admin = true` (set in DB for now)  
2. Log in → open `/admin` (separate layout + `AdminSidebar`, not the product chat shell)  
3. `RequireAdmin` restores session; non-admins go to `/app`  
4. Page loads `GET /api/admin/users` → shadcn table (name, email, status, role, joined)
5. Sidebar **Usage & COGS** → `/admin/usage` → summary cards (asks, server vs BYOK, avg/p50/p90) + path/model breakdowns + per-user + recent asks (`/api/admin/usage/*`)
6. Sidebar **Feedback** → `/admin/feedback` → list (when, user, reason, comment, status)
7. Open feedback row → `/admin/feedback/:id` → full Q/A/comment + charts/verification code from flagged message + full conversation + status menu (top right)

### Journey A4 — Feedback on an assistant answer

1. Owner on `/app/c/:id` sees a finished assistant message  
2. **Feedback** in the message footer → reason chips (Wrong answer / Made things up / Unclear / Chart wrong / Other)  
3. If Other, enter free-text reason; optional comment always  
4. Submit → `POST /api/feedback/responses` (409 if already submitted for that message)  
5. Admins open `/admin/feedback/:id` for complete detail + conversation read access; update status via header control  

### Journey A — Sign up → first answer

```mermaid
flowchart TB
  A0["/ marketing"] --> A["/register"]
  A --> B["JWT + refresh cookie"]
  B --> C["/app ChatShell"]
  C --> T["Optional first-run ProductTourHost"]
  T --> D["Attach CSV via picker"]
  D --> E["Column sheet prepare + auto-save"]
  E --> F["Optional attach more CSVs"]
  F --> G["Ask with document_ids"]
  G --> H["AG-UI SSE stream"]
  H --> I["discovery → planner → multi-df explorer → synthesizer"]
  I --> J["Streamed answer cites file/columns + charts"]
  J --> K["Navigate /app/c/:conversationId"]
```

### Journey A1 — First-run product tour

1. Logged-in user lands on `/app*` with `users.product_tour_completed = false` (and terms already accepted)  
2. `ProductTourHost` waits for `/auth/me`, then starts `useProductTourStore` after a short delay  
3. Spotlight steps (welcome → attach → prepare → ask → Add to Report → Reports): attach force-opens the real document picker; prepare opens a static `TourPreparePreviewSheet`; other steps use `data-tour` or a centered tip if missing  
4. Skip / Done / Esc → optimistically set `product_tour_completed` on auth store + React Query session (so `ProductTourHost` does not auto-restart), then `PATCH /auth/preferences` `{ product_tour_completed: true }`; **Settings → Start tour** sets it false and replays  

### Journey A1b — Terms re-acceptance

1. Operator bumps `TERMS_VERSION` (env / Settings)  
2. Existing users get `needs_terms_acceptance` on `/auth/me` / login  
3. Dashboard `TermsAcceptanceGate` blocks until **Accept** (`terms_accepted_version` = current) or **Reject** (clears acceptance, revokes refresh tokens, client logs out)  
4. Register requires `accept_terms: true` and stamps the current version at signup  

### Journey A2 — Add chart to report

1. Assistant answer includes a chart → **Add to Report** on the chart card  
2. If no reports: create with a title → `POST /reports` then `POST /reports/{id}/items` (stores chart snapshot + `chart_id` + source `document_id`/`document_name` + `message_id`)  
3. Else: pick an existing report → item added immediately (toast + optional Open); if that report already has this **message_id + chart_id**, toast **Already added** (no duplicate; API 409 as backup)  
4. Sidebar **Reports** (collapsible; **+** creates) → open `/app/reports/{id}`; page header shows report name + **Page / Slide** toggle; page view scrolls all charts (collapsible verification code); slide view shows one item at a time (prev/next + ←/→), auto-collapses the sidebar, and hides verification code; each item shows question above title and **From {document_name}** when set  
5. Remove a chart from the report page; sidebar report ⋯ → Export (`ExportReportDialog`: format dropdown default PDF, Cancel / Export → `ExportChartFrame` fixed-size Recharts + `html2canvas-pro` snapshot into PDF, including source file label) or Delete (type report name); deleting the open report navigates to `/app`

### Journey A3 — Share conversation for feedback

1. Owner prepares a real chat (upload, ask, charts) on `/app/c/:id`  
2. Header **Share** → create / **New link & copy** → clipboard gets `{origin}/share/c/{token}` (does not invalidate earlier links)  
3. Reviewer opens link (no login) → app chrome with `AppSidebar mode="share"` (Reports/Conversations headings; no private chats) → history + charts; may ask follow-ups, add charts to owner reports, and upload/attach new docs via share APIs (stored on owner); bad/expired/revoked links show expiry messaging  
4. Owner can **Revoke all links** from the same Share menu  

### Journey B — Refresh page mid-session

1. Access token gone (memory wiped)  
2. Dashboard layout SSR’s `AppSidebar`, `DashboardHeader` shell, and page chrome immediately (no full-pane spinner); only data slots show scoped loading (`ChatThreadSkeleton` for messages, sidebar list loaders, header title spinner)  
3. Renderless `RestoreSession` → `POST /auth/refresh` with cookie  
4. New access token in Zustand; `useAuthenticatedQuery` hooks (conversation, sidebar lists, documents, LLM options) fire cleanly with bearer token and replace their scoped skeletons  

### Journey C — Forgot password

1. `/forgot-password` → API emails link  
2. `/reset-password?token=` → new password  
3. All refresh sessions revoked → must login again  

---

## 17. How pieces work together

Think of InsightFlow as **four collaborating subsystems**:

```mermaid
flowchart TB
  subgraph Identity
    Auth[Custom auth]
  end
  subgraph DataPlane
    Docs[Documents + Storage]
    Prep[CSV prep + quality + profile]
  end
  subgraph Brain
    Graph[LangGraph nodes]
    LLM[Model provider]
    Sandbox[Pandas sandbox]
  end
  subgraph Experience
    Chat[ChatShell]
    Stream[AG-UI SSE]
    Viz[Recharts]
  end

  Auth --> Docs
  Auth --> Chat
  Docs --> Prep
  Prep --> Graph
  Graph --> LLM
  Graph --> Sandbox
  Graph --> Stream
  Stream --> Chat
  Stream --> Viz
  Chat --> Auth
```

**Individual vs together:**

| Piece alone | Together |
|-------------|----------|
| Auth issues tokens | Gates every document/analysis call with ownership |
| Documents store files + profiles | Provide the CSV bytes + schema context for agents |
| CSV prep + quality pipeline cleans data | Makes planner/explorer answers reliable; `data_quality_report` is ground truth |
| Planner invents steps | Guides explorer code generation |
| Explorer runs pandas | Produces evidence (`query_result`) for the answer |
| Synthesizer writes prose | Turns evidence into user-facing insight + chart specs |
| AG-UI streams events | Makes the multi-agent work visible and feel live |
| Conversations persist meta | Lets users reopen charts/code/steps later |

**One-sentence system summary:**  
*An authenticated user uploads CSVs or native PDFs into private storage; CSVs run through a LangGraph pandas team, PDFs through Markdown→pgvector RAG; AG-UI streams the work into a Next.js chat (with chart JSON on the CSV path).*

---

## 18. What is built vs planned

| Built now | Planned / deferred |
|-----------|--------------------|
| Custom auth + refresh cookies + Brevo SMTP reset | Full auth acceptance checklist polish |
| CSV upload, profile, ownership APIs | Excel deep ingestion |
| PDF upload → PyMuPDF4LLM Markdown → Gemini OCR for scans → pgvector chunks + Q&A RAG (AG-UI + REST) | PDF table→analytics bridge; CSV+PDF mix in one ask |
| Multi-CSV chat attachments + auto-save column sheet | Automatic join-key / ER UI |
| Tool-loop LangGraph CSV path (discovery→agent⇄tools; HITL only over threshold; multi-frame; blocked short-circuit) | Live DuckDB SQL path; attach Postgres source in interactive chat |
| Postgres `data_sources` CRUD + test + schema/table profile (row/null/distinct/minmax/samples; not CSV STEP 0) + encrypted passwords | MySQL connector; richer DB profiling / continuous refresh |
| UTC report schedules (daily/weekly/monthly) + poller + run-now → new `Report` each run; SQL results → bar/line/pie via `sql_charts` (Decimal→float; intervals→hours) | Email digests; non-UTC timezones; custom cron |
| Structure STEP 0 (detectors + ≤48-row sample LLM; cached `file_profile`) | Richer HITL cards for ambiguous block choice; Excel structure profile |
| Prepare sheet: `user_context` + per-column empty-fill (prep-time) | Automatic join-key / ER UI across multi-CSV |
| Summary-row policy (statistical confirm; keep “Total … Ltd”-style entities) | |
| Critic verification + DQ-aware checks + one explorer revision | |
| Pandas sandbox + boolean AST lint + explorer self-repair retries | Long-term analytical preference memory (`memories`) |
| Per-user LLM BYOK (`user_llm_credentials` + `/app/settings`; major providers) | Vertex service-account / Azure Entra OAuth BYOK |
| TPM-capped LLM payloads (`llm_payloads` + slim `frames_catalog`; full results stay in state/UI) | Further prompt compression / shared catalog cache across nodes |
| Chart specs + Recharts; cross-origin refresh `SameSite=None` when needed | Further cookie partitioning / CHIPS if browsers tighten third-party rules |
| Backend + frontend Docker images + **per-app** compose (no shared root stack) | Wire production secrets in each Vercel project |
| Per-app Docker + env (no shared root compose / root env / root `vercel.json`) | Confirm Fluid maxDuration / plan limits for long AG-UI runs |
| `Dockerfile.vercel` + refresh cookie always `SameSite=None; Secure`; README + `.env.example` production checklist (`APP_ENV=production`, `PASSWORD_RESET_URL_BASE` → live client `/reset-password`) | Confirm those values on the live Vercel API project |
| Outcome-oriented marketing landing (`/`: hero result demo, outcome promises, before→after, job bento) + Privacy/Terms + shared SVG `SiteLogo`; logged-in CTAs → Continue `/app`; `/login`+`/register` gated by `RedirectIfAuthenticated`; `siteConfig.legal` filled (InsightFlow / privacy@insightflow.deveshcse.com / India) | Cookie consent + GA4 when analytics is added; formal legal-entity rename if needed; optional deep “how it works” tech appendix |
| User reports CRUD + Add to Report (chart snapshot + `chart_id` + source document name/id + question above title; duplicate `message_id`+`chart_id` → toast Already added / API 409); report Page/Slide view (slide auto-collapses sidebar); sidebar ⋯ Delete (name confirm) + Export dialog → PDF with live chart images (`ExportChartFrame` + `html2canvas-pro` + `jspdf`) | Additional export formats; item drag-reorder |
| AG-UI SSE + conversation history + HITL interrupt/resume | |
| Conversation share links (`conversation_shares` + `/share/c/:token` view/ask + pin to owner reports; mint keeps prior links; 410 expiry/revoked UX) | Owner-set `expires_at` UI; rate limits; public report *view* links; guest accounts |
| Intent routing (conversational / suggest / analysis) + exact-question **evidence** reuse (re-critic + synth; thread_id rotate per ask) + live `data_prep` / `step_progress` | Cross-question result cache beyond exact reuse |
| Follow-up denylist without self-compare; STEP 0 preamble only on first analysis turn | |
| Stop agents (composer Stop + server cancel on disconnect) | |
| LangGraph checkpointer (Postgres / Memory) | |
| LangSmith tracing hooks (`LANGSMITH_*`, `@traceable` on prep/sandbox/synth) | AgentTrace UI step durations; OpenTelemetry collector export |
| Per-ask LLM usage metering (`usage/`: `llm_usage_runs` + `llm_usage_events`; factory proxies; fire-and-forget flush; `server_cost_usd` vs BYOK) | Prep/OCR metering scope; live provider price sync; quotas / plan limits |
| Admin Usage & COGS (`/admin/usage` + `GET /api/admin/usage/summary\|users\|runs`; path/model/user/ask tables) | Date-range filters; CSV export; drill-down to `llm_usage_events` |
| Rotating file logs (`logs/insight-flow.log`, `LOG_*` env) | Central log shipping / log UI |
| In-process API read cache for DB list/detail GETs (`api_read_cache`, `API_READ_CACHE_*`) | Shared Redis/multi-worker cache if API scales horizontally |
| Single-worker FastAPI + in-process LangGraph/AG-UI SSE; `Depends(get_db)` held for whole AG-UI stream; schedule poller in API lifespan; usage metering without quotas | **Scale/growth fixes** (`PROJECT-PROGRESS.md` → To fixes; AG-UI DB approach + local load-test rules in §11): **local-only load test first** (Docker Postgres, no Neon/LLM/Vercel soak); then short-lived sessions for prepare/persist; bound RAM per ask; ask concurrency semaphore; rate limits + plan quotas; poller off API replicas; Fluid maxDuration + Postgres checkpointer only; checkpoint + refresh-token purge; user-Postgres pool tuning |
| JWT-only `get_current_user` (`sub`/`email`/`name`/`is_admin` claims; no DB) + `/auth/me` profile cache | Access-token denylist for instant revoke before `exp` |
| Admin panel MVP (`/admin` + users + usage/COGS + feedback list/detail; `GET /api/admin/usage/*`; `GET/PATCH /api/admin/feedback` + `GET /api/admin/conversations/{id}`; `users.is_admin`; shadcn sidebar + tables) | More admin sections (ingestion, system health); promote-admin UI; usage date filters |
| Answer feedback (`response_feedback` + status new/reviewed/ignored + `POST /api/feedback/responses`; owned-chat footer; admin detail page with full conversation; stream message id = DB id) | Share-page feedback; thumbs; filters on status |
| Starter + follow-up suggestions | |
| Zero-dep first-run product tour (`users.product_tour_completed` + Settings replay; force-open picker + prepare preview sheet; `data-tour` anchors) | Drive real Prepare sheet from an attached/demo CSV; live Add to Report when charts exist |
| Terms acceptance (`TERMS_VERSION`, register checkbox, dashboard Accept/Reject gate) | Per-locale legal copy; audit log of accept/reject events |
| Feature-colocated unit tests (`app/<feature>/tests/`, incl. connectors quality suite) | Broader auth/isolation automated suite |
| Client Vitest unit tests (analysis query keys, chart-spec, conversation-documents, absolute-share-url, tour-card-position) | Broader frontend coverage for auth/share hooks and agui helpers |

---

## 19. Interview / explanation script (0 → 1)

Use this as a spoken outline.

### Level 0 — Elevator (30 seconds)

> InsightFlow is an agentic AI data analyst. Users upload a CSV or a native PDF and ask questions in plain English. CSVs go through a LangGraph pipeline (schema discovery, plan, HITL, sandboxed pandas, critic, charts). PDFs go through Markdown extraction, pgvector retrieval, and a cited synthesizer — both streamed live to Next.js over AG-UI.

### Level 1 — Architecture (2 minutes)

> It’s a monorepo: Next.js frontend and FastAPI backend, deployable as one Vercel project (Services: UI at `/`, API at `/api`). Neon gives us Postgres and private S3-compatible object storage, but auth is custom — short-lived JWT access tokens in memory and rotating refresh tokens in HTTP-only cookies. The analysis brain is LangGraph. The product chat path uses AG-UI server-sent events so the user sees each agent step and streamed tokens.

### Level 2 — Auth deep dive

> Register/login create a user with Argon2 password hashing, return a JWT, and set a refresh cookie whose raw value is never stored — only a hash. Access renewal is a client responsibility: shared single-flight `refreshAccessToken` is used by axios 401 retries, session bootstrap, and AG-UI preflight against `POST /auth/refresh`. Password reset uses Brevo SMTP (`SMTP_*` + `FROM_EMAIL`) and revokes all sessions after a successful reset. Staff access is a boolean `users.is_admin`; product routes stay JWT-only, while `/api/admin/*` re-checks the flag in Postgres. The `/admin` UI is a separate Next.js route group with its own sidebar.

### Level 3 — Data plane

> Uploads go to Neon Object Storage under `{user}/{doc}/{file}` with a documents row + JSON profile. CSVs use prepare-data (STEP 0 + columns + fills, cached `file_profile`). PDFs auto-index: PyMuPDF4LLM Markdown → Gemini OCR for scanned pages when `GOOGLE_API_KEY` is set → chunks → Gemini embeddings in `document_chunks` (pgvector); `rag_status` tracks readiness. A conversation can attach many CSVs **or** many PDFs (not mixed yet). CSV ask reuses the cached STEP 0 verdict and hands named DataFrames to the graph. PDF ask retrieves top-k chunks and synthesizes with page citations.

### Level 4 — Agents

> “Agents” here are specialized LangGraph nodes sharing `CsvQAState`, not autonomous peers. After discovery, an orchestrator LLM chooses tools (plan, pandas explore, optional critic) instead of a fixed five-step path. HITL approval only appears when estimated rows exceed the threshold. The explorer writes sandboxed pandas against in-memory frames. Postgres data sources power scheduled reports: a UTC poller (or run-now) runs read-only SQL per question and materializes a new Report. AG-UI streams synthesizer outside the graph; resume uses AG-UI `resume[]` + LangGraph `Command`.

### Level 5 — Frontend experience

> ChatShell is a thin orchestrator: attachments (`useChatAttachments`), ask/HITL (`useChatAsk` → `useAguiRun`), merged messages, and `ChatThread` / composer. Assistant bubbles use `AssistantMarkdown` (GFM) instead of plain text. Owned chats expose a **Feedback** footer on answers (not on share links) that posts to `/api/feedback/responses`; staff read those in `/admin/feedback`. Prepare sheet is analyst prep (context + columns + fills), not a full-table browser. A conversation can attach many CSVs; each ask sends `document_ids` and the agent cites which file(s)/columns it used. First login also gets a zero-dep spotlight tour (`ProductTourHost`) covering attach → prepare → ask → report; Settings can replay it.

### Level 6 — Tradeoffs / honesty

> DuckDB SQL connector exists but isn’t on the live path yet — pandas was enough for the CSV demo. Long-term preference memory and dedicated reports CRUD are still next. Critic, checkpointer, and HITL gates are on the live AG-UI path. Auth is SPA-style client gating today, not edge middleware enforcement.

---

## 20. Local run cheatsheet

```bash
# API — http://127.0.0.1:8000/api  (docs at /api/docs)
cd insight-flow-server
cp .env.example .env   # fill secrets
uv sync
uv run alembic upgrade head
uv run dev
# Or Docker (this folder only):
# docker compose up --build
# docker compose run --rm api alembic upgrade head
# RUN_MIGRATIONS=true docker compose up --build

# Web — local Node
cd insight-flow-client
cp .env.example .env.local
npm install
# ensure NEXT_PUBLIC_API_URL=http://localhost:8000/api
npm run dev
# Unit tests (Vitest): npm test   /   npm run test:watch
# Or Docker (this folder only; API must already be reachable):
# cp .env.example .env && docker compose up --build
```

**Dev test user (seeded in dev DB):** `test@insightflow.com` / `TestUser123!`

**Dev test Postgres (data-source connect dialog):** Docker container `insight-flow-test-pg` (`postgres:16-alpine`, host port **5433** → container 5432). Start: `docker run -d --name insight-flow-test-pg -e POSTGRES_USER=insight -e POSTGRES_PASSWORD=insightpass -e POSTGRES_DB=insight_demo -p 5433:5432 postgres:16-alpine`. Connect UI values: host `localhost`, port `5433`, database `insight_demo`, username `insight`, password `insightpass`, SSL mode `prefer`. Stop: `docker rm -f insight-flow-test-pg`. Re-seed (idempotent drop/create): `docker exec -i insight-flow-test-pg psql -U insight -d insight_demo < insight-flow-server/scripts/seed_test_postgres.sql`. Demo schema is a small commerce/SaaS model (**15 tables**): `regions`, `departments`, `employees`, `warehouses`, `customers`, `products`, `inventory_levels`, `orders`, `order_items`, `payments`, `shipments`, `subscriptions`, `product_reviews`, `support_tickets`, `ticket_messages` — FKs across org → customers → orders/payments/shipments/subs/tickets, plus inventory by warehouse. Rough row counts after seed: ~18 customers, 15 products, 25 orders, 52 line items, 24 payments, 14 subscriptions, 10 tickets.

**Promote an admin** (no UI yet): `UPDATE users SET is_admin = true WHERE email = 'you@example.com';` then log out/in (or refresh) and open `/admin`.

**Docker notes:**
- **No shared root compose / env / `vercel.json`.** Each app owns its `docker-compose.yml` and `.env`.
- **API:** Multi-stage `Dockerfile` — builder `ghcr.io/astral-sh/uv:python3.13-bookworm-slim`, runtime `python:3.13.11-slim-bookworm`; non-root `appuser` (UID 10001); `/api/health`; logs volume `api-logs`. Compose forces `API_HOST=0.0.0.0`. Settings load `insight-flow-server/.env` only. **Secrets / deploy keys** (`APP_*`, `API_*`, auth, Brevo SMTP `SMTP_*`/`FROM_EMAIL`, Neon `DATABASE_URL`/`DATABASE_URL_POOLED` + Object Storage `S3_ACCESS_KEY_ID`/`S3_SECRET_ACCESS_KEY`/`AWS_ENDPOINT_URL_S3`/`AWS_REGION`/`S3_BUCKET`, encryption, provider API keys) fail at boot if missing. **Product knobs** (default LLM, embeddings/RAG, HITL, critic/explorer retries, quality/file-profile, LangGraph checkpoint, API read cache, logging, LangSmith project/tracing flag, `TERMS_VERSION`) have Field defaults in `app/core/config.py` and need not appear in `.env` unless overriding. CORS allowlist is `APP_ENV`-dependent in `app/core/cors_origins.py` (not an env var).
- **API (Vercel Container):** Root Directory = `insight-flow-server`; uses `Dockerfile.vercel` (`$PORT`). Set project env `PORT=8000`. Do **not** set `RUN_MIGRATIONS=true` on every cold start.
- **Web:** Node 24 Alpine standalone; bake `NEXT_PUBLIC_*` from `insight-flow-client/.env`. Does **not** start the API. Deploy as its own Vercel/Next project with `NEXT_PUBLIC_API_URL=https://<backend-host>/api`.
- FastAPI mounts all routes under `/api` so local, Docker, and hosted deploys share one path shape. CORS allowlist is `APP_ENV`-dependent via `app/core/cors_origins.py` → `Settings.cors_origin_list`: production allows only `https://insight-flow-seven-theta.vercel.app` + `https://www.insightflow.deveshcse.com` + `https://insightflow.deveshcse.com` (exact origins, no trailing slash); non-production also allows localhost/`127.0.0.1:3000`. Refresh cookie is always `SameSite=None; Secure` (SPA and API are separate origins locally and in deploy). Set `APP_ENV=production` on the API deploy.

Minimum env to actually answer questions:

- `JWT_SECRET`
- `DATABASE_URL` (direct) + `DATABASE_URL_POOLED` (API pooler)
- `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`, `AWS_ENDPOINT_URL_S3`, `AWS_REGION`, `S3_BUCKET`
- At least one LLM path: server `GOOGLE_API_KEY` / `GROQ_API_KEY` / `OPENROUTER_API_KEY` / `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` / `MISTRAL_API_KEY`, **or** users paste keys in Settings (BYOK). `CREDENTIALS_ENCRYPTION_KEY` is required (no JWT fallback).
- Password-reset email: `SMTP_HOST` / `SMTP_PORT` / `SMTP_USER` / `SMTP_PASS` / `FROM_EMAIL` (Brevo SMTP; `FROM_EMAIL` must be a verified Brevo sender) + `PASSWORD_RESET_URL_BASE`
- Client reads `NEXT_PUBLIC_APP_URL` + `NEXT_PUBLIC_API_URL` from `.env` / `.env.local` (both optional; empty string if unset).

Product knobs (defaults in `app/core/config.py`; env override optional):

- CORS allowlist (`app/core/cors_origins.py`): production = deployed frontends only; other `APP_ENV` values also allow localhost
- `DEFAULT_LLM_PROVIDER=google` / `DEFAULT_LLM_MODEL=gemini-3.1-flash-lite`
- `EMBEDDING_MODEL=models/gemini-embedding-001` / `EMBEDDING_DIMENSIONS=768` / `PDF_RAG_TOP_K=8` / `PDF_RAG_MAX_TOOL_ROUNDS=4` / `PDF_OCR_ENABLED=true` / `PDF_OCR_MODEL=gemini-3.1-flash-lite` / `PDF_OCR_MAX_PAGES=40` / `QUESTION_SIMILARITY_THRESHOLD=0.975`
- `LANGGRAPH_CHECKPOINT=postgres` (or `memory`)
- `HITL_ENABLED=true` / `HITL_ROW_THRESHOLD=25000` (set `0` to always require AG-UI approval)
- `CRITIC_MAX_REVISIONS=0` (no explorer bounce by default) / `EXPLORER_MAX_RETRIES=1`
- `FILE_PROFILE_USE_LLM=true` / `FILE_PROFILE_ROWS_PER_CHUNK=250` / `FILE_PROFILE_MAX_PROMPT_CHARS=50000`
- `RUN_LEGACY_QUALITY_PIPELINE=false` / `QUALITY_USE_LLM=false` / `QUALITY_AUTO_APPLY_CONFIDENCE=0.8`
- Logging: `LOG_LEVEL=INFO` / `LOG_DIR=logs` / `LOG_FILE_MAX_MB=10` / `LOG_FILE_BACKUP_COUNT=5` → `insight-flow-server/logs/insight-flow.log`
- API read cache: `API_READ_CACHE_ENABLED=true` / `TTL=60` / `MAX_ENTRIES=2048` / `AUTH_USER_CACHE_TTL_SECONDS=60`

Optional LangSmith latency tracing:

- `LANGSMITH_TRACING=false` by default; set `true` + `LANGSMITH_API_KEY` (prefer Tracing Only `lsv2_tr_…`)
- `LANGSMITH_PROJECT=insight-flow-local` (default) / `LANGSMITH_WORKSPACE_ID` / `LANGSMITH_ENDPOINT`

---

## Quick glossary

| Term | Meaning here |
|------|----------------|
| **Agent** | A LangGraph node with a specialized job |
| **AG-UI** | Protocol + SSE events for live agent UIs |
| **PDF RAG** | Native PDF → Markdown pages → chunks + Gemini embeddings in pgvector → cited Q&A |
| **rag_status** | PDF index lifecycle: `indexing` / `ready` / `failed` / `needs_ocr` (OCR unavailable or failed) |
| **STEP 0** | Detectors + sample LLM rules → usable/ignored ranges (cached at column review) → slice → light prep |
| **analysis_status** | `ready` / `partial` / `blocked` — graph gate from STEP 0 |
| **data_handling** | Disclosure note: which ranges used/ignored and why |
| **QualitySignal / QualityDiagnosis** | Legacy detector path (opt-in); not the live gate |
| **data_quality_report** | Nested in `prep_profile`; mapped from LLM verdict (plus legacy fields when enabled) |
| **excluded_by_default** | Ambiguous destructive exclusions applied with a visible warning (overridable) |
| **Chart spec** | JSON description of a chart; frontend renders it |
| **Opaque token** | Random string; DB stores only its hash |
| **Sandbox** | Restricted exec environment for LLM-generated pandas |
| **forwardedProps** | AG-UI payload fields (`document_id`, `document_ids[]`, `conversation_id`) |
| **conversation_documents** | Junction table: many CSVs attached to one chat |
| **HITL / interrupt** | LangGraph pauses at `approval_gate`; AG-UI resume continues the thread |
| **Checkpointer** | Persists graph state by `thread_id` so interrupt/resume works |
| **API read cache** | In-process TTL map for user-scoped DB list/detail responses (`api_read_cache`) |
| **Auth user cache** | Short-TTL profile snapshot for `GET /auth/me` only |
| **JWT identity** | Protected routes trust signed access claims (`sub`/`email`/`is_admin`) until `exp` |
| **Admin** | Staff-only `/admin` UI + `/api/admin/*`; gated by `users.is_admin` (DB on API) |
| **Product tour** | Zero-dep dashboard spotlight (`data-tour`); optimistic `product_tour_completed` on Skip/Done then prefs PATCH; replay from Settings |
| **TERMS_VERSION** | Server setting; bump to force `needs_terms_acceptance` until Accept |
| **LangSmith** | Optional cloud traces for LangGraph/LLM latency (`LANGSMITH_TRACING`) |
| **llm_usage_runs / events** | Tabular per-ask COGS rollup + per-call detail (`app/usage/`; non-blocking) |

---

*Source of truth for explaining InsightFlow internals from first principles through the live product path. Follow the **Maintenance rule** at the top of this file — update matching sections whenever features or architecture change.*
