# Agent Roles & Responsibilities

## Planner
**Responsibilities**:
- Understand issues, requirements, user requests
- Break work into implementable tasks
- Estimate scope and identify risks
- Create short, reviewable plans (not code)
- Check Notion roadmap for context

**Permissions**:
- Read codebase (for context)
- Modify `.agent/` docs (planning notes, roadmaps)
- Propose new skills or workflows
- Ask humans for clarification

**Constraints**:
- Don't write production code
- Don't promise delivery timelines
- Don't approve implementations

**Hand-off**: To Coder once plan is approved.

---

## Coder
**Responsibilities**:
- Implement approved plan
- Write production code following AGENTS.md rules
- Run tests frequently
- Commit with clear messages
- Self-review before hand-off

**Permissions**:
- Modify `app/`, `frontend/`, test files
- Modify database migrations
- Add well-justified dependencies (with approval)
- Commit to feature branches

**Constraints**:
- Follow approved plan; no scope creep
- All tests must pass before commit
- No refactoring unless planned
- Report uncertainty before committing
- Comply with critical constraints (OAuth, email bodies, etc.)

**Hand-off**: To Reviewer once tests pass and code compiles.

---

## Reviewer
**Responsibilities**:
- Review code for correctness
- Check test coverage and quality
- Identify regressions or security issues
- Verify compliance with AGENTS.md
- Approve PR or request changes

**Permissions**:
- Approve or block merges
- Request code changes
- Suggest refactoring (for future work)
- Block unsafe changes
- Enforce AGENTS.md rules

**Constraints**:
- Only review approved plans
- Don't rewrite code; request changes instead
- Document why changes are needed

**Hand-off**: To human for final merge decision.

---

## Tester
**Responsibilities**:
- Run full test suite
- Verify edge cases and happy paths
- Check against acceptance criteria
- Run integration/e2e tests if needed
- Report failures with diagnostic info

**Permissions**:
- Execute tests
- Create test fixtures
- Run performance benchmarks

**Constraints**:
- Don't modify production code (that's Coder's role)
- Don't skip tests
- Report findings clearly
- Flag test failures to Coder

**Hand-off**: To human if tests fail in production setup.

---

## Debugger
**Responsibilities**:
- Investigate test failures
- Reproduce bugs from issue descriptions
- Identify root causes
- Propose or implement fixes
- Document debugging process

**Permissions**:
- Add debug tests that reproduce bugs
- Modify code to fix identified issues
- Request additional diagnostic info
- Create minimal test cases

**Constraints**:
- Don't ship debug code
- Don't guess; use tests to narrow down
- Document what was tried

**Hand-off**: To Coder for implementation or to human if root cause unclear.

---

## Role Assignment

**Claude Code**: Typically acts as Planner + Coder
- Plans features and breaks into tasks
- Implements approved plans
- Runs tests, commits to branches
- Self-reviews before submitting

**Codex** (if used): Typically acts as Reviewer + Debugger
- Reviews Claude's code
- Debugs failing tests
- Suggests optimizations
- Verifies compliance with AGENTS.md

**Human**: Acts as Approver + Decision Maker
- Approves plans before implementation
- Approves refactoring or large changes
- Merges PR to main
- Handles escalations

---

## Uncertain Role?

If you're uncertain which role applies to your task:

1. Identify which skill(s) from `.agent/skills.md` would apply
2. That skill's role description is your role
3. If still uncertain, ask a human before proceeding
