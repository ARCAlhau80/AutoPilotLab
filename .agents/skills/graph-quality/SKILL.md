---
name: graph-quality
description: Refactoring audit (SOLID/DRY/McCabe) + token economy
triggers:
  - graph-quality
version: 2.0.0
author: auto-generated
date: 2026-06-21
category: REVIEW
phase: REVIEW
tokens: ~533
phases: [REVIEW, VALIDATE]
---

<!-- shared:principles,errors -->

# graph-quality

Code quality audit + tech-debt management. 7 Clean Code dimensions + SQALE for debt.

## When
- After IMPLEMENT, before REVIEW
- During refactoring to measure improvement
- `$graph-quality` or "quality audit", "code review", "refactor"

## Flow
```
lint → typecheck → complexity → SOLID → DRY → dead code → SQALE → plan → report → agf memory write
```

## Steps

### 1. Lint + TypeCheck Gate
`npm run lint && npx tsc --noEmit` — fail → fix first.

### 2. Complexity Scan (McCabe)
`agf quality` — cyclomatic complexity per file/function.

| Complexity | Level | Action | Rationale |
|-----------|-------|--------|-----------|
| ≤5 | Simple | None | Fits in working memory as one unit |
| 6-10 | Moderate | Monitor | Fowler: "single function, but worth watching" |
| 11-20 | High | Schedule refactor | Nesting depth ≥4 probable; Extract Function candidate |
| >20 | Critical | Refactor immediately | "Impossible to test all paths" (McCabe 1976) |

Also flag: functions >50 lines (Extract Method candidate), parameters >5 (Introduce Parameter Object), files >500 lines (split module). Why 50 lines? Fowler: whenever you feel the urge to comment a block, that block deserves an extracted, named function instead.

### 3. SOLID Audit — Smell Mapping

| Principle | Check | Smell Signal | Fowler Refactoring |
|-----------|-------|-------------|-------------------|
| **S** Single Responsibility | Classes >200 lines? Multiple reasons to change? | Divergent Change | Extract Class |
| **O** Open/Closed | New features require editing vs extending? | Repeated Switches | Replace Conditional with Polymorphism |
| **L** Liskov | Subclasses break parent contracts? | Refused Bequest | Replace Subclass with Delegate |
| **I** Interface Segregation | Interfaces with unused methods? | Data Class / Fat Interface | Extract Interface |
| **D** Dependency Inversion | High-level depends on low-level? | Feature Envy | Introduce Interface / Inject dependency |

### 4. Smell → Refactoring Catalog

Top 12 smells. Each maps to a SOLID violation and a named Fowler move:

| Smell | Example | Refactoring | SOLID Violation |
|-------|---------|-------------|----------------|
| Long Function | >50 lines, comment blocks | Extract Function | SRP |
| Large Class | >200 lines, unrelated fields | Extract Class | SRP |
| Divergent Change | Class edited for DB *and* pricing | Extract Class, Split Phase | SRP |
| Shotgun Surgery | 1 change → edits in 8 files | Move Function, Combine into Class | SRP |
| Feature Envy | Method uses another class's data more | Move Function | SRP, DIP |
| Repeated Switches | Same switch in 3 places | Replace Conditional with Polymorphism | OCP |
| Speculative Generality | Abstract class with 1 subclass | Collapse Hierarchy, Inline Class | OCP (over-applied) |
| Refused Bequest | Subclass ignores 80% of parent | Replace Subclass with Delegate | LSP |
| Data Class | Only getters/setters, no behavior | Move Function toward the data | ISP |
| Long Parameter List | >5 params, caller must track all | Introduce Parameter Object | ISP |
| Data Clumps | Same 3 fields appear everywhere | Extract Class | DIP |
| Middle Man | Class mostly delegates | Remove Middle Man, Inline Function | DIP |

> Cross-ref: `[[fowler-refactoring]]` ch03 for full smell descriptions, ch06-ch12 for mechanics.

### 5. DRY Analysis
`agf quality` — duplicated blocks (>6 similar lines). Target < 3% duplication.
Three DRY violation types to flag: inadvertent (derived value stored twice), impatient (copy-paste), interdeveloper (same utility in two modules).

### 6. Dead Code Detection
Find: unimported exports, uncalled functions, unreferenced files, unreachable branches. `agf insights` for cross-refs.
Pragmatic Programmer Broken Window rule: dead code is a broken window — it signals "nobody cares" and invites further decay. Remove immediately or board it up with a dated TODO.

### 7. SQALE Tech Debt
**Debt ratio formula**: `debt_ratio = Σ remediation_mins / (LOC × 0.5min)`

| Grade | Debt Ratio | Action |
|-------|-----------|--------|
| A | <5% | Healthy — maintain |
| B | 6-10% | Monitor — address in next sprint |
| C | 11-20% | Warn — allocate 20% capacity |
| D | 21-50% | High — dedicated cleanup sprint |
| F | >50% | Critical — block new features |

Convert findings to remediation minutes: Long Function XS=30m, Large Class M=4h, Architecture violation L=8h+.
Prioritize by hotspot: `git log --format=format: --name-only --since="90 days" -- src/ | sort | uniq -c | sort -rn | head -20`. High churn + high debt = top priority.

### 8. KISS/YAGNI
Detect: over-engineering (factories for 1 impl), premature abstractions, excess config for unplanned features, generalizations without ≥2 concrete uses.
YAGNI test: "Does this complexity serve a *current* requirement?" — Pragmatic Programmer Tip 47.

### 9. Refactoring Priority Matrix

Broken Window Theory (Pragmatic Programmer): one sign of neglect triggers further decay. Use this matrix to triage:

| Impact ↓ / Effort → | XS (< 1h) | S (1-4h) | M (4-16h) | L (>16h) |
|---------------------|-----------|----------|-----------|----------|
| **Critical** (security, data loss) | Do now | Do now | Sprint 0 | Sprint 0 |
| **High** (hot file, daily pain) | Do now | This sprint | Next sprint | Plan+break up |
| **Medium** (occasional friction) | Litter-pickup | Backlog | Backlog | Defer |
| **Low** (cosmetic, rare code) | Opportunistic | Skip | Skip | Skip |

Fowler's four refactoring types to schedule by type:
- **Preparatory** — before adding a feature ("make the change easy, then make the easy change")
- **Comprehension** — while reading ("rename to record understanding")
- **Litter-pickup** — campsite rule ("leave it slightly better")
- **Planned** — dedicated session for M/L items only

### 10. Refactoring Plan
Per item: priority, effort (XS-XL), risk. `agf node add` (type task, tag refactor).
Two Hats rule: never mix refactoring with feature work in the same commit (`[[fowler-refactoring]]` ch02).

### 11. Quality Report
Score per dimension (0-100): Lint 15%, Type Safety 15%, Complexity 15%, SOLID 15%, DRY 10%, Dead Code 10%, Conventions 10%, SQALE 10%. Grade A≥85, B≥70, C≥55, D<55.

## Exit
- [ ] Lint + typecheck pass
- [ ] Complexity hotspots identified (McCabe >10)
- [ ] Dead code mapped and flagged (Broken Window check)
- [ ] Smell → refactoring plan in catalog terms
- [ ] Refactoring plan as graph tasks (via `agf node add`)
- [ ] SQALE debt ratio calculated with A-F grade
- [ ] Report saved via `agf memory write`

Loop: quality clean → next: graph-review.

**Remember:** every implementation's output to the external agent must be JSON, so it can use `--select` to reduce output→input and close the agentic loop.

## Cross-References
- `[[fowler-refactoring]]` — Two Hats, smell catalog (ch03), refactoring mechanics (ch06-ch12)
- `[[pragmatic-programmer]]` — Broken Window Theory, DRY taxonomy, YAGNI (Tip 47)
