# Definition of Done

A task is complete **only when ALL of the following are true**:

## Code Quality
- [ ] Code compiles / passes syntax check
- [ ] No new linting errors (or documented exceptions)
- [ ] Follows project naming conventions
- [ ] No commented-out code or debug statements
- [ ] No unnecessary imports

## Testing
- [ ] All new code has tests
- [ ] All modified code has updated tests
- [ ] All tests pass (unit, integration, e2e as applicable)
- [ ] Test coverage didn't decrease (or approved exception)
- [ ] Tests have clear, descriptive names
- [ ] No skipped tests (no `.skip`, `.only`) in commits

## Documentation
- [ ] README updated if setup steps changed
- [ ] API docs updated if public behavior changed
- [ ] Inline comments added for non-obvious logic
- [ ] Architecture notes updated if design changed
- [ ] Function/API docstrings complete

## Security & Compliance
- [ ] No OAuth tokens in logs or LLM context
- [ ] No email/doc bodies stored in DB
- [ ] No secrets in environment or hardcoded
- [ ] All critical constraints from AGENTS.md verified

## Review & Integration
- [ ] Self-review checklist passed (see below)
- [ ] Peer agent review passed (if applicable)
- [ ] All comments addressed or discussed
- [ ] Changes in separate branch (if using git)
- [ ] Commit messages are clear and reference issue

## Agent Integrity
- [ ] Changes follow AGENTS.md rules
- [ ] No silent failures; uncertainty reported
- [ ] No unauthorized dependency additions
- [ ] Follows approved plan or documents why plan changed

---

## Self-Review Checklist (Agent)

Before asking for human review, complete this checklist:

### Logic & Correctness
- [ ] Does the code do what the plan said it should?
- [ ] Are there any edge cases I missed?
- [ ] Could this code be misused?
- [ ] Have I verified all error paths?

### Code Quality
- [ ] Is there duplication I could remove?
- [ ] Are variable/function names clear?
- [ ] Did I follow naming conventions?
- [ ] Would I understand this code in 6 months?

### Testing
- [ ] Did I run all tests?
- [ ] Do new tests pass? Do they fail without the code?
- [ ] Is test coverage acceptable?
- [ ] Are all test names descriptive?

### Safety & Constraints
- [ ] Did I check AGENTS.md critical constraints?
- [ ] Are OAuth tokens handled safely?
- [ ] Are secrets never logged or committed?
- [ ] Is email/doc body data handled correctly?

### Documentation
- [ ] Did I update docs and comments?
- [ ] Are code changes documented?
- [ ] Are breaking changes noted?

### Integration
- [ ] Did I check the diff for accidental changes?
- [ ] Did I verify no debug code remains?
- [ ] Do tests in other modules still pass?

---

## Escalation Criteria

Ask a human **BEFORE committing** if:

- [ ] Task scope conflicts with the approved plan
- [ ] New risks emerged during implementation
- [ ] You're uncertain about the right approach
- [ ] Tests reveal unexpected behavior
- [ ] Changes affect multiple modules or systems
- [ ] Performance or security concern arises
- [ ] Dependencies need updating
- [ ] Google API rate limits or quota issues
- [ ] Calendar write operations required
- [ ] Critical constraints may be violated

---

## Acceptance Criteria (by Phase)

### Phase 1: Understanding ✓
- Issue is clarified
- Notion roadmap checked
- Scope estimated
- Risks identified

### Phase 2: Planning ✓
- Plan is written (text, not code)
- Affected modules listed
- Tests identified
- Human approval obtained

### Phase 3: Implementation ✓
- Code compiles
- Tests pass
- Changes follow AGENTS.md
- No security/performance concerns

### Phase 4: Review ✓
- Self-review passed
- Peer review passed (if applicable)
- Coverage maintained
- All comments addressed

### Phase 5: Integration ✓
- Merged to main
- CI passes
- Notion updated
- No regressions in other modules

---

## What "Done" Does NOT Mean

- ❌ Code "works" but tests don't fully cover it
- ❌ Feature implemented but docs not updated
- ❌ Tests pass but code is duplicative or unclear
- ❌ Approved plan changed without re-approval
- ❌ Dependencies added without approval
- ❌ Silent failures or uncertain approach
- ❌ Merged without human review
- ❌ AGENTS.md rules violated or bypassed

If ANY of these apply, the task is NOT done. Flag it and return to earlier phase.
