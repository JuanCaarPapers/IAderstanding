# Project Architecture & Standards

## Tech Stack

- **Language**: Python 3.12 (backend), TypeScript/JavaScript (frontend)
- **Backend Framework**: FastAPI with async/await
- **Frontend Framework**: Next.js 14 App Router
- **Package Manager**: pip (backend), npm (frontend)
- **Testing**: pytest (backend), Jest/Vitest (frontend)
- **Database**: PostgreSQL 16 + SQLAlchemy async + Alembic
- **LLM**: Claude Sonnet 4.6 (synthesis) + Claude Haiku 4.5 (routing)
- **Auth**: OAuth 2.0 Google Workspace
- **Infrastructure**: Docker Compose local MVP

## Project Structure

```
backend/
  app/
    core/          — Config, security, dependencies, models, session
    api/routes/    — HTTP endpoints (auth, health, projects, modules)
    integrations/  — Google Workspace connectors (Gmail, Calendar, Drive)
    services/      — Business logic (digest, brief, router, etc.)
    prompts/       — System prompts (one per module, static strings only)
    db/            — SQLAlchemy models, session factory
  tests/
    test_*.py      — Unit/integration tests
  requirements.txt
  alembic/         — Database migrations

frontend/
  app/
    layout.tsx     — Root layout
    page.tsx       — Pages
  components/      — React components
  lib/             — Utilities, types
  tests/           — Component/integration tests
  package.json

docker-compose.yml
.env.example
AGENTS.md          — Agent constitution
CLAUDE.md          — Claude Code adapter
.agent/            — Agent documentation
```

## Key Architectural Principles

1. **Request Orchestration** — FastAPI receives request, routes to appropriate service
2. **Haiku Routing** — Cheap pre-classification (email/event/query → project)
3. **Data Privacy** — OAuth tokens decrypted in memory only; email bodies never stored
4. **Static Prompts** — System prompts are constants; no f-strings (breaks caching)
5. **Audit Trail** — Every API call logged to `AuditLog` (even failures)
6. **Model Boundaries** — Haiku for classification, Sonnet for synthesis; never swap

## Commands

```bash
# Install
cd backend && pip install -r requirements.txt
cd frontend && npm install

# Dev
cd backend && uvicorn app.main:app --reload
cd frontend && npm run dev
docker compose up --build  # full stack

# Test
cd backend && pytest
cd backend && pytest tests/test_health.py -v

# Lint/Format
cd backend && ruff check .  # if ruff is installed
cd frontend && npm run lint

# Database
docker compose up postgres  # start Postgres container
alembic upgrade head        # apply migrations
alembic revision -m "msg"   # create migration
```

## Important Conventions

- **Naming**: `snake_case` for Python functions/variables, `PascalCase` for classes; `camelCase` for JavaScript/TypeScript
- **API routes**: `/api/{module}/{action}` (e.g., `/api/digest/generate`, `/api/brief/get`)
- **Environment variables**: Copy `.env.example` → `.env`; never commit secrets
- **Comments**: JSDoc for public APIs (TS), docstrings for public functions (Python)
- **Error handling**: Propagate with context; never silent failures
- **Logging**: Structured logging via app framework; no `console.log` in production code
- **Database**: Use `async` SQLAlchemy; tokens encrypted with Fernet; email bodies in memory only
- **OAuth**: Tokens auto-refresh if <5min to expiry; always decrypt → use → discard pattern

## Testing Expectations

- Minimum coverage: 70% for domain/service logic, 50% overall
- All public behavior must have tests
- No skipped tests (`.skip`, `.only`) in committed code
- Tests must pass before commit
- Each test: clear name describing behavior + expected outcome
- Unit tests mock external services (Google Workspace, Claude API)
- Integration tests use Docker containers (Postgres, etc.)

## Critical Constraints

All agents must follow these non-negotiable rules:

- **OAuth tokens**: Never in LLM context, logs, or DB plaintext
- **Email/doc bodies**: Never stored in DB (metadata only)
- **Gmail connector**: Always `format="metadata"`, never `format="full"`
- **Calendar writes**: Require explicit user confirmation
- **System prompts**: Static string constants (no f-strings)
- **Cache control**: `{"type": "ephemeral"}` on every system block
- **Temperature**: 0.7 max (never exceed 0.8)
- **Model usage**: Haiku for routing, Sonnet for synthesis
- **Input limits**: 50 emails/query, 5 docs/brief, 100 emails/report
