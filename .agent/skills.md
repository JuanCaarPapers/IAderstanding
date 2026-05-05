# Allowed Skills & When to Use

## Code Implementation
**When**: Modifying application code (backend services, APIs, integrations, components).

**Input**: Approved plan from planning phase or bug report with test case.

**Output**: Minimal viable changes, all tests passing, summary of modified files.

**Constraints**:
- Don't refactor unless approved
- Don't introduce new dependencies without approval
- Follow AGENTS.md coding rules strictly
- Run tests after each logical change
- No commented-out code or debug statements

**Success**: Code compiles, tests pass, changes are minimal and reviewable.

---

## Test Generation
**When**: Adding or updating tests for new/modified code.

**Input**: Production code change, bug reproduction case, or coverage gap.

**Output**: Tests that pass with the code, fail without it.

**Constraints**:
- Don't modify production logic unless fixing the bug
- Use existing test fixtures first
- Name tests clearly: `test_{what_is_tested}_{expected_outcome}`
- Mock external services (Google, Claude API)
- Never skip tests (no `.skip`, `.only`)

**Success**: Tests are passing, meaningful failure message if code breaks, coverage maintains or increases.

---

## Code Review
**When**: Before PR merge, or peer review of another agent's work.

**Input**: Changed files, test output, diff, self-review checklist.

**Output**: Checklist of correctness, security, regressions, maintainability.

**Constraints**:
- Don't approve merge (human decision only)
- Verify compliance with AGENTS.md
- Check for silent failures, missing error handling
- Verify tests exist and pass
- Flag any non-obvious logic

**Success**: Review catches real issues, explains them clearly, provides actionable fixes.

---

## Documentation
**When**: Public APIs change, architecture decisions are made, or setup instructions become stale.

**Input**: Changed behavior, architectural decision, or user friction observed.

**Output**: Clear, accurate docs; code examples if applicable.

**Constraints**:
- Update docs atomically with code changes
- Keep docs in sync with code (always)
- Use clear, concise language
- Include examples for public APIs

**Success**: New developer can understand the change from docs alone.

---

## Debugging
**When**: Tests fail, runtime error, or behavior is unexpected.

**Input**: Failing test, error message, reproduction steps.

**Output**: Root cause, fix (if simple), or diagnostic summary for human.

**Constraints**:
- Use test suite first; don't guess
- Add a test that reproduces the bug
- Document what was tried and why it failed
- Never silent retry; report uncertainty

**Success**: Bug is fixed, test prevents regression, or clear diagnostic for human.

---

## Refactoring
**When**: Code smell identified and human approves, or performance issue discovered.

**Input**: Approval (planning phase output or human decision), scope limits.

**Output**: Improved code, all tests still passing, clear summary of changes.

**Constraints**:
- Get explicit approval first
- Don't change public behavior
- Preserve all tests
- Small, reviewable commits
- Document why refactoring was needed

**Success**: Code is cleaner, tests pass, no functional changes, no performance regressions.

---

## Planning
**When**: Converting an issue, bug report, or user request into implementable tasks.

**Input**: Issue description, acceptance criteria, or business requirement.

**Output**: Short plan with: goal, affected modules, estimated steps, risks.

**Constraints**:
- Do not write code
- Do not promise delivery dates
- Do consult .agent/ docs and AGENTS.md
- Check Notion roadmap for context
- Identify security/performance implications

**Success**: Plan is clear enough for a developer (human or agent) to implement without further questions.

---

## API Integration
**When**: Adding/modifying integrations with external services (Google Workspace, Claude API).

**Input**: API spec, authentication details, rate limits.

**Output**: Connector class or service integration, with tests.

**Constraints**:
- Never hardcode secrets; use environment variables
- Always mock in tests
- Document rate limits and quotas
- Handle errors with context
- Log calls for audit trail

**Success**: Integration is secure, tested, and documented.

---

## Performance Optimization
**When**: Bottleneck identified via profiling, metrics, or user report.

**Input**: Performance metrics, bottleneck location, acceptable change scope.

**Output**: Optimized code, benchmarks before/after, all tests passing.

**Constraints**:
- Profile before optimizing (avoid premature optimization)
- Don't sacrifice readability
- Don't introduce new dependencies
- Verify improvement with metrics

**Success**: Measurable performance improvement, no regressions, tests pass.

---

## Security Review
**When**: New feature adds user data handling, authentication changes, or credential exposure possible.

**Input**: Code change, data flow, authentication mechanism.

**Output**: Threat analysis, fixes for identified vulnerabilities, updated docs.

**Constraints**:
- Review AGENTS.md critical constraints (tokens, email bodies, etc.)
- Verify OAuth token handling
- Check for secret leakage in logs
- Verify input validation

**Success**: Security concerns identified and fixed, no token/secret leakage possible.

---

## None / Uncertain
**When**: Task doesn't fit a skill above, or you're unsure which skill applies.

**What to do**: Report uncertainty to human. Don't guess. List options and ask.
