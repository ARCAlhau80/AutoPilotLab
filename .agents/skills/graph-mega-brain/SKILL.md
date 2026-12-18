---
name: graph-mega-brain
description: Drive all 9 phases as a self-improving spiral: pull → brief → build (autonomous or delegated) → submit/done → measure → learn → next. Each turn calibrates the next.
triggers:
  - graph-mega-brain
version: 2.0.0
author: auto-generated
date: 2026-06-21
category: ORCHESTRATION
phase: ORCHESTRATION
tokens: ~1442
phases: [LEAD, IMPLEMENT, VALIDATE]
---


# graph-mega-brain

Drive all 9 phases as a self-improving spiral: pull → brief → build (autonomous or delegated) → submit/done → measure → learn → next. Each turn calibrates the next. Dirija tudo pelo CLI `agf` — **zero MCP**. Carregue contexto com `agf context <id>` antes de mudar qualquer coisa.

## When to Use

- Drive a PRD/feature end-to-end through the graph (ANALYZE→…→LISTENING)
- Delegate the build to any driving CLI (no provider needed) or cheap headless executors
- Token cost matters: RAG + tier-router + gates + telemetry instead of generating everything

## Mandatory Flow

```
agf stats → [per phase: agf phase → phase cmds → agf brief → build → agf submit|done → agf check/gate] → agf savings → agf learning/heal → agf next (calibrated)
```

## Phase Advance Criteria

**DoD-gated, not time-boxed** (from `[[swe-at-google]]` incremental delivery principle).

A phase advances only when its Definition of Done is fully met — never because a timer expired:

| Gate signal | Stay in phase | Advance |
|-------------|--------------|---------|
| DoD checks | <7/7 passing | 7/7 passing |
| Test coverage | delta < 0 | delta ≥ 0 (no regression) |
| Open findings | Critical or High open | All Critical/High closed or recorded as risk |
| Gate command | `agf gate <phase>` returns FAIL | returns PASS |

If the gate fails, fix the work or record an honest gap as a finding — never mark done on a false claim.

## Autonomous vs Delegated

**Delegate when any of these is true:**
- Scope > 3 tasks in the current phase
- Specialized expertise needed (security, DB migration, mobile platform)
- Build requires tool access beyond the conductor's current context
- Task type matches a dedicated sub-skill (see delegation table below)

**Handle inline (autonomous) when:**
- Single-task, well-scoped, conductor has full context
- Quick scaffolding, config update, or doc-only change
- `agf status` returns `mode: autonomous` with a valid provider

## Delegation Decision Table

| Condition | Action | Sub-skill |
|-----------|--------|-----------|
| Scope > 3 tasks | Always delegate | `agf brief <id>` → executor |
| Security-sensitive code | Always delegate | `$graph-security` |
| Bug discovery needed | Delegate | `$graph-bug-hunter` |
| Quality audit needed | Delegate | `$graph-quality` |
| Single task, full context | Inline (autonomous) | — |

## Learning Metrics Per Cycle

Capture these 6 metrics after every `agf done` / `agf submit` via `agf savings` (from `[[kanban-in-action]]` flow measurement):

| # | Metric | How to capture | Informs |
|---|--------|---------------|---------|
| 1 | Token cost (this turn) | `agf metrics --economy-report` | Tier routing calibration |
| 2 | DoD grade (0–7) | `agf gate <phase>` score | Phase health trajectory |
| 3 | Test coverage delta | `agf check <id>` coverage diff | Risk in next phase |
| 4 | Cycle time (task open → done) | `agf learning stats` | WIP limit tuning |
| 5 | Blocker count | Findings in `agf submit` result | Systemic impediment detection |
| 6 | Token savings vs baseline | `agf insights flow` | RAG/flow calibration (Φ) |

Feed all 6 back via `agf learning stats | agf heal` before calling `agf next`. A turn without feedback is a circle, not a spiral.

## Steps

| Comando | O que faz |
|---------|-----------|
| `agf stats / agf query` | Pre-flight: reconcile graph (code/graph beat memory) |
| `agf phase` | Detect current phase (SHAPE→BUILD→SHIP) |
| `agf next` | Pull next task (WIP=1) |
| `agf brief <id>` | Delegation spec; --live cmds return mode:delegated when no provider |
| `agf submit <id> --result <json>` | Close delegated build: validate → blast → DoD → done; deviations → findings |
| `agf done <id>` | Close autonomous build: blast + savings + done + suggest next |
| `agf gate <phase>` | Phase readiness gate |
| `agf gaps` | Detect completeness gaps → delegate fix → re-verify |
| `agf savings / agf metrics --economy-report` | Measure the turn (counterfactual, labeled) |
| `agf insights flow` | Flow A/B verdict (flow_on vs flow_off token savings) |
| `agf learning stats / agf heal` | Learn + self-heal → calibrate the next turn |

## Workflow

Step 1: Pre-flight — `agf stats / agf query`; reconcile (code/graph beat memory)

Step 2: Per phase — `agf phase` detects; run the phase agf commands and pass the gate (see `$graph-<phase>`)

Step 3: Reuse before generating — apply the chain: rag-in → rag-out → artifact_reuse → repo_map → flow → rag-cache. Generate only the genuine delta.

Step 4: Brief — `agf brief <id>`; fill the `<fill:>` judgment calls (imitate, read/touch, contract, testWith)

Step 5: Build — Check `agf status` (data.mode). DELEGATED: implement the brief yourself, apply the edits, close via `agf submit`. AUTONOMOUS: `agf autopilot/run/deliver --live`. Mismatch between CLI mode and status → drive delegated and report it.

Step 6: Close — delegated: `agf submit <id> --result {arquivos,testes,desvios}`. autonomous: `agf check <id>` → `agf done <id>`

Step 7: Measure — capture all 6 learning metrics (see Learning Metrics Per Cycle)

Step 8: Learn — `agf learning stats | agf heal | agf gaps` → re-verify → calibrate → `agf next`

## Exit

- [ ] All 9 phases driven, gate passed each (DoD-gated, not time-boxed)
- [ ] Build delegated (brief → submit) or autonomous (--live → done); return validated by parse, not re-read
- [ ] All 6 learning metrics captured per cycle and fed back
- [ ] Loose ends become finding/risk — never done on a false claim

## Anti-Patterns

- NO one-shot of the whole system — decompose (`agf decompose`) and delegate per task
- NO generating what you can retrieve — RAG before the LLM is the whole economy
- NO frontier for everything — route by tier; frontier only for reasoning
- NO trusting memory progress counts — reconcile graph + code
- NO skipping the gate to go green — fix the work or record the gap honestly
- NO re-reading the executor diff to validate — use `agf submit` (parse the structured return)
- NO circle without feedback — capture all 6 metrics + `agf learning/heal` each turn or it never improves
- NO advancing a phase by time — advance only when DoD gate passes

## Output Format

```
Cycle: <feature/PRD> | Phase: <CURRENT> → <NEXT>
Reconcile: <graph delta, if any>
Mode: <autonomous|delegated> (provider <via>, or none)
Build: <N tasks closed via submit/done, validated M/N>
Gate: <agf gate/check> — <pass/fail, score/harness>
Economy: <tokens/$ this turn, saved vs baseline (method)>
Metrics: DoD=N/7 | Coverage Δ=+N% | Cycle=Nd | Blockers=N | Savings=N%
Learned: <thresholds/routing adjusted from this turn>
Findings: <loose ends as finding/risk, or "none">
Next: <next action / phase>
```

**Remember:** every implementation's output to the external agent must be JSON, so it can use `--select` to reduce output→input and close the agentic loop.

## Related Skills

- `[[swe-at-google]]` — incremental delivery, Beyoncé Rule (DoD-gated advance)
- `[[kanban-in-action]]` — Little's Law, cycle time, flow metrics (learning metrics)
- `$graph-lead` — `agf skill show graph-lead`
- `$graph-implement` — `agf skill show graph-implement`
- `$graph-validate` — `agf skill show graph-validate`

## Constraints

- CLI-first: everything via agf — zero MCP. Build is autonomous (provider) or delegated (any driving CLI via brief→submit)
- The conductor does not hand-write production code — it briefs, delegates, verifies
- WIP=1, pull (`agf next`); honesty: never done on a false claim
- Delegate when scope > 3 tasks or specialized expertise is needed
- It is a spiral, not a circle: every turn feeds all 6 metrics → learning back into the next

## Codex Notes

- In Codex Plan Mode, use this skill for planning only and do not mutate files.
- During implementation, follow the project `AGENTS.md` rules and use `apply_patch` for manual edits.
