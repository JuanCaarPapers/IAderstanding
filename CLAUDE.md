# Claude Code: Project Adapter

Claude Code integration with Ianderstanding follows the multi-agent framework defined in **AGENTS.md**.

## Read First

1. **AGENTS.md** — Constitution. All agents follow this.
2. **.agent/project.md** — Architecture, tech stack, commands
3. **.agent/workflows.md** — Development phases and hand-offs
4. **.agent/skills.md** — When and how to use each skill
5. **.agent/roles.md** — Role definitions and responsibilities
6. **.agent/done-definition.md** — Acceptance criteria

## Conflict Resolution

1. **AGENTS.md wins** — Common rules always override
2. Then the closest local instruction file (e.g., folder-level rules)
3. Then tool-specific instructions (Claude Code hooks, etc.)

## Claude Code Notes

- When in doubt about scope, ask human before crossing package boundaries
- Use Bash for shell commands; use Edit/Write for files
- Commit frequently with clear messages
- Update Notion roadmap after completing tasks
- Report uncertainty honestly; don't guess

## Quick Reference

**Project**: Executive PA aggregating Google Workspace for briefs, digests, reports

**Stack**: FastAPI + Next.js 14 + PostgreSQL 16 + Claude API (Sonnet 4.6 + Haiku 4.5)

**Workflows**: Check AGENTS.md for standard 5-phase workflow (understand → plan → implement → review → integrate)

**Critical**: OAuth tokens never in logs/LLM; email bodies never in DB; system prompts static strings; Temperature ≤0.7
