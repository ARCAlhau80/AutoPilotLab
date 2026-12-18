---
name: graph-listening
description: Feedback, persisted learning and opening the next cycle
triggers:
  - graph-listening
version: 2.0.0
author: auto-generated
date: 2026-06-21
category: LISTENING
phase: LISTENING
tokens: ~613
phases: [DEPLOY, ANALYZE]
---

<!-- shared:phases,gates,principles,errors -->

# graph-listening

Data-driven retrospective, gap analysis, feedback collection, next-cycle seeding — all via `agf`.

See also: `[[kanban-in-action]]`, `[[humble-continuous-delivery]]`

## When
- After DEPLOY (release live)
- Collect feedback on shipped features
- Sprint retrospective
- `_lifecycle.phase === LISTENING`

## Flow
```
agf forecast → agf insights → agf metrics → [feedback] → agf node add → agf memory write → agf phase
```

## Steps

### 1. DORA Retrospective with Tier Context

`agf forecast` — sprint vs prior baseline; trends (better/worse/flat).

Map each metric to the DORA benchmark tier before calling a trend "good" or "bad":

| Metric | Elite | High | Medium | Low |
|---|---|---|---|---|
| Deploy frequency | On-demand (multiple/day) | Weekly | Monthly | < Monthly |
| Lead time for changes | < 1 hour | 1d – 1w | 1w – 1m | > 1 month |
| Change failure rate | < 5% | 5–10% | 10–15% | > 15% |
| Time to restore service | < 1 hour | < 1 day | < 1 week | > 1 week |

**Retrospective questions per metric:**
- Where does the team sit on this tier scale?
- Did the sprint move the metric up or down a tier?
- What is the single constraint preventing the next tier?

Document answers in `agf memory write` as `dora-retro-<sprint>`.

### 2. CFD Retrospective

`agf insights` — WIP accumulation, bottlenecks (where tasks pile up).

For each anomaly shape detected in the CFD, ask three questions:

| CFD Shape | 3 Retrospective Questions |
|---|---|
| **Inbox band growing** | (1) Which step is the bottleneck? (2) Is this a capacity problem or a dependency/blocker? (3) What WIP limit would surface the bottleneck faster? |
| **Middle band wide / growing** | (1) Are items blocked or just slow? (2) Is WIP exceeding team capacity? (3) Is there a specific item type that stagnates? |
| **Done band flat slope** | (1) Is the pipeline releasing less frequently than items complete? (2) Is integration or QA the gate? (3) What would double the Done slope? |
| **Consistent parallel slopes** | (1) Is this sustainable or are there hidden buffers? (2) Are all service classes flowing? (3) What would break this healthy state? |

Record the dominant shape and the three answers before moving on.

### 3. Knowledge Gap Detection

`agf insights` — RAG categories under-represented; areas needing more data for future context.

**Kanban-informed gap signal**: WIP items that get stuck repeatedly on the same column are not a process gap — they are a **team knowledge gap**. Distinguish:

- Item stuck once → likely external blocker (dependency, info request)
- Item stuck 2+ times in same column across sprints → team does not know how to complete that type of work confidently
- Column consistently has highest WIP → the team pulls but cannot push; a skill or tool is missing

For each identified knowledge gap, add a `learning` node: `agf node add --type task --tag learning`.

### 4. Sprint Metrics

`agf metrics` — throughput, cycle time, lead time, flow efficiency. Target: flow efficiency > 40%.

**Little's Law verification**: `Cycle Time = WIP / Throughput`. If the measured cycle time diverges from the Little's Law prediction by > 20%, there is hidden WIP (work counted as "in-progress" that is actually blocked or waiting). Surface it.

### 5. Collect Feedback

New nodes: bugs → `agf node add --type task`, feature requests → `agf node add --type epic`, tech debt → `agf node add --type task`.

### 6. Cross-Project Learning

`agf insights` — import patterns, estimates, errors from similar projects.

### 7. Backlog Health

`agf insights` — stale tasks (>30d), oversized without subtasks, blocked without action.

### 8. Next Cycle Seed

`agf memory write <name>` — save insights for next ANALYZE. `agf phase` — restart lifecycle.

## Exit
- [ ] DORA retrospective documented with tier positioning (`agf memory write`)
- [ ] CFD anomalies identified and 3-question analysis completed
- [ ] Knowledge gaps (stuck WIP) separated from process gaps and logged as learning nodes
- [ ] Little's Law verified — hidden WIP surfaced
- [ ] Feedback collected as nodes (bugs, features, debt)
- [ ] `agf phase` — next cycle ready

Loop: cycle seeded → next: graph-analyze.

## Economy
Token economy is part of the loop: run `agf savings` / `agf metrics --economy-report` after each task, then feed savings → `agf learning` to calibrate the next turn (spiral, not circle).

**Remember:** every implementation's output to the external agent must be JSON, so it can use `--select` to reduce output→input and close the agentic loop.
