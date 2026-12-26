
## 8. Phased Implementation Roadmap (Clarified)

### Retained Eight-Phase Structure with Clarified Dependencies

#### Phase 1: Foundation & Authentication
- **Dependencies**: None
- **Acceptance criteria**: Docker Compose brings up API, DB, Ollama; API docs at `/api/docs`; JWT auth working (login/logout); RBAC enforced on endpoints; Health check returns OK
- **Testing**: Integration tests for auth flow; Database connection test; Migration rollback test

#### Phase 2: AI Provider Abstraction & Ollama Integration
- **Dependencies**: Phase 1 (database, auth) must be complete
- **Acceptance criteria**: `/api/v1/ai/query` endpoint works with Ollama; Streaming responses functional; Error messages displayed gracefully; Model configurable via env var; Falls back gracefully on timeout
- **Testing**: Unit tests for AI service; Integration tests with Ollama (if available); Streaming connectivity test

#### Phase 3: Student Data Migration & Management
- **Dependencies**: Phase 1 & 2 foundation
- **Acceptance criteria**: All 3 students importable (including "Simson" format); Average calculation matches original logic (within floating point); Student data accessible via API; JSON files kept as backup during transition
- **Testing**: Import accuracy test (compare JSON averages to DB calculations); Edge case tests (missing data, null marks)

#### Phase 4: Conversation & Message Management
- **Dependencies**: Phase 1, 2, 3 (student data)
- **Acceptance criteria**: Conversations persist across sessions; History displays correctly in UI; AI context includes recent messages; Export functionality works
- **Testing**: Persistence test (create, read, update conversations); Context trimming test; Export format test

#### Phase 5: Quiz & Assessment Interface
- **Dependencies**: Phase 1-4
- **Acceptance criteria**: Teacher can create quiz with questions; Student can take quiz; Results stored and displayed; Performance tracked in student profile
- **Testing**: Quiz creation and question addition; Quiz attempt submission; Score calculation; Performance aggregation

#### Phase 6: TTS, OCR, & Supporting Features
- **Dependencies**: Phase 1-5
- **Acceptance criteria**: TTS plays answer text; OCR extracts text from uploaded images; Uploads validated and stored; Fallback works when primary engine fails
- **Testing**: TTS playback test (unit-level); OCR accuracy test with sample images; Upload validation test

#### Phase 7: Administrator Dashboard & Reporting
- **Dependencies**: All previous phases
- **Acceptance criteria**: Admin can manage users; System metrics display; Reports generate correctly; Data export functional
- **Testing**: Admin UI accessibility; API permission tests; Data export integrity

#### Phase 8: Monitoring, Logging & DevOps
- **Dependencies**: All phases
- **Acceptance criteria**: Logs are structured JSON; Health checks pass; Metrics visible in Prometheus; Backups verified restorable
- **Testing**: Load testing; Failure scenario tests; Backup restore drill

---

## 7. Backend Student Data Isolation and RBAC (Corrected)

### Role-Based Access Control (RBAC)

- **Role model**: `roles` table with `name` (student/teacher/admin) and `permissions` (JSONB)
- **FastAPI dependency**: `current_user` and `current_role` injected via dependency injection into every endpoint
- **Permission checks**: Decorator-like pattern `require_role("teacher")` or `require_permission("students.read")` on endpoint functions
- **Role hierarchy**: admin > teacher > student; each role has specific permitted actions

### Student Data Isolation

- **Row-Level Security (RLS)**: PostgreSQL RLS policies on all student-related tables (`students`, `conversations`, `messages`, `quizattempts`, `performance`)
- **User ID filtering**: Every query that accesses student data includes `WHERE user_id = current_user.id` or `WHERE student_id = current_user.id`
- **Teacher-owned data**: `teacher_id` field on quizzes, conversations; enforced via FastAPI dependency that validates `teacher_id` matches current user's teacher record
- **Student-owned data**: Students can only access their own data; `student_id` matches `current_user.id`; attempt to access another student's data returns 403 Forbidden
- **Admin override**: Admin role can bypass isolation policies for legitimate administrative purposes; all admin actions logged for audit

### Specific RLS Policies (PostgreSQL examples)

```sql
-- Students can only see their own conversations
CREATE POLICy "Students own conversations" ON conversations
    USING (user_id = current_setting('app.current_user_id')::integer);

-- Teachers can see conversations in their classes
CREATE POLICY "Teachers own class conversations" ON conversations
    USING (teacher_id = current_setting('app.current_user_id')::integer);

-- Admins can see all data
CREATE POLICY "Admins see all" ON conversations
    USING (role_id = (SELECT id FROM roles WHERE name = 'admin'));
```

### FastAPI Enforcement Pattern

```python
# Dependency to get current user and enforce isolation
def get_current_user(db: Session = Depends(get_db), token: str = Depends(oauth2_scheme)) -> models.User:
    user = crud.user.get_by_token(db, token=token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid authentication credentials")
    # Enforce student data isolation
    if user.role.name == "student":
        # Student can only access their own resources
        pass  # RLS handles this at DB level
    elif user.role.name == "teacher":
        # Teacher can access their own students' data
        pass  # RLS handles this at DB level
    return user

# Endpoint with automatic isolation
@router.get("/api/v1/students/{student_id}", response_model=StudentSchema)
def get_student(student_id: int, current_user: models.User = Depends(get_current_user)):
    # FastAPI + RLS ensures student_id matches current_user.id for students
    # Teachers can access any student in their class
    return crud.student.get(db, id=student_id)
```
---

## 6. Deployment Environment Separation (Corrected)

### Local Development
- **FastAPI**: `http://localhost:8000` with debug mode
- **Ollama**: `http://host.docker.internal:11434` or `http://localhost:11434` (direct host access from Docker container)
- **Frontend**: `http://localhost:3000` with hot-reload
- **Database**: PostgreSQL local or Docker container `postgres:15`
- **Environment**: `.env.local` with development settings
- **Ollama network**: Direct localhost access; no TLS required; suitable for development only

### On-Premise Deployment
- **FastAPI**: Docker container on-premise servers; exposed via internal load balancer
- **Ollama**: Docker container on same Docker network as FastAPI; `http://ollama:11434` within Docker Compose; TLS termination at reverse proxy (Traefik/Nginx)
- **Frontend**: Docker container served via Nginx reverse proxy; HTTPS with internal certificates
- **Database**: PostgreSQL on-premise with pgBackrest backup; Row-Level Security (RLS) enabled
- **Environment**: `.env.prod` with production settings; internal DNS service discovery
- **Ollama network**: Same Docker network as FastAPI; no public internet access; TLS via self-signed certificates terminated at reverse proxy; firewall rules allow only FastAPI-Ollama communication

### Hosted Deployment (Cloud)
- **FastAPI**: Render.com / Railway / ECS Fargate; scalable container infrastructure
- **Ollama**: Separate VM or cloud GPU instance; exposed via HTTPS endpoint; or use hosted LLM provider (but Phase 00B requires local Ollama)
- **Frontend**: Vercel / Netlify; CDN-deployed with edge routing
- **Database**: Cloud PostgreSQL (Supabase / Railway / Aurora); IAM-based access control
- **Environment**: Secret management via platform (Vault / Render Secrets); no local .env files
- **Ollama network**: Outbound HTTPS to Ollama host; mutual TLS or VPN tunnel between FastAPI and Ollama; possible latency considerations; may require model quantization optimization for WAN conditions

### Ollama Network Security Summary

| Scenario | FastAPI → Ollama | Security |
|----------|-----------------|----------|
| Local Dev | `http://host.docker.internal:11434` | None; trusted network |
| On-Premise | `http://ollama:11434` (Docker net) + reverse proxy TLS | Firewall restricted; TLS at proxy |
| Hosted | HTTPS to Ollama host + VPN/mTLS | Mutual TLS or VPN; encrypted WAN link |

---

## 5. Next.js App Router Structure (Corrected)

### Page and Layout Conventions

- **`app/page.tsx`**: Default page for route directory; use for route root pages
- **`app/layout.tsx`**: Root layout wrapping all pages; include `<html>`, `<head>`, and `<body>`; add global CSS and providers
- **Route files**: `app/dashboard/student/page.tsx` for student dashboard; `app/dashboard/teacher/page.tsx` for teacher dashboard
- **Avoid unnecessary API routes**: Only create `app/api/.../route.ts` when truly needed for backend logic; prefer server actions or centralized API routes under `app/api/v1/`
- **Convention over configuration**: Follow Next.js App Router conventions - `page.tsx` for UI, `loading.tsx` for streaming, `error.tsx` for error boundaries, `not-found.tsx` for 404s
- **Component organization**: `components/ui/` for shadcn/ui base components; `components/student/`, `components/teacher/` for domain-specific components; no API routes in components folder

---

## 4. Service and Repository Responsibilities (Corrected)

### Clear Separation of Concerns

- **CRUD Layer**: Responsible for database operations only - creating, reading, updating, and deleting records. No business logic. Maps directly between SQLAlchemy models and Pydantic schemas.

- **Services Layer**: Contains actual business logic - AI prompt construction, validation, calculation, orchestration. Uses CRUD functions to interact with the database. Import CRUD from `app.crud.*`, not the other way around.

- **Middleware**: Cross-cutting concerns - authentication, rate limiting, validation. Does not contain business logic specific to any domain.

- **Avoid Duplicated Business Logic**: All business rules live in one place - the Services layer. CRUD functions are thin wrappers. If multiple services need the same logic, extract it to a utility function or a base service class.

- **Example**: `calculate_average()` logic exists in `services/progress-service.py`, not duplicated in `crud/student.py` or `api/students.py`. The API endpoint calls the service, which calls the CRUD.

---

## Security and Privacy Design Corrections

### 3. Secure Authentication Design (Corrected)

Replace the localStorage authentication-token approach with a secure design using HTTP-only secure cookies:

- **HTTP-only secure cookies**: Authentication tokens stored in HTTP-only, Secure cookies set by the FastAPI response header; inaccessible to JavaScript, preventing XSS token theft
- **CSRF protection**: FastAPI enables CSRF protection via `fastapi_csrmiddleware` or `python-fastapi-security`; cookies areSameSite=lax/strict by default; double-submit cookie pattern for API endpoints
- **Session expiry**: Access tokens short-lived (15 minutes); refresh tokens stored in HttpOnly cookies with longer expiry (7 days); token rotation on each use
- **Refresh handling**: Frontend refreshes access token via `/api/v1/auth/refresh` endpoint when access token expires; backend validates refresh token, issues new access token pair; insecure fallback to re-authentication
- **Cookie configuration**: `Set-Cookie: session_token=...; HttpOnly; Secure; SameSite=Strict; Path=/api`; frontend reads token only from cookies, never from localStorage or sessionStorage
- **Token blacklisting**: Backend maintains token revocation list; immediate invalidation on logout; refresh token rotation prevents reuse attacks

This design eliminates the vulnerabilities of localStorage-based token storage while maintaining a smooth developer experience.

---
# PHASE 00B — PRODUCTION ARCHITECTURE DESIGN

## AI Teacher — Sarvesh Software Solutions

**Repository:** `D:\AI_assistent\AIteacher`
**Base Phase:** Phase 00A Audit Report

---

## 1. Executive Summary

This document presents a comprehensive production architecture design for transforming the AI Teacher hackathon prototype into a commercial, production-ready educational AI platform. The existing project is a monolithic Streamlit application with a single file (`AI.py`) containing all logic, using Google Gemini API as the sole AI provider, static JSON files for student data, and no database, authentication, or deployment configuration.

The proposed architecture replaces the monolithic Streamlit design with a modular, scalable system using:
- **Frontend:** Next.js + TypeScript with App Router
- **Backend:** FastAPI + Python
- **AI Runtime:** Ollama (local LLMs)
- **Database:** PostgreSQL with SQLAlchemy ORM
- **Migrations:** Alembic

This design is modular, production-oriented, and incremental — enabling step-by-step migration from the existing hackathon prototype without unnecessary rewrites.

## 14. Final Recommendations

### 14.1 Immediate Actions (Week 1-2)

1. **Do not modify existing source files** — Preserve `AI.py`, `students.json`, etc. as-is for reference
2. **Create `PHASE_00B_PRODUCTION_ARCHITECTURE.md`** — This document is being created
3. **Set up repository structure** — Add `.gitignore` entries for new artifacts (Docker, logs, `.env`)
4. **Initialize Ollama** — Pull and benchmark recommended model(s) on RTX 4050
5. **Create environment variable template** — `.env.example` with all required variables

### 14.2 Short-Term Priorities (Month 1)

1. **Set up FastAPI + PostgreSQL + Alembic** — Foundation Phase 1
2. **Migrate student data** — Import from JSON to DB with format normalization
3. **Implement AI provider abstraction** — Ollama as primary
4. **Build basic authentication** — JWT, roles, RBAC
5. **Create Docker Compose** — Local development environment

### 14.3 Medium-Term Priorities (Month 2-3)

1. **Implement full AI tutoring endpoint** — Streaming, context, personalization
2. **Build student dashboard** — Progress, average, quiz history
3. **Teacher quiz creation** — Questions, attempts, results
4. **Conversation persistence** — History, search, export
5. **TTS and OCR supporting features**

### 14.4 Long-Term Priorities (Month 4+)

1. **Administrator dashboard** — Full platform management
2. **Monitoring and logging** — Production observability
3. **Compliance verification** — FERPA, COPPA, GDPR as applicable
4. **Performance optimization** — Caching, connection pooling, query optimization
5. **Scalability improvements** — Multiple Ollama instances, read replicas

### 14.5 Key Principles

1. **Incremental migration** — Preserve existing functionality; don't break working features
2. **Provider independence** — AI service abstraction enables future provider switches
3. **Security by design** — RBAC, input validation, secret management from day one
4. **Educational data protection** — Privacy, compliance, minor data protection prioritized
5. **Production-ready from start** — Docker, CI/CD, testing, monitoring from Phase 1
6. **No unnecessary rewrites** — Build on existing logic; extract and abstract rather than discard

### 14.6 What This Document Does NOT Contain

- ❌ No application code written (design-only phase)
- ❌ No database schemas created (Alembic migrations planned but not executed)
- ❌ No Ollama models downloaded (benchmark first)
- ❌ No existing files modified or deleted
- ❌ No dependency modifications (`requirements.txt` unchanged)
- ❌ No commitment or Git pushes

---
---
## Appendix A: Verified Ollama Status

```
ollama --version → 0.40.25
ollama list → (empty — no models loaded)
```

**Important**: No Ollama models are currently installed. Benchmarking on the RTX 4050 (6GB VRAM) must occur before model finalization. Do not download models during Phase 00B.

## Appendix B: Key Existing Files (Checksums for Reference)

- `AI.py` — 4,486 bytes, monolithic Streamlit app
- `students.json` — 736 bytes, student data (duplicate, inconsistent format)
- `student.json` — identical to students.json
- `student_data.json` — identical to students.json
- `requirements.txt` — 13 packages, many unpinned/unused
- `PROJECT_AUDIT_REPORT.md` — Phase 00A audit (preserved unchanged)
- `README.md` — 2 lines, 50 bytes (minimal)
- `robot_model.glb` — 4.7MB, unused 3D asset

## Appendix C: Dependency Inventory

| Package | Purpose | Status in New Architecture |
|---------|---------|---------------------------|
| `streamlit` | UI framework | **Replaced by Next.js** |
| `pyttsx3` | TTS engine | **Replace with edge-tts/bark** |
| `google-generativeai` | Gemini SDK | **Migration path only** |
| `panda3d` | 3D engine | **Unused — remove from new project** |
| `numpy` | Numerical computing | **Keep for data processing** |
| `requests` | HTTP client | **Replace with httpx** |
| `Pillow` | Image processing | **Keep for OCR preprocessing** |
| `speechrecognition` | Audio input | **Not required for Phase 1** |
| `gTTS` | Google TTS | **Replace with local TTS** |
| `pytesseract` | OCR | **Keep, cross-platform fix needed** |
| `python-dotenv` | Env vars | **Keep, improved management** |

## 13. Risks and Unresolved Decisions

| Risk | Impact | Mitigation |
|------|--------|------------|
| **Ollama model availability** | No models currently installed; benchmarking required before commitment | Run inference benchmarks on RTX 4050 before final model selection; keep Gemini as fallback during transition |
| **VRAM limitations (6GB)** | May limit model choices to 7B parameters at 4-bit quantization | Test multiple quantized models; consider CPU offload for less critical paths; optimize prompt sizes |
| **Data format inconsistencies** | "Simson" entry has "subject" vs "subjects" key | Create robust import script that normalizes both formats; map to unified DB schema |
| **Gemini API key dependency** | Existing code requires `GEMINI_API_KEY` | Create `.env.example` without actual key; migrate to provider abstraction; remove requirement before production |
| **Tesseract OCR on non-Windows** | Hardcoded Windows path in existing code | Package Tesseract in Docker; use cross-platform OCR library; test on target deployment OS |
| **Student data privacy (minors)** | Educational data has legal protections | FERPA/COPPA compliance verification; implement data isolation; add parental consent flows |
| **Rate limiting under load** | Educational usage patterns may trigger false positives | Configurable limits; whitelist educational institutions; monitor and adjust thresholds |
| **Streaming stability** | Network interruptions during streaming | Implement reconnection logic; fallback to non-streaming; show partial results |
| **Concurrent Ollama requests** | Multiple users hitting Ollama simultaneously | Connection pooling; rate limiting; model queue management; consider multiple Ollama instances |

### Decisions Requiring Approval

1. **Initial AI model**: `phi3:medium` vs `llama3:8b` at `Q4_K_M` — must benchmark on actual hardware
2. **Deployment model**: On-premise (Docker + local Ollama) vs Hosted (cloud with remote Ollama) — determines infrastructure requirements
3. **Gemini migration timeline**: When to remove Gemini dependency vs keep as fallback
4. **FERPA/COPPA compliance level**: Required legal verification before handling minor data
5. **Tesseract OCR strategy**: Package in Docker vs use server-installed; cloud-based OCR vs local
6. **Backup strategy details**: Retention period, storage location, encryption requirements

### Phase 7: Administrator Dashboard & Reporting

| Item | Details |
|------|---------|
| **Objective** | Full admin interface for platform management |
| **Scope** | - User management (CRUD), System settings, Analytics/dashboard, Log viewing, Data export/import, Backup management |
| **Expected files/modules** | `app/api/admin/`, dashboard components, analytics endpoints, reporting utilities |
| **Dependencies** | All previous phases |
| **Acceptance criteria** | - Admin can manage users - System metrics display - Reports generate correctly - Data export functional |
| **Testing requirements** | - Admin UI accessibility - API permission tests - Data export integrity |
| **Risks** | Admin privilege escalation; data export size limits; performance on large datasets |

### Phase 8: Monitoring, Logging & DevOps

| Item | Details |
|------|---------|
| **Objective** | Production observability and operations |
| **Scope** | - Structured logging implementation, Health check endpoints, Metrics collection (Prometheus), Alerting configuration, Backup verification, Disaster recovery test |
| **Expected files/modules** | `app/logging.py`, Prometheus metrics, Grafana dashboards, backup scripts, CI/CD pipeline |
| **Dependencies** | All phases |
| **Acceptance criteria** | - Logs are structured JSON - Health checks pass - Metrics visible in Prometheus - Backups verified restorable |
| **Testing requirements** | - Load testing - Failure scenario tests - Backup restore drill |
| **Risks** | Logging performance impact; metrics overhead; alert configuration errors |

### Phase 5: Quiz & Assessment Interface

| Item | Details |
|------|---------|
| **Objective** | Quiz creation, delivery, and results |
| **Scope** | - Quiz CRUD (teacher), Question bank management, Quiz attempt tracking, Scoring and results display, Performance analytics |
| **Expected files/modules** | `app/crud/quiz.py`, `app/crud/question.py`, `app/services/quiz-service.py`, API endpoints, UI components |
| **Dependencies** | Phase 1-4 |
| **Acceptance criteria** | - Teacher can create quiz with questions - Student can take quiz - Results stored and displayed - Performance tracked in student profile |
| **Testing requirements** | - Quiz creation and question addition - Quiz attempt submission - Score calculation - Performance aggregation |
| **Risks** | Scoring logic consistency; question option formatting; time limit enforcement |

### Phase 6: TTS, OCR, & Supporting Features

| Item | Details |
|------|---------|
| **Objective** | Text-to-speech and OCR functionality |
| **Scope** | - TTS endpoint with async execution, OCR endpoint with image preprocessing, File upload validation, Fallback TTS engines, Cross-platform TTS |
| **Expected files/modules** | `app/services/tts-service.py`, `app/api/uploads.py`, OCR engine configuration, file storage utilities |
| **Dependencies** | Phase 1-5 |
| **Acceptance criteria** | - TTS plays answer text - OCR extracts text from uploaded images - Uploads validated and stored - Fallback works when primary engine fails |
| **Testing requirements** | - TTS playback test (unit-level) - OCR accuracy test with sample images - Upload validation test |
| **Risks** | TTS engine availability; OCR accuracy variations; file storage limits; privacy concerns |

## 12. Phased Implementation Roadmap

### Phase 1: Foundation & Authentication

| Item | Details |
|------|---------|
| **Objective** | Establish clean architecture foundation; authentication and basic API |
| **Scope** | - FastAPI project structure, SQLAlchemy models, Alembic migrations, PostgreSQL database, JWT authentication, User role system (student/teacher/admin), .env.example template, Basic health check endpoint |
| **Expected files/modules** | `app/core/config.py`, `app/core/database.py`, `app/models/`, `app/schemas/`, `app/middleware/auth.py`, `alembic/`, `Dockerfile`, `docker-compose.yml` |
| **Dependencies** | None (fresh start within existing repo) |
| **Acceptance criteria** | - Docker Compose brings up API, DB, Ollama - API docs at `/api/docs` - JWT auth working (login/logout) - RBAC enforced on endpoints - Health check returns OK |
| **Testing requirements** | - Integration tests for auth flow - Database connection test - Migration rollback test |
| **Risks** | Database schema changes may affect existing data migration; Docker network configuration for Ollama |

### Phase 2: AI Provider Abstraction & Ollama Integration

| Item | Details |
|------|---------|
| **Objective** | Implement AI service layer with Ollama as primary provider |
| **Scope** | - `AIProvider` abstract base class, `OllamaProvider` implementation, `ProviderManager` for selection, Streaming support via Ollama, Prompt construction with personalization, Error handling, timeouts, circuit breaker |
| **Expected files/modules** | `app/providers/base.py`, `app/providers/ollama.py`, `app/providers/provider_manager.py`, `app/services/ai-service.py` |
| **Dependencies** | Phase 1 (database, auth) must be complete |
| **Acceptance criteria** | - `/api/v1/ai/query` endpoint works with Ollama - Streaming responses functional - Error messages displayed gracefully - Model configurable via env var - Falls back gracefully on timeout |
| **Testing requirements** | - Unit tests for AI service - Integration tests with Ollama (if available) - Streaming connectivity test |
| **Risks** | Ollama may not have models loaded; model quantization may not fit VRAM; streaming may have connection issues |

### Phase 3: Student Data Migration & Management

| Item | Details |
|------|---------|
| **Objective** | Migrate static JSON student data to PostgreSQL; preserve existing functionality |
| **Scope** | - Data import script from JSON to DB, Normalize "subject" vs "subjects" format, `calculate_average` service ported, Student profile CRUD endpoints, Average marks display in UI |
| **Expected files/modules** | `app/crud/student.py`, `app/services/progress-service.py`, `database/seed_data.py`, import/migration scripts |
| **Dependencies** | Phase 1 & 2 foundation |
| **Acceptance criteria** | - All 3 students importable (including "Simson" format) - Average calculation matches original logic (within floating point) - Student data accessible via API - JSON files kept as backup during transition |
| **Testing requirements** | - Import accuracy test (compare JSON averages to DB calculations) - Edge case tests (missing data, null marks) |
| **Risks** | "Simson" has different key structure; must handle gracefully without data loss |

### Phase 4: Conversation & Message Management

| Item | Details |
|------|---------|
| **Objective** | Persistent conversation history and messaging |
| **Scope** | - Conversation CRUD, Message persistence in PostgreSQL, Conversation context for AI prompts, Search/filter conversations, Export conversation history |
| **Expected files/modules** | `app/crud/conversation.py`, `app/crud/message.py`, `app/services/conversation-service.py`, API endpoints |
| **Dependencies** | Phase 1, 2, 3 (student data) |
| **Acceptance criteria** | - Conversations persist across sessions - History displays correctly in UI - AI context includes recent messages - Export functionality works |
| **Testing requirements** | - Persistence test (create, read, update conversations) - Context trimming test - Export format test |
| **Risks** | Context window management; large conversation performance; data privacy in exports |

## 11. Proposed Folder Structures

### 11.1 Frontend (Next.js + TypeScript)

```
ai-teacher/
├── src/
│   ├── app/
│   │   ├── favicon.ico
│   │   ├── layout.tsx
│   │   ├── globals.css
│   │   ├── auth/
│   │   │   ├── login-page.tsx
│   │   │   └── register-page.tsx
│   │   ├── dashboard/
│   │   │   ├── page.tsx
│   │   │   └── student/
│   │   │       └── page.tsx
│   │   │   ├── teacher/
│   │   │       └── page.tsx
│   │   │   └── admin/
│   │   │       └── page.tsx
│   │   ├── ai-tutor/
│   │   │   └── page.tsx
│   │   └── api/
│   │       └── ai/route.ts          # API route for AI queries
│   │       └── health/route.ts      # Health check endpoint
│   ├── components/
│   │   ├── ui/
│   │   │   ├── button.tsx
│   │   │   ├── card.tsx
│   │   │   ├── input.tsx
│   │   │   ├── label.tsx
│   │   │   └── dropdown.tsx
│   │   ├── chat/
│   │   │   ├── message-bubble.tsx
│   │   │   ├── chat-input.tsx
│   │   │   └── conversation-list.tsx
│   │   ├── layout/
│   │   │   ├── header.tsx
│   │   │   ├── sidebar.tsx
│   │   │   └── footer.tsx
│   │   ├── student/
│   │   │   ├── profile-card.tsx
│   │   │   ├── progress-chart.tsx
│   │   │   └── quiz-status.tsx
│   │   └── teacher/
│   │       ├── class-roster.tsx
│   │       ├── quiz-creator.tsx
│   │       └── student-progress.tsx
│   ├── lib/
│   │   ├── ai-service.ts          # API client for FastAPI
│   │   ├── auth.ts                # Auth token management
│   │   ├── storage.ts             # LocalStorage wrappers
│   │   └── validation.ts          # Zod schemas
│   ├── hooks/
│   │   ├── use-auth.ts
│   │   ├── use-chat.ts            # WebSocket or polling for messages
│   │   ├── use-progress.ts
│   │   └── use-student.ts
│   ├── types/
│   │   ├── student.ts
│   │   ├── conversation.ts
│   │   ├── quiz.ts
│   │   ├── ai-response.ts
│   │   └── global.d.ts
│   ├── styles/
│   │   ├── tailwind.config.js
│   │   └── styles.css
│   └── utils/
│       ├── formatters.ts
│       ├── helpers.ts
│       └── constants.ts
├── package.json
├── tailwind.config.js
├── tsconfig.json
├── next.config.js
└── .env.example
```

### 11.2 Backend (FastAPI + Python)

```
backend/
├── app/
│   ├── api/
│   │   ├── v1/
│   │   │   ├── auth.py
│   │   │   ├── students.py
│   │   │   ├── teachers.py
│   │   │   ├── ai.py
│   │   │   ├── conversations.py
│   │   │   ├── messages.py
│   │   │   ├── quizzes.py
│   │   │   └── uploads.py
│   │   └── health.py
│   ├── core/
│   │   ├── config.py
│   │   ├── database.py
│   │   └── logging.py
│   ├── crud/
│   │   ├── user.py
│   │   ├── student.py
│   │   ├── teacher.py
│   │   ├── conversation.py
│   │   ├── message.py
│   │   ├── quiz.py
│   │   ├── question.py
│   │   ├── performance.py
│   │   └── file.py
│   ├── providers/
│   │   ├── base.py          # AIProvider ABC
│   │   ├── ollama.py
│   │   ├── gemini.py
│   │   └── provider_manager.py
│   ├── services/
│   │   ├── ai-service.py
│   │   ├── conversation-service.py
│   │   ├── progress-service.py
│   │   └── quiz-service.py
│   ├── middleware/
│   │   ├── auth.py
│   │   ├── rate_limit.py
│   │   └── validation.py
│   ├── models/
│   │   ├── user.py
│   │   ├── role.py
│   │   ├── student.py
│   │   ├── teacher.py
│   │   ├── conversation.py
│   │   ├── message.py
│   │   ├── quiz.py
│   │   ├── question.py
│   │   ├── performance.py
│   │   └── file.py
│   ├── schemas/
│   │   ├── user.py
│   │   ├── student.py
│   │   ├── teacher.py
│   │   ├── conversation.py
│   │   ├── message.py
│   │   ├── quiz.py
│   │   └── question.py
│   ├── utils/
│   │   ├── security.py        # bcrypt, JWT
│   │   ├── helpers.py
│   │   └── constants.py
│   └── __init__.py
├── alembic/
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       ├── 001_initial_schema.py
│       └── ...
├── tests/
│   ├── test_auth.py
│   ├── test_students.py
│   ├── test_ai.py
│   ├── test_conversations.py
│   └── test_quotes.py
├── requirements.txt
├── .env.example
├── Dockerfile
└── docker-compose.yml
```

### 11.3 Shared/Utility Structures

```
shared/
├── types/
│   ├── student-types.ts
│   ├── ai-types.ts
│   └── enums.ts
├── constants/
│   ├── prompts.ts
│   ├── thresholds.ts
│   └── model-configs.ts
└── schemas/
    └── common-schemas.py
```