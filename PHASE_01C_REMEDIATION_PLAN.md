# AI Teacher — PHASE 01C REMEDIATION PLAN

**Project:** AI Teacher (Sarvesh Software Solutions)
**Repository:** `D:\AI_assistent\AIteacher`
**Phase Addressed:** Phase 01C — Authentication and Authorization
**Basis:** `PHASE_01C_SECURITY_REVIEW_REPORT.md` (overall determination: DO NOT APPROVE)
**Plan Type:** Read-only remediation planning (no source modifications)
**Author:** Kilo Code
**Date:** 12/24/2026

---

## 1. Executive Summary

The Phase 01C Security Review returned **DO NOT APPROVE**. The implementation contains CRITICAL findings (application cannot start; tokens not in HTTP-only cookies; refresh tokens usable as access tokens; no refresh-token rotation/revocation/reuse detection) and multiple HIGH-severity architectural defects (duplicate SQLAlchemy engines/session factories, Alembic disconnected from model metadata, weak `SECRET_KEY` default, no CSRF protection).

This document is a **read-only remediation plan**. It does not modify any application source files, apply migrations, or introduce dependencies. It maps every security finding to a remediation task, establishes a safe incremental execution order, lists files expected to change, documents database migration considerations, defines testing strategy, and specifies acceptance criteria for each subphase.

Remediation is divided into small, independently reviewable subphases. Per the strategy, application startup and database consistency are prioritized before authentication changes. Existing migration history (`001_initial_schema.py`) is preserved; new migrations are additive only.

**Overall remediation goal:** Return Phase 01C to an APPROVE or APPROVE WITH CONDITIONS state so work may proceed to Phase 01D.


## 2. Mapping of Security Findings to Remediation Tasks

Findings referenced below use the IDs from `PHASE_01C_SECURITY_REVIEW_REPORT.md` Section 9.

| Finding ID | Severity | Root Cause | Remediation Task | Subphase |
|------------|----------|------------|------------------|----------|
| AUTH-01 | HIGH | `config.py` defines only module-level constants; `app.py` imports a non-existent `config` object | Fix application startup/config import | A |
| AUTH-02 | CRITICAL | Tokens returned in JSON body; no `Set-Cookie`/`HttpOnly`/`Secure`/`SameSite` anywhere | Store tokens in HTTP-only secure cookies; never return in JSON | D |
| AUTH-03 | MEDIUM | No CSRF middleware; CORS allows credentials with wildcard origins | Add CSRF protection; fix CORS `allow_origins`/`allow_credentials` | F |
| AUTH-04 | CRITICAL | No `type` claim on JWTs; `get_current_user` accepts any bearer JWT | Add token-type discrimination (access vs refresh) | D |
| AUTH-05 | MEDIUM | `jwt.decode` called without `issuer`/`audience`; tokens lack `iss`/`aud` claims | Add issuer/audience claims and validation | I |
| AUTH-06 | MEDIUM | Insecure hardcoded `SECRET_KEY` default | Remove default; require strong secret via env; fail startup on placeholder | A |
| AUTH-07 | LOW | Expiry config read inconsistently (imported constant vs `os.getenv`) | Use imported config constants consistently | A |
| AUTH-08 | INFORMATIONAL | Token lifetimes match Phase 00B | None (positive finding) | — |
| REF-01 | CRITICAL | Refresh endpoint re-issues identical refresh token; no rotation | Rotate refresh token on each use; invalidate prior token server-side | E |
| REF-02 | HIGH | No logout endpoint; no token blacklist/revocation table | Add `refresh_tokens` table + `/auth/logout` revocation endpoint | E |
| REF-03 | HIGH | Stateless refresh JWT with no `jti`; no server-side record | Add `jti` to refresh tokens; store issued/revoked `jti`; reject repeats | E |
| REF-04 | MEDIUM | No locking/token-family handling for concurrent refreshes | Token-family versioning or short reuse window | E |
| REF-05 | INFORMATIONAL | Refresh-token expiry validated via `exp` | None (positive finding) | — |

| PWD-01 | INFORMATIONAL | bcrypt via passlib correctly configured | None (positive finding) | — |
| PWD-02 | MEDIUM | `UserCreate.password` is unconstrained `str` | Add `min_length`/complexity validation | G |
| PWD-03 | MEDIUM | Differentiated 400/401 responses leak email existence | Single generic 401 for all login failures; generic registration response | G |
| PWD-04 | LOW | `authenticate_user` branches on user existence before verify | Low priority; address after higher-severity items | G |
| PWD-05 | INFORMATIONAL | `is_verified` field present; no verification flow | None for Phase 01C (deferred feature) | — |
| DB-01 | HIGH | Two independent `create_engine` instances | Consolidate to one engine/session factory; remove duplicate | B |
| DB-02 | HIGH | Two `SessionLocal`s; four `get_db()` definitions | One canonical `get_db()`; remove duplicates | B |
| DB-03 | HIGH | Alembic `target_metadata = None`; migrations decoupled from models | Set `target_metadata = Base.metadata`; align column types | B |
| DB-04 | MEDIUM | No refresh-token/blacklist table in migration | Add `refresh_tokens` table via new Alembic migration | C |
| DB-05 | MEDIUM | `permissions` = `Text` (model) vs `sa.JSON()` (migration) vs JSONB (Phase 00B) | Align on single type (JSONB) across model and migration | B |
| DB-06 | LOW | DB URL with embedded credentials committed in `alembic.ini` | Use `DATABASE_URL` env var in `alembic.ini` | A |
| DB-07 | INFORMATIONAL | PostgreSQL target and seed roles match architecture | None (positive finding) | — |
| RB-01 | MEDIUM | `require_role` exact-match only; no `admin > teacher > student` hierarchy | Implement role rank or permission-based checks | H |
| RB-02 | MEDIUM | No server-side ownership/user-ID filtering | Ownership validation in CRUD/service; prepare RLS | H |
| RB-03 | INFORMATIONAL | Inactive-user protection implemented | None (positive finding) | — |
| RB-04 | INFORMATIONAL | 401/403 handling implemented | None (positive finding) | — |
| RB-05 | MEDIUM | No RLS policies; RLS deferred to Phase 01D+ | Add PostgreSQL RLS policies; set `app.current_user_id` per request | H |


## 3. Recommended Execution Order

Subphases are ordered so that each builds on a stable, verified foundation. No subphase begins until the prior subphase's acceptance criteria are met.

| Order | Subphase | Focus | Primary Findings Addressed | Prerequisites |
|-------|----------|-------|---------------------------|---------------|
| 1 | **A** | Application startup & configuration | AUTH-01, AUTH-06, AUTH-07, DB-06 | None (read-only plan) |
| 2 | **B** | Database consistency (engine/session/Alembic) | DB-01, DB-02, DB-03, DB-05 | A |
| 3 | **C** | Migration — refresh-token schema | DB-04 | B |
| 4 | **D** | Authentication core — cookie storage & token-type separation | AUTH-02, AUTH-04 | A, B |
| 5 | **E** | Refresh-token lifecycle (rotation/revocation/reuse) | REF-01, REF-02, REF-03, REF-04 | C, D |
| 6 | **F** | CSRF + CORS hardening | AUTH-03 | D |
| 7 | **G** | Password validation & generic auth responses | PWD-02, PWD-03, PWD-04 | D |
| 8 | **H** | RBAC hierarchy, user isolation, RLS | RB-01, RB-02, RB-05 | B, E |
| 9 | **I** | JWT issuer/audience validation | AUTH-05 | D |
| 10 | **J** | Python environment restoration & automated testing | Section 8 (test executability) | A, D |

**Rationale for ordering:**
- **A first:** AUTH-01 makes the application non-importable; nothing else can be validated at runtime until the app starts. AUTH-06 (weak secret) and DB-06 (committed credentials) are configuration-level and safe to fix early.
- **B second:** DB-01/DB-02 (duplicate engines/sessions) and DB-03 (Alembic metadata) are foundational to every database-touching change; fixing them before auth changes avoids rework and inconsistent session semantics.
- **C before D/E:** The `refresh_tokens` table (DB-04) is required by REF-01/REF-02/REF-03; it is additive and preserves `001_initial_schema.py`.
- **D before E:** Cookie storage (AUTH-02) and token-type separation (AUTH-04) change the token contract that refresh lifecycle builds on.
- **H last among server-side changes:** RBAC/user-isolation/RLS depend on a stable session layer (B) and refresh lifecycle (E).


## 4. Files Expected to Change

The following files are expected to be modified across remediation. No files are deleted or renamed; new migration files are additive only.

| File | Expected Changes | Subphases |
|------|-----------------|-----------|
| `backend/config.py` | Fix `config` export/import; remove insecure `SECRET_KEY` default; consistent expiry access | A |
| `backend/app.py` | Fix `from backend.config import config` import; CORS `allow_origins`/`allow_credentials` | A, F |
| `backend/core/database.py` | Canonical engine/SessionLocal/`get_db()`; `Base.metadata` exposure for Alembic | B |
| `backend/db.py` | Remove duplicate engine/session (or re-export from `core.database`) | B |
| `backend/middleware/auth.py` | Use canonical `get_db`; role-hierarchy/permission checks; token-type validation | B, D, H |
| `backend/api/v1/auth.py` | Cookie-based token set/read; token-type separation; refresh rotation/revocation; logout endpoint; generic responses | D, E, F, G |
| `backend/auth.py` | Generic login/registration responses; consistent config access | D, G |
| `backend/utils/security.py` | Token-type (`type`) claim; `jti` claim; `iss`/`aud` claims; consistent expiry; decode validation by type | D, E, I |
| `backend/schemas/user.py` | Password `min_length`/complexity; token schemas (optional) | G |
| `backend/crud/user.py` | Consistent error handling; timing considerations (PWD-04) | G |
| `backend/alembic/env.py` | `target_metadata = Base.metadata` | B |
| `backend/alembic/alembic.ini` | `sqlalchemy.url` from env var (`%(DATABASE_URL)s`) | A |
| `backend/alembic/versions/001_initial_schema.py` | **Not modified** — preserve existing migration history | — |
| `backend/alembic/versions/002_refresh_tokens.py` | **New** additive migration: `refresh_tokens` table | C |
| `backend/.env.example` | Update security settings placeholders (no real secrets) | A |
| `backend/requirements.txt` | **No new dependencies** beyond existing set; CSRF via existing-compatible approach only | F |
| `backend/tests/test_auth.py` | Add cookie/token-type/rotation/reuse/enumeration tests | J |
| `backend/tests/test_basic.py` | Fix Flask-style `app.test_client()` to FastAPI `TestClient` | J |
| `backend/tests/test_db_connectivity.py` | Make DB connection tests conditional (skip without live DB) | J |

**Note:** `backend/api/__init__.py` does not exist on disk (confirmed ENOENT); no change planned unless needed as part of consolidation.

## 5. Database Migration Considerations

### Migration strategy: additive only, preserve history

- **Do not modify** `alembic/versions/001_initial_schema.py`. It represents committed migration history and must be preserved.
- **Add** a new migration `002_refresh_tokens.py` (or next sequential revision) creating the `refresh_tokens` table. It must have `down_revision = '001'` to preserve the linear chain.
- **Do not** run `alembic revision --autogenerate` against a live database as part of this plan (no production DB access permitted by audit rules); the migration is hand-written and reviewed statically.

### DB-04: `refresh_tokens` table (new migration 002)

Suggested columns (planning only, not executed):
- `id` Integer PK
- `jti` String(255), unique, indexed — JWT ID for rotation/reuse detection
- `user_id` Integer, FK to `users.id`, indexed
- `token_hash` String(255), indexed — stored hash of refresh token (never plaintext)
- `expires_at` DateTime(timezone=True)
- `revoked` Boolean, default False
- `created_at` DateTime(timezone=True), server default `now()`
- `replaced_by_jti` String(255), nullable — token-family chain for rotation tracking
- Index on `user_id`, `jti`, `revoked`

### DB-03 / DB-05: Alembic metadata + `permissions` type alignment

- Set `target_metadata = Base.metadata` in `alembic/env.py` so autogenerate can detect model changes going forward.
- Align `permissions` column type: Phase 00B specifies JSONB. Choose a single type across `models/user.py` (`Column(Text)`) and `001_initial_schema.py` (`sa.JSON()`). Recommendation: migrate both to JSONB-compatible type for PostgreSQL. Because `001_initial_schema.py` is preserved, the alignment is reflected in the model and in future migrations; a data-migration consideration exists only if the table already contains data (not applicable in pre-production).
- Verify `users.role_id` FK consistency between model and migration (both reference `roles.id`).

### DB-06: `alembic.ini` credentials

- Replace hardcoded `sqlalchemy.url` with env-var substitution (e.g., `%(DATABASE_URL)s`) so `alembic` reads `DATABASE_URL` from the environment at runtime. Never commit real credentials.

### Regression risks (database)

- Changing `permissions` type could affect existing data if the table is populated; in pre-production this is acceptable, but a production migration would need a type-cast/data-conversion step.

## 6. Testing Strategy

### Test executability (Subphase J)

The security review confirmed **zero tests are executable** in the current environment (no working Python interpreter; AUTH-01 import error; Flask-style `app.test_client()` in `test_basic.py`; live DB connections in `test_db_connectivity.py`).

Remediation testing strategy:
1. **Restore a working Python interpreter** before any test execution (environment task, outside source-code scope).
2. **Fix `tests/test_basic.py`**: replace `app.test_client()` (Flask-style) with FastAPI `TestClient` (`from fastapi.testclient import TestClient`).
3. **Make `tests/test_db_connectivity.py` conditional**: skip live-connection tests when no PostgreSQL is available (e.g., `pytest.mark.skipif` on missing `DATABASE_URL`/unreachable DB), so the suite can run in CI without a live DB.
4. **Keep `tests/test_auth.py`** JWT/password unit tests runnable standalone (they import `utils.security`, not the full app once AUTH-01 is fixed).
5. **Add new security tests** (see below) once cookie/token-type/refresh changes are implemented.

### New security tests to add (mapped to findings)

| Test Area | Finding(s) | What to prove |
|-----------|-----------|---------------|
| Token-type discrimination | AUTH-04 | `create_access_token` sets `type="access"`; `create_refresh_token` sets `type="refresh"`; `decode_token`/auth dependency rejects a refresh token used as a bearer access token (401) |
| Cookie storage | AUTH-02 | Login/refresh responses set `Set-Cookie` with `HttpOnly`, `Secure`, `SameSite=Strict`, `Path=/api`, and `Expires`; tokens are NOT present in JSON response body |
| Refresh rotation | REF-01 | Successful refresh returns a *new* refresh token (`jti` differs) and marks/revokes the prior `jti` |
| Revocation / logout | REF-02 | `/auth/logout` revokes current token family; subsequent refresh with revoked `jti` returns 401 |
| Reuse detection | REF-03 | Replaying a used `jti` is rejected; second use of same refresh token fails |
| Password length | PWD-02 | Registration with password < min_length returns 422/400; valid-length password succeeds |
| Generic auth responses | PWD-03 | Login with unknown email, wrong password, and inactive account all return the same generic 401; registration does not confirm email existence |
| Role hierarchy | RB-01 | `admin` can access `teacher`-scoped endpoints; `student` cannot access `teacher` endpoints (403) |
| CORS credentials | AUTH-03 | `allow_credentials=True` is not combined with `allow_origins=["*"]` |

### Test categories

- **Unit tests:** password hashing, JWT create/decode, token-type validation, config loading — no DB, no network.
- **Integration tests (FastAPI TestClient):** login/refresh/logout flows, cookie attributes, generic responses, role enforcement — use an in-memory SQLite override of `SessionLocal` where possible; avoid live PostgreSQL.
- **Migration tests:** verify `002_refresh_tokens.py` upgrade/downgrade is syntactically valid and reversible (offline, no live DB).

### What cannot be tested in this plan

- Live PostgreSQL connectivity (`test_db_connectivity.py` live tests) — requires a database, which is out of scope per audit rules.
- Runtime validation of cookie behavior in a browser — frontend is a separate project (out of scope).
- Production deployment behavior (HTTPS/`Secure` cookie enforcement requires TLS termination).

- Adding `target_metadata = Base.metadata` may cause `alembic revision --autogenerate` to propose changes to `001_initial_schema.py`-defined tables if models drift; review any autogenerated output carefully before committing.



## 7. Acceptance Criteria for Every Subphase

A subphase is complete only when all its criteria are met and verified (statically, and by test execution where the environment allows).

### Subphase A — Application startup & configuration

Findings: AUTH-01, AUTH-06, AUTH-07, DB-06

Acceptance criteria:
- [ ] `from backend.app import app` succeeds without `ImportError` (AUTH-01 resolved).
- [ ] `config` object (or module-level constants) is consistently importable by `app.py`, `middleware/auth.py`, `api/v1/auth.py`, `utils/security.py`.
- [ ] `SECRET_KEY` has no insecure hardcoded default; startup fails or warns if `SECRET_KEY` equals the placeholder or is unset (AUTH-06).
- [ ] All token-expiry reads use the imported config constants, not ad-hoc `os.getenv` calls (AUTH-07).
- [ ] `alembic.ini` `sqlalchemy.url` references `DATABASE_URL` environment variable; no embedded credentials committed (DB-06).
- [ ] `.env.example` contains only safe placeholder values (no real secrets).
- [ ] Tests: config-loading unit test passes; startup-import test passes.

### Subphase B — Database consistency

Findings: DB-01, DB-02, DB-03, DB-05

Acceptance criteria:
- [ ] One canonical SQLAlchemy engine and one `SessionLocal` (in `backend/core/database.py`); `backend/db.py` removes its duplicate or re-exports (DB-01, DB-02).
- [ ] One canonical `get_db()` dependency; duplicates in `middleware/auth.py` and `api/v1/auth.py` removed or delegated to the canonical source (DB-02).
- [ ] All modules import engine/Session/Base from `core.database` only (DB-01, DB-02).
- [ ] `alembic/env.py` sets `target_metadata = Base.metadata` (DB-03).
- [ ] `permissions` column type aligned (single type, JSONB for PostgreSQL) across model and future migrations (DB-05).
- [ ] `001_initial_schema.py` is unmodified (migration history preserved).
- [ ] Tests: engine/session singleton test; Alembic config loads with `target_metadata` set; no duplicate `get_db` definitions.

### Subphase C — Migration — refresh-token schema

Finding: DB-04

Acceptance criteria:
- [ ] New additive Alembic migration (e.g., `002_refresh_tokens.py`) with `down_revision = '001'`.
- [ ] Migration creates `refresh_tokens` table with `jti`, `user_id` FK, `token_hash`, `expires_at`, `revoked`, `created_at`, `replaced_by_jti`.
- [ ] Migration has `upgrade()` and `downgrade()` (reversible; drops only the new table).

### Subphase E — Refresh-token lifecycle

Findings: REF-01, REF-02, REF-03, REF-04

Acceptance criteria:
- [ ] Successful refresh issues a **new** refresh token (new `jti`) and a new access token (REF-01).
- [ ] Prior refresh `jti` is marked revoked/replaced (token-family chain via `replaced_by_jti`) (REF-01, REF-02).
- [ ] `/auth/logout` endpoint revokes the current token family (REF-02).
- [ ] Replayed/used `jti` is rejected (401) (REF-03).
- [ ] Refresh tokens are looked up server-side in `refresh_tokens` table (not purely stateless) (REF-03).
- [ ] Concurrent refresh handling: token-family versioning or short reuse window prevents multiple valid access tokens from one refresh (REF-04).
- [ ] Expired refresh tokens are rejected (REF-05 already satisfied; regression check).
- [ ] Tests: rotation test (new `jti`); revocation-after-logout test; replay-rejection test; concurrent-refresh test.

### Subphase F — CSRF + CORS hardening

Finding: AUTH-03

Acceptance criteria:
- [ ] CSRF protection added for state-changing cookie-authenticated requests (double-submit cookie or middleware) (AUTH-03).
- [ ] CORS does **not** combine `allow_credentials=True` with `allow_origins=["*"]`; origins restricted to explicit list (AUTH-03).
- [ ] Tests: CSRF-missing-request-rejected test; CORS-credentials-wildcard-absence test.

### Subphase G — Password validation & generic auth responses

Findings: PWD-02, PWD-03, PWD-04

Acceptance criteria:
- [ ] `UserCreate.password` enforces `min_length` (e.g., 8–12) server-side (PWD-02).
- [ ] Registration rejects too-short passwords with 422/400 (PWD-02).
- [ ] Login returns a single generic 401 for unknown email, wrong password, and inactive account (PWD-03).
- [ ] Registration response does not confirm email existence (generic) (PWD-03).
- [ ] Tests: password-min-length test; generic-login-response test (same status/body for all failure cases); generic-registration-response test.

### Subphase H — RBAC hierarchy, user isolation, RLS

Findings: RB-01, RB-02, RB-05




Acceptance criteria:
- [ ] `require_role` enforces role hierarchy (`admin > teacher > student`) or permission-based checks (`require_permission`) (RB-01).
- [ ] Server-side ownership validation pattern defined (`WHERE user_id = current_user.id`) for resource endpoints (RB-02).
- [ ] PostgreSQL RLS policies prepared for `students`, `conversations`, `messages`, `quizattempts`, `performance` using `app.current_user_id` (RB-05).
- [ ] Request middleware sets `app.current_user_id` per authenticated request (RB-05).
- [ ] Tests: role-hierarchy test (admin accesses teacher endpoint); ownership/IDOR-rejection test (403 for another user's resource); RLS policy SQL review.

### Subphase I — JWT issuer/audience validation

Finding: AUTH-05

Acceptance criteria:
- [ ] Access and refresh tokens carry `iss` and `aud` claims (AUTH-05).
- [ ] `decode_token` validates `issuer` and `audience` where applicable to deployment topology (AUTH-05).
- [ ] Tests: iss/aud claim presence test; token-with-wrong-issuer/audience-rejected test.

### Subphase J — Python environment restoration & automated testing

Basis: Security Review Section 8

Acceptance criteria:
- [ ] Working Python interpreter restored (environment task; not a source change).
- [ ] `pytest` installed and discoverable.
- [ ] `tests/test_basic.py` uses FastAPI `TestClient` (not Flask-style `app.test_client()`).
- [ ] `tests/test_db_connectivity.py` live-connection tests are conditional/skippable without PostgreSQL.
- [ ] Full test suite collects and runs; auth unit tests pass.
- [ ] New security tests (from Section 6) added and passing where environment permits.
- [ ] No test results or coverage figures are fabricated; where tests cannot run (no DB, no interpreter), that limitation is documented.

- [ ] `001_initial_schema.py` unmodified.
- [ ] Tests: migration script parses without errors; downgrade reverses upgrade (offline validation).

### Subphase D — Authentication core: cookie storage & token-type separation

Findings: AUTH-02, AUTH-04

Acceptance criteria:
- [ ] Login and refresh set access and refresh tokens via `Set-Cookie` with `HttpOnly`, `Secure` (conditional on HTTPS), `SameSite=Strict` (or Lax), `Path=/api`, and `Expires`/`Max-Age` (AUTH-02).
- [ ] Login and refresh responses do **not** include `access_token`/`refresh_token` in JSON body (AUTH-02).
- [ ] JWTs carry a `type` claim (`"access"` or `"refresh"`) (AUTH-04).
- [ ] `get_current_user` rejects a token whose `type` is not `"access"` (401) (AUTH-04).
- [ ] Refresh endpoint expects a token whose `type` is `"refresh"`; rejects otherwise (401) (AUTH-04).
- [ ] `decode_token` validates signature, expiry, and type context (AUTH-04).
- [ ] Tests: cookie-attribute test; token-in-body absence test; type-claim test; refresh-as-access-rejection test (401).

## 8. Risks and Unresolved Decisions

| Risk | Severity | Description | Mitigation |
|------|----------|-------------|------------|
| Python interpreter unavailable | HIGH | No working Python in this environment; tests cannot be executed; runtime security controls unverifiable. | Restore interpreter before remediation execution; document test-execution gap; validate statically where possible. |
| AUTH-01 blocks all runtime validation | CRITICAL | Application cannot start; no endpoint reachable until fixed. | Subphase A is first and unblocks all subsequent validation. |
| Frontend token handling out of scope | MEDIUM | Moving tokens to HTTP-only cookies requires frontend changes (read cookies, not localStorage bearer tokens); frontend is a separate project. | Backend remediation proceeds; document required frontend coordination as a dependency for end-to-end cookie auth. |
| Phase 01B report missing | MEDIUM | Cannot perform document-to-document Phase 01B vs 01C consistency check. | Proceed with code-level inspection; flag missing report as a documentation gap to resolve separately. |
| `permissions` type alignment | MEDIUM | Model (`Text`) vs migration (`sa.JSON()`) vs Phase 00B (JSONB) mismatch; changing type may affect existing data. | Align on JSONB in model + future migrations; preserve `001_initial_schema.py`; add data-conversion step only if table is populated in production. |
| RLS deferred to Phase 01D+ | MEDIUM | Conflicts with Phase 00B Phase 1 acceptance criterion "RBAC enforced on endpoints." | Prepare RLS policies and `app.current_user_id` middleware in Subphase H; enable enforcement in Phase 01D. |
| No rate limiting on auth endpoints | MEDIUM | Not a security-review finding ID but noted as outstanding; exposes register/login/refresh to brute-force. | Defer to a dedicated rate-limiting task; document as post-Phase-01C hardening. |
| CSRF dependency selection | LOW | Introducing a CSRF middleware may add a dependency; strategy says no unapproved dependencies. | Prefer double-submit cookie pattern using existing dependencies (FastAPI + python-jose/passlib) before adding new packages. |
| `Secure` cookie attribute requires HTTPS | INFORMATIONAL | `Secure` cookies are only sent over HTTPS; local dev over HTTP will not persist them. | Use `Secure=True` conditional on environment (or `Secure=False` in dev via env flag); document dev vs prod cookie behavior. |

### Dependencies on other remediation tasks (summary)

- **B → D/E:** Single engine/session and canonical `get_db()` required before auth endpoints can reliably read/write tokens and refresh-token rows.
- **C → E:** `refresh_tokens` table required before rotation/revocation/reuse detection can be implemented.
- **D → E:** Token-type separation and cookie storage define the contract that refresh lifecycle operates on.
- **B → H:** Stable session layer required before ownership/RLS enforcement is meaningful.
- **J → A:** Working Python interpreter required before any test can validate Subphase A fixes.

---

**End of plan.** This is a read-only remediation plan. No application source files are modified, no migrations are applied, and no Phase 01D work is initiated. Await explicit approval before execution.

