# Agent Workflows

## Standard Development Workflow

All agents follow this 5-phase workflow for every task.

### Phase 1: Understanding
- [ ] Read the issue / requirement fully
- [ ] Clarify ambiguity (ask human or document assumptions)
- [ ] Check **Notion roadmap** — source of truth for task status
- [ ] Identify which modules/services are involved
- [ ] Estimate scope and potential risks
- [ ] Identify affected tests and documentation

**Checkpoint**: Short summary of plan (text, not code).

### Phase 2: Planning
- [ ] Break work into minimal steps
- [ ] Identify tests that must pass
- [ ] List files that will be modified
- [ ] Check for dependency conflicts
- [ ] Identify any security/performance concerns
- [ ] Verify plan aligns with AGENTS.md constraints

**Checkpoint**: Human approves plan or requests changes.

### Phase 3: Implementation
- [ ] Implement only what was approved
- [ ] Run tests frequently (after each logical step)
- [ ] Commit frequently with clear messages
- [ ] Document why non-obvious decisions were made
- [ ] Follow coding rules from AGENTS.md

**Checkpoint**: All tests pass, no new lint errors.

### Phase 4: Review
- [ ] Self-review: does code do what plan said?
- [ ] Check for edge cases
- [ ] Run full test suite
- [ ] Check coverage didn't drop
- [ ] Verify compliance with AGENTS.md
- [ ] Document any known limitations

**Checkpoint**: Changes are reviewable and ready for merge.

### Phase 5: Integration
- [ ] Merge to main / staging
- [ ] Verify CI passes
- [ ] Update Notion roadmap if task complete

## Hand-offs Between Agents

When multiple agents work on same issue:

1. Agent A completes phase and commits with clear message
2. Agent A posts summary: "Phase 2 complete. Plan: [brief summary]"
3. Agent B reads summary and committed code, confirms understanding
4. Agent B proceeds to next phase
5. If conflicts: sync via AGENTS.md rules, never silent overrides

## Hotfix Workflow

1. Confirm criticality with human
2. Minimal fix only (no refactoring)
3. Add test that reproduces the bug
4. Merge and notify downstream
5. Plan larger fix for next cycle

## Refactoring Workflow

1. Get explicit approval for scope and timeline
2. Preserve all tests; don't change behavior
3. Make changes in small, reviewable commits
4. Ensure all tests pass at each commit
5. Document why refactoring was needed

## Backend Service Implementation (Fase 1+)

When implementing a new module (digest, brief, portfolio, etc.):

1. **Create service file** — `app/services/{module}.py`
   - Implement business logic
   - Add docstrings with input/output types
   - Include error handling

2. **Create prompt file** — `app/prompts/{module}.py`
   - Define `{MODULE}_SYSTEM_PROMPT` as static string constant
   - Include `cache_control: {"type": "ephemeral"}` in Claude API call
   - Never use f-strings

3. **Create route** — `app/api/routes/{module}.py`
   - Add `GET` or `POST` endpoint
   - Use `Depends(get_current_user)` for auth
   - Call service with Google data
   - Log to `AuditLog`
   - Return response with `sources` field

4. **Add tests** — `backend/tests/test_{module}.py`
   - Mock Google connectors
   - Mock Claude API calls
   - Test happy path + edge cases
   - Verify no token leakage in logs

5. **Update Notion** — Link implementation to roadmap task

## Database Migration Workflow

For schema changes:

1. `docker compose up postgres` — start Postgres container
2. Edit `app/db/models.py` if needed
3. Run: `alembic revision -m "descriptive message"`
4. Edit generated migration in `alembic/versions/`
5. Run: `alembic upgrade head`
6. Test: `pytest backend/tests/test_app_lifecycle.py`
7. Commit migrations with schema changes

## Testing Workflow

For every code change:

1. Write or update test before/alongside code
2. Run test → verify it fails (catches test bugs)
3. Implement code → verify test passes
4. Run full suite: `pytest backend/tests/`
5. Check coverage doesn't drop
6. Commit test + code together

## Escalation Points

Stop and ask human BEFORE committing if:

- Task scope doesn't match approved plan
- New risks emerged during implementation
- You're uncertain about the right approach
- Tests reveal unexpected behavior
- Changes affect multiple modules/systems
- Performance or security concern arises
- Dependencies need updating
- Google API rate limits or quota issues
- Calendar write operations required
