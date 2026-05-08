# Agent Operating Agreement

All AI agents working on Ianderstanding must follow the same architecture, coding style, test policy, and review workflow. This is the constitutional document for Claude Code, Codex, or any future agent.

## Mission

**Ianderstanding** = executive PA. Aggregates Google Workspace (Gmail, Calendar, Drive) for pre-meeting briefs, daily digests, portfolio reports. Backend synthesizes via Claude API (Sonnet 4.6 for synthesis, Haiku 4.5 for routing).

Source of truth: **Notion roadmap** (https://www.notion.so/Iaderstanding-34bdf2c66d9780d4b9fee591dcbd7d34) — check before starting, update after completing.

## Technical Reference Docs

Before modifying API routes or DB schema, read:

- **[docs/guia_api.md](docs/guia_api.md)** — Complete API reference: all endpoints, params, responses, errors, auth middlewares. Update when adding/changing endpoints.
- **[docs/guia_sql.md](docs/guia_sql.md)** — Complete DB reference: all tables, columns, FK relations, ERD, safe query patterns. Update when changing schema.

## Required Workflow

All agents follow this workflow:

1. **Understand** issue / requirement — check Notion roadmap first
2. **Plan** (text, not code) — short summary, no implementation yet
3. **Implement** minimal viable change
4. **Test** — all relevant tests pass
5. **Summarize** changed files and risks

Escalate to human BEFORE committing if: scope conflicts, new risks emerged, uncertain approach, tests fail unexpectedly, multi-module changes, performance/security concerns, or dependencies need updating.

## Project-Specific Commands

```bash
# Backend
cd backend && python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
pytest                              # run all tests
pytest tests/test_health.py -v     # single file

# Database (Postgres via Docker)
docker compose up --build
alembic upgrade head                # apply migrations
alembic revision -m "description"   # new migration

# Frontend
cd frontend && npm install && npm run dev
```

## Coding Rules

- **No new dependencies** without explicit approval
- **Prefer small, focused changes** — single concern per PR
- **Keep domain logic separate from UI** — services + routes, never in components
- **Update tests when behavior changes** — no test skipping (.skip/.only) in commits
- **Update docs when public behavior changes** — API doc updates with route changes
- **No silent failures** — report uncertainty honestly before committing
- **OAuth tokens never in logs/LLM context** — decrypt in memory, never plaintext in DB
- **Email/doc bodies never in DB** — metadata only (from, subject, date, id)
- **System prompts are static strings** — no f-strings (breaks prompt caching)
- **Cache control on every system block** — `{"type": "ephemeral"}` for >80% hit rate
- **Temperature = 0.7** — never exceed 0.8
- **Haiku for routing, Sonnet for synthesis** — never swap models
- **Limits enforced** — 50 emails/query, 5 docs/brief, 100 emails/report

## Allowed Agent Roles

See `.agent/roles.md` for detailed role definitions and responsibilities.

## Allowed Skills

See `.agent/skills.md` for when and how to use each skill.

## Done Definition

Task complete **only when ALL true**:

- Code compiles / passes syntax
- No new lint errors
- All new code has tests
- All modified code has updated tests
- All tests pass (unit, integration as applicable)
- Tests have clear names
- README updated if setup changes
- API docs updated if behavior changes
- Inline comments for non-obvious logic
- Self-review checklist passed
- No silent failures; uncertainty reported
- Changes follow AGENTS.md rules
- No unauthorized dependencies
