# AI Teacher — PHASE 01C SECURITY REVIEW REPORT

**Project:** AI Teacher (Sarvesh Software Solutions)
**Repository:** `D:\AI_assistent\AIteacher`
**Phase Audited:** Phase 01C — Authentication and Authorization
**Audit Type:** Read-only security audit (no source modifications)
**Auditor:** Cline
**Date:** 12/24/2026
**Working Directory:** `D:\AI_assistent\AIteacher`

---

## 1. Executive Summary

This is an independent, read-only security audit of the Phase 01C Authentication and Authorization implementation. The audit inspected the approved Phase 00B production architecture, the Phase 01C completion report, and the actual source code under `D:\AI_assistent\AIteacher\backend`.

**Overall determination: DO NOT APPROVE.**

The implementation contains multiple CRITICAL and HIGH-severity findings. Most significantly:

1. **The application cannot start.** `backend/app.py` imports `from backend.config import config`, but `backend/config.py` defines only module-level constants and has no `config` object. This raises `ImportError` at import time, so the FastAPI app — and every auth endpoint — is non-functional and could not be validated at runtime.
2. **Tokens are not stored in HTTP-only cookies.** Login and refresh return access and refresh tokens in plain JSON response bodies. There are no `Set-Cookie` headers and no `HttpOnly`, `Secure`, or `SameSite` cookie attributes. This directly contradicts the Phase 00B architecture, which mandates HTTP-only secure cookies to prevent XSS token theft.
3. **A refresh token can be used as an access token.** Tokens carry no `type` claim, and `decode_token` performs no token-type discrimination. A refresh token presented in an `Authorization: Bearer` header authenticates the user successfully, granting full authenticated access.
4. **No refresh-token rotation, revocation, or reuse detection.** The refresh endpoint re-issues the same refresh token, there is no refresh-token table/blacklist, and logout does not invalidate anything. Theft of a refresh token yields access until its 7-day expiry with no recovery path.

Additional significant issues include duplicate SQLAlchemy engines/session factories, an Alembic configuration disconnected from the model metadata (`target_metadata = None`), no CSRF protection, no password-length validation, account-enumeration information leakage via distinct status codes/messages, no role-hierarchy enforcement, no server-side user isolation, and no rate limiting on auth endpoints.

Because the code could not be executed (no working Python interpreter exists in this environment — see Section 8), all findings are based on static source inspection. Runtime behavior was not verified.

---

## 2. Files Inspected

The following documents were reviewed:

| Document | Status |
|----------|--------|
| `PHASE_00B_PRODUCTION_ARCHITECTURE.md` | Present and inspected |
| `PHASE_01A_BACKEND_FOUNDATION_REPORT.md` | Present and inspected |
| `PHASE_01B_DATABASE_IMPLEMENTATION_REPORT.md` | **MISSING** (not found in repository) |
| `PHASE_01C_AUTHENTICATION_REPORT.md` | Present and inspected |

The following source files were inspected (all under `D:\AI_assistent\AIteacher\backend\`):

- `app.py` — FastAPI application entry point
- `config.py` — Application, database, and security settings
- `db.py` — SQLAlchemy engine, session factory, `get_db()`
- `auth.py` — `AuthService` (register_user, login_user)
- `core/database.py` — Declarative `Base`, engine, `SessionLocal`, `get_db()`
- `core/__init__.py`
- `models/user.py` — SQLAlchemy `User`, `Role` models
- `schemas/user.py` — Pydantic user/token schemas
- `crud/user.py` — User CRUD (`get_user_by_email`, `get_user`, `create_user`, `authenticate_user`)
- `utils/security.py` — bcrypt hashing, JWT create/decode
- `middleware/auth.py` — `oauth2_scheme`, `get_current_user`, `get_current_active_user`, `require_role`
- `api/v1/auth.py` — Auth endpoints (register, login, me, refresh)
- `api/v1/router.py` — v1 router (auth inclusion, health)
- `alembic/alembic.ini` — Alembic configuration (hardcoded DB URL)
- `alembic/env.py` — Alembic environment (`target_metadata = None`)
- `alembic/versions/001_initial_schema.py` — Initial migration
- `tests/test_auth.py` — Authentication tests
- `tests/test_basic.py` — Basic backend tests
- `tests/test_db_connectivity.py` — Database connectivity tests
- `.env.example` — Environment template
- `requirements.txt` — Dependencies

Package markers (`__init__.py`) were also noted for `api`, `api/v1`, `crud`, `models`, `schemas`, `utils`, `middleware`.

**Note:** `backend/api/__init__.py` does not exist on disk (read returned ENOENT), despite being listed in the Phase 01C report. `backend/api/v1/__init__.py` exists.

## 3. Authentication Architecture Findings

### Comparison against Phase 00B architecture

Phase 00B ("Secure Authentication Design") requires:
- HTTP-only, Secure cookies for authentication tokens (inaccessible to JavaScript)
- CSRF protection (double-submit cookie or middleware)
- Short-lived access tokens (15 min); refresh tokens in HttpOnly cookies (7 days); token rotation on each use
- Token blacklisting / revocation on logout
- Cookie config: `HttpOnly; Secure; SameSite=Strict; Path=/api`

### Mismatches identified

| # | Phase 00B requirement | Actual implementation | Mismatch |
|---|----------------------|----------------------|----------|
| 1 | Tokens in HTTP-only Secure cookies | Tokens returned in JSON body; no `Set-Cookie` at all | **Mismatch** |
| 2 | `HttpOnly; Secure; SameSite` cookie attributes | No cookies set; no attributes configured | **Mismatch** |
| 3 | Cookie `Path=/api`, explicit expiry | No cookie path/expiry settings | **Mismatch** |
| 4 | CSRF protection for state-changing requests | None implemented | **Mismatch** |
| 5 | Refresh-token rotation on each use | Same refresh token re-returned; no rotation | **Mismatch** |
| 6 | Token blacklisting / revocation on logout | No blacklist table; no logout endpoint; no revocation | **Mismatch** |

### Verified behaviors

- **Authorization bearer headers supported:** `OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")` is configured in `middleware/auth.py:17` and used by `get_current_user`. Protected endpoints (`/me`, `/refresh`) require a bearer JWT. (Partially matches architecture, but see AUTH-04 below.)
- **Access token expiry:** 15 minutes (`ACCESS_TOKEN_EXPIRE_MINUTES=15`) — matches Phase 00B.
- **Refresh token expiry:** 7 days (`REFRESH_TOKEN_EXPIRE_DAYS=7`) — matches Phase 00B.
- **JWT algorithm:** HS256, validated via `jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])` in `utils/security.py:49`.
- **JWT signature validation:** Performed (correct key and algorithm).
- **Expiration handling:** `exp` claim set on both token types (`utils/security.py:29-32,41`); `jwt.decode` rejects expired tokens (returns `None` on `JWTError`).
- **Invalid-token handling:** `decode_token` returns `None` for any `JWTError`, which `get_current_user` converts to a 401 `Could not validate credentials` (`middleware/auth.py:38-51`).

### Authentication findings

**AUTH-01 — HIGH — Application cannot start (import error)**
- **File/function:** `backend/app.py:6` (`from backend.config import config`); `backend/config.py`
- **Evidence:** `config.py` defines only module-level constants (`APP_NAME`, `SECRET_KEY`, etc.). There is no `config` object/instance in the module. `app.py:6` attempts `from backend.config import config`, which raises `ImportError: cannot import name 'config' from 'backend.config'`.
- **Impact:** The FastAPI application object cannot be constructed. The server cannot start and no auth endpoint is reachable. Runtime validation of all security controls is impossible from this code state.
- **Recommendation:** Either instantiate a settings object named `config` in `config.py` (e.g., a pydantic `Settings` instance) and import it, or change `app.py` to import the module-level constants directly.

**AUTH-02 — CRITICAL — Access and refresh tokens are not stored in HTTP-only cookies**
- **File/function:** `backend/api/v1/auth.py` — `login` (lines 29-33), `refresh_token` (lines 42-79); `backend/auth.py:51-54` (`login_user` returns tokens in a dict)
- **Evidence:** `login` returns `{"access_token": ..., "refresh_token": ..., "token_type": "bearer"}` in the response body (no `Response.set_cookie` calls anywhere in the codebase). `refresh_token` accepts `refresh_token: str` as a body parameter and returns the tokens in JSON. There are zero `Set-Cookie` headers, and no `HttpOnly`, `Secure`, or `SameSite` settings anywhere.
- **Impact:** Tokens are accessible to JavaScript running in the frontend (localStorage-style storage), making them trivially stealable via XSS. This is the exact vulnerability Phase 00B sought to eliminate. Immediate compromise risk.
- **Recommendation:** Set access and refresh tokens via `Set-Cookie` with `HttpOnly`, `Secure`, `SameSite=Strict` (or Lax), explicit `Path`, and `Expires`/`Max-Age`; read tokens from cookies on the server side, never return them in JSON bodies.

**AUTH-03 — MEDIUM — No CSRF protection for cookie-authenticated state-changing requests**
- **File/function:** `backend/api/v1/auth.py` (`register`, `login`, `refresh_token`); `backend/app.py` (CORS middleware only)
- **Evidence:** No CSRF middleware (e.g., `fastapi-csrf-middleware`), no double-submit cookie pattern, and no `SameSite=Strict` cookies exist. `app.py` configures `CORSMiddleware` with `allow_origins=["*"]` and `allow_credentials=True`, which is itself an insecure combination (credentials with wildcard origins).
- **Impact:** If cookie-based auth is introduced, state-changing endpoints (login, refresh) would be vulnerable to cross-site request forgery.
- **Recommendation:** Add CSRF protection (double-submit cookie or middleware) and fix CORS to not combine `allow_credentials=True` with `allow_origins=["*"]`.

**AUTH-04 — CRITICAL — Refresh tokens are accepted as access tokens (no token-type separation)**
- **File/function:** `backend/utils/security.py` (`create_access_token`, `create_refresh_token`, `decode_token`); `backend/middleware/auth.py:29-51` (`get_current_user`)
- **Evidence:** Both token types carry only `sub` (and `user_id` for access) plus `exp`; there is no `type`/`token_type` claim to distinguish them. `decode_token` validates only signature/expiry. `get_current_user` decodes any bearer JWT, extracts `sub`, and loads the user — it never checks whether the token is an access token. A refresh token presented in `Authorization: Bearer <refresh_token>` authenticates successfully.
- **Impact:** A stolen refresh token grants full authenticated access to all protected endpoints (e.g., `/me`), not just token refresh. Violates separation of access and refresh tokens required by Phase 00B.
- **Recommendation:** Add a `type` claim (`"access"` / `"refresh"`) at creation; validate the expected type in `decode_token`/auth dependency based on usage context; reject a refresh token used as a bearer access token.

**AUTH-05 — MEDIUM — No issuer (`iss`) or audience (`aud`) validation**
- **File/function:** `backend/utils/security.py:46-52` (`decode_token`)
- **Evidence:** `jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])` is called with no `issuer` or `audience` parameters. Tokens contain no `iss` or `aud` claims.
- **Impact:** Tokens issued by other services or for other audiences could be accepted if they share the signing key. No multi-tenant/service isolation.
- **Recommendation:** Add `issuer` and `audience` claims at issuance and validate them on decode (where applicable to the deployment topology).

**AUTH-06 — MEDIUM — Weak hardcoded default `SECRET_KEY`**
- **File/function:** `backend/config.py:32`; `.env.example:24`
- **Evidence:** `SECRET_KEY = os.getenv("SECRET_KEY", "changeme-in-production-please-set-secret-key")`. The default is a predictable, well-known placeholder. JWT signing depends entirely on this secret.
- **Impact:** If deployed without overriding `SECRET_KEY`, an attacker can forge arbitrary JWTs (access and refresh) and impersonate any user.
- **Recommendation:** Remove the insecure default or fail startup if `SECRET_KEY` equals the placeholder/unset; require a strong, randomly generated secret via environment variable.

**AUTH-07 — LOW — Inconsistent token-expiry configuration access**
- **File/function:** `backend/utils/security.py:40` (`create_refresh_token` reads `REFRESH_TOKEN_EXPIRE_DAYS` via `os.getenv`); `backend/auth.py:44` and `backend/api/v1/auth.py:70` (read `ACCESS_TOKEN_EXPIRE_MINUTES` via `os.getenv`); `backend/utils/security.py:25-34` (`create_access_token` uses imported `ACCESS_TOKEN_EXPIRE_MINUTES`)
- **Evidence:** Expiry values are read inconsistently — sometimes from the imported config constant, sometimes re-read from `os.environ` at call time.
- **Impact:** Configuration drift risk; changes to env vars may not apply uniformly across token-creation paths.
- **Recommendation:** Use the imported config constants consistently in all token-creation paths.

**AUTH-08 — INFORMATIONAL — Access (15 min) and refresh (7 day) lifetimes match Phase 00B**
- Verified: `ACCESS_TOKEN_EXPIRE_MINUTES=15`, `REFRESH_TOKEN_EXPIRE_DAYS=7` in `config.py:34-35`. (Positive finding; no remediation required.)


## 4. Refresh-Token Lifecycle Findings

The refresh-token lifecycle is substantially unimplemented. Statuses below distinguish implemented/verified, implemented-but-untested, partially implemented, and not implemented.

| Lifecycle requirement | Status | Evidence |
|----------------------|--------|----------|
| Refresh-token issuance at login | Implemented (untested) | `auth.py:49` creates `create_refresh_token(data={"sub": user.email})`; returned in login response (`api/v1/auth.py:52`) |
| Refresh-token rotation on each use | **Not implemented** | `refresh_token` endpoint returns the *same* refresh token unchanged (`api/v1/auth.py:78`: `"refresh_token": refresh_token`) |
| Previous refresh-token invalidation | **Not implemented** | No old-token invalidation; no refresh-token storage table |
| Refresh-token reuse detection | **Not implemented** | No `jti` tracking, no one-time-use flag, no replay detection |
| Session revocation / logout | **Not implemented** | No logout endpoint; no token blacklist/revocation table; no server-side session tracking |
| Expiration validation | Implemented (untested) | `decode_token` validates `exp` via `jwt.decode`; expired tokens return `None` |
| Refresh token not accepted as access token | **Not implemented** | See AUTH-04; no `type` discrimination |
| Handling of concurrent refresh requests | **Not implemented** | No locking, no token-family tracking, no race handling for simultaneous refreshes |

### Refresh-token lifecycle findings

**REF-01 — CRITICAL — No refresh-token rotation; same token re-issued on every refresh**
- **File/function:** `backend/api/v1/auth.py:42-79` (`refresh_token` endpoint)
- **Evidence:** The endpoint validates the refresh token, then returns `"refresh_token": refresh_token` — the identical token string — alongside a new access token. No new refresh token is generated and the old one is not invalidated.
- **Impact:** A refresh token is long-lived (7 days) and reusable indefinitely. Theft provides uninterrupted access for the full window. Contradicts Phase 00B "token rotation on each use."
- **Recommendation:** Issue a new refresh token on each successful refresh, invalidate/revoke the prior token (via `jti` blacklist or token-family chain), and store issued refresh tokens server-side.

**REF-02 — HIGH — No refresh-token revocation / session revocation**
- **File/function:** `backend/api/v1/auth.py`; database schema (`alembic/versions/001_initial_schema.py`)
- **Evidence:** There is no `refresh_tokens` table, no token-blacklist table, and no logout/revoke endpoint. The Phase 01C report itself lists "Token blacklisting: Not implemented" as an outstanding decision.
- **Impact:** Compromised refresh tokens cannot be invalidated; users cannot be forcibly logged out; stolen tokens remain valid until expiry.
- **Recommendation:** Add a `refresh_tokens` table (token `jti`, user_id, expires_at, revoked flag) and a `/auth/logout` endpoint that revokes the current token family.

**REF-03 — HIGH — No refresh-token reuse/replay detection**
- **File/function:** `backend/api/v1/auth.py:42-79`; `backend/utils/security.py`
- **Evidence:** Refresh tokens are stateless JWTs with no `jti`, no usage counter, and no server-side record. A captured refresh token can be replayed any number of times until expiry.
- **Impact:** Replay attacks succeed; no detection of token theft.
- **Recommendation:** Include `jti` in refresh tokens, store issued `jti` server-side, mark used/revoked `jti`, and reject repeats.

**REF-04 — MEDIUM — No handling of concurrent refresh requests**
- **File/function:** `backend/api/v1/auth.py:42-79`
- **Evidence:** No locking, no token-family/rotation counter, no race-condition handling. Concurrent refresh requests with the same token would both succeed and both receive new access tokens.
- **Impact:** Parallel refreshes can produce multiple valid access tokens from one refresh token, weakening single-session semantics.
- **Recommendation:** Implement token-family versioning or short-lived refresh-token reuse windows to handle concurrency safely.

**REF-05 — INFORMATIONAL — Refresh-token expiry (7 days) is validated**
- Verified: `create_refresh_token` sets `exp` (`utils/security.py:40-41`); `decode_token` rejects expired tokens. No server-side storage means expiry is the only enforcement. (Positive finding; rotation still missing.)


## 5. Password Security Findings

No actual password values are included in this report, per the audit rules.

### Verified (positive)

- **bcrypt via passlib:** `backend/utils/security.py:12` — `pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")`. bcrypt is the configured scheme with automatic salt generation. (`PWD-01` informational below.)
- **No plaintext password storage:** `models/user.py:25` stores `password_hash`; `crud/user.py:28` hashes before insert. Login returns only tokens, never the password.
- **Generic login failure for missing user / wrong password:** `crud/user.py:40-47` (`authenticate_user`) returns `None` for both "user not found" and "wrong password"; `auth.py:33-37` returns a single 401 "Incorrect email or password".

### Password security findings

**PWD-01 — INFORMATIONAL — bcrypt password hashing properly configured (verified behavior)**
- **File/function:** `backend/utils/security.py:12-22`
- **Evidence:** `CryptContext(schemes=["bcrypt"], deprecated="auto")`; `get_password_hash` uses `pwd_context.hash` (auto-salt); `verify_password` uses `pwd_context.verify`. Tests confirm differing hashes for identical passwords (`tests/test_auth.py:21-28`).
- **Impact:** None — this is a correct implementation.

**PWD-02 — MEDIUM — No password length or complexity validation**
- **File/function:** `backend/schemas/user.py:11-12` (`UserCreate.password: str`)
- **Evidence:** `UserCreate.password` is an unconstrained `str` with no `min_length`, no complexity rules, and no upper bound. Registration accepts empty or single-character passwords.
- **Impact:** Weak passwords (including empty strings) can be set, increasing brute-force/credential-stuffing risk.
- **Recommendation:** Add `min_length` (e.g., 8–12) and optional complexity validation on `UserCreate.password`; enforce server-side.


**PWD-03 — MEDIUM — Account enumeration via differentiated login responses**
- **File/function:** `backend/auth.py:29-42` (`login_user`); `backend/api/v1/auth.py:29-33` (`login`)
- **Evidence:** `login_user` returns 401 "Incorrect email or password" when the user is missing or the password is wrong, but returns 400 "Inactive user" when the account exists yet `is_active` is false. The distinct status codes (400 vs 401) and messages let an attacker determine whether an email is registered and whether it is active. Registration also returns 400 "Email already registered" (`auth.py:21-24`), confirming email existence.
- **Impact:** Enables email enumeration and active/inactive account profiling, supporting targeted attacks.
- **Recommendation:** Return a single generic 401 for all login failures (including inactive users), and use a generic registration response that does not confirm email existence.

**PWD-04 — LOW — Timing-attack considerations**
- **File/function:** `backend/crud/user.py:42-46` (`authenticate_user`)
- **Evidence:** `verify_password` is called only after a successful `get_user_by_email` lookup. When the user exists, password verification runs; when missing, it returns early. bcrypt's `verify` is constant-time internally, but the overall function branches on user existence.
- **Impact:** Minor theoretical timing difference between existing and non-existing emails; low practical risk given the generic error messages (once PWD-03 is fixed).
- **Recommendation:** Not critical; address after higher-severity items.

**PWD-05 — INFORMATIONAL — `is_verified` field exists but no verification flow**
- **File/function:** `backend/models/user.py:28`; Phase 01C outstanding decision #6
- **Evidence:** `is_verified` column exists but no email-verification flow is implemented. Not a current password-security defect, but an incomplete feature.
- **Impact:** Unverified accounts can log in and access protected endpoints.

## 6. Database Integration Findings

### Phase 01B vs Phase 01C comparison

The Phase 01B database implementation report (`PHASE_01B_DATABASE_IMPLEMENTATION_REPORT.md`) is **missing** from the repository, so a direct document-to-document comparison cannot be performed. The database layer in Phase 01C consists of `backend/db.py`, `backend/core/database.py`, `backend/models/user.py`, and Alembic migration `001_initial_schema.py`.

### Duplicate engines and session factories (key finding)

There are **two separate SQLAlchemy engines** and **two separate session factories**, both created from the same `DATABASE_URL`:

1. `backend/db.py:10-20` — `engine`, `SessionLocal`, `get_db()`
2. `backend/core/database.py:10-23` — `Base`, `engine`, `SessionLocal`, `get_db()`

There are also **four `get_db()` definitions**:
- `backend/db.py:23-32`
- `backend/core/database.py:26-32`
- `backend/middleware/auth.py:20-26` (uses `core/database.SessionLocal`)
- `backend/api/v1/auth.py:15-20` (uses `core/database.SessionLocal`)

**Evidence:** `models/user.py:6` imports `from backend.core.database import Base`, so all models are bound to `core/database.py`'s `Base`. Meanwhile `db.py` creates an independent engine/session factory that is not bound to the model metadata. Tests import `from backend.db import SessionLocal, engine` (`tests/test_db_connectivity.py:49,56`).

### Declarative Base / Alembic consistency

- Models use `core/database.py`'s `Base`.
- `backend/alembic/env.py:15` sets `target_metadata = None` — Alembic is **not connected** to the SQLAlchemy model metadata. Autogenerate (`alembic revision --autogenerate`) cannot detect model changes, and `target_metadata` is not set to `Base.metadata`.
- Migration `001_initial_schema.py` is hand-written and creates `users`, `roles`, `students`, `teachers` tables plus default roles. It is not generated from the models.

### Database integration findings

**DB-01 — HIGH — Duplicate SQLAlchemy engines**
- **File/function:** `backend/db.py:10-17` and `backend/core/database.py:13-20`
- **Evidence:** Both modules call `create_engine(DATABASE_URL, ...)` with identical pooling arguments, creating two independent engine instances and connection pools.
- **Impact:** Unpredictable connection-pool behavior, split pool configuration, potential for two different pools hitting the same database, and ambiguity about which engine manages model metadata.
- **Recommendation:** Consolidate to a single engine and session factory (preferably `core/database.py`), import it everywhere, and remove the duplicate from `db.py` (or re-export).

**DB-02 — HIGH — Duplicate session factories and multiple `get_db()` definitions**
- **File/function:** `backend/db.py`, `backend/core/database.py`, `backend/middleware/auth.py:20-26`, `backend/api/v1/auth.py:15-20`
- **Evidence:** Two `SessionLocal` instances bound to two different engines, plus endpoint-local `get_db()` redefinitions.
- **Impact:** Inconsistent session lifecycle across request paths; risk of sessions created on the "wrong" engine relative to model metadata; difficult to manage transactions consistently.
- **Recommendation:** Use one canonical `get_db()` dependency (from `core/database.py`) and remove duplicates.

**DB-03 — HIGH — Inconsistent declarative Base and disconnected Alembic metadata**
- **File/function:** `backend/models/user.py:6`; `backend/alembic/env.py:15` (`target_metadata = None`)
- **Evidence:** Models inherit from `core/database.Base`, but Alembic's `target_metadata` is `None`, so migrations are decoupled from the ORM models. Migration `001_initial_schema.py` is hand-written and may drift from the models.
- **Impact:** Schema migrations cannot be auto-generated from models; risk of migration/model divergence; `users.role_id` FK and `permissions` column type differ between model (`Text`) and migration (`sa.JSON()`).
- **Recommendation:** Set `target_metadata = Base.metadata` in `alembic/env.py` and align migration column types with models (e.g., `permissions` as `Text` to match the model, or migrate model to `JSON`).

**DB-04 — MEDIUM — No refresh-token / revocation table**
- **File/function:** `alembic/versions/001_initial_schema.py`
- **Evidence:** Migration creates only `users`, `roles`, `students`, `teachers`. No table for refresh tokens, token blacklist, or sessions.
- **Impact:** Impossible to implement refresh-token rotation, revocation, or reuse detection without schema changes. Blocks REF-01/REF-02/REF-03.
- **Recommendation:** Add a `refresh_tokens` (or `token_blacklist`) table in a new migration before implementing rotation.

**DB-05 — MEDIUM — PostgreSQL compatibility vs `permissions` column type**
- **File/function:** `backend/models/user.py:14` (`permissions = Column(Text, ...)`) vs `alembic/versions/001_initial_schema.py:41` (`sa.JSON()`)
- **Evidence:** Phase 00B specifies `permissions` as JSONB; the model stores it as `Text`, while the migration uses `sa.JSON()`.
- **Impact:** Type mismatch between ORM model and migration schema; potential serialization errors on PostgreSQL.
- **Recommendation:** Align on a single type (JSONB for PostgreSQL) across model and migration.

**DB-06 — LOW — Hardcoded database credentials in Alembic config**
- **File/function:** `backend/alembic/alembic.ini:3` (`sqlalchemy.url = postgresql://ai_teacher:...@localhost:5432/ai_teacher`)
- **Evidence:** A database URL with embedded credentials is committed in `alembic.ini`. (Actual credential value is not reproduced in this report, per audit rules.)
- **Impact:** Credentials checked into version control; not environment-driven.
- **Recommendation:** Use `DATABASE_URL` environment variable in `alembic.ini` (e.g., via `%(DATABASE_URL)s`) and never commit real credentials.

**DB-07 — INFORMATIONAL — PostgreSQL target and seed roles match architecture**
- Verified: `DATABASE_URL` targets PostgreSQL; `001_initial_schema.py` seeds `student`, `teacher`, `admin` roles and creates `users`/`roles` tables with FKs and indexes (including `ix_users_role_id` noted as "future RLS compatibility"). Consistent with the approved PostgreSQL architecture.



## 7. Authorization Findings

### Verified behaviors

- **Role-based dependency (`require_role`):** `backend/middleware/auth.py:63-71` enforces an exact role match and raises 403 if the role does not match. Used as an optional endpoint dependency.
- **Inactive-user protection:** `get_current_active_user` (`middleware/auth.py:54-60`) raises 400 "Inactive user" when `current_user.is_active` is false. Login also rejects inactive users (`auth.py:38-42`).
- **401 / 403 handling:** Missing/invalid credentials → 401 (`WWW-Authenticate: Bearer`); insufficient role → 403; inactive → 400.
- **Default role assignment:** New users are assigned the `student` role by default (`crud/user.py:25-26`).

### Authorization gaps

**RB-01 — MEDIUM — Role hierarchy not enforced (exact-match only)**
- **File/function:** `backend/middleware/auth.py:63-71` (`require_role`)
- **Evidence:** `require_role` checks `current_user.role.name != required_role` — an exact string match. Phase 00B defines a hierarchy `admin > teacher > student`. An `admin` user cannot access a `teacher`-only endpoint (and vice versa) because the roles are not equal.
- **Impact:** Admin users are unnecessarily blocked from teacher/student endpoints; fine-grained role inheritance is absent.
- **Recommendation:** Implement role-hierarchy awareness (e.g., a rank order) or permission-based checks (`require_permission`) as described in Phase 00B.

**RB-02 — MEDIUM — No server-side user isolation / resource ownership checks**
- **File/function:** `backend/api/v1/auth.py`; no student/teacher/resource endpoints exist yet
- **Evidence:** No endpoint enforces `WHERE user_id = current_user.id` or checks that a requested resource ID belongs to the current user. Phase 00B requires user-ID filtering on every query accessing student/teacher data and RLS at the DB level. Neither is implemented.
- **Impact:** When resource endpoints are added (Phase 01D+), there is no enforced pattern preventing a user from accessing another user's records by changing resource IDs (IDOR). Authorization would depend on frontend controls unless backend checks are added.
- **Recommendation:** Implement ownership validation in CRUD/service layers and prepare for PostgreSQL RLS (`app.current_user_id` policies) as specified in Phase 00B.

**RB-03 — INFORMATIONAL — Inactive-user protection implemented (verified behavior)**
- `get_current_active_user` and `login_user` both reject `is_active = false` users. Consistent with Phase 00B.

**RB-04 — INFORMATIONAL — 401/403 responses implemented (verified behavior)**
- Credential failures return 401 with `WWW-Authenticate: Bearer`; role failures return 403.

**RB-05 — MEDIUM — Row-Level Security (RLS) not implemented**
- **File/function:** `alembic/versions/001_initial_schema.py`; no RLS policies anywhere
- **Evidence:** Phase 00B requires PostgreSQL RLS policies on `students`, `conversations`, `messages`, `quizattempts`, `performance` using `app.current_user_id`. No RLS policies exist in migrations or code. The Phase 01C report explicitly defers RLS to Phase 01D+, which conflicts with Phase 00B's Phase 1 acceptance criterion "RBAC enforced on endpoints."
- **Impact:** Database-level data isolation is absent; authorization relies solely on application-layer checks (which are themselves incomplete per RB-02).
- **Recommendation:** Add RLS policies and set `app.current_user_id` per request, per Phase 00B.


## 8. Automated Test Results

### Test executability

**The test suite could not be executed in this environment.**

**Reason:** No working Python interpreter is available:
- `python.exe` / `python3.exe` are Windows Store stubs that do not launch Python.
- The `py` launcher reports Python 3.13.7 but fails with `Fatal Python error: Failed to import encodings module / ModuleNotFoundError: No module named 'encodings'` for every invocation (including `py -c` and with `PYTHONHOME` set).
- The `Python313` installation directory is present but contains no `python.exe` (incomplete/corrupted install).

Because no interpreter can run, `pytest` cannot be invoked, the application cannot be imported, and no tests — passed, failed, or skipped — were observed. This is an environmental limitation, not a result inferred from the code. Per audit rules, no test results or coverage figures are invented.

### Static analysis of test files

| Test file | Test methods (static count) | Executable? | Notes |
|-----------|----------------------------|-------------|-------|
| `tests/test_auth.py` | 7 (`test_password_hash_and_verify`, `test_different_passwords_different_hashes`, `test_create_and_decode_token`, `test_decode_invalid_token`, `test_register_endpoint_exists`, `test_login_endpoint_exists`, `test_me_endpoint_requires_auth`) | **No** | Imports `from backend.app import app`, which fails at import time due to AUTH-01 (`ImportError: cannot import name 'config'`). Cannot be collected. |
| `tests/test_basic.py` | 4 (`test_app_exists`, `test_root_endpoint`, `test_health_endpoint`, `test_api_routing`) | **No** | Uses `app.test_client()` (a Flask-style method), which does not exist on FastAPI/Starlette — would raise `AttributeError` at runtime even if import succeeded. |
| `tests/test_db_connectivity.py` | 8 | **No** | `test_engine_connection` and `test_session_close_always_executes` open a live connection to the PostgreSQL `DATABASE_URL`; no database is available in this environment, and connecting to/probing external databases is outside audit scope. |

**Total discovered test methods: 19**
**Executed: 0**
**Passed: 0**
**Failed: 0**
**Skipped: 0**
**Authentication-specific tests: 7 (none executable)**

### Missing security test cases

No tests exist for:
- HTTP-only cookie setting/attributes on login/refresh
- CSRF protection
- Refresh-token rotation / reuse detection / revocation
- Refresh token rejected as access token
- Token-type (`type` claim) discrimination
- JWT issuer/audience validation
- Password length/minimum enforcement
- Account-enumeration resistance (generic error responses)
- Role-hierarchy enforcement (admin accessing teacher endpoints)
- User isolation / IDOR protection
- Rate limiting on auth endpoints
- Inactive-user access rejection (covered only implicitly)

### Coverage

Coverage cannot be reported (tests not executed; no coverage tooling configured).


## 9. Security Findings by Severity

### CRITICAL

| ID | Affected file/function | Evidence | Potential impact | Recommended correction |
|----|------------------------|----------|------------------|------------------------|
| AUTH-02 | `backend/api/v1/auth.py` (`login`, `refresh_token`); `backend/auth.py:51-54` | Tokens returned in JSON body; no `Set-Cookie`; no `HttpOnly`/`Secure`/`SameSite` anywhere | Tokens readable by JavaScript; XSS leads to immediate full account compromise. Contradicts Phase 00B. | Issue tokens via `Set-Cookie` with `HttpOnly`, `Secure`, `SameSite=Strict`, explicit `Path` and `Expires`; never return tokens in JSON bodies. |
| AUTH-04 | `backend/utils/security.py` (`create_*_token`, `decode_token`); `backend/middleware/auth.py:29-51` | No `type` claim; `get_current_user` authenticates any bearer JWT; refresh token works as access token | Stolen refresh token grants full authenticated access to all protected endpoints. | Add `type` claim (`access`/`refresh`); validate expected type on decode/use; reject refresh tokens presented as bearer access tokens. |
| REF-01 | `backend/api/v1/auth.py:42-79` (`refresh_token`) | Same refresh token re-returned; no rotation | Long-lived reusable refresh token; theft = access for full 7-day window with no recovery. | Rotate refresh token on each use; invalidate prior token server-side. |
| REF-02 | `backend/api/v1/auth.py`; database schema (`alembic/versions/001_initial_schema.py`) | No logout endpoint; no blacklist/revocation table; Phase 01C report lists blacklisting as not implemented | Compromised tokens cannot be invalidated; no forced logout; persistent attacker access. | Add `refresh_tokens`/`token_blacklist` table and `/auth/logout` revocation endpoint. |
| REF-03 | `backend/api/v1/auth.py:42-79`; `backend/utils/security.py` | Stateless refresh JWT; no `jti`; no server-side record | Refresh-token replay succeeds; no detection of token theft. | Add `jti`; store issued/revoked `jti` server-side; reject repeats.


### HIGH

| ID | Affected file/function | Evidence | Potential impact | Recommended correction |
|----|------------------------|----------|------------------|------------------------|
| AUTH-01 | `backend/app.py:6`; `backend/config.py` | `from backend.config import config` but no `config` object exists | Application cannot start; no endpoint reachable; runtime security unverifiable. | Define/export a `config` object (e.g., pydantic `Settings` instance) or import module-level constants directly. |
| AUTH-03 | `backend/app.py` (CORS); `backend/api/v1/auth.py` | `allow_origins=["*"]` + `allow_credentials=True`; no CSRF middleware/double-submit | CSRF on state-changing requests if cookies adopted; browser may reject credentials+wildcard. | Restrict `allow_origins`; disable credentials with wildcard; add CSRF protection. |
| AUTH-06 | `backend/config.py:32`; `.env.example:24` | `SECRET_KEY` default = `changeme-in-production-please-set-secret-key` | JWT forgery / impersonation of any user if default not overridden. | Remove insecure default; require strong secret via env; fail startup on placeholder. |
| DB-01 | `backend/db.py:10-17`; `backend/core/database.py:13-20` | Two `create_engine(DATABASE_URL, ...)` instances | Split connection pools; ambiguous engine ownership; unpredictable pool behavior. | Consolidate to one engine/session factory; remove duplicate. |
| DB-02 | `backend/db.py`; `backend/core/database.py`; `middleware/auth.py:20-26`; `api/v1/auth.py:15-20` | Two `SessionLocal`s; four `get_db()` definitions | Inconsistent session lifecycle across request paths; transaction-management risk. | One canonical `get_db()`; remove duplicates. |
| DB-03 | `backend/models/user.py:6`; `backend/alembic/env.py:15` | Models bound to `core.database.Base`; Alembic `target_metadata = None` | Migrations decoupled from models; schema/model drift; autogenerate broken. | Set `target_metadata = Base.metadata`; align migration/model column types. |


### MEDIUM

| ID | Affected file/function | Evidence | Potential impact | Recommended correction |
|----|------------------------|----------|------------------|------------------------|
| AUTH-05 | `backend/utils/security.py:46-52` | `jwt.decode` with no `issuer`/`audience`; no `iss`/`aud` claims | Tokens from other services/audiences accepted if key shared. | Add and validate `iss`/`aud` claims where applicable. |
| PWD-02 | `backend/schemas/user.py:11-12` | `password: str` with no `min_length`/complexity | Weak/empty passwords accepted; brute-force risk. | Add `min_length` and complexity validation server-side. |
| PWD-03 | `backend/auth.py:29-42` | 400 "Inactive user" vs 401 "Incorrect email or password"; register returns "Email already registered" | Email enumeration and active/inactive profiling. | Single generic 401 for all login failures; generic registration response. |
| RB-01 | `backend/middleware/auth.py:63-71` | Exact role match; no `admin > teacher > student` hierarchy | Admin blocked from teacher/student endpoints; no role inheritance. | Implement role rank or permission-based checks (`require_permission`). |
| RB-02 | `backend/api/v1/auth.py`; CRUD layer | No `WHERE user_id = current_user.id`; no ownership checks | IDOR risk when resource endpoints are added; authorization not backend-enforced. | Add ownership validation; prepare RLS (`app.current_user_id`) per Phase 00B. |
| RB-05 | `alembic/versions/001_initial_schema.py` | No RLS policies; Phase 01C defers RLS to 01D+ | No DB-level data isolation; conflicts with Phase 00B Phase 1 acceptance. | Add PostgreSQL RLS policies; set `app.current_user_id` per request. |
| REF-04 | `backend/api/v1/auth.py:42-79` | No concurrency/locking/token-family handling | Concurrent refreshes produce multiple valid access tokens. | Token-family versioning or short reuse window. |
| DB-04 | `alembic/versions/001_initial_schema.py` | No refresh-token/blacklist table | Blocks rotation/revocation/reuse detection. | Add `refresh_tokens` table in new migration. |
| DB-05 | `backend/models/user.py:14` vs `001_initial_schema.py:41` | `permissions` = `Text` in model, `sa.JSON()` in migration | Type mismatch on PostgreSQL; serialization errors. | Align type (JSONB) across model and migration. |


### LOW

| ID | Affected file/function | Evidence | Potential impact | Recommended correction |
|----|------------------------|----------|------------------|------------------------|
| AUTH-07 | `backend/utils/security.py:40`; `auth.py:44`; `api/v1/auth.py:70` | Expiry read via mix of imported config constants and `os.getenv` | Configuration drift between token-creation paths. | Use imported config constants consistently. |
| DB-06 | `backend/alembic/alembic.ini:3` | DB URL with embedded credentials committed to config | Credentials in version control. | Use environment variable; never commit real credentials. |
| PWD-04 | `backend/crud/user.py:42-46` | Early return on missing user before `verify_password` | Minor timing difference on user existence. | Low priority; address after higher-severity items. |


### INFORMATIONAL

| ID | Finding | Evidence |
|----|---------|----------|
| AUTH-08 | Access (15 min) / refresh (7 day) lifetimes match Phase 00B | `config.py:34-35` |
| PWD-01 | bcrypt via passlib correctly configured (auto-salt) | `utils/security.py:12-22` |
| RB-03 | Inactive-user protection implemented | `middleware/auth.py:54-60`; `auth.py:38-42` |
| RB-04 | 401/403 handling implemented | `middleware/auth.py` |
| DB-07 | PostgreSQL target; default `student`/`teacher`/`admin` roles seeded | `config.py:25`; `001_initial_schema.py:78-87` |
| REF-05 | Refresh-token expiry validated via `exp` | `utils/security.py:40-41` |
| PWD-05 | `is_verified` field present; no verification flow | `models/user.py:28`; Phase 01C outstanding decision #6 |


## 10. Required Corrections, Prioritized

The following corrections are required before Phase 01C can be approved. They are listed in priority order; no fixes are applied by this audit (read-only).

1. **(CRITICAL) AUTH-02** — Store access and refresh tokens in HTTP-only, Secure, SameSite cookies; never return tokens in JSON bodies.
2. **(CRITICAL) AUTH-04** — Add token-type discrimination so refresh tokens cannot be used as access tokens.
3. **(CRITICAL) REF-01/REF-02/REF-03** — Implement refresh-token rotation, server-side refresh-token storage/blacklist, revocation/logout, and reuse detection (requires a new `refresh_tokens` migration).
4. **(HIGH) AUTH-01** — Fix the `from backend.config import config` ImportError so the application can start.
5. **(HIGH) AUTH-06** — Remove the insecure `SECRET_KEY` default; require a strong secret via environment variable.
6. **(HIGH) AUTH-03** — Add CSRF protection and fix the `allow_origins=["*"]` + `allow_credentials=True` CORS combination.
7. **(HIGH) DB-01/DB-02** — Consolidate duplicate SQLAlchemy engines, session factories, and `get_db()` definitions into one canonical source.
8. **(HIGH) DB-03** — Connect Alembic to model metadata (`target_metadata = Base.metadata`) and align migration/model column types.
9. **(MEDIUM) AUTH-05** — Add issuer/audience validation to JWT decode.
10. **(MEDIUM) PWD-02/PWD-03** — Add password-length validation and generic login/registration responses to prevent account enumeration.
11. **(MEDIUM) RB-01/RB-02** — Implement role-hierarchy/permission enforcement and server-side user isolation (ownership checks); add RLS policies per Phase 00B.
12. **(MEDIUM) DB-04/DB-05/DB-06** — Add refresh-token table; align `permissions` type; remove hardcoded DB credentials from `alembic.ini`.
13. **(LOW) AUTH-07/DB-06/PWD-04** — Consistent expiry config; remove committed credentials; minor timing hardening.


## 11. Outstanding Risks

- **Runtime verification was not possible.** No working Python interpreter exists in this environment (broken `py` launcher / missing `python.exe`), so the application could not be imported or started and the test suite could not be executed. All findings are based on static source inspection. The import error (AUTH-01) alone means the app is non-functional in its current state.
- **Refresh-token storage requires a schema migration** (`refresh_tokens` table) that does not yet exist and was not generated from the models (Alembic `target_metadata = None`).
- **Phase 01B database implementation report is missing**, so a document-to-document Phase 01B vs 01C consistency check could not be completed.
- **Frontend token handling is out of scope** (separate project per Phase 01C report), but moving tokens to HTTP-only cookies requires coordinated frontend changes to read cookies rather than bearer tokens from localStorage.
- **No rate limiting** exists on `/auth/register`, `/auth/login`, or `/auth/refresh`, exposing these endpoints to brute-force and credential-stuffing attacks.
- **No token blacklist** means logout/revocation cannot be enforced even after the above corrections are partially applied.
- **RLS is deferred** to a later phase despite Phase 00B listing database-level isolation as a Phase 1 acceptance criterion.


## 12. Final Recommendation

**DO NOT APPROVE — Security or architectural corrections are required.**

Phase 01C does not meet the reviewed requirements. The implementation has CRITICAL defects (application cannot start; tokens not in HTTP-only cookies; refresh tokens usable as access tokens; no refresh-token rotation/revocation/reuse detection) and multiple HIGH-severity architectural defects (duplicate engines/session factories, Alembic disconnected from model metadata, weak `SECRET_KEY` default, no CSRF protection). These must be corrected and the test suite must be made executable and passing before Phase 01C can be approved and before proceeding to Phase 01D.

No application source files were modified during this audit. The only file created is this report (`PHASE_01C_SECURITY_REVIEW_REPORT.md`), as permitted by the audit rules.
