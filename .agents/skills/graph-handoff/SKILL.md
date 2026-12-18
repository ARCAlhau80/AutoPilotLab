---
name: graph-handoff
description: PR, memory capture and graph snapshot
triggers:
  - graph-handoff
version: 2.0.0
author: auto-generated
date: 2026-06-21
category: HANDOFF
phase: HANDOFF
tokens: ~670
phases: [REVIEW, DEPLOY]
---


# graph-handoff

Execute the HANDOFF phase of the lifecycle, driven entirely by the `agf` CLI (ZERO MCP). Creates PRs, captures technical decisions as memories, shares knowledge, and finalizes documentation for delivery.

## When to Use

- After REVIEW phase has approved the changes
- Creating a PR for the sprint's work
- Capturing decisions and knowledge for future cycles
- The current phase reported by `agf phase` is `HANDOFF`

## Memory Capture Criteria

Not every note deserves a memory. Capture entries that fall into one of three categories:

| Category | Trigger | Examples |
|----------|---------|---------|
| **Decisions** | Architectural or design choice with trade-offs | "Used polling instead of WebSocket because the infra doesn't support long-lived connections" |
| **Non-obvious constraints** | Undocumented limitation that will bite the next cycle | "Auth token TTL is 15 min — never cache it longer than 10 min in the client" |
| **Lessons learned** | Anything you had to discover empirically that should be documented | "Vitest mock.resetModules() must be called before each test or module state bleeds" |

Memories that do not fit any category are noise — skip them. Run `agf memory write <name>` only for qualifying entries.

## PR Quality Checklist (5 Items)

From `[[swe-at-google]]` ch9: a PR must be understandable to someone who was not in the room.

Before `gh pr create`, verify:

- [ ] **Description** — what changed and why, in plain language (not a list of file names)
- [ ] **Context** — link to the task/epic node IDs and the problem being solved
- [ ] **Testing notes** — what was tested, how, and what the results were (include key test output or coverage delta)
- [ ] **Rollback plan** — how to revert if the deploy goes wrong (migration rollback, feature flag off, previous image tag)
- [ ] **Affected systems** — list every service, API contract, or config file touched by this change

PRs that fail any item should be revised before creating — reviewers cannot add context they don't have.

## Required Docs for Handoff

All items must be Y before `agf gate handoff` runs:

| Doc | Required? | How to satisfy |
|-----|-----------|----------------|
| `CLAUDE.md` updated | Y | Add any new conventions, toolchain changes, or env vars introduced this sprint |
| API docs updated | Y if public API changed | Update OpenAPI spec or inline JSDoc; N/A otherwise |
| ADR created | Y if an architectural decision was made | `agf memory write` alone is insufficient — ADR captures rationale persistently |
| Changelog entry | Y | One line per user-visible change; format: `[type] short description` |
| `AGENTS.md` updated | Y if new agent or workflow constraint added | N/A otherwise |

## Mandatory Flow

```
agf memory write <name> → agf snapshot create → agf export → agf export (knowledge) → [create PR] → agf gate handoff → agf phase DEPLOY
```

## Workflow

### Step 1: Capture Technical Decisions

```bash
agf memory write <name>
```

Only capture entries meeting the Memory Capture Criteria above. Memories land under `workflow-graph/memories/`.

### Step 2: Create Snapshot

```bash
agf snapshot create
```

Audit trail for the graph state at handoff.

### Step 3: Export Deliverables

```bash
agf export
agf export --format mermaid
```

Generate PR body content and visual graph overview.

### Step 4: Share Knowledge with Team

```bash
agf export
```

Creates a knowledge package (memory + docs, deduplicated by content hash).

### Step 5: Prepare Commit

```bash
git status
git diff --staged
git log --oneline -5
```

Commit follows project conventions. No force-push; no `--no-verify`.

### Step 6: Create Pull Request

Apply the PR Quality Checklist (5 items) before running:

```bash
gh pr create --title "<PR title>" --body "$(cat <<'EOF'
## Summary
<what changed and why>

## Tasks completed
<node IDs and titles>

## Testing notes
<what was tested, key results, coverage delta>

## Rollback plan
<how to revert>

## Affected systems
<services, APIs, config files>

## Graph
<mermaid output from agf export --format mermaid>
EOF
)"
```

### Step 7: Update Required Docs

Work through the Required Docs for Handoff table. CLAUDE.md, ADR, changelog, AGENTS.md — all applicable items must be Y.

### Step 8: Validate Gate

```bash
agf gate handoff
```

Gate criteria: all sprint tasks done, snapshot created, knowledge exported, memories captured, PR created, required docs updated.

### Step 9: Transition

```bash
agf phase DEPLOY
```

## Final Handoff Gate (5-Item Checklist)

All five must be green before HANDOFF is complete:

- [ ] `agf gate handoff` exits with score ≥ 80/100
- [ ] PR created and passes the 5-item PR Quality Checklist
- [ ] All memory entries match one of the three capture categories (no noise)
- [ ] Required Docs table has no outstanding Y items
- [ ] `agf phase DEPLOY` accepted (phase transition confirmed)

If any item is red, resolve it and re-run `agf gate handoff` before declaring HANDOFF done. See `[[kanban-in-action]]`: work is not done until it has moved through every stage — blocked items are still WIP.

## Output Format

```
Phase: HANDOFF → DEPLOY
PR: #N (url)
Snapshot: created
Memories: N decisions captured (category breakdown)
Knowledge: M docs exported
Docs: CLAUDE.md ✓ | API docs ✓/N/A | ADR ✓/N/A | Changelog ✓ | AGENTS.md ✓/N/A
Gate: handoff_ready — score N/100, grade X
Status: Ready to proceed to DEPLOY phase
```

## Anti-Patterns

- Do NOT capture every note as a memory — only decisions, constraints, and lessons
- Do NOT skip `agf memory write` for qualifying entries — rediscovery is expensive
- Do NOT create PRs without the 5-item checklist satisfied
- Do NOT skip snapshots — they are the audit trail
- Do NOT forget CLAUDE.md and changelog — they are always required
- Do NOT skip `agf export` — enables cross-project learning
- Do NOT ignore `nextAction` from `agf phase`

## Cross-References

- `[[swe-at-google]]` ch9 (Code Review) — PR quality, description standards, LGTM model
- `[[kanban-in-action]]` — done means through every stage, WIP and flow discipline

## Codex Notes

- In Codex Plan Mode, use this skill for planning only and do not mutate files.
- During implementation, follow the project `AGENTS.md` rules and use `apply_patch` for manual edits.

## Economy

Token economy is part of the loop: run `agf savings` / `agf metrics --economy-report` after each task, then feed savings → `agf learning` to calibrate the next turn (spiral, not circle).

**Remember:** every implementation's output to the external agent must be JSON, so it can use `--select` to reduce output→input and close the agentic loop.
