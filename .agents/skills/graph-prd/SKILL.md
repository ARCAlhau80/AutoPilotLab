---
name: graph-prd
description: Turn a vague idea into a structured PRD (5W2H, JTBD, Pareto, MoSCoW, INVEST, GWT, Risk Matrix) and import into the graph
triggers:
  - graph-prd
version: 2.0.0
author: auto-generated
date: 2026-06-21
category: ANALYZE
phase: ANALYZE
tokens: ~759
phases: [ANALYZE]
---

# graph-prd

Phase 0 — Transform a vague idea into a structured, import-ready PRD using 7 product methodologies: 5W2H, Jobs-to-be-Done, Pareto 80/20, MoSCoW, INVEST, Given-When-Then, and Risk Matrix.

## When to Use

- Starting from scratch with only a vague idea or feature concept
- Before the ANALYZE phase when no PRD document exists yet
- When you want a structured requirements elicitation process that covers all angles
- When you want a PRD that scores high on the PRD-quality gate (`agf gate analyze`)

## Mandatory Flow

```
5W2H → JTBD → Brainstorm+Pareto → MoSCoW → INVEST decomposition → Given-When-Then → Risk Matrix → Out-of-Scope → Generate PRD.md → `agf import-prd <file> --dry-run` → $graph-analyze
```

Note: This skill is PRE-lifecycle. It does NOT change the phase (`agf phase`). The transition to ANALYZE happens via `$graph-analyze`.

## Workflow

### Step 1: Vision & Context (5W2H)

Ask the user the 7 structured questions — present them as a single block for the user to answer:

- **What** — What is the product/feature? What problem does it solve?
- **Why** — Why is this needed now? What's the business justification?
- **Who** — Who are the target users? Who are the stakeholders?
- **Where** — Where will this run? (platform, environment, infrastructure)
- **When** — What's the timeline? MVP deadline? Phased delivery?
- **How** — How will it work at a high level? Key technical approach?
- **How Much** — What are the resource constraints? Team size, budget, token limits?

After answers, synthesize a **Vision Statement** (2-3 sentences) and confirm with the user.

### Step 2: Jobs-to-be-Done (JTBD)

Extract user jobs from 5W2H answers. Format each as: **"When [situation], I want to [motivation], so I can [expected outcome]."** Present 2-5 JTBD statements for user review. Identify what the current workaround is and what success looks like.

### Step 3: Hypothesis Format

Each JTBD must produce at least one falsifiable hypothesis (from [[pragmatic-programmer]] and [[swe-at-google]] — requirements that cannot be falsified are untestable):

```
IF  [user action or system behavior]
THEN [observable outcome]
BECAUSE [assumption being validated]
```

Example:
```
IF  a user uploads a file > 10MB
THEN the system rejects it with a clear error within 200ms
BECAUSE the storage quota assumption is 10MB max per upload
```

Every hypothesis must be falsifiable — "users will like it" is not a hypothesis; "DAU increases by 10% in 30 days" is.

### Step 4: Feature Brainstorm & Pareto Analysis (80/20)

Ask the user to brainstorm ALL features (no filter, quantity over quality).

Then apply Pareto 80/20:
1. Rate each feature: **Value** (1-10) and **Effort** (1-10)
2. Calculate **Value/Effort ratio**
3. Present a sorted table
4. Highlight the **top 20%** by ratio — these are the Pareto winners

```
| Feature | Value | Effort | Ratio | Pareto? |
|---------|-------|--------|-------|---------|
| ...     | 9     | 3      | 3.0   | TOP 20% |
```

Ask user to confirm the shortlist.

### Step 5: MoSCoW Prioritization

Categorize ALL features from Step 4. Decision criteria (from [[swe-at-google]] — scope creep is the primary enemy of sustainable delivery):

| Priority | Label | Decision rule |
|----------|-------|---------------|
| 1–2 | **Must** | Cannot launch without — blocking launch or legal/compliance |
| 3 | **Should** | High value, not launch-blocking — deferred to sprint 2 if needed |
| 4 | **Could** | Nice-to-have — first cut when constrained |
| — | **Won't** | Explicitly out of scope this version |

Present the categorization and ask user to adjust. Only Must + Should proceed to decomposition.

### Step 6: Epic & Story Decomposition (INVEST)

Group Must + Should features into **Epics** (become `##` headings in PRD). For each epic, decompose into **Tasks** (become `###` headings).

Validate each task against INVEST criteria:
- **I**ndependent — Can be developed without other tasks?
- **N**egotiable — Not over-specified? Room for implementation decisions?
- **V**aluable — Delivers user-facing value?
- **E**stimable — Can we size it? Assign `**Tamanho:** XS|S|M|L|XL`
- **S**mall — Completable in 1 sprint? If L/XL, decompose further
- **T**estable — Can we write acceptance criteria?

Add metadata to each task:
```
**Tamanho:** S
**Prioridade:** 2
**Tags:** auth, security
**Depende de:** Task 1.1
```

### Step 7: Acceptance Criteria (Given-When-Then)

For each task from Step 6, write testable AC using BDD format (mandatory — from [[swe-at-google]] Beyoncé Rule: if a behavior matters, put a test on it):

```
**Criterios de aceite:**
- GIVEN user is on login page WHEN enters valid credentials THEN receives JWT token
- GIVEN invalid password WHEN login attempted THEN shows error message
```

Target: 2-3 AC per task. Every AC must be testable (concrete values, observable outcomes). Vague AC like "system works correctly" are rejected. Checklist format (`- [ ] ...`) is acceptable for simple tasks.

### Step 8: Risk Register (P×I Matrix)

Apply the Risk Matrix (Probability × Impact = Severity):

```
| Risk | Probability | Impact | Score | Severity | Mitigation |
|------|-------------|--------|-------|----------|------------|
| ...  | High (3)    | High(3)| 9     | Critical | ...        |
```

Scoring scale — Probability: Low=1, Med=2, High=3. Impact: Low=1, Med=2, High=3.

| Score | Severity | Required action |
|-------|----------|-----------------|
| 7–9   | Critical | Mitigation required before sprint 1 |
| 4–6   | High | Mitigation planned in sprint 1 |
| 1–3   | Low | Monitor only |

Identify at least 2 risks. For each Critical/High risk, define a concrete mitigation strategy.

### Step 9: Out-of-Scope Statement

Explicitly list what this PRD does NOT cover (from [[swe-at-google]] — explicit non-requirements prevent scope creep and align stakeholders):

```
## Fora do Escopo
- Mobile native apps (web-only MVP)
- Multi-tenant support (single org only)
- Real-time collaboration (async only)
- <add items confirmed as Won't with the user>
```

At least 3 explicit out-of-scope items are required. If the user cannot name 3, prompt: "What would a stakeholder typically ask for that we are deliberately not building?"

### Step 10: PRD Generation

Assemble the structured markdown using the parser-compatible format. Required sections and parser contract:

- `# PRD: <Title>` — document root
- `## Visao Geral` — vision + JTBD
- `## Hipoteses` — falsifiable hypotheses from Step 3
- `## Fase N — <Name>` → `### Epic: <Name>` → `#### Task N.M: <Title>` — hierarchy
- Task metadata: `**Tamanho:** S`, `**Prioridade:** 2`, `**Tags:** ...`, `**Depende de:** Task X.Y`
- `**Criterios de aceite:**` label required for AC detection (parser looks for this exact label)
- `## Riscos` → `### Risk: <Name>` with `Probabilidade:`, `Impacto:`, `Mitigacao:`
- `## Restricoes` → `### Constraint: <Name>`
- `## Fora do Escopo` → bullet list of ≥3 explicit non-requirements

Parser rules: `##` = epic, `###`/`####` = task. Do NOT use `##` for tasks.

Save to `docs/_internal/prd/<kebab-case-name>.md`.

### Step 11: Quality Validation (Dry Run)

```bash
agf import-prd docs/_internal/prd/<name>.md --dry-run
```

Review: epics detected, tasks have AC, risks and constraints found, dependencies inferred. Iterate if issues found.

### Step 12: Transition

```
PRD ready at docs/_internal/prd/<name>.md
Next step: Run $graph-analyze to import this PRD and begin the 9-phase lifecycle.
```

## Output Format

```
Phase: PRD (Phase 0 — Pre-lifecycle)
Methodologies: 5W2H, JTBD, Hypotheses, Pareto 80/20, MoSCoW, INVEST, GWT, Risk P×I, Out-of-Scope
File: docs/_internal/prd/<name>.md
Epics: N defined
Tasks: M with acceptance criteria
Hypotheses: H falsifiable statements
Risks: K identified (J Critical/High with mitigation)
Out-of-scope: ≥3 explicit items
Dry-run: `agf import-prd --dry-run` — X nodes extracted
Quality: PRD-quality gate (`agf gate analyze`) target ≥ 70/100
Next: $graph-analyze
```

**Remember:** every implementation's output to the external agent must be JSON, so it can use `--select` to reduce output→input and close the agentic loop.

## Anti-Patterns

- Do NOT skip methodology steps — each feeds the next
- Do NOT write vague hypotheses — every hypothesis must be falsifiable
- Do NOT write code or make architecture decisions — that belongs to DESIGN
- Do NOT run `agf import-prd` without `--dry-run` first
- Do NOT change the phase (`agf phase`) — pre-lifecycle, transition via `$graph-analyze`
- Do NOT generate the PRD without user confirmation at each step
- Do NOT use `##` headings for tasks — the parser maps `##` to epics
- Do NOT skip the Out-of-Scope section — scope creep is the enemy of sustainable delivery
- Do NOT skip risk/constraint sections — they account for 30% of the prd_quality score
- Do NOT produce vague AC — use concrete Given-When-Then with measurable outcomes

## Codex Notes

- In Codex Plan Mode, use this skill for planning only and do not mutate files.
- During implementation, follow the project `AGENTS.md` rules and use `apply_patch` for manual edits.

## Cross-References

- [[swe-at-google]] — Beyoncé Rule (testable AC), scope creep, sustainability
- [[pragmatic-programmer]] — falsifiable hypotheses, Design by Contract, DRY
