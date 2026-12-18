---
name: graph-deploy
description: Release, DORA, provider choice and cost proof
triggers:
  - graph-deploy
version: 2.0.0
author: auto-generated
date: 2026-06-21
category: DEPLOY
phase: DEPLOY
tokens: ~614
phases: [HANDOFF, LISTENING]
---

<!-- shared:phases,gates,principles,errors,harness -->

# graph-deploy

CI pipeline, release validation, DORA health, post-release verification — all via `agf`.

See also: `[[humble-continuous-delivery]]`, `[[kanban-in-action]]`

## When
- After HANDOFF (PR + docs ready)
- CI green → release
- `_lifecycle.phase === DEPLOY`

## Flow
```
agf forecast → agf gate deploy → [CI/merge] → agf snapshot create → agf gate deploy → agf phase
```

## Steps

### 1. DORA Release Health
`agf forecast` — deploy frequency, lead time, change fail rate, MTTR.

**4-Tier DORA Benchmarks** (State of DevOps):

| Metric | Elite | High | Medium | Low |
|--------|-------|------|--------|-----|
| Deploy Frequency | Multiple/day | Weekly–monthly | Monthly–6 months | < 6 months |
| Lead Time for Changes | < 1 hour | 1 day–1 week | 1 week–1 month | > 6 months |
| Change Failure Rate | 0–15% | 0–15% | 16–30% | 16–30% |
| MTTR | < 1 hour | < 1 day | 1 day–1 week | > 6 months |

If MTTR or CFR is in Medium/Low → block release and fix pipeline health first.

### 2. Release Gate
`agf gate deploy` — 5 required + 2 recommended:

**Required:** CI passed · PR merged · all tests green · snapshot created · all tasks done  
**Recommended:** harness ≥ 70 · no open critical bugs

### 3. Deploy Gate Failure Priority

When `agf gate deploy` fails, fix in this order:

1. **CI failures** (lint, typecheck, build) — nothing else matters until green
2. **Test failures** (unit, integration) — a red test is a stopped pipeline
3. **Snapshot missing** — run `agf snapshot create` before proceeding
4. **Open tasks** — close or move to next cycle via `agf task update`
5. **Harness < 70** — add missing tests or update harness config; do not lower threshold

Never ship with a harness score below 70. If harness is the only failing check,
pause release and spend one cycle raising coverage. `[[humble-continuous-delivery]]` ch07.

### 4. CI Pipeline
Monitor: lint → typecheck → unit → integration → build. Fail → fix → re-run.

**Build time rule** (Humble): if any stage exceeds 10 minutes, developers stop running
it locally — defeating CI. Keep commit stage under 10 min total.

### 5. Merge & Deploy
PR merge → deploy. Post-deploy: run smoke tests immediately (see section below).

### 6. Post-Release Snapshot
`agf snapshot create` — capture post-release baseline.

### 7. Deploy Ready Gate (final)
`agf gate deploy` — all 7 checks must pass. Harness ≥ 70 is mandatory.

---

## Smoke Test Checklist (agf CLI+MCP)

Run these 5 checks immediately after every deploy. If any fails → rollback (see below).

- [ ] `agf status` exits 0 and reports the correct phase
- [ ] MCP server responds to a basic tool call (ping or list)
- [ ] At least one task can be created, read, and deleted end-to-end
- [ ] `agf gate deploy` passes all required checks on the deployed snapshot
- [ ] Logs contain no ERROR-level entries in the first 60 seconds post-start

`[[humble-continuous-delivery]]` ch05: "Smoke-test every deployment immediately."

---

## Rollback vs Roll-Forward Decision

| Condition | Rollback | Roll-Forward |
|-----------|----------|-------------|
| Smoke test failure within 5 min of deploy | ✓ Always rollback | — |
| Data migration already ran | — | ✓ Must roll forward (migration is irreversible) |
| Bug is small, reproducible, fixable in < 30 min | — | ✓ Roll forward; faster and safer |
| Unknown blast radius / production impact unclear | ✓ Rollback first, investigate | — |
| Previous version known to be stable | ✓ Rollback to it | — |
| No previous stable snapshot available | — | ✓ Must roll forward |

**Default rule:** When in doubt, roll back. A known-good state beats an unknown state.
The cost of an extra deploy is always lower than the cost of extended downtime.

`[[humble-continuous-delivery]]` ch10: "Never bypass the pipeline for emergency fixes."

---

## CFD Anomaly Detection

Read the Cumulative Flow Diagram from `agf metrics` / kanban export to catch flow
problems before they become release blockers. `[[kanban-in-action]]` ch11.

| Shape you see | Diagnosis | Action |
|---|---|---|
| **Inbox band growing** (top band widens right) | Downstream bottleneck — work arrives faster than it completes | Apply Theory of Constraints: find the slowest column and subordinate all others to it |
| **Middle band fat / plateau** (In Progress or Review band stays wide) | WIP too high or items blocked mid-flow | Enforce WIP limit; swarm on blockers; stop starting, start finishing |
| **Done band slope flattening** (throughput dropping) | Release pipeline friction or quality gate failures accumulating | Check gate failures, test health, and deploy frequency |

**Key measurement:** lead time = horizontal gap between task creation and Done.
If lead time is growing week-over-week → WIP is too high. Reduce WIP before
raising throughput targets.

---

## Exit
- [ ] CI green (lint + typecheck + tests + build)
- [ ] PR merged, release deployed
- [ ] Smoke tests passed (all 5)
- [ ] `agf gate deploy` all checks pass
- [ ] `agf phase`

Loop: deployed → next: graph-listening.

## Economy
Run `agf savings` / `agf metrics --economy-report` after each task, then feed
savings → `agf learning` to calibrate the next turn (spiral, not circle).

**Remember:** every implementation's output to the external agent must be JSON, so it can use `--select` to reduce output→input and close the agentic loop.
