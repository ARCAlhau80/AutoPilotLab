---
name: graph-validate
description: E2E, acceptance criteria, product-relevant eval and metrics
triggers:
  - graph-validate
version: 2.0.0
author: auto-generated
date: 2026-06-21
category: VALIDATE
phase: VALIDATE
tokens: ~795
phases: [IMPLEMENT, REVIEW]
---


# graph-validate

Execute the VALIDATE phase of the lifecycle, driven entirely by the `agf` CLI (ZERO MCP). Runs comprehensive validation: E2E tests, acceptance criteria verification, integrity checks, and quality metrics via DORA.

## Validation vs Verification (Opening Principle)

These are distinct activities and both are required before advancing:

- **Verification** = "Did we build it correctly?" — tests pass, code compiles, DoD checks green. Runs first.
- **Validation** = "Did we build the right thing?" — acceptance criteria met, user scenarios covered, AC is testable. Runs second.

Passing verification alone is not sufficient to exit VALIDATE. A task can have green tests yet fail validation if its AC cannot be traced to a verified behavior. See `[[swe-at-google]]` ch11: "coverage measures that a line was invoked, not that it was verified to behave correctly."

## When to Use

- After IMPLEMENT phase has completed a sprint's worth of tasks
- Verifying that all acceptance criteria are met across multiple tasks
- Running E2E tests that span multiple components
- The current phase reported by `agf phase` is `VALIDATE`

## Done Definition (7 Checks)

A task is "done" only when ALL 7 checks pass:

| # | Check | How to verify |
|---|-------|---------------|
| 1 | All unit + integration tests pass | `npx vitest run` exits 0 |
| 2 | All acceptance criteria are explicitly met | Each AC line maps to a passing test or manual log |
| 3 | No regressions introduced | Full suite green vs baseline |
| 4 | Code reviewed and LGTM | PR or self-review record exists |
| 5 | Documentation updated (CLAUDE.md / API docs / ADR) | Files modified or confirmed unchanged |
| 6 | Status flow was valid (went through `in_progress`) | `agf check <id>` status_flow = pass |
| 7 | No open blocking issues or flaky tests on the path | Test run shows 0 flakes, 0 blockers |

`agf check <task_id>` enforces all 7 checks. A task failing any check must return to IMPLEMENT.

## Scenario Coverage Minimum

"Enough" scenario coverage means at minimum four categories per feature:

1. **Happy path** — expected inputs produce expected outputs
2. **Error path × 3** — at least three distinct failure modes (invalid input, network/IO failure, auth/permission failure)
3. **Boundary** — edge of valid range (empty list, max length, zero, negative)
4. **Edge case** — combinations or ordering that are unusual but valid

`agf insights` reports scenario coverage. Gate blocks if any feature has only happy-path coverage.

## DORA Quality Gate

These thresholds must be met before `agf gate validate` can pass:

| DORA Metric | Target | Hard block? |
|-------------|--------|-------------|
| Change Failure Rate | < 5% (status reversals / done) | Yes — fix rework before advancing |
| Lead Time P85 | < 24h (created → done) | Advisory — flag for retro |
| MTTR | < 1h (mean time from rework open → closed) | Yes — open rework blocks gate |
| AC Pass Rate | ≥ 95% of tasks | Yes — failing tasks return to IMPLEMENT |

See `[[humble-continuous-delivery]]` for the deployment pipeline model: only builds that pass every gate reach the next stage.

## Mandatory Flow

```
agf check <id> (task) → agf check <id> (ac) → agf check <id> (done_integrity) → agf check <id> (status_flow) → agf insights (scenario_coverage) → agf forecast (dora) → agf metrics → agf gate validate → agf phase REVIEW
```

## Workflow

### Step 1: Identify Scope

```bash
agf kanban
```

Filter for current sprint `done` column.

### Step 2–3: Task + AC Validation (per task)

```bash
agf check <task_id>
```

Validates DoD (7 checks) and AC quality (INVEST scoring + measurability).

### Step 4: Run Full Test Suite

```bash
npx vitest run
npx vitest run tests/integration/
```

Verify: all unit + integration tests pass, zero regressions, zero flaky tests.

### Step 5–6: Done Integrity + Status Flow

```bash
agf check <id>
```

`done_integrity` — all `done` nodes meet 7-check DoD.  
`status_flow` — valid transitions (went through `in_progress`).

### Step 7: Scenario Coverage

```bash
agf insights
```

Must show happy path + ≥ 3 error paths + boundary + edge case per feature. Gate blocks on happy-path-only coverage.

### Step 8: DORA Quality Metrics

```bash
agf forecast
```

Apply thresholds from the DORA Quality Gate table above. Hard-block metrics must be resolved before Step 10.

### Step 9: Sprint Metrics

```bash
agf metrics
```

Review: task completion rate, AC pass rate, avg completion time vs estimates.

### Step 10: Validate Gate

```bash
agf gate validate
```

All 7-check DoD, DORA hard-block metrics, and scenario coverage must pass.

### Step 11: Transition

```bash
agf phase REVIEW
```

## Output Format

```
Phase: VALIDATE → REVIEW
Tasks validated: N/M passed
Tests: N passed, M failed
AC pass rate: X%
Scenario coverage: happy+3err+boundary+edge = Y/4 per feature
DORA: CFR Y%, lead time P85 Zh, MTTR Wh
Gate: validate_ready — score N/100, grade X
Status: Ready to proceed to REVIEW phase
```

## Anti-Patterns

- Do NOT conflate verification (tests pass) with validation (AC met) — both are required
- Do NOT skip E2E tests — unit tests alone are insufficient
- Do NOT mark validation as passed if tests fail — fix first
- Do NOT ignore flaky tests — treated as high-priority bugs (`[[swe-at-google]]` ch11)
- Do NOT validate tasks still `in_progress` — complete first
- Do NOT accept happy-path-only scenario coverage — the gate blocks it
- Do NOT ignore `nextAction` from `agf phase`

## Cross-References

- `[[swe-at-google]]` ch11 (Testing Overview) — test taxonomy, Beyoncé Rule, flaky tests
- `[[humble-continuous-delivery]]` — deployment pipeline gates, DORA metrics model

## Codex Notes

- In Codex Plan Mode, use this skill for planning only and do not mutate files.
- During implementation, follow the project `AGENTS.md` rules and use `apply_patch` for manual edits.

## Economy

Token economy is part of the loop: run `agf savings` / `agf metrics --economy-report` after each task, then feed savings → `agf learning` to calibrate the next turn (spiral, not circle).

**Remember:** every implementation's output to the external agent must be JSON, so it can use `--select` to reduce output→input and close the agentic loop.
