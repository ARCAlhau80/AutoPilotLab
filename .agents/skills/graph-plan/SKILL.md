---
name: graph-plan
description: Atomic decomposition (≤2h) + sprint + deterministic scaffold
triggers:
  - graph-plan
version: 2.0.0
author: auto-generated
date: 2026-06-21
category: PLAN
phase: PLAN
tokens: ~777
phases: [DESIGN, IMPLEMENT]
---


# graph-plan

Execute the PLAN phase of the lifecycle, driving the `agf` CLI (zero MCP). Decomposes epics into atomic tasks (auto or manual), plans sprints, maps dependencies, and prepares for implementation using DORA metrics for estimation.

## When to Use

- After DESIGN phase is complete (ADRs documented, architecture defined)
- Breaking epics into implementable tasks
- Planning sprint scope and priorities
- The current phase reported by `agf phase` is `PLAN`

## Mandatory Flow

```
agf context <id> → agf decompose / agf node add → agf edge add → agf forecast → agf insights → agf phase implement
```

## Workflow

### Step 1: Load Context

```bash
agf context <epic id>
agf search "<epic title + decisions>"
```

Review ADRs, requirements, and architecture from DESIGN phase.

### Step 2: Import Cross-Project Estimates

```bash
agf search "estimates patterns velocity"
```

Query `agf` history → extract velocity patterns from similar past epics → apply DORA-calibrated estimates to current sprint. Use historical deployment frequency and lead time P85 as anchors. Skip if no prior history exists.

### Step 3: Decompose Epics

**Option A — Smart Decompose (v6.0 recommended):**
```bash
agf decompose <epic_id>
```

Auto-creates subtasks: 1 AC = 1 subtask with test type inference:

| Keywords in AC | Inferred test type |
|----------------|-------------------|
| api, endpoint, database, persists, sync, fetch, http | **integration** |
| page, click, browser, redirect, ui, form, button | **e2e** |
| Everything else | **unit** |

**Option B — Manual decomposition:**
```bash
agf node add --type task
agf node add --type subtask
```

**Atomic decomposition rules (XP Anti-Vibe-Coding):**
- Each task completable in ≤ 2h
- Each task has clear AC with testable assertions
- Each task has XP size estimate (XS, S, M, L, XL)
- Prefer many small tasks over few large ones

### Step 4: Decomposition Quality Criteria

Validate every task against these 4 rules before proceeding (from [[pragmatic-programmer]]):

1. **Independent** — deliverable without blocking or being blocked by a sibling task
2. **Estimable** — team can assign an XP size (XS–XL) with confidence; if not, spike first
3. **Testable** — has at least one concrete acceptance criterion with a measurable outcome
4. **< 1 day** — completable within a single working day; if not, decompose further

Any task failing 2+ criteria must be re-decomposed before continuing.

### Step 5: PERT Estimation

Use 3-point PERT when a task has significant uncertainty (size M or larger):

```
PERT estimate  = (O + 4M + P) / 6
Std deviation  = (P − O) / 6
95% confidence = PERT + 2 × σ
```

- **O** = Optimistic (best-case, no surprises)
- **M** = Most likely (realistic, normal conditions)
- **P** = Pessimistic (worst-case, realistic blockers)

Use single-point estimates only for XS/S tasks with no technical unknowns. For tasks with dependencies on external systems or unfamiliar APIs, always apply PERT.

### Step 6: Map Dependencies

```bash
agf edge add <from> <to> --type <rel>
```

Edge types: `task → task`, `subtask → task`, `task → epic`, `task → decision`.

### Step 7: Sprint Capacity Formula

Calculate available capacity before assigning tasks:

```
sprint_capacity = available_hours × focus_factor
focus_factor    = 0.70  (team, ≥2 people — meetings, reviews, interruptions)
focus_factor    = 0.80  (solo — fewer context switches but no pairing buffer)
buffer          = 10–15% of capacity — reserved for unknowns and scope creep
assignable      = sprint_capacity − buffer
```

Map PERT estimates (hours) to assignable capacity. Do not exceed `assignable` when loading a sprint.

### Step 8: Review DORA Metrics

```bash
agf forecast
```

Use historical velocity (deployment frequency, lead time) to validate sprint capacity.

### Step 9: Validate Sprint Health

```bash
agf insights
```

Score the sprint plan: balanced load, no oversized tasks, dependencies resolved.

### Step 10: Definition of Ready (DoR)

Run `agf gate plan` and verify all 7 checks before transitioning to IMPLEMENT (see also [[kanban-in-action]] — work entering a column must meet entry criteria):

| # | Check | What it verifies |
|---|-------|-----------------|
| 1 | `has_decomposition` | Every epic has ≥1 task |
| 2 | `has_acceptance_criteria` | Every task has ≥1 AC |
| 3 | `no_oversized_tasks` | No task larger than L without subtask decomposition |
| 4 | `dependencies_mapped` | All edges added, no cycles |
| 5 | `sprint_assigned` | Every in-scope task has a sprint assignment |
| 6 | `estimates_present` | Every task has an XP size (XS–XL) |
| 7 | `capacity_validated` | Total estimated hours ≤ sprint assignable capacity |

If any check fails, fix it and re-run the gate.

### Step 11: Sync Stack Documentation

Ensure the knowledge base has current API docs for the stack before IMPLEMENT. Refresh stack docs so the executor has accurate references.

### Step 12: Transition

Once gate passes:
```bash
agf phase implement
```

Follow the next-action hint printed by the `agf` CLI for the recommended next command.

## Output Format

```
Phase: PLAN → IMPLEMENT
Tasks: N tasks, M subtasks created (K via agf decompose)
Sprints: J sprints planned
Dependencies: D edges mapped
PERT applied: X tasks (M or larger, uncertain)
Sprint capacity: H hours assignable (focus_factor=0.7x, buffer=15%)
DORA: velocity X tasks/day, lead time P85 Yh
DoR gate: 7/7 checks passed — score N/100, grade X
Status: Ready to proceed to IMPLEMENT phase
```

## Anti-Patterns

- Do NOT write code during PLAN — this phase is planning only
- Do NOT create tasks larger than 2h — use `agf decompose` or decompose manually
- Do NOT skip acceptance criteria — they drive TDD in IMPLEMENT
- Do NOT ignore dependencies — they determine execution order
- Do NOT plan everything at once — plan 1-2 sprints ahead, refine later
- Do NOT use single-point estimates for uncertain M/L/XL tasks — apply PERT
- Do NOT overfill sprints — always subtract the buffer from assignable capacity
- Do NOT skip DoR — a task that fails DoR will block IMPLEMENT
- Do NOT skip refreshing stack docs — current API references prevent executor hallucination

## Codex Notes

- In Codex Plan Mode, use this skill for planning only and do not mutate files.
- During implementation, follow the project `AGENTS.md` rules and use `apply_patch` for manual edits.

## Economy

Token economy is part of the loop: run `agf savings` / `agf metrics --economy-report` after each task, then feed savings → `agf learning` to calibrate the next turn (spiral, not circle).

**Remember:** every implementation's output to the external agent must be JSON, so it can use `--select` to reduce output→input and close the agentic loop.

## Cross-References

- [[kanban-in-action]] — WIP limits, Little's Law, sprint entry criteria
- [[pragmatic-programmer]] — INVEST, decomposition quality, estimability
