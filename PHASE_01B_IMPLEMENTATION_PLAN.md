# AI Teacher — PHASE 01B: Database Infrastructure Setup

## Implementation Plan

## 1. Proposed Database Architecture

### 1.1 Technology Stack

| Component | Choice | Rationale |
|-----------|--------|-----------|
| **Database** | PostgreSQL | Production-grade, open-source, ACID-compliant, FERPA-compatible data storage |
| **ORM** | SQLAlchemy 2.x | Consistent with Phase 00B architecture; full features; synchronous or async support |
| **Migration** | Alembic | Standard SQLAlchemy migration tool; no Redis or unnecessary infrastructure |
| **Driver** | psycopg2-binary (sync) or asyncpg (async) | Pure PostgreSQL driver; choice depends on sync/async decision |
| **Connection Pool** | SQLAlchemy `QueuePool` (sync) or `AsyncQueuePool` (async) | Connection pooling for production readiness |
| **Row-Level Security** | PostgreSQL RLS (planned for future phase) | Designed for future implementation; not activated in Phase 01B |

### 1.2 Sync vs Async Deliberate Choice

## 2. Files to Create or Modify

### New Files

| File | Purpose |
|------|---------|
| `alembic/versions/001_initial_schema.py` | First Alembic migration — creates all planned tables (design only) |
| `alembic/head.py` | Alembic migration head reference |
| `tests/test_db_connectivity.py` | Database connectivity and basic operation tests |
| `backend/db.py` | Database engine creation, session management |
| `backend/models/` (directory) | SQLAlchemy model definitions (planned for later phase) |
| `backend/schemas/` (directory) | Pydantic schemas (planned for later phase) |

### Modified Files

## 3. Dependencies and Version Choices

### 3.1 Core Dependencies (Add to `backend/requirements.txt`)

```txt
# Phase 01B additions
sqlalchemy>=2.0.0    # SQLAlchemy ORM 2.x
psycopg2-binary>=2.9.0  # Sync PostgreSQL driver (chosen for sync approach)
alembic>=1.12.0       # Database migration tool
# asyncpg>=0.29.0     # (Optional) async driver — not installed in Phase 01B
# async-sqlalchemy>=0.22.0  # (Optional) async ORM — not installed in Phase 01B
```

### 3.2 Version Rationale

## 4. Database Session Lifecycle

### 4.1 Session Management Strategy

**Synchronous context manager pattern:**

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import QueuePool

# Engine creation (in backend/db.py)
engine = create_engine(
    DATABASE_URL,
    poolclass=QueuePool,
## 5. Alembic Migration Strategy

### 5.1 Alembic Initialization

```bash
# From backend directory
cd D:\AI_assistent\AIteacher\backend
alembic init alembic
```

This creates:
- `alembic/env.py` — environment configuration
- `alembic/script.py.mako` — migration script template
- `alembic/versions/` — directory for migration files

## 6. Testing Strategy

### 6.1 Database Connectivity Tests

**`tests/test_db_connectivity.py`** — pytest tests:

```python
import pytest
from sqlalchemy import create_engine, text
from backend.config import settings

class TestDatabaseConnectivity:
    """Basic database connectivity and configuration tests."""
    
    def test_database_url_configured(self):
## 7. Security Considerations

### 7.1 Credential Management

- **Never hardcode credentials** — `DATABASE_URL` must come from environment variables only
- `.env.example` provides placeholder format — no actual passwords
- Environment variables loaded via `python-dotenv` (already in Phase 01A)
- Production deployment must set `DATABASE_URL` via system environment or Docker secrets

### 7.2 Connection Pool Security

- `pool_size` configured conservatively (default 5) — prevents connection exhaustion
- `max_overflow` set to 10 — allows temporary spikes without unbounded growth
- `pool_timeout` set to 30 seconds — prevents indefinite hanging
- `pool_pre_ping=True` — recommended for production; detects dropped connections
## 8. Acceptance Criteria

### 8.1 Technical Acceptance Criteria

| Criterion | Description |
|-----------|-------------|
| `DB_API_001` | `DATABASE_URL` environment variable is configured and SQLAlchemy engine creates successfully |
| `DB_API_002` | `alembic init` completed; `alembic upgrade head` runs without errors |
| `DB_API_003` | `get_db()` dependency yields sessions that close properly |
| `DB_API_004` | `/api/v1/db/health` endpoint returns `{"status": "healthy"}` when DB operational |
| `DB_API_005` | `alembic current` shows correct head revision |
| `DB_API_006` | `alembic downgrade base` rolls back to starting state without data loss |
| `DB_API_007` | Connection pool (`QueuePool`) configured with `pool_size=5`, `max_overflow=10`, `pool_timeout=30` |
| `DB_API_008` | No credentials hardcoded in source files — all from environment variables |

### 8.2 Testing Acceptance Criteria

| Criterion | Description |
|-----------|-------------|
| `DB_TEST_001` | `tests/test_db_connectivity.py` all 4+ tests pass |
| `DB_TEST_002` | Alembic migration `001_initial_schema.py` runs on fresh test database |
| `DB_TEST_003` | Session creation and closure tested with `TestSessionLifecycle` |
| `DB_TEST_003` | Health endpoint returns correct JSON structure |
| `DB_TEST_004` | Test runs against sync driver (psycopg2) — no async dependencies |

### 8.3 Documentation Acceptance Criteria

| Criterion | Description |
|-----------|-------------|
| `DOC_001` | `PHASE_01B_IMPLEMENTATION_PLAN.md` created and comprehensive |
| `DOC_002` | `backend/config.py` documents all database-related env vars |
| `DOC_003` | `alembic/env.py` configured with `target_metadata = Base.metadata` |
| `DOC_004` | `backend/requirements.txt` includes `sqlalchemy`, `psycopg2-binary`, `alembic` |
| `DOC_005` | Session lifecycle pattern documented in plan (context manager `get_db()`) |

---
## 9. What Is Explicitly Not Included

The following are explicitly excluded from Phase 01B and will be addressed in later phases:

- ❌ Authentication (JWT, OAuth2, sessions) — Phase 01C
- ❌ Password hashing (bcrypt, passlib) — Phase 01C
- ❌ RBAC/role-based access control — Phase 01C
- ❌ User, student, or teacher CRUD operations — Phase 01C+
- ❌ Student JSON data migration — Phase 01D or later
- ❌ AI or Ollama integration — beyond Phase 01B scope
- ❌ Conversations or messages tables/data — Phase 01D+
- ❌ Quizzes or assessments — Phase 01E+
- ❌ TTS or OCR functionality — beyond Phase 01B
- ❌ Frontend development — separate Next.js project
- ❌ Row-Level Security policies — designed for future phase after auth
- ❌ Database user management/privilegrants beyond minimum — DBA function
- ❌ Connection pooling tuning beyond basic `QueuePool` config
- ❌ Read replicas, sharding, or clustering — single-database setup only
---
## 10. Implementation Plan Summary

| Aspect | Decision |
|--------|----------|
| **Database** | PostgreSQL |
| **ORM** | SQLAlchemy 2.x (sync) |
| **Driver** | psycopg2-binary |
| **Migrations** | Alemic 1.12+ |
| **Session Model** | `get_db()` context manager, `db.close()` in `finally` |
| **Pool** | `QueuePool` with `pool_size=5`, `max_overflow=10`, `pool_timeout=30`, `pool_pre_ping=True` |
| **Health Endpoint** | `/api/v1/db/health` |
| **Credentuals** | Environment variables only (`DATABASE_URL`) |
| **RLS Design** | Planned for future; tables include `user_id` columns |
| **Exclusions** | No auth, no CRUD, no AI, no TTS/OCR, no frontend |

---
*This Phase 01B implementation plan is designed as a planning document only. No source files are modified, no database connections are active, and no implementation code has been executed. Awaiting explicit approval before proceeding with file creation and implementation.*
---

### 7.3 Future RLS Considerations

- **Design for RLS, implement later** — All tables planned with `user_id` column for future RLS
- No `SELECT *` patterns — explicit column selection recommended for future RLS compatibility
- Indexes on `user_id` columns planned for query performance with RLS
- No RLS policies created in Phase 01B — designed for Phase 01C+ after auth implementation

### 7.4 Database User Privileges

- **Minimum required privileges** for application user:
  - `CREATE TABLE`, `CREATE VIEW` (for Alembic migrations)
  - `SELECT`, `INSERT`, `UPDATE`, `DELETE` on tables
  - `USAGE` on schemas
- **NOT required in Phase 01B**: `CREATE ROLE`, `ALTER DEFAULT PRIVILEGES`, advanced RLS operations
---
        """DATABASE_URL must be set in environment."""
        assert settings.DATABASE_URL is not None
        assert "postgresql://" in settings.DATABASE_URL
    
    def test_engine_creation(self):
        """SQLAlchemy engine must create successfully."""
        engine = create_engine(settings.DATABASE_URL)
        assert engine is not None
    
    def test_connection(self):
        """Must be able to obtain a connection."""
        engine = create_engine(settings.DATABASE_URL)
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1")).scalar()
            assert result == 1
    
    def test_session_creation(self):
        """SQLAlchemy session must create and close properly."""
        from backend.db import SessionLocal
        db = SessionLocal()
        assert db is not None
        db.close()
```

### 6.2 Session Lifecycle Tests

- `test_session_create_close` — session creation and proper closure
- `test_session_commit_rollback` — commit on success, rollback on error
- `test_pool_under_load` — connection pool handles multiple concurrent requests (basic test)

### 6.3 Alembic Migration Tests

- `test_migration_head` — `alembic upgrade head` runs successfully
- `test_migration_down` — `alembic downgrade base` works
- `test_migration_isolated` — migration works on isolated/test database

### 6.3 Health Endpoint Tests

- `test_db_health_endpoint` — `/api/v1/db/health` returns 200 when DB operational
- `test_db_health_offline` — endpoint handles DB unavailability gracefully
```
---
### 5.2 Migration Strategy

| Migration | Description |
|-----------|-------------|
| `001_initial_schema.py` | Creates all planned tables (design-only; actual column definitions subject to review) |
| `002_add_rls_policies.py` | **Excluded from Phase 01B** — RLS policies designed later |
| `003_add_sample_data.py` | **Excluded from Phase 01B** — sample data seeding later |

### 5.3 Migration Review Checklist

- [ ] All `CREATE TABLE` statements use appropriate PostgreSQL types
- [ ] All primary keys defined (typically `id` as Integer, nullable=False, autoincrement=True)
- [ ] All `created_at` columns use `server_default=func.now()`
- [ ] All foreign keys have `ondelete='CASCADE'` or appropriate strategy
- [ ] No `TEXT` columns without length limits on PostgreSQL (VARCHAR preferred for constrained data)
- [ ] Enum types considered for: `role.name`, `user.role`, `student.grade_level`, `question.difficulty`, `quiz.time_limit` unit

### 5.4 Alembic Configuration (`alembic/env.py`)

```python
from logging.config import fileConfig
from sqlalchemy import engine_from_config
from alembic import context

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# add model's MetaData object here for 'autogenerate' support
target_metadata = Base.metadata  # From backend/models.py (not created yet)

# other values from the config, defined by the needs of env.py,
# may need to be overridden here

def run_migrations_offline():
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.run_migrations_offline()

def run_migrations_online():
    """Run migrations in 'online' mode."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section),
        prefix="sqlalchemy.",
    )
    
    with connectable.connect() as connection:
        context.configure(
            connection=connection, 
            target_metadata=target_metadata
        )
        context.run_migrations()
```

### 5.5 Migration Testing

- `alembic upgrade head` — verifies migration runs without error
- `alembic downgrade base` — verifies can roll back to start
- `alembic current` — shows current revision head
- Test with fresh database: `createdb ai_teacher_test && alembic upgrade head`
---
    pool_size=5,           # 5 persistent connections
    max_overflow=10,       # +10 temporary connections
    pool_timeout=30,       # 30 seconds timeout
    echo=False,            # Set True in DEBUG mode for SQL logging
)

# Session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Dependency injection (FastAPI)
def get_db():
    """Yield a database session, ensuring proper cleanup."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

### 4.2 Session Lifecycle Rules

1. **Creation** — Session created per request via `get_db()` dependency
2. **Usage** — Session used within FastAPI endpoint function
3. **Commit/Rollback** — Endpoint responsible for `db.commit()` or `db.rollback()`
4. **Closure** — `finally` block ensures `db.close()` always executes
5. **Connection Pool Return** — `db.close()` returns connection to `QueuePool`
6. **Error Handling** — Any exception during request triggers `db.rollback()` before close

### 4.2 Example Endpoint Pattern

```python
from fastapi import Depends, APIRouter
from sqlalchemy.orm import Session
from backend.db import get_db

router = APIRouter(prefix="/api/v1")

@router.get("/api/v1/stats/db")
def db_stats(db: Session = Depends(get_db)):
    """Example of proper session usage."""
    try:
        # Perform database operations
        result = db.execute("SELECT 1").scalar()
        db.commit()  # Commit if operations succeed
        return {"status": "ok", "query_result": result}
    except Exception:
        db.rollback()  # Rollback on error
        raise
```
---
| Dependency | Version | Reason |
|------------|---------|--------|
| `SQLAlchemy` | >=2.0.0 | Major version jump from 1.x; requires Python 3.9+; Phase 01A Python 3.11 compatible; introduces new API patterns (sync/async) |
| `psycopg2-binary` | >=2.9.0 | Sync PostgreSQL driver; binary distribution avoids compile issues; well-maintained; compatible with SQLAlchemy 2.x |
| `Alemic` | >=1.12.0 | Supports SQLAlchemy 2.x migration features; familiar API for Phase 00B users |
| `python-dotenv` | >=1.0.0 | Already in Phase 01A; reused for DATABASE_URL management |

### 3.2 Excluded Dependencies (Not in Phase 01B)

- `asyncpg` — reserved for Phase 01C+ if async chosen
- `redis` — explicitly excluded per Phase 00B/01B requirements
- `passlib[bcrypt]` — reserved for auth phase (Phase 01C+)
- `python-jose[jwt]` — reserved for auth phase (Phase 01C+)
---
| File | Modification |
|------|-------------|
| `backend/config.py` | Add `DATABASE_URL` env var; add `SYNC_DATABASE_URL` if async chosen; add `DB_ECHO` for debug SQL logging |
| `backend/app.py` | Add database dependency injection (`get_db`) — **read-only**; will add in Phase 01C after auth |
| `backend/api/v1/router.py` | Add `/api/v1/db/health` endpoint — **read-only**; will add DB check logic |
| `backend/.env.example` | Add database configuration variables |

### Files Not Modified (Preserved)

- `AI.py` — monolithic Streamlit app, unchanged
- `PROJECT_AUDIT_REPORT.md` — Phase 00A audit, unchanged
- `requirements.txt` — Phase 01A versions, unchanged (may be updated in Phase 01B for db drivers)
- `backend/tests/test_basic.py` — unchanged (Phase 01A tests)
- No existing source files overwritten or deleted
---
**Decision: Synchronous database access (SQLAlchemy 2.x with psycopg2-binary)**

**Rationale:**
1. **Simplicity** — Synchronous code is easier to understand, debug, and maintain for the current team
2. **Phase 00B Compatibility** — The existing architecture document doesn't mandate async; synchronous is acceptable
3. **Fewer Dependencies** — sync driver has fewer moving parts than async setup (event loop, session management)
4. **Current Usage** — Phase 01A used synchronous FastAPI with `test_client()`, maintaining sync consistency
5. **Future Async Path** — Async can be added later via `asyncpg` and `asyncmy` without refactoring sync code paths
6. **FastAPI Compatibility** — FastAPI works perfectly with sync database dependencies; `run_in_executor` available if needed

**If async is desired later:** Replace `psycopg2-binary` with `asyncpg`, update session management, and update the Alembic configuration — but this is explicitly Phase 01B+.

### 1.3 Entity Relationship Overview (Planned, Not Implemented)

*(Design only — no models created yet)*

Planned entities (for design review only):
- `users` — email, password_hash (hashed in future phase), role, is_active, is_verified, created_at
- `roles` — name, permissions (JSONB)
- `students` — user_id (FK), average_marks, grade_level, learning_style, profile_data (JSONB)
- `teachers` — user_id (FK), subjects (JSONB), specialization, biography, max_concurrent_students
- `conversations` — id (UUID), user_id (FK), title, is_active, metadata (JSONB), created_at, updated_at
- `messages` — id (UUID), conversation_id (FK), role, content, created_at, metadata (JSONB)
- `quizzes` — id, teacher_id, title, description, subject, grade_level, time_limit, is_active, created_at
- `questions` — id, quiz_id, text, options (JSONB), correct_option, explanation, difficulty
- `quiz_attempts` — id, student_id, quiz_id, score, max_score, completed_at, time_taken, answers (JSONB)
- `student_performance` — id, student_id (UNIQUE), current_average, total_quizzes, accuracy_percentage, last_assessed, grade_level

### 1.4 Row-Level Security (RLS) Design (Future, Not Implemented)

**Design requirement for future phase:**
- RLS policies will be designed with a user/tenant transaction-context strategy
- Context passed via FastAPI dependency `get_current_user()` (not implemented yet)
- Policy templates planned for:
  - Students: `USING (user_id = current_user_id())`
  - Teachers: `USING (teacher_id = current_user_id())` OR `USING (user_id IN (SELECT student_id FROM teachers WHERE teacher_id = current_user_id()))`
  - Admins: `USING (role_id = (SELECT id FROM roles WHERE name = 'admin'))`
- Context function `current_user_id()` to be designed in a later phase after auth implementation
---
**Phase:** 01B — Database Infrastructure Setup
**Status:** Plan — Awaiting Approval
**Repository:** `D:\AI_assistent\AIteacher`
**Base Phase:** Phase 00A Audit, Phase 01A Backend Foundation
**Date:** 12/23/2026

---