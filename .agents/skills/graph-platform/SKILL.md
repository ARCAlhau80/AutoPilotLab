---
name: graph-platform
description: Platform audit — web vitals, a11y and harness
triggers:
  - graph-platform
version: 2.0.0
author: auto-generated
date: 2026-06-21
category: VALIDATE
phase: VALIDATE
tokens: ~606
phases: [VALIDATE, DEPLOY]
---

<!-- shared:principles,errors,harness -->

# graph-platform

Integrated platform audit: tests, performance, accessibility, harness engineering, kanban.

> Cross-references: [[khorikov-unit-testing]] (Test Pyramid, Four Pillars); [[swe-at-google]] ch11 (Testing Overview); [[kanban-in-action]] (WIP limits, flow metrics)

## When
- VALIDATE/REVIEW — full audits before ship
- DEPLOY gate — harness ≥ 70 mandatory
- `$graph-platform` or "platform audit", "test audit", "performance check", "accessibility", "harness", "kanban"

## Flow
```
test audit → perf audit → a11y audit → harness scan → kanban → platform score → report → agf memory write
```

---

## Test Audit (Pyramid + FIRST)

1. **Suite Gate:** `npm test` — zero failures, else STOP.
2. **Coverage:** statements/branches/functions/lines ≥ 70%.
3. **Pyramid Ratio Targets** (from Khorikov): target **70% unit / 20% integration / 10% E2E**.
   - Unit: fast, isolated, tests a single behavior or function
   - Integration: tests one managed dependency (real DB, real file system)
   - E2E: tests full user journey through real deployment
   - **Inverted pyramid signal**: if E2E% > unit%, the suite is slow, fragile, and expensive to maintain. Immediate action required.
4. **FIRST:** Fast (no >5s tests), Independent (no shared/ordered state), Repeatable (no unseeded random/Date, no flaky), Self-validating (asserts not console.log), Timely (TDD).
5. **Quality:** descriptive names (`it("should X when Y")`), 1 assert/test, edge cases (null, empty, boundary).

### Test Pyramid Ratio Remediation

| Signal | Action |
|--------|--------|
| E2E > 30% | Decompose into unit + integration tests |
| Integration < 10% | Add real-DB integration tests for repositories |
| Unit < 60% | Identify domain logic with no unit coverage |
| No tests at all | Walking Skeleton first — one E2E, then build pyramid down |

---

## Performance Audit (Web Vitals + N+1 + Bundle)

1. **Bundle:** `npx tsup --silent && ls -lh dist/` — chunks > 100KB? Tree-shaking effective?
2. **Vitals:** FCP < 1.8s, LCP < 2.5s, CLS < 0.1, TTI < 3.8s.
3. **N+1:** loops with SQLite queries, `forEach` + `store.getNode()`, un-batched queries. `agf insights`.
4. **Memory:** unbounded caches (Map no TTL), listeners without cleanup, unclosed file handles, unbounded arrays.
5. **Benchmark:** vs prior baseline. Regression > 10% → flag.

---

## Accessibility Audit (WCAG 2.2 AA)

1. **POUR:** Perceivable (text alternatives, captions, contrast), Operable (keyboard, time, seizure-safe, navigable), Understandable (readable, predictable, input help), Robust (assistive-tech compatible).
2. **ARIA:** correct roles/properties/states, input labels, image alt, heading hierarchy (no skipped levels).
3. **Keyboard:** logical tab order, visible focus, skip links, modal focus traps.
4. **Contrast:** normal ≥ 4.5:1, large ≥ 3:1. `agf check <id>`.
5. **Screen Reader:** `agf check <id>` — Playwright + axe-core.

---

## Harness Engineering

### Harness Score Formula

```
harness_score = (type_coverage × 0.25)
              + (test_coverage  × 0.25)
              + (arch_fitness   × 0.15)
              + (docs_coverage  × 0.10)
              + (naming_clarity × 0.10)
              + (error_handling × 0.05)
              + (context_density× 0.05)
              + (provenance     × 0.05)
```

| Dimension | Weight | CLI |
|-----------|--------|-----|
| Type Coverage | 25% | `agf harness` |
| Test Coverage | 25% | Coverage report |
| Architecture Fitness | 15% | `agf insights` (coupling) + layer check |
| Docs Coverage | 10% | CLAUDE.md, README, rules/, docs/ |
| Naming Clarity | 10% | Descriptive names (no data/result/temp) |
| Error Handling | 5% | Typed errors, no empty catch |
| Context Density | 5% | JSDoc on exports |
| Provenance | 5% | Nodes with source_file receipt |

Grades: A≥85, B≥70, C≥55, D<55. Deploy gate: B (≥70) mandatory. `agf harness` (scan → trend → advice).

---

## Kanban Board Health

Run `agf kanban` — swimlane per epic.

### Quick Health Signals

| Signal | Healthy | Warning |
|--------|---------|---------|
| WIP violations | 0 | Any column over WIP limit |
| Aging items | 0 items > 3 days in same state | >10% of cards stale |
| Blocked ratio | < 5% of active cards | > 10% blocked |

- **WIP (Little's Law):** WIP = 1/agent. cycle_time = WIP/throughput. Flag violations immediately.
- **Bottleneck (TOC):** Find the most-loaded column. VALIDATE piling up → stop IMPLEMENT, focus VALIDATE.
- **Flow Metrics:** `agf metrics` — throughput, cycle/lead time, blocked %. Target flow efficiency > 40%.
- **Aging items:** cards stuck >3 days in the same column signal blockers, unclear AC, or missing dependencies. Surface in standup.

### Kanban Remediation

- WIP violation → refuse new work until column drains below limit
- Blocked > 10% → run impediment review, not more sprints
- Aging > 3 days → split the card or escalate the blocker

---

## Platform Health Synthesis

Five sub-audits combine into one platform score:

```
platform_score = (test_score  × 0.30)
               + (perf_score  × 0.25)
               + (a11y_score  × 0.20)
               + (harness_score × 0.15)
               + (kanban_score × 0.10)
```

| Sub-Audit | Weight | Key Gate |
|-----------|--------|----------|
| Test (pyramid + coverage) | 30% | Zero failures, ≥70% coverage |
| Performance (vitals + N+1) | 25% | 0 regressions > 10% |
| Accessibility (WCAG 2.2 AA) | 20% | 0 critical violations |
| Harness (4-dim formula) | 15% | Score ≥ 70 |
| Kanban (WIP + flow) | 10% | WIP ≤ 1, blocked < 10% |

**Grades:** A≥85, B≥70, C≥55, D<55. Platform grade B is the minimum for DEPLOY.

---

## Exit
- [ ] Test suite green, coverage ≥ 70%, pyramid not inverted
- [ ] Performance: 0 regressions > 10%
- [ ] A11y: 0 critical WCAG violations
- [ ] Harness score ≥ 70 (formula verified)
- [ ] Kanban: WIP ≤ 1, aging < 3 days, blocked < 10%
- [ ] Platform health score documented and ≥ 70
- [ ] Report saved via `agf memory write`

Loop: audits pass → next: graph-deploy.

**Remember:** every implementation's output to the external agent must be JSON, so it can use `--select` to reduce output→input and close the agentic loop.
