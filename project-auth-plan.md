# InsightFlow AI – Authentication & User Data Isolation

## 1. Overview

Authentication is a foundational requirement for InsightFlow AI because users will upload private documents, connect external databases, generate analytical reports, and maintain conversation history.

The application must ensure that every user can access only their own data.

We do not need a complex Role-Based Access Control (RBAC) system. The initial implementation will use a simple user authentication model with strict user-level data ownership.

### Objectives

- Allow users to register and authenticate.
- Support login and logout.
- Support forgot-password and reset-password workflows.
- Identify authenticated users across frontend and backend.
- Ensure documents and other resources belong to their respective owners.
- Prevent unauthorized access to another user's data.
- Isolate conversations, agent execution, memory, and reports by user.
- Store uploaded documents in private, user-scoped object storage.

---

# 2. Selected Architecture (Option B)

## 2.1 Decision Summary

| Concern | Decision |
|---|---|
| Auth implementation | **Custom auth routes on FastAPI** |
| Frontend role | Next.js auth UI only; talks to FastAPI (no Supabase Auth / Better Auth) |
| Tokens | **Access token + refresh token** |
| Password reset email | **Resend** |
| Database | **Supabase PostgreSQL** (single DB) |
| File storage | **Supabase Storage** (private, user-scoped) |
| Supabase Auth | **Not used** |
| Better Auth | **Not used** |

### Why this split?

- One auth system owned by the API (no parallel auth product).
- Supabase still provides free-tier **Postgres + Storage**.
- Next.js stays a client of the API for auth and app data.
- FastAPI remains the security boundary for identity and ownership.

**Important:** Custom auth routes do **not** remove per-request verification. Every protected FastAPI route must still:

1. Validate the access token.
2. Extract the authenticated `user_id`.
3. Enforce ownership on user-owned resources.

Never trust a `user_id` supplied by the frontend.

---

# 3. Technology Responsibilities

| Component | Technology | Responsibility |
|---|---|---|
| Frontend | Next.js | Auth UI (login/register/forgot/reset), store tokens, call API |
| Authentication API | FastAPI custom `/auth/*` routes | Register, login, logout, refresh, forgot/reset password |
| Password hashing | Passlib / Argon2 or bcrypt | Hash and verify passwords |
| Access token | Short-lived JWT | Authenticate API requests |
| Refresh token | Long-lived opaque token (DB-backed) | Issue new access tokens; revoke on logout/reset |
| Email | Resend | Password reset emails |
| Database | Supabase PostgreSQL | Users, refresh tokens, reset tokens, app tables |
| File storage | Supabase Storage | Private document objects (server-side via service role) |
| AI / agents | FastAPI + LangGraph | Protected analytical workflows |

### Official docs

- FastAPI security: https://fastapi.tiangolo.com/tutorial/security/
- Resend: https://resend.com/docs
- Supabase Database: https://supabase.com/docs/guides/database
- Supabase Storage: https://supabase.com/docs/guides/storage

---

# 4. Authentication Architecture

```mermaid
flowchart TD
    A[Next.js Auth UI] -->|POST /auth/*| B[FastAPI Auth Routes]
    B --> C[Supabase PostgreSQL]
    B -->|reset email| D[Resend]

    A -->|API + Bearer access token| E[Protected FastAPI Routes]
    E --> F[Verify access JWT]
    F --> G[Extract user_id]
    G --> H[Ownership checks]
    H --> I[App services]

    I --> J[Postgres app tables]
    I --> K[Supabase Storage]
```

## 4.1 End-to-end flow

1. User registers or logs in via Next.js forms.
2. Next.js calls FastAPI `/auth/register` or `/auth/login`.
3. FastAPI validates credentials, issues **access token** + **refresh token**.
4. Next.js stores tokens (see §5) and sends `Authorization: Bearer <access_token>` on API calls.
5. FastAPI verifies the access token on every protected route.
6. When the access token expires, Next.js calls `/auth/refresh` with the refresh token.
7. Logout revokes the refresh token server-side.
8. Forgot/reset password uses Resend + server-side reset tokens.

---

# 5. Token Design

## 5.1 Access token (JWT)

| Property | MVP decision |
|---|---|
| Type | Signed JWT |
| Lifetime | Short (e.g. 15 minutes) |
| Claims | `sub` (user id), `email`, `type=access`, `iat`, `exp`, `jti` optional |
| Transport | `Authorization: Bearer <access_token>` |
| Verification | FastAPI validates signature, `exp`, and `type` |

Access tokens are **stateless**. Do not put sensitive secrets in claims.

## 5.2 Refresh token

| Property | MVP decision |
|---|---|
| Type | Opaque random token (not a long-lived JWT preferred for MVP) |
| Storage | Hash stored in PostgreSQL (`refresh_tokens` table) |
| Lifetime | Longer (e.g. 7–30 days) |
| Rotation | Issue a new refresh token on each successful refresh; revoke the old one |
| Revocation | Logout, password reset, and explicit revoke delete/invalidate the row |

## 5.3 Frontend token handling (MVP)

- Store access + refresh tokens in memory and/or `localStorage` / secure client storage for the portfolio MVP.
- Prefer migrating to HTTP-only cookies later if XSS hardening becomes a priority.
- Never expose signing secrets or Supabase service role keys to the browser.
- Attach only the **access token** to normal API requests.
- Use the refresh token only with `/auth/refresh` (and clear both on logout).

## 5.4 Backend dependency

```python
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    token = credentials.credentials
    payload = verify_access_token(token)
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401)
    user = await users_repo.get_by_id(user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=401)
    return user
```

Illustrative only — use a real JWT library, algorithm allowlist, and secret from env.

---

# 6. Auth API Endpoints (FastAPI)

| Method | Endpoint | Auth required | Description |
|---|---|---|---|
| POST | `/auth/register` | No | Create account + return tokens |
| POST | `/auth/login` | No | Authenticate + return tokens |
| POST | `/auth/refresh` | Refresh token | Rotate tokens |
| POST | `/auth/logout` | Access (or refresh) | Revoke refresh token(s) |
| POST | `/auth/forgot-password` | No | Send reset email via Resend |
| POST | `/auth/reset-password` | Reset token | Set new password; revoke sessions |
| GET | `/auth/me` | Access token | Current user profile |

## 6.1 Register — `POST /auth/register`

Request:

```json
{
  "name": "Devesh Mishra",
  "email": "user@example.com",
  "password": "StrongPassword123!"
}
```

Behavior:

1. Validate email/password strength.
2. Reject duplicate emails.
3. Hash password (Argon2 or bcrypt).
4. Create `users` row in Supabase Postgres.
5. Create refresh token row.
6. Return access token, refresh token, and safe user profile.

## 6.2 Login — `POST /auth/login`

Behavior:

1. Look up user by email.
2. Verify password hash.
3. Reject inactive users.
4. Issue access + refresh tokens.
5. Return tokens + safe user profile.

Use generic error messages where needed to reduce account enumeration (`Invalid email or password`).

## 6.3 Refresh — `POST /auth/refresh`

Request:

```json
{
  "refresh_token": "..."
}
```

Behavior:

1. Hash/lookup refresh token.
2. Reject missing, expired, or revoked tokens.
3. Revoke the presented refresh token.
4. Issue new access + refresh tokens (rotation).

## 6.4 Logout — `POST /auth/logout`

Behavior:

1. Authenticate via access token when possible.
2. Revoke the current refresh token (body/header) and optionally all refresh tokens for the user.
3. Client discards both tokens.

## 6.5 Forgot password — `POST /auth/forgot-password`

Behavior:

1. Accept email.
2. If user exists, create a short-lived password reset token (hashed in DB).
3. Send email via **Resend** with a Next.js reset link containing the token.
4. Always return a generic message:

```json
{
  "message": "If an account exists with this email, password reset instructions have been sent."
}
```

## 6.6 Reset password — `POST /auth/reset-password`

Behavior:

1. Accept reset token + new password.
2. Validate token authenticity and expiry.
3. Update password hash.
4. Invalidate reset token.
5. Revoke all refresh tokens for that user.
6. Require login again (or optionally issue fresh tokens — MVP: require login).

---

# 7. User-Level Data Isolation

## 7.1 Core principle

Every user-owned resource must be associated with the authenticated user ID from the verified access token.

Example:

```sql
SELECT *
FROM documents
WHERE user_id = :authenticated_user_id;
```

A user must never access another user's data by changing IDs in the request.

## 7.2 Resources requiring ownership

| Resource | Ownership requirement |
|---|---|
| Documents | Each document belongs to one user |
| Storage objects | Object keys scoped to one user |
| Data Sources | Each connection belongs to one user |
| Conversations | Each conversation belongs to one user |
| Messages | Via owned conversation |
| Reports | Each report belongs to one user |
| Memories | Each memory belongs to one user |
| User Settings | Each config belongs to one user |
| Agent Threads | Each thread belongs to one user |
| Refresh tokens | Each token belongs to one user |

## 7.3 Ownership enforcement

Every protected endpoint must:

1. Verify access token.
2. Extract `user_id`.
3. Scope queries by that `user_id`.
4. Return `404` for inaccessible resources when appropriate.

```python
@router.get("/documents/{document_id}")
async def get_document(
    document_id: str,
    current_user=Depends(get_current_user),
):
    document = await document_service.get_by_id_for_user(
        document_id,
        current_user.id,
    )
    if not document:
        raise HTTPException(status_code=404)
    return document
```

---

# 8. Database Schema (Supabase PostgreSQL)

One database for auth tables and application tables.

## 8.1 Auth tables (app-owned)

```sql
CREATE TABLE users (
    id UUID PRIMARY KEY,
    email TEXT NOT NULL UNIQUE,
    name TEXT,
    password_hash TEXT NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE refresh_tokens (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash TEXT NOT NULL UNIQUE,
    expires_at TIMESTAMPTZ NOT NULL,
    revoked_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_refresh_tokens_user_id ON refresh_tokens(user_id);

CREATE TABLE password_reset_tokens (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash TEXT NOT NULL UNIQUE,
    expires_at TIMESTAMPTZ NOT NULL,
    used_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

Do **not** use Supabase `auth.users` for this design. Application `users` is the source of identity.

## 8.2 Application tables

| Table | Important fields |
|---|---|
| documents | id, user_id, filename, storage_bucket, storage_path, file_type, size_bytes |
| data_sources | id, user_id, name, type, connection_config |
| conversations | id, user_id, title, thread_id |
| messages | id, conversation_id, role, content |
| reports | id, user_id, conversation_id, title, content |
| memories | id, user_id, memory_type, content |
| user_settings | id, user_id, provider, model, preferences |

Example:

```sql
CREATE TABLE documents (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    filename VARCHAR(255) NOT NULL,
    storage_bucket TEXT NOT NULL,
    storage_path TEXT NOT NULL,
    file_type VARCHAR(50),
    size_bytes BIGINT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_documents_user_id ON documents(user_id);

CREATE UNIQUE INDEX idx_user_settings_user_id ON user_settings(user_id);
```

---

# 9. Document Storage (Supabase Storage only)

Use **Supabase Storage** for CSV/Excel/PDF uploads. Use the **service role key only on the FastAPI server**.

## Storage layout

Private bucket (e.g. `documents`):

```text
documents/
  {user_id}/
    {document_id}/
      original-filename.csv
```

## Upload flow (MVP)

1. Verify access token in FastAPI.
2. Validate file type/size.
3. Create `documents` row owned by `current_user.id`.
4. Upload object via Supabase Storage API using service role.
5. Persist `storage_bucket` + `storage_path`.
6. Process file only after ownership + storage write succeed (or compensate on failure).

## Storage rules

- Private bucket; no public user-document URLs.
- Do not trust client-supplied storage paths.
- Check Postgres ownership before download, delete, or signed URL creation.
- Signed URLs (if used) must be short-lived.
- Never ship `SUPABASE_SERVICE_ROLE_KEY` to Next.js.

---

# 10. LangGraph and AG-UI Isolation

1. Authenticate with access token.
2. Resolve conversation by `conversation_id` **and** `user_id`.
3. Load `thread_id` from that owned record only.
4. Run/resume LangGraph with that thread id.
5. Stream AG-UI events only for the authenticated execution.

Prefer PostgreSQL-backed LangGraph checkpoints on the same Supabase database when practical.

---

# 11. Security Requirements

## Authentication

- Hash passwords with Argon2 or bcrypt.
- Use a strong `JWT_SECRET` / signing key from env.
- Keep access tokens short-lived; rotate refresh tokens.
- Revoke refresh tokens on logout and password reset.
- Rate-limit register, login, refresh, and forgot-password.
- Generic responses for forgot-password.
- HTTPS in deployed environments.

## Authorization

- No RBAC in MVP.
- Protected routes require a valid access token.
- Derive `user_id` only from verified tokens.
- Enforce ownership in SQL queries.
- Never trust body/query `user_id`.

## Secrets

- `JWT_SECRET`, `RESEND_API_KEY`, `DATABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` are server-only.
- Do not log passwords, tokens, or secrets.

## API

- Explicit CORS origins.
- Validate payloads and upload size limits.
- Avoid leaking internal errors.

---

# 12. Backend API Structure

```text
/auth
    POST /register
    POST /login
    POST /refresh
    POST /logout
    POST /forgot-password
    POST /reset-password
    GET  /me

/documents
    POST   /
    GET    /
    GET    /{document_id}
    DELETE /{document_id}

/data-sources
    POST   /
    GET    /
    GET    /{source_id}
    DELETE /{source_id}

/conversations
    POST   /
    GET    /
    GET    /{conversation_id}
    DELETE /{conversation_id}

/reports
    GET    /
    GET    /{report_id}
    DELETE /{report_id}

/memory
    GET    /
    POST   /
    PATCH  /{memory_id}
    DELETE /{memory_id}

/settings
    GET    /
    PATCH  /
```

Public: auth register/login/refresh/forgot-password/reset-password + health.  
All other application routes require a valid access token.

---

# 13. Project Structure

```text
insight-flow/
├── insight-flow-client/                 # Next.js
│   ├── app/
│   │   ├── (auth)/
│   │   │   ├── login/
│   │   │   ├── register/
│   │   │   ├── forgot-password/
│   │   │   └── reset-password/
│   │   └── (protected)/
│   ├── lib/
│   │   ├── api.ts                       # API client + Bearer token
│   │   └── auth-storage.ts              # access/refresh token helpers
│   └── components/
│
├── insight-flow-server/                 # FastAPI (uv)
│   └── app/
│       ├── api/routes/
│       │   ├── auth.py
│       │   ├── documents.py
│       │   └── ...
│       ├── core/
│       │   ├── config.py
│       │   ├── security.py              # password hash, JWT, refresh helpers
│       │   └── dependencies.py          # get_current_user
│       ├── services/
│       │   ├── auth_service.py
│       │   ├── email_service.py         # Resend
│       │   └── storage.py               # Supabase Storage
│       ├── models/
│       ├── schemas/
│       └── db/
│
├── .env.example
├── project-plan.md
└── project-auth-plan.md
```

---

# 14. Seven-Day Plan (Auth-aware)

| Day | Scope |
|---|---|
| Day 1 | Users schema, register/login/refresh/logout, access+refresh tokens, `/auth/me`, Next.js auth UI |
| Day 2 | Forgot/reset via Resend, protected routes, ownership helpers, Supabase Storage uploads, CSV/Excel/PDF |
| Day 3 | MySQL/Postgres connectors with user-scoped records |
| Day 4 | LangGraph workflow with authenticated user context |
| Day 5 | Analysis, verification, visualizations, user-owned reports |
| Day 6 | Memory, AG-UI, conversation isolation, HITL |
| Day 7 | Auth/isolation/storage tests, deploy, docs |

Google OAuth and advanced account management can be postponed.  
Auth, token revocation, Storage isolation, and ownership cannot.

---

# 15. Acceptance Criteria

### Authentication

- [ ] User can register.
- [ ] User can log in and receive access + refresh tokens.
- [ ] User can refresh tokens; old refresh token is revoked.
- [ ] User can log out; refresh token no longer works.
- [ ] User can request password reset email (Resend).
- [ ] User can reset password; previous refresh tokens are invalid.
- [ ] Invalid credentials are rejected.
- [ ] Expired/invalid access tokens are rejected.
- [ ] Protected APIs reject unauthenticated requests.

### Data isolation

- [ ] User A can upload/retrieve their documents.
- [ ] User B cannot access User A's metadata, files, sources, conversations, reports, memories, or threads.
- [ ] Changing a resource ID does not bypass ownership checks.
- [ ] AG-UI streams are isolated by authenticated user/conversation.

### Storage

- [ ] Objects live under user-scoped paths in a private bucket.
- [ ] Service role key is never exposed to the client.
- [ ] Downloads/signed URLs require ownership checks.

---

# 16. Environment Variables

| Variable | Where | Purpose |
|---|---|---|
| `DATABASE_URL` | Server | Supabase Postgres (pooled OK for API) |
| `DATABASE_URL_DIRECT` | Server/migrations | Optional direct URL |
| `JWT_SECRET` | Server | Sign/verify access tokens |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | Server | Access token TTL |
| `JWT_REFRESH_TOKEN_EXPIRE_DAYS` | Server | Refresh token TTL |
| `RESEND_API_KEY` | Server | Password reset email |
| `EMAIL_FROM` | Server | From address for Resend |
| `PASSWORD_RESET_URL_BASE` | Server | Next.js reset page base URL |
| `NEXT_PUBLIC_SUPABASE_URL` | Server (Storage client) | Supabase project URL |
| `SUPABASE_SERVICE_ROLE_KEY` | Server only | Storage uploads/downloads |
| `SUPABASE_STORAGE_BUCKET` | Server | Private documents bucket |
| `NEXT_PUBLIC_API_URL` | Client | FastAPI base URL |
| `NEXT_PUBLIC_APP_URL` | Client | Frontend URL |

`NEXT_PUBLIC_SUPABASE_ANON_KEY` is **not required** for Option B if the browser never talks to Supabase directly. Storage goes through FastAPI.

---

# 17. Final Architectural Decisions

| Concern | Final decision |
|---|---|
| Auth style | Option B — custom FastAPI auth |
| Frontend | Next.js UI → FastAPI only |
| Tokens | Access JWT + DB-backed refresh token |
| Email | Resend |
| Database | Supabase PostgreSQL |
| File storage | Supabase Storage |
| Supabase Auth | Not used |
| Better Auth | Not used |
| RBAC | Not required |
| Authorization | User-level ownership on every protected resource |

## Final Decision

InsightFlow AI will implement **custom authentication on FastAPI** with **access and refresh tokens**, send password-reset mail through **Resend**, and use **Supabase only for PostgreSQL and private object storage**.

Next.js does not implement a second auth backend. FastAPI verifies access tokens on protected routes and enforces ownership before any document, storage object, conversation, report, memory, or agent thread is accessed.

**Fundamental rule:** A user can access only the resources that belong to their authenticated account.
