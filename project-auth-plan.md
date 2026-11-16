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

---

# 2. Authentication Technology

## 2.1 Selected Technology

**Better Auth – Official TypeScript Library**

Website: https://www.better-auth.com/

Documentation: https://www.better-auth.com/docs

Better Auth will handle authentication in the Next.js application.

We will not use unofficial Python ports or recently created third-party implementations for authentication.

### Why Better Auth?

- Official TypeScript ecosystem.
- Next.js integration.
- Built-in email/password authentication.
- Session management.
- Password reset functionality.
- OAuth support if needed later.
- Database integration.
- Extensible authentication architecture.

### Technology Responsibilities

| Component | Technology | Responsibility |
|---|---|---|
| Frontend | Next.js | Authentication UI |
| Authentication | Better Auth | Registration, login, logout, sessions |
| Auth persistence | PostgreSQL or SQLite | Users and sessions |
| Backend | FastAPI | Protected API endpoints |
| Token verification | JWT/JWKS or trusted session verification | Verify authenticated identity |
| Email | Resend | Password reset emails |

**Important architectural decision:** Better Auth and FastAPI are separate services. FastAPI must independently verify the user's identity. It must never trust a user ID supplied by the frontend.

---

# 3. Authentication Architecture

```mermaid
flowchart TD
    A[Next.js Frontend] --> B[Better Auth Client]
    B --> C[Better Auth Server]
    C --> D[Users and Sessions Database]

    A --> E[Protected API Requests]
    E --> F[FastAPI Backend]

    F --> G[Authentication Verification]
    G --> H[Extract Authenticated User ID]

    H --> I[Authorization / Ownership Check]
    I --> J[Application Services]

    J --> K[Documents]
    J --> L[Data Sources]
    J --> M[Conversations]
    J --> N[Reports]
    J --> O[Memory]
```

## 3.1 Authentication Flow

1. User opens the application.
2. User registers or logs in through the Next.js frontend.
3. Better Auth validates credentials.
4. Better Auth creates an authenticated session.
5. The frontend uses the authenticated session for subsequent requests.
6. FastAPI independently verifies the authentication credential.
7. FastAPI identifies the authenticated user.
8. Application services retrieve or modify only resources owned by that user.

### Backend Authentication Contract

FastAPI should expose a reusable authentication dependency:

```python
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    token = credentials.credentials

    payload = verify_jwt(token)

    user_id = payload.get("sub")

    if not user_id:
        raise HTTPException(status_code=401)

    user = await get_user_by_id(user_id)

    if not user:
        raise HTTPException(status_code=401)

    return user
```

This is illustrative pseudocode. The actual implementation must use a verified token issuer, signature, algorithm allowlist, issuer, audience, expiration, and key rotation strategy.

Alternatively, FastAPI can validate Better Auth sessions through a trusted shared session store or server-side verification mechanism.

**Decision:** Prefer short-lived signed JWT access tokens with a trusted JWKS verification mechanism for the separately deployed FastAPI backend, provided the official Better Auth JWT integration is configured and verified correctly.

Do not assume that a Better Auth session cookie is automatically a JWT.

---

# 4. Authentication Features and API Endpoints

We will implement five application-level authentication operations.

| Method | Endpoint | Description |
|---|---|---|
| POST | `/auth/register` | Register a new user |
| POST | `/auth/login` | Authenticate a user |
| POST | `/auth/logout` | Terminate the current session |
| POST | `/auth/forgot-password` | Request a password reset |
| POST | `/auth/reset-password` | Reset the account password |

These can be thin application routes or wrappers around Better Auth's official handlers. Password hashing, session creation, and reset-token validation should remain inside Better Auth.

## 4.1 Registration

**Endpoint:** `POST /auth/register`

Expected behavior:

1. Accept name, email, and password.
2. Validate input.
3. Check email uniqueness.
4. Hash the password securely through Better Auth.
5. Create the user account.
6. Create the appropriate session if supported by the configured flow.
7. Return the authenticated session or account response.

Example request:

```json
{
  "name": "Devesh Mishra",
  "email": "user@example.com",
  "password": "StrongPassword123!"
}
```

## 4.2 Login

**Endpoint:** `POST /auth/login`

Expected behavior:

1. Accept email and password.
2. Validate credentials.
3. Create an authenticated session.
4. Return the session or issue the configured authentication credential.
5. Allow access to protected application routes.

## 4.3 Logout

**Endpoint:** `POST /auth/logout`

Expected behavior:

1. Identify the current authenticated session.
2. Invalidate the session.
3. Clear the relevant authentication cookie or client session.
4. Return a successful logout response.

## 4.4 Forgot Password

**Endpoint:** `POST /auth/forgot-password`

Expected behavior:

1. Accept the user's email.
2. Generate a secure, time-limited password reset token through Better Auth.
3. Send a password reset email using Resend.
4. Return a generic response regardless of whether the email exists.

The response must not reveal whether an email address is registered.

Example response:

```json
{
  "message": "If an account exists with this email, password reset instructions have been sent."
}
```

## 4.5 Reset Password

**Endpoint:** `POST /auth/reset-password`

Expected behavior:

1. Accept the reset token and new password.
2. Validate token authenticity and expiration.
3. Update the password securely.
4. Invalidate the reset token.
5. Invalidate existing sessions where appropriate.
6. Require the user to authenticate again if the session was revoked.

---

# 5. User-Level Data Isolation

## 5.1 Core Principle

Every user-owned resource must be associated with an authenticated user ID.

The backend must derive the user ID from verified authentication context, not from frontend input.

For example:

**Users**

| id | email |
|---|---|
| user_101 | user1@example.com |
| user_102 | user2@example.com |

**Documents**

| id | user_id | filename |
|---|---|---|
| doc_001 | user_101 | sales.csv |
| doc_002 | user_101 | report.pdf |
| doc_003 | user_102 | customers.xlsx |

When User 101 requests documents, the backend should retrieve only records associated with `user_101`.

```sql
SELECT *
FROM documents
WHERE user_id = :authenticated_user_id;
```

A user must never be able to access another user's documents by changing a document ID in the request.

## 5.2 Resources Requiring Ownership

Every user-specific resource must have ownership enforced.

| Resource | Ownership requirement |
|---|---|
| Documents | Each document belongs to one user |
| Data Sources | Each connection belongs to one user |
| Conversations | Each conversation belongs to one user |
| Messages | Accessible only through an owned conversation |
| Reports | Each report belongs to one user |
| Memories | Each memory belongs to one user |
| User Settings | Each configuration belongs to one user |
| Agent Threads | Each thread belongs to one user |

For messages, ownership can be enforced through the parent conversation rather than duplicating `user_id` on every message. If a separate `user_id` is stored, it must be checked for consistency.

## 5.3 Ownership Enforcement

Every protected backend endpoint must:

1. Authenticate the request.
2. Extract the verified user ID.
3. Retrieve the requested resource.
4. Check resource ownership.
5. Perform the requested operation only if ownership is valid.

Example:

```python
@router.get("/documents/{document_id}")
async def get_document(
    document_id: str,
    current_user = Depends(get_current_user),
):
    document = await document_service.get_by_id(document_id)

    if not document or document.user_id != current_user.id:
        raise HTTPException(status_code=404)

    return document
```

Prefer including ownership in the database query itself:

```sql
SELECT *
FROM documents
WHERE id = :document_id
  AND user_id = :authenticated_user_id;
```

This reduces the risk of accidentally accessing a resource before checking ownership.

Return `404` for inaccessible resources where appropriate to avoid exposing their existence.

---

# 6. Database Schema Updates

The application database will contain authentication-related tables and user-owned application tables.

## 6.1 Authentication Tables

Better Auth will manage its own user, session, account, and verification-related tables according to its schema.

Do not manually duplicate these tables unless the official integration requires custom fields.

Typical entities include:

- user
- session
- account
- verification

## 6.2 Application Tables

The application will maintain its own domain tables.

| Table | Important fields |
|---|---|
| documents | id, user_id, filename, file_path, file_type |
| data_sources | id, user_id, name, type, connection_config |
| conversations | id, user_id, title, thread_id |
| messages | id, conversation_id, role, content |
| reports | id, user_id, conversation_id, title, content |
| memories | id, user_id, memory_type, content |
| user_settings | id, user_id, provider, model, preferences |

Use foreign keys to reference the Better Auth user table.

Example:

```sql
CREATE TABLE documents (
    id UUID PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES "user"(id),
    filename VARCHAR(255) NOT NULL,
    file_path TEXT NOT NULL,
    file_type VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_documents_user_id
ON documents(user_id);
```

The example assumes PostgreSQL and a Better Auth user ID represented as text. The actual column types must match the generated Better Auth schema.

## 6.3 Unique Constraints

For user-specific settings and similar one-to-one records:

```sql
CREATE UNIQUE INDEX idx_user_settings_user_id
ON user_settings(user_id);
```

This ensures that each user has only one primary settings record.

---

# 7. Document and File Storage Security

Document ownership must be enforced at both the database and file-storage levels.

A database record containing `user_id` does not automatically make the underlying file private.

## Storage Structure

Use a user-scoped storage structure:

```text
storage/
    users/
        user_101/
            documents/
                sales.csv
                report.pdf

        user_102/
            documents/
                customers.xlsx
```

For production deployment, private object storage is preferable.

Requirements:

- Never expose private documents through public URLs.
- Do not trust filenames or storage paths supplied by clients.
- Generate internal storage identifiers.
- Resolve file access through authenticated backend endpoints.
- Check document ownership before reading, downloading, deleting, or processing a file.
- Use short-lived signed URLs only when necessary.
- Prevent path traversal.
- Avoid placing uploaded files in publicly served frontend directories.

For the portfolio MVP, local private storage can be sufficient if the hosting environment supports persistent storage. Otherwise, use private object storage.

---

# 8. LangGraph and AG-UI User Isolation

Authentication must extend to agent execution.

An authenticated user must not be able to access another user's conversation or LangGraph checkpoint state.

## 8.1 Conversation Ownership

Each conversation must contain:

- `conversation_id`
- `user_id`
- `thread_id`

The backend should resolve the conversation using both the conversation identifier and authenticated user ID.

## 8.2 LangGraph Thread Isolation

For every agent execution:

1. Authenticate the request.
2. Resolve the requested conversation.
3. Verify conversation ownership.
4. Retrieve its associated LangGraph thread ID.
5. Execute the graph using that thread ID.

Example:

```python
config = {
    "configurable": {
        "thread_id": conversation.thread_id
    }
}
```

The thread ID must come from a verified database record, not directly from an untrusted client request.

## 8.3 AG-UI Authentication

AG-UI connections must also be authenticated.

Requirements:

- Verify the user before starting agent execution.
- Associate the execution with an owned conversation.
- Validate ownership before resuming interrupted workflows.
- Do not expose another user's agent events.
- Do not allow clients to resume another user's workflow using a guessed thread ID.
- Scope streaming connections to the authenticated execution.

---

# 9. Security Requirements

The following requirements are mandatory.

## Authentication

- Use official Better Auth.
- Use secure password hashing provided by the authentication library.
- Use secure, HTTP-only cookies where cookie-based sessions are used.
- Configure `Secure` and appropriate `SameSite` attributes.
- Use HTTPS in deployed environments.
- Validate token signatures and claims when using JWT.
- Apply rate limiting to login, registration, and password reset.
- Prevent account enumeration through authentication responses.
- Invalidate sessions on logout and password reset as appropriate.

## Authorization

- No RBAC in the initial version.
- Every protected route must require authentication.
- Derive user IDs from verified credentials.
- Enforce ownership at the database query level.
- Never trust `user_id` supplied in request bodies.
- Protect document downloads and file processing.
- Validate ownership before accessing LangGraph threads.

## API Security

- Configure CORS with explicit trusted origins.
- Protect cookie-authenticated endpoints against CSRF.
- Validate request payloads.
- Apply request size limits.
- Avoid returning sensitive internal errors.
- Do not log passwords, tokens, API keys, or database credentials.

## AI and Provider Configuration

- Store provider API keys securely.
- Never expose API keys in frontend responses.
- Associate provider configurations with the owning user.
- Avoid sending confidential documents or database credentials to external LLM providers.
- Use synthetic data for public demonstrations.

---

# 10. Updated Backend API Structure

```text
/auth
    POST /register
    POST /login
    POST /logout
    POST /forgot-password
    POST /reset-password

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

All application routes other than explicitly public authentication operations must require authenticated access.

The authentication routes may be implemented by Better Auth itself rather than duplicated in FastAPI.

---

# 11. Updated Project Structure

```text
insightflow-ai/
│
├── frontend/
│   ├── app/
│   │   ├── (auth)/
│   │   │   ├── login/
│   │   │   ├── register/
│   │   │   ├── forgot-password/
│   │   │   └── reset-password/
│   │   │
│   │   ├── (protected)/
│   │   │   ├── dashboard/
│   │   │   ├── data-sources/
│   │   │   ├── analyst/
│   │   │   ├── reports/
│   │   │   ├── memory/
│   │   │   └── settings/
│   │   │
│   │   └── api/
│   │
│   ├── lib/
│   │   ├── auth.ts
│   │   └── auth-client.ts
│   │
│   └── components/
│
├── backend/
│   └── app/
│       ├── api/
│       │   ├── routes/
│       │   └── agui/
│       │
│       ├── core/
│       │   ├── security.py
│       │   ├── dependencies.py
│       │   └── config.py
│       │
│       ├── middleware/
│       │   └── authentication.py
│       │
│       ├── agents/
│       ├── workflows/
│       ├── connectors/
│       ├── memory/
│       ├── services/
│       ├── models/
│       └── schemas/
│
└── README.md
```

---

# 12. Updated Seven-Day Implementation Plan

Authentication must be implemented early because every subsequent module depends on user identity and ownership.

| Day | Updated implementation scope |
|---|---|
| Day 1 | Project setup, Better Auth integration, registration, login, logout, FastAPI authentication verification |
| Day 2 | Forgot/reset password, protected routes, user-level data ownership, CSV/Excel/PDF ingestion |
| Day 3 | MySQL/PostgreSQL connectors with user-scoped data source records |
| Day 4 | LangGraph multi-agent workflow with authenticated user context |
| Day 5 | Analysis, verification, visualizations, and user-owned reports |
| Day 6 | User-specific memory, AG-UI, conversation isolation, human approval |
| Day 7 | Authentication and isolation testing, integration testing, deployment, documentation |

If time becomes constrained, Google OAuth, email verification, and advanced account management can be postponed.

Authentication and resource isolation cannot be postponed.

---

# 13. Authentication and Data Isolation Acceptance Criteria

The implementation is complete when the following tests pass.

### Authentication

- [ ] A user can register.
- [ ] A user can log in.
- [ ] A user can log out.
- [ ] A user can request a password reset.
- [ ] A user can reset their password.
- [ ] Invalid credentials are rejected.
- [ ] Expired or invalid authentication credentials are rejected.
- [ ] Protected APIs reject unauthenticated requests.

### Data Isolation

- [ ] User A can upload and retrieve their documents.
- [ ] User B cannot retrieve User A's documents.
- [ ] User B cannot download User A's files.
- [ ] User B cannot access User A's database connection records.
- [ ] User B cannot retrieve User A's conversations.
- [ ] User B cannot access User A's reports.
- [ ] User B cannot access User A's saved memories.
- [ ] User B cannot access User A's LangGraph thread.
- [ ] Modifying a resource ID in a request does not bypass ownership validation.
- [ ] AG-UI execution and streaming are isolated by authenticated user and conversation.

---

# 14. Final Architectural Decisions

| Concern | Final decision |
|---|---|
| Authentication framework | Official Better Auth |
| Authentication language | TypeScript |
| Authentication location | Next.js |
| AI backend | FastAPI |
| Backend identity verification | Signed JWT/JWKS or trusted session verification |
| Registration | Supported |
| Login | Supported |
| Logout | Supported |
| Forgot password | Supported |
| Reset password | Supported |
| RBAC | Not required |
| User roles | Not required |
| Resource authorization | User-level ownership |
| Document isolation | `user_id` ownership |
| Conversation isolation | `user_id` + verified thread association |
| Memory isolation | User-specific records |
| File storage | Private, user-scoped storage |
| Email provider | Resend |
| Authentication database | Shared or separately configured relational persistence, depending on deployment |

## Final Decision

InsightFlow AI will use the official Better Auth TypeScript library for authentication, with FastAPI independently verifying authenticated requests.

There will be no RBAC or complex permission system in the initial version.

Every user-owned resource will be associated with an authenticated user ID, and every backend operation will enforce ownership before accessing that resource.

**The fundamental security rule is: A user can access only the documents, data sources, conversations, reports, memories, and agent execution contexts that belong to their authenticated account.**