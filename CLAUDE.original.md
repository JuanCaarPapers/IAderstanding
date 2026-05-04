# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Ianderstanding** is an executive project assistant that aggregates context from Google Workspace (Gmail, Calendar, Drive) to automate pre-meeting briefings, daily digests, and portfolio status reports.

Documentation lives in the cowork folder at `/Users/juang/Documents/Claude/Projects/🤖 Ianderstanding: Idesrtanding/`. The **Notion roadmap** (https://www.notion.so/Iaderstanding-34bdf2c66d9780d4b9fee591dcbd7d34) is the single source of truth for task status — consult it before starting work and update it after completing tasks.

## Tech Stack

- **Backend**: FastAPI (Python 3.12) — `backend/`
- **Frontend**: Next.js 14 App Router — `frontend/`
- **LLM**: Claude Sonnet 4.6 (synthesis) + Claude Haiku 4.5 (routing)
- **Database**: PostgreSQL 16 + SQLAlchemy async + Alembic
- **Auth**: OAuth 2.0 Google Workspace; tokens encrypted with Fernet in `oauth_tokens` table
- **Infrastructure**: Docker Compose local MVP

## Development Commands

```bash
# Start full stack
docker compose up --build

# Backend local (outside Docker)
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload

# Run tests
cd backend && pytest
cd backend && pytest tests/test_health.py -v   # single file

# Database migrations
cd backend
alembic upgrade head                              # apply all
alembic revision -m "description"                 # new manual revision
# Note: --autogenerate requires a live DB. Connect via Docker, then run.

# Frontend
cd frontend && npm install && npm run dev
```

## Architecture

FastAPI is the central orchestrator. Request flow:

1. Web or Telegram → FastAPI (JWT verified via `Depends(get_current_user)`)
2. **Haiku 4.5 Project Router** classifies email/event/query to project (cheap pre-routing)
3. Google connectors fetch data — OAuth tokens decrypted in memory, **never reach LLM**
4. FastAPI assembles context + static system prompt → Claude API
5. Response logged to `AuditLog`; result returned to channel

### Implemented (Fase 0)

| Path | Purpose |
|---|---|
| `app/core/config.py` | `Settings` via pydantic-settings; all env vars |
| `app/core/security.py` | `encrypt_token`/`decrypt_token` (Fernet) + `create_access_token`/`decode_token` (JWT) |
| `app/core/dependencies.py` | `get_current_user`, `get_admin_user`, `get_current_oauth_token` (auto-refreshes if <5min to expiry) |
| `app/db/models.py` | `User`, `OAuthToken`, `Project`, `AuditLog` |
| `app/db/session.py` | `AsyncSession` factory via asyncpg; `get_db` dependency |
| `app/api/routes/auth.py` | `GET /api/auth/google` → consent · `GET /api/auth/google/callback` → JWT · `GET /api/auth/me` |
| `app/api/routes/health.py` | `GET /api/health` — DB ping, returns 200/503 |
| `app/api/routes/projects.py` | Full CRUD `/api/projects` — soft delete via `is_active=False` |
| `app/integrations/gmail.py` | `GmailConnector` — `get_unread_emails(hours, limit)`, `get_emails_by_keywords(keywords, days, limit)` |
| `app/integrations/calendar.py` | `CalendarConnector` — `get_todays_events()`, `get_events_range(days)` |

### To implement (Fase 1+)

- `app/services/` — one service file per agent module (digest, brief, portfolio, report, chat)
- `app/prompts/` — one file per module with `MODULE_SYSTEM_PROMPT` constant
- `app/api/routes/` — endpoints per module

### Agent modules

| Module | Model | Max inputs | Output |
|---|---|---|---|
| Digest | Sonnet | 50 emails + calendar | ≤500 words, 5 sections |
| Meeting Brief | Sonnet | 1 event + emails (14d) + 5 docs | ≤1000 words with sources |
| Project Router | Haiku | text + project list | project name or "unknown" |
| Portfolio | Sonnet + deterministic | 7d emails/events per project | traffic-light array |
| Report | Sonnet | project + period + docs | markdown with audit trail |
| Chat | Sonnet | message + session history | conversational + sources |

## Key Patterns

**All protected endpoints** use `Depends(get_current_user)`; admin endpoints use `Depends(get_admin_user)`.

**OAuth token lifecycle:** `get_current_oauth_token` → decrypts from DB → refreshes via Google if <5min expiry → returns plain string **only in memory**. Token is never logged, never passed to Claude.

**Every Claude API call** must use this structure:
```python
response = await client.messages.create(
    model="claude-sonnet-4-20250514",
    system=[{"type": "text", "text": MODULE_SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}],
    messages=[{"role": "user", "content": context}],
)
```

**Every response** must include `sources: list[Source]` field. Every call must write an `AuditLog` (even on failure).

## Critical Constraints

- OAuth tokens → never in LLM context, logs, or DB plaintext
- Email/doc bodies → never stored in DB (only metadata: from, subject, date, id)
- Gmail connector always uses `format="metadata"` — **never** `format="full"`
- Calendar writes require explicit user confirmation before execution
- System prompts must be static string constants — no f-strings (breaks prompt caching)
- `cache_control: {"type": "ephemeral"}` on every system block; target >80% hit rate
- Temperature = 0.7; never exceed 0.8
- Haiku for classification, Sonnet for synthesis — never swap
- Limits: 50 emails/query · 5 docs/brief · 100 emails/report

## Environment Variables

Copy `.env.example` → `.env` and fill in:
- `SECRET_KEY` — generate with `python3 -c "import secrets; print(secrets.token_hex(32))"`
- `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` — from Google Cloud Console
- `GOOGLE_REDIRECT_URI` — `http://localhost:8000/api/auth/google/callback`
- `ANTHROPIC_API_KEY`

Google Cloud APIs to enable: Gmail API, Google Calendar API, Google Drive API.

## Decision Gate (before Fase 1)

All must pass before implementing any agent module:
1. `docker compose up --build` — all 3 containers healthy
2. `GET /api/health` → `{"status": "ok"}`
3. OAuth flow complete → tokens stored encrypted in DB (verify with psql: should be binary, not plaintext)
4. `GmailConnector.get_unread_emails()` returns `EmailMetadata` list with no body content
5. `CalendarConnector.get_todays_events()` returns events
6. Project CRUD working end-to-end
7. `pytest` → 2/2 passed

## Cost Target

< $0.25/user/day via prompt caching + Haiku for routing + 50-email caps.
