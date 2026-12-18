---
name: graph-analyze
description: Requirements, acceptance criteria and Definition of Ready (7 checks)
triggers:
  - graph-analyze
version: 2.0.0
author: auto-generated
date: 2026-06-21
category: ANALYZE
phase: ANALYZE
tokens: ~725
phases: [PRD, DESIGN]
---


# graph-analyze

Execute the ANALYZE phase of the lifecycle, driving the `agf` CLI (zero MCP). Creates the PRD, defines requirements, and imports them into the execution graph. Entry point of the 9-phase lifecycle.

## When to Use

- Starting a new project or feature from scratch
- Defining requirements for a new epic
- Importing an existing PRD into the graph
- The current phase reported by `agf phase` is `ANALYZE`

## Mandatory Flow

```
[agf search] → agf import-prd <file> / agf node add → agf edge add → agf gate analyze → agf phase design
```

## Workflow

### Step 0: Cross-Project Learning

If similar projects exist, apply learning before starting analysis:

```bash
agf search "<errors | estimates | adrs | patterns>"
agf memory read <name>
```

Process: query `agf` history → extract patterns from completed epics (velocity, failure modes, recurring risks) → apply to current analysis. This calibrates estimates and surfaces known risks early. Skip only if the project is the first of its kind.

### Step 1: Understand the Scope

Ask the user what they want to build. Gather:
- Problem statement
- Target users
- Core features (MVP scope)
- Non-functional requirements
- Known constraints

### Step 2: Requirements Quality Gate

Before creating nodes, validate requirements against 4 criteria (from [[swe-at-google]] — requirements that fail this gate produce untestable, ambiguous, or incomplete specs):

| Criterion | Test | Fail signal |
|-----------|------|-------------|
| **Testable** | Can you write a passing/failing test for it? | "system should be fast" → fail |
| **Unambiguous** | Does every reader interpret it the same way? | "intuitive UI" → fail |
| **Complete** | Does it fully describe the behavior including edge cases? | "handle errors" → fail |
| **Consistent** | Does it contradict any other requirement? | conflicting constraints → fail |

Any requirement failing 2+ criteria must be rewritten or resolved before importing.

### Step 3: Ambiguity Resolution Protocol

When requirements are unclear, follow this sequence before creating graph nodes:

1. **Spike** — time-box exploration to 2h max. Write throwaway code or research to reduce uncertainty.
2. **Clarify** — ask the user the specific clarifying question raised by the spike. One question at a time.
3. **Document assumption** — if clarification is unavailable, record the assumption explicitly:
   ```bash
   agf node add --type constraint --title "Assumption: <text>"
   ```

Never silently assume. Every assumption that cannot be confirmed becomes a named constraint node so it surfaces in the DoR gate.

### Step 4: Create or Import PRD

**Option A — Import existing PRD (preferred if $graph-prd was used):**
```bash
agf import-prd <file>
```

**Option B — Create PRD from conversation:**
Write a structured PRD covering vision, problem, objectives, architecture overview, functional requirements, non-functional requirements, and risk analysis. Save as `prd.md`, then import with `agf import-prd prd.md`.

### Step 5: Structure Requirements as Nodes

```bash
agf node add --type requirement
agf node add --type epic
```

### Step 6: Create Edges

```bash
agf edge add <from> <to> --type <rel>
```

Edge types: `requirement → epic`, `epic → milestone`, `requirement → requirement`.

### Step 7: Risk & Constraint Analysis

```bash
agf node add --type risk
agf node add --type constraint
```

Link risks to the requirements/epics they affect. Each Critical/High risk (P×I ≥ 6) must have a mitigation node.

### Step 8: Save Key Decisions

```bash
agf memory write <name>
```

Record requirement decisions, validated assumptions, and risk mitigations that should inform DESIGN.

### Step 9: Analysis Depth Calibration

Stop deepening analysis when confidence in estimates reaches ≥70%. Three signals that indicate sufficient confidence:

1. **Estimation signal** — team can assign an XP size to every epic without heated debate
2. **Risk signal** — no risks remain at Critical severity without a mitigation strategy
3. **Scope signal** — out-of-scope items are explicitly listed and agreed upon

If any signal is absent, run one more round of the Ambiguity Resolution Protocol (Step 3) and reassess. Over-analyzing past 70% confidence yields diminishing returns (from [[kanban-in-action]] — WIP in analysis has a cost; stop when flow can resume).

### Step 10: Validate — PRD Quality

```bash
agf gate analyze
```

### Step 11: Definition of Ready (DoR) — 7 Checks

```bash
agf gate analyze
```

All 7 checks must pass before transitioning to DESIGN. This is the gate between ANALYZE and PLAN (from [[kanban-in-action]] — every column entry requires meeting explicit entry criteria):

| # | Check | What it verifies |
|---|-------|-----------------|
| 1 | `has_requirements` | ≥1 epic or requirement node in graph |
| 2 | `has_acceptance_criteria` | Every epic has ≥1 testable AC node |
| 3 | `no_orphans` | No requirement or epic is disconnected from the graph |
| 4 | `no_cycles` | No dependency cycles in the requirement graph |
| 5 | `has_constraints` | ≥1 constraint node (including documented assumptions) |
| 6 | `has_risks` | ≥1 risk node with P×I score |
| 7 | `prd_quality_score` | PRD quality score ≥ 60/100 |

If any check fails, fix the identified issue and re-run. Do not advance to DESIGN until 7/7 pass.

### Step 12: Transition

Once both gates pass:
```bash
agf phase design
```

Follow the next-action hint printed by the `agf` CLI.

## Output Format

```
Phase: ANALYZE → DESIGN
PRD: imported (N requirements, M epics, K risks, J constraints)
Assumptions documented: A nodes created
Ambiguities resolved: B spikes run
Quality gate: prd_quality — score N/100, grade X
DoR gate: 7/7 checks passed
Cross-project learning: L patterns applied from history
Analysis confidence: ≥70% (estimation + risk + scope signals green)
Status: Ready to proceed to DESIGN phase
```

## Anti-Patterns

- Do NOT start coding during ANALYZE — this phase is requirements only
- Do NOT create task-level nodes yet — that happens in PLAN
- Do NOT skip risk/constraint analysis — they inform DESIGN decisions
- Do NOT silently assume — every unresolved ambiguity becomes a named constraint node
- Do NOT over-analyze — stop when confidence signals reach ≥70%
- Do NOT advance to DESIGN with any DoR check failing
- Do NOT ignore cross-project learning — past patterns prevent repeat mistakes
- Do NOT use deprecated forms — use `agf node add` to create nodes

## Codex Notes

- In Codex Plan Mode, use this skill for planning only and do not mutate files.
- During implementation, follow the project `AGENTS.md` rules and use `apply_patch` for manual edits.

## Economy

Token economy is part of the loop: run `agf savings` / `agf metrics --economy-report` after each task, then feed savings → `agf learning` to calibrate the next turn (spiral, not circle).

**Remember:** every implementation's output to the external agent must be JSON, so it can use `--select` to reduce output→input and close the agentic loop.

## Cross-References

- [[swe-at-google]] — requirements quality gate, testability, Hyrum's Law on implicit assumptions
- [[pragmatic-programmer]] — DRY, Design by Contract, spike-before-implement
- [[kanban-in-action]] — column entry criteria, WIP in analysis, flow resumption signals
