---
name: graph-implement
description: TDD Red → Green → Refactor, driven by the guardrailed loop
triggers:
  - graph-implement
version: 2.0.0
author: auto-generated
date: 2026-06-21
category: IMPLEMENT
phase: IMPLEMENT
tokens: ~663
phases: [PLAN, VALIDATE, BUGS]
---

<!-- shared:phases,gates,dod,pipeline,principles,errors -->
<!-- cross-ref: [[goos-tdd]] [[khorikov-unit-testing]] -->

# graph-implement

Core coding phase. TDD mandatory. Every line traced via `agf`.

## When
- After PLAN (tasks decomposed, sprints planned)
- `_lifecycle.phase === IMPLEMENT`
- User says "next task", "implement", "start coding"

## Flow
```
agf start → [TDD Outer Loop → Inner Loop] → agf done <id>
```

---

## Steps

### 1. Start Task
`agf start` = `agf next` + `agf context <id>` + `agf node status <id> in_progress`. Returns task + context + ragContext + tddHints. Blocked → see Blocker Decision Tree below.

### 2. Pre-Checks
`agf check <id>` (TDD adherence) · `agf insights` (stale refs / code sync).

### 3. TDD — Two-Loop Model

Every feature lives inside two nested loops [[goos-tdd ch01, ch04]]:

**Outer loop (acceptance)** — opens first, closes last:
- Write one failing acceptance test in domain language (no infrastructure names in the test body).
- This test defines "done" for the task. It stays red until the full behavior is delivered.
- Use when the task is a user-facing behavior, API contract, or integration path (see Walking Skeleton below).

**Inner loop (unit)** — runs many times inside the outer loop:
- **RED** `< 5 min`: Write one failing unit test from AC + tddHints. Name it as a behavior sentence.
- **GREEN** `< 15 min`: Minimal implementation to pass. No gold-plating.
- **REFACTOR** `< 10 min`: Clean up. Tests stay green. No regressions. Extract value types, remove duplication.
- Repeat until the acceptance test passes.

**Which loop to start with?**

| Situation | Start here |
|---|---|
| New feature / new integration path | Acceptance test (outer loop) first |
| Known algorithm / pure logic / utility | Unit test (inner loop) directly |
| Bug fix | Failing regression test (unit) first |
| Brownfield: cannot run end-to-end yet | Automate the build → add characterization tests over code you must change → then refactor |

Test pain = design signal. If writing the test is hard, stop and diagnose [[goos-tdd ch20]]:
- Can't inject a dependency → extract an interface
- Constructor takes 5+ args → bundle correlated args into a named type
- Must run the whole system → missing port/adapter seam
- Hard to construct test data → use Test Data Builder (see below)

### 4. Finish Task
Run `npm run test:blast` first. Then `agf done <id>` — 9 DoD checks → AC validation → `agf node status <id> done` → epic promotion check.

### 5. Delegated Mode (optional)
`agf brief <id>` → executor implements → `agf submit <id> --result <json>` (brief→submit loop closes in one step on valid return).

### 6. Spiral Feedback
After done: `agf savings` / `agf metrics --economy-report` → `agf learning` → calibrate next task.

Concrete metrics to track [[khorikov-unit-testing ch04]]:
- **False positive rate**: tests that went red on correct refactors → fragile tests, over-mocked
- **Cycle durations**: Red/Green/Refactor times per task → slow green = design problem
- **Test pyramid shape**: unit:integration:e2e ratio → should be wide at bottom
- **Blocker recurrence**: same blocker in > 1 task → systemic dependency risk

---

## Walking Skeleton [[goos-tdd ch10]]

Build a Walking Skeleton once per new system or major integration boundary — not per feature.

A skeleton is the thinnest end-to-end slice that compiles, deploys, and exercises one complete path with trivially obvious logic.

**When to build one:**
- Iteration Zero of a new service or subsystem
- First task that crosses a new external boundary (DB, message bus, third-party API)

**How:**
1. Write the acceptance test first in domain language only.
2. Name helpers as if they exist (`FakePaymentGateway`, `AppRunner`) — build them next.
3. Identify minimum components to carry one value end-to-end.
4. Automate: checkout → compile → unit test → integrate → deploy to staging-like env → run acceptance test.
5. Pass with trivially obvious logic; all effort goes to wiring.
6. Document anything NOT truly end-to-end (fake servers, stubbed services) as explicit project risk.
7. Only then: begin feature development under this harness.

If the skeleton takes longer than expected, those delays are risks found early — not a failure.

---

## Test Data Builder [[goos-tdd ch22]]

Use whenever a class has 3+ constructor args or tests repeatedly construct the same type with minor variations.

```ts
// Builder per type, all fields defaulted to valid values
class OrderBuilder {
  private data = { id: 'order-1', amount: 100, status: 'pending' }

  withAmount(amount: number) { return new OrderBuilder({ ...this.data, amount }) }
  withStatus(status: string) { return new OrderBuilder({ ...this.data, status }) }
  but()  { return new OrderBuilder({ ...this.data }) }   // copy constructor
  build(): Order { return new Order(this.data) }
}

const anOrder = () => new OrderBuilder()

// In tests:
const paid = anOrder().withStatus('paid').build()
const refunded = anOrder().withStatus('paid').but().withStatus('refunded').build()
```

**Rules:**
- Static factory with a readable name: `anOrder()`, `aUser()`, `aPayment()`
- `but()` returns a copy — use to produce sibling objects from a shared prototype
- Pass builders through helpers, not built objects — outer code can add its own defaults
- When constructors change: update one builder, not every test

---

## DoD Grade A Criteria [[khorikov-unit-testing ch04, ch06, ch07]]

The 9 DoD checks are the gate. "Grade A" means all of these hold:

**Tests**
- [ ] All tests pass (`npm run test:blast` green)
- [ ] New behavior covered by at least one acceptance test and focused unit tests
- [ ] No test asserts on stubs (only on mocks / return values / state)
- [ ] Test names read as behavior sentences: `"returns empty list when user has no orders"`
- [ ] Preferred style: output-based > state-based > communication-based [[khorikov ch06]]

**Code**
- [ ] Domain logic lives in pure functions or domain objects (Functional Core) — no I/O mixed in
- [ ] Infrastructure calls (DB, HTTP, queues) in adapters only — domain never imports infra packages
- [ ] No class with both business logic and I/O (use Humble Object if found) [[khorikov ch07]]
- [ ] Functions < 50 lines, files < 800 lines, nesting ≤ 4 levels

**Integration**
- [ ] `agf node status <id>` = `done`
- [ ] `testFiles` populated on node
- [ ] Epic promotion checked if all children done

---

## Blocker Decision Tree

```
Blocker found on agf start
│
├─ Can I unblock it now? (missing data, wrong status, dependency not done)
│   ├─ YES → fix it → restart step 1
│   └─ NO
│       ├─ Is there another ready task in the sprint?
│       │   ├─ YES → agf next (pick the other task)
│       │   └─ NO
│       │       ├─ Is the blocker systemic (infra, external team)?
│       │       │   ├─ YES → escalate + park task → agf node status <id> blocked
│       │       │   │         → log in agf learning → move to next sprint
│       │       │   └─ NO → decompose blocker into a new child task
│       │       │             → agf node status <blocker-id> in_progress
│       │       │             → implement blocker task first
│       └─ (after resolution) → return to original task
```

---

## Exit
- [ ] 9 DoD checks pass (Grade A target — see checklist above)
- [ ] `npm run test:blast` passed
- [ ] `testFiles` populated on node
- [ ] Epic promotion checked (if all children done)

Close: `agf submit <id>` (delegated) or `agf check <id>` → `agf done <id>` → next: graph-validate.

**Remember:** every implementation's output to the external agent must be JSON, so it can use `--select` to reduce output→input and close the agentic loop.
