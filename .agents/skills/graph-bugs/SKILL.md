---
name: graph-bugs
description: Bug discovery + structured fix (5-Whys) with regression test
triggers:
  - graph-bugs
version: 2.0.0
author: auto-generated
date: 2026-06-21
category: IMPLEMENT
phase: IMPLEMENT
tokens: ~595
phases: [IMPLEMENT]
---

<!-- shared:pipeline,dod,principles,errors -->

# graph-bugs

Automated bug discovery + structured fix. Two modes: **hunt** (find) and **fix** (correct).

See also: `[[effective-debugging]]`

## When
- **Hunt:** before VALIDATE, code review, or periodically in LISTENING
- **Fix:** reported bug, failing test, post-deploy regression
- `$graph-bugs` or "find bugs", "fix bug", "debug"

## Flow — Hunt
```
LSP diagnostics → ESLint deep → pattern detection → circular deps → regression hotspots → error catalog → triage → agf node add → agf memory write
```

## Flow — Fix
```
select bug → agf start → reproduce (RED) → 5 Whys → impact → fix (GREEN) → regression → verify AC → prevent → agf done
```

## Steps — Bug Hunt

### 1. LSP Diagnostics
`agf insights` — warnings/errors from active language servers.

### 2. ESLint Deep Scan
`npx eslint . --max-warnings 0` — categorize by rule (security, quality, convention).

### 3. Anti-Pattern Detection
Look for: non-null `!`, `any`, empty catch, magic numbers (>3 uses), `console.error` in prod, `setTimeout` without cleanup.

### 4. Bug Category Patterns

Eight categories with detection patterns — match the category before starting to fix:

| Category | Grep / AST Signal | Tool |
|---|---|---|
| **Null dereference** | `!\.`, optional chain missing, `as T` cast | ESLint `@typescript-eslint/no-non-null-assertion` |
| **Async / race** | `await` inside loops, unguarded concurrent writes, missing `useEffect` cleanup | ESLint `no-await-in-loop`, TSan (runtime) |
| **Error swallowing** | empty `catch {}`, `.catch(() => {})`, unhandled Promise | ESLint `no-empty`, `no-floating-promises` |
| **Stale closure** | captured variables in callbacks that change, missing deps array | ESLint `react-hooks/exhaustive-deps` |
| **Type coercion** | `==` instead of `===`, implicit `any`, implicit `toString` | ESLint `eqeqeq`, `@typescript-eslint/no-explicit-any` |
| **Resource leak** | missing `finally`, `clearTimeout` absent, stream not closed | Static: grep `setTimeout` without paired `clear` |
| **Off-by-one** | `<` vs `<=` in loops/slices, fence-post in array access | Manual review + boundary unit tests |
| **Config / env** | hardcoded values, `process.env.X` without fallback or validation | Grep for bare `process.env`, secret scanner |

When a pattern match fires, classify the bug by category before opening the fix. Category determines test type (see `[[graph-fix-bugs]]` regression matrix).

### 5. Hotspot Priority Algorithm

Rank discovered bugs by risk score before triaging:

```
Risk = Change Frequency × Cyclomatic Complexity × (1 − Test Coverage)
```

- **Change frequency**: commits touching the file in the last 30d (`git log --since="30 days ago" -- <file> | wc -l`)
- **Cyclomatic complexity**: from ESLint `complexity` rule or `npx ts-complexity`
- **Test coverage**: from vitest/jest coverage report (0.0–1.0 scale; invert: low coverage = high risk)

Score ≥ 6 → critical triage. Score 3–5 → high. Score < 3 → medium/low.

`agf insights` exposes change frequency and hotspot files directly.

### 6. Circular Dependencies
`agf insights` — circular module deps.

### 7. Regression Hotspots
`agf insights` — high-churn files (30d). Correlate with closed bugs.

### 8. Error Catalog Mining
`agf search "<error pattern>"` — recurring error patterns in knowledge store.

### 9. Triage
Classify: severity (critical/high/medium/low), confidence, category (from Bug Category Patterns above), location. `agf node add` (type task, tag bug).

---

## Steps — Bug Fix

### 1. Select Bug
Pick from graph (status backlog, type task, tag bug). Highest risk score first.

### 2. Start Task
`agf start` — pull next, follow pipeline.

### 3. Reproduce (RED)
Write a test that reproduces the bug. Must FAIL. `npx vitest run <test-file>`.

### 4. Root Cause (5 Whys)
Ask "why" 5× from the symptom. Each why must be **verified with evidence** before moving to the next. Document root cause in node description.

### 5. Impact / Blast Radius
`agf insights` — what else breaks if touched here?

### 6. Fix (GREEN)
Minimal fix. Test passes. No extra features.

### 7. Regression Suite
`npx vitest run --changed` — module tests + bug-covering tests.

### 8. Verify AC
`agf check <id>`. No AC → `agf node update <id>` to add it.

### 9. Prevention
`agf memory write <name>` — root cause + fix pattern + bug category to prevent recurrence.

### 10. Finish Task
`agf done <id>` — DoD checks.

## Exit — Hunt
- [ ] Bugs triaged as graph nodes with category label
- [ ] Hotspot risk scores documented
- [ ] Report (severity + confidence + category) saved

## Exit — Fix
- [ ] RED confirms bug → GREEN confirms fix
- [ ] Root cause documented (verified 5 Whys)
- [ ] Regression suite passes
- [ ] Prevention pattern saved via `agf memory write`
- [ ] DoD passes

Loop: fix done → `agf done <id>` → next: graph-validate.

**Remember:** every implementation's output to the external agent must be JSON, so it can use `--select` to reduce output→input and close the agentic loop.
