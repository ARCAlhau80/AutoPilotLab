---
name: graph-review
description: Blast radius, API contracts and graph visualization
triggers:
  - graph-review
version: 2.0.0
author: auto-generated
date: 2026-06-21
category: REVIEW
phase: REVIEW
tokens: ~707
phases: [VALIDATE, HANDOFF]
---


# graph-review

Execute the REVIEW phase of the lifecycle, driven entirely by the `agf` CLI (ZERO MCP). Performs structured
code review across five dimensions, quantifies blast radius, scores code health, and gates the transition
to HANDOFF.

## When to Use

- After VALIDATE phase has confirmed all tests pass
- Reviewing code changes before creating PR
- Analyzing blast radius of changes
- The current phase reported by `agf phase` is `REVIEW`

## Mandatory Flow

```
agf insights (impact) → agf insights (code_sync) → agf export --format mermaid → agf metrics → [review dimensions + LGTM checklist] → agf gate review → agf phase HANDOFF
```

## Review Dimensions

Every change must be assessed across these five lenses before LGTM. Answer Y/N for each:

| # | Dimension | Question |
|---|-----------|----------|
| 1 | **Correctness** | Does the code do what it claims? Are edge cases handled? |
| 2 | **Tests** | Do tests verify real behavior, not just coverage? Are they independently runnable? |
| 3 | **Design** | Does this fit the architecture decided in ADRs? Does it respect existing interfaces? |
| 4 | **Code Health** | Is the codebase left measurably better (or at least no worse) than before this change? |
| 5 | **Documentation** | Are new behaviors, interfaces, and non-obvious decisions explained? |

Any N blocks LGTM. Route back to IMPLEMENT/VALIDATE to fix before advancing.

→ From `[[swe-at-google]]` ch9: code review's primary purpose is not bug detection but ensuring
  comprehension, consistency, and shared ownership over time.

## Blast Radius Formula

Blast radius quantifies the risk surface of a change before it ships.

```
blast_radius = LOC_changed × dependency_fan_out × (1 - test_coverage_ratio)
```

| Variable | Source |
|----------|--------|
| `LOC_changed` | `git diff main...HEAD --stat \| tail -1` |
| `dependency_fan_out` | modules that import changed modules, from `agf insights` |
| `test_coverage_ratio` | fraction of changed lines covered by tests (0.0–1.0) |

**Severity thresholds:**

| Score | Severity | Action |
|-------|----------|--------|
| 0–50 | Low | Proceed |
| 51–200 | Medium | Flag in output; ensure tests cover changed paths |
| 201–500 | High | Require explicit risk acknowledgment before LGTM |
| > 500 | Critical | Block; decompose change or increase coverage first |

Run `agf insights` to get `dependency_fan_out` — do not guess transitive dependencies manually.

## Workflow

### Step 1: Blast Radius Analysis

```bash
agf insights
```

Get upstream/downstream dependents for each modified module. Apply the Blast Radius Formula above.
Record the numeric score and severity in the output block.

### Step 2: Code-Aware Sync Check

```bash
agf insights
```

Detect stale sourceRefs, missing testFiles, and symbol drift. Fix all issues before proceeding — stale
refs cause confusion in future sprints.

### Step 3: Visualize Graph State

```bash
agf export --format mermaid
```

A good dependency visualization must:
- Show any **cycles** (cycles = hidden coupling, block LGTM if new cycles appear)
- Confirm the blast radius nodes are visible and correctly connected
- Reflect the actual post-change state (re-export after fixes)

### Step 4: Collect Metrics

```bash
agf metrics
```

Review velocity, quality (AC pass rates), complexity (task sizes, dependency depth).

### Step 5: Structured Code Review

```bash
git diff main...HEAD
git log main..HEAD --oneline
```

Apply the five **Review Dimensions** above. Check:
- ADR compliance — design decisions from DESIGN phase respected
- Security (OWASP Top 10 — injection, auth, exposure, etc.)
- Error handling completeness
- No new cycles introduced (confirmed via mermaid visualization)

### Step 6: Code Health Gate

A change passes the Code Health Gate when **all three** hold:

1. **No net regression** — complexity, coverage, and dependency fan-out are not worse than before.
2. **Campsite Rule** — at least one small improvement was made beyond the minimum required change
   (better name, extracted function, removed dead code). *(From `[[fowler-refactoring]]`: always leave
   the code slightly better than you found it.)*
3. **No new cycles** — mermaid visualization shows no dependency cycles introduced by this change.

Binary: **PASS** or **FAIL**. A FAIL here blocks LGTM regardless of other checks.

### Step 7: Knowledge Quality Feedback

Use `agf search "<q>"` to inspect RAG knowledge store. Flag stale or misleading entries for cleanup.
Record in `agf memory write` so future retrieval improves.

### Step 8: LGTM Checklist

LGTM means "I have verified this change is correct enough to proceed to HANDOFF." All five must be true:

- [ ] All five Review Dimensions answered Y
- [ ] Blast radius score computed and within acceptable severity (or risk acknowledged)
- [ ] Code Health Gate: PASS
- [ ] No new dependency cycles (mermaid confirmed)
- [ ] ADR decisions from DESIGN phase respected

If any item is unchecked, do not issue LGTM. Return to the appropriate phase.

→ From `[[swe-at-google]]` ch9: LGTM is a permission bit — it means correctness and comprehension have
  been verified, not just "I skimmed it." Seek the minimum number of reviewers needed; rubber-stamping
  adds noise without quality signal.

### Step 9: Validate Gate

```bash
agf gate review
```

**Gate criteria:**
- All sprint tasks validated
- Blast radius analyzed and severity recorded
- Code sync clean (no stale refs)
- LGTM checklist complete
- Metrics within acceptable ranges

### Step 10: Transition

```bash
agf phase HANDOFF
```

Follow the `nextAction` reported by `agf phase`.

## Output Format

```
Phase: REVIEW → HANDOFF
Blast radius: score=<N> severity=<Low|Medium|High|Critical> (LOC=X fan_out=Y coverage=Z)
Review dimensions: Correctness=Y/N Tests=Y/N Design=Y/N CodeHealth=Y/N Docs=Y/N
Code health gate: PASS/FAIL
Cycles: none / [list new cycles if any]
LGTM: YES / NO (reason if NO)
Code sync: M stale refs, K missing testFiles — fixed/pending
Gate: review_ready — score N/100, grade X
Status: Ready to proceed to HANDOFF / Blocked (reason)
```

## Anti-Patterns

- Do NOT skip `agf insights` blast radius — manual analysis misses transitive dependencies
- Do NOT ignore code_sync warnings — stale refs cause confusion in future sprints
- Do NOT rubber-stamp reviews — each Review Dimension must be explicitly verified
- Do NOT skip ADR compliance — design decisions exist for a reason
- Do NOT issue LGTM when any LGTM checklist item is unchecked
- Do NOT accept a new dependency cycle without explicit justification and a plan to remove it
- Do NOT forget to flag stale RAG knowledge — it degrades future retrieval quality

## Codex Notes

- In Codex Plan Mode, use this skill for planning only; do not mutate files.
- During implementation, follow the project `AGENTS.md` rules and use `apply_patch` for edits.

## Economy

Token economy is part of the loop: run `agf savings` / `agf metrics --economy-report` after each task,
then feed savings → `agf learning` to calibrate the next turn (spiral, not circle).

**Remember:** every implementation's output to the external agent must be JSON, so it can use `--select` to reduce output→input and close the agentic loop.
