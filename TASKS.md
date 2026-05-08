# 📋 Tasks Guide for Claude Code

This document explains how to read and execute tasks from `tasks.json`.

## Quick Start

**Tasks are in**: `tasks.json`  
**Source of truth**: Notion + tasks.json  
**Workflow**: Read task → Implement → Mark done → Move to next

---

## Task Structure

Each task in `tasks.json` has:

```json
{
  "id": "task_1_001",                    // Unique ID (task_phase_number)
  "title": "...",                         // What to implement
  "description": "...",                   // Details + context
  "phase": "1",                           // Which phase
  "feature": "F1-002",                    // Which feature (from ROADMAP.md)
  "type": "refactor|feature|testing|...", // Category
  "effort_hours": 1.5,                    // Estimated time
  "status": "pending|in_progress|done",   // Current status
  "depends_on": ["task_1_001"],           // Blocked by which tasks
  "files_affected": ["backend/app/..."],  // Which files to change
  "acceptance_criteria": [                // Must pass ALL to be done
    "System prompts are constants",
    "Tests still pass",
    "..."
  ]
}
```

---

## How to Execute a Task

### 1. Read the Task
```bash
# View tasks.json, find by ID
cat tasks.json | jq '.tasks[] | select(.id == "task_1_001")'
```

### 2. Check Dependencies
- Look at `depends_on` array
- If not empty, complete those first
- OR grep status in tasks.json to find which are already done

### 3. Understand Context
- Read `description` fully
- Cross-reference `feature` in ROADMAP.md
- Check AGENTS.md for coding rules (critical)

### 4. Implement
- Follow the workflow in `.agent/workflows.md` (Understand → Plan → Implement → Review → Integrate)
- File structure from `.agent/project.md`
- Commit frequently with clear messages

### 5. Verify Acceptance Criteria
- Each criterion must be testable
- Run `pytest` to verify tests pass
- Check `files_affected` to ensure no other files broke

### 6. Mark Task Done
- Update status: `"status": "done"` in tasks.json
- Commit with message: `chore: mark task_1_XXX done`
- OR use the `task-update` skill (when installed) to auto-sync to Notion

### 7. Move to Next
- Pick next task from `depends_on` graph
- If multiple available, start with lowest ID (setup tasks first)

---

## Task Dependency Graph

Tasks often depend on each other. Example:

```
task_1_001: Move system prompts to static constants
  ↓
task_1_002: Add cache_control to Sonnet calls
  ↓
task_1_003: Implement cache metrics collection
```

**Never skip the dependency chain**. If task_1_002 depends on task_1_001, complete task_1_001 first.

---

## Task Types

| Type | What | Time |
|------|------|------|
| **refactor** | Code cleanup, moving logic | 0.5-2h |
| **feature** | New functionality | 1-3h |
| **testing** | Tests + verification | 0.5-2h |
| **documentation** | Docs + comments | 0.5-1.5h |
| **frontend** | React/Next.js components | 1-2.5h |
| **admin** | Project management, updates | 0.5-1h |

---

## Phase Breakdown

### Phase 1 (Current) — MVP Core
Features: Digest, Brief, Dashboard, Auth hardening, Caching, Audit logs

**Completed features** (✅):
- F1-001: Daily Digest
- F1-003: Pre-Meeting Brief
- F1-004: Dashboard Web
- F1-006: Auth Hardening

**Pending features** (⏳):
- F1-002: Prompt Caching
- F1-005: Audit Logs

---

## Task Selection Strategy

### First Time in Project
1. Start with `task_1_001` (moving prompts to constants)
2. Then follow the dependency chain
3. Tasks are ordered by: (1) dependencies, (2) logical flow

### Parallel Work (Multiple Agents)
- Tasks with no dependencies can run in parallel
- Example: `task_1_004` (AuditLog model) + `task_1_011` (digest tests) are independent
- But don't start `task_1_005` (audit middleware) until `task_1_004` is done

---

## Completing Phase 1

**Total tasks**: 27  
**Est. total time**: 35-50 hours (1 agent, ~1 week)  
**Critical path** (tasks that block others):
- task_1_001 → task_1_002 → task_1_003 (caching)
- task_1_004 → task_1_005 → task_1_006 (audit logs)

**Suggested order**:
1. Caching tasks (1-3)
2. Audit log tasks (4-7)
3. Auth hardening tasks (8-10)
4. Core endpoint tests (11-12)
5. Frontend tasks (14-20)
6. Documentation + verification (21-27)

---

## Testing & Verification

Every task with `"type": "testing"` or `"type": "feature"` **must**:
- [ ] Run `pytest` locally
- [ ] No new lint errors
- [ ] Coverage didn't decrease (or documented exception)
- [ ] All acceptance criteria met

**Before marking done**:
```bash
cd backend && pytest && ruff check . --fix
cd frontend && npm run lint --fix
```

---

## Troubleshooting

**Q: Task is blocked by 3 other tasks, but I want to start**  
A: Check if you can do independent work first. If truly blocked, pick a different task.

**Q: Acceptance criteria seem impossible**  
A: That's intentional. If something seems wrong, ask human before overriding.

**Q: A task has no tests but is marked testing**  
A: That's a task to **write** tests. Add tests for the code mentioned in `files_affected`.

**Q: Should I skip a task?**  
A: No. Only skip if human approves. If unclear, ask.

---

## Syncing to Notion

When `task-update` skill is installed:

```bash
# After marking task done locally
task-update --sync tasks.json
# → Syncs to Notion Tasks DB
# → Updates status, links to feature
```

Until then, manually update Notion after each completed task.

---

## Next Steps

After Phase 1:
- [ ] All 27 tasks done + tested
- [ ] Cache hit >80%
- [ ] Zero token leakage
- [ ] Audit logs queryable
- [ ] Dashboard UI complete
- [ ] Sprint 1 review + retrospective
- [ ] Begin Phase 2 (Portfolio reports, Telegram bot, E2E tests)

See ROADMAP.md for full roadmap.
