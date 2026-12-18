---
name: graph-design
description: ADRs, interfaces and architecture decisions (harness gate ≥ 55)
triggers:
  - graph-design
version: 2.0.0
author: auto-generated
date: 2026-06-21
category: DESIGN
phase: DESIGN
tokens: ~743
phases: [ANALYZE, PLAN]
---


# graph-design

Execute the DESIGN phase of the lifecycle, driving the `agf` CLI (zero MCP). Defines architecture, creates ADRs, establishes technical design, and validates contract coverage before planning.

## When to Use

- After ANALYZE phase is complete (PRD imported, requirements defined)
- Making architectural decisions for a new feature
- Documenting technical choices (ADRs)
- The current phase reported by `agf phase` is `DESIGN`

## Mandatory Flow

```
agf context <id> → agf node add (decision) → agf edge add → agf insights → agf gate design → agf phase plan
```

## ADR Trigger Criteria

Write an ADR when **any one** of the following is true:

| Condition | Example |
|-----------|---------|
| Decision affects ≥ 2 components | Changing the auth strategy touches API, DB, and frontend |
| Decision is reversible-costly | Migrating databases, switching runtimes |
| Decision affects a public interface | New API shape, event schema, CLI flag |
| Decision has rejected alternatives | Chose REST over GraphQL after evaluation |
| Decision was disputed during design | Team debated two options — record the winner and why |

**No ADR needed:** internal implementation detail within a single module, naming, or formatting choices.

## Contract Coverage Requirements

Every public interface must be "covered" before the design gate passes:

| Interface type | Coverage = |
|----------------|-----------|
| REST/GraphQL endpoint | OpenAPI/schema definition + ≥1 contract test |
| Event / message | Schema (JSON Schema or Avro) + consumer test |
| CLI command | `--help` spec + integration test |
| Exported function/class | TypeScript types + unit tests for boundary conditions |
| Database schema | Migration file + at least one query test |

An interface without a schema is undocumented; without a contract test it is unverified. Both are required to count as covered.

## Design Reviewability Test (20-Min Rule)

Before submitting an ADR or design doc for review, apply this test from `[[swe-at-google]]` ch9:

> "Can a senior engineer who did not attend the design session understand the decision and its trade-offs in ≤ 20 minutes?"

If no, the design is not ready. Ask three questions:

1. **Is the problem stated without jargon?** — A reader with no prior context should understand what problem is being solved.
2. **Are the alternatives documented?** — At minimum, one alternative and why it was rejected.
3. **Are the consequences actionable?** — Follow-up tasks, risks accepted, and trade-offs stated explicitly.

## Architecture Anti-Patterns Checklist

Check for these five patterns during design review:

| Anti-pattern | Signal | Fix |
|---|---|---|
| **Distributed monolith** | Services deployed independently but share a DB or call each other synchronously for every request | Decouple via events or API contracts; each service owns its data |
| **God service** | One service owns all business logic; others are thin adapters | Split by bounded context (DDD); re-assign responsibilities |
| **Chatty interface** | N calls per user action instead of 1 aggregate | Introduce aggregate endpoints or BFF pattern |
| **Leaky abstraction** | Callers must know internal details of a component to use it | Strengthen the contract; hide implementation behind a clean interface |
| **Premature generalization** | Generic framework built for requirements that don't exist yet | Apply YAGNI (`[[pragmatic-programmer]]`); design for current scope, extend when pressure is real |

## Workflow

### Step 1: Load Context

```bash
agf context <epic or requirement id>
agf search "<architecture keywords>"
```

Review requirements, constraints, and risks from ANALYZE phase.

### Step 2: Impact Analysis (for existing codebases)

If modifying existing modules, run Code Intelligence first:
```bash
agf insights
```

**Blast radius scope:** `agf insights` traverses the dependency graph starting from the changed component. Capture:
- Direct callers and importers (depth 1)
- Tests that exercise the changed component (affected test count)
- Shared data schemas or events referenced downstream

This gives a blast radius estimate: low (<5 modules), medium (5-20), high (>20). High blast radius → require additional ADR and a migration plan before proceeding.

### Step 3: Create ADR Decision Nodes

For each significant architectural choice (see ADR Trigger Criteria above):
```bash
agf node add --type decision
```

**ADR Format for description:**
```markdown
## Status: Accepted
## Context: [Why this decision is needed]
## Decision: [What was decided and how]
## Consequences: [Trade-offs, follow-up work, risks accepted]
```

**Common decisions:** Technology stack, data storage, API design, communication patterns, error handling, testing strategy, deployment model.

### Step 4: Link Decisions

```bash
agf edge add <from> <to> --type <rel>
```

Edge types: `decision → requirement`, `decision → epic`, `decision → risk`, `decision → decision`.

### Step 5: Interface Design

Define contracts between components. Document as constraint nodes:
```bash
agf node add --type constraint
```

Apply Contract Coverage Requirements above to each constraint node.

### Step 6: Save Architectural Decisions

```bash
agf memory write <name>
```

Record key architectural choices for future retrieval.

### Step 7: Validate ADRs

```bash
agf insights
```

Apply the Design Reviewability Test to each ADR. Verify Architecture Anti-Patterns Checklist.

### Step 8: Validate Contract Coverage

```bash
agf insights
```

Verify interface/contract completeness across components using Contract Coverage Requirements table.

### Step 9: Validate Design Gate

```bash
agf gate design
```

**Gate criteria:**
- Key architectural decisions documented as ADR nodes (ADR Trigger Criteria met)
- Decisions linked to requirements they address
- No orphan requirements without design coverage
- Interface contracts defined with schema + contract test
- Blast radius estimated for all high-impact changes

If validation fails, add missing ADRs or edges.

### Step 10: Transition

Once gate passes:
```bash
agf phase plan
```

Follow the next-action hint printed by the `agf` CLI for the recommended next command.

## Output Format

```
Phase: DESIGN → PLAN
ADRs: N decision nodes created
Contracts: M interface constraints defined (schema + test)
Impact: K existing modules analyzed | blast_radius=<low|medium|high>
Coverage: J/T requirements addressed by decisions
Gate: design_ready — score N/100, grade X
Status: Ready to proceed to PLAN phase
```

## Anti-Patterns

- Do NOT create implementation tasks during DESIGN — that happens in PLAN
- Do NOT write code — design is documentation and decision-making only
- Do NOT skip ADRs — undocumented decisions lead to inconsistency
- Do NOT over-design — focus on decisions that affect MVP scope (YAGNI)
- Do NOT ignore the next-action hint from the `agf` CLI — it guides the optimal next command
- Do NOT use deprecated forms — use `agf node add` to create nodes
- Do NOT skip Code Intelligence on existing codebases — impact analysis prevents surprises
- Do NOT mark an interface as "covered" without both a schema and a contract test

## Related Skills

- `[[swe-at-google]]` — Design Reviewability Test (ch9), code as liability
- `[[pragmatic-programmer]]` — YAGNI, Orthogonality, Design by Contract

## Codex Notes

- In Codex Plan Mode, use this skill for planning only and do not mutate files.
- During implementation, follow the project `AGENTS.md` rules and use `apply_patch` for manual edits.

## Economy

Token economy is part of the loop: run `agf savings` / `agf metrics --economy-report` after each task, then feed savings → `agf learning` to calibrate the next turn (spiral, not circle).

**Remember:** every implementation's output to the external agent must be JSON, so it can use `--select` to reduce output→input and close the agentic loop.
