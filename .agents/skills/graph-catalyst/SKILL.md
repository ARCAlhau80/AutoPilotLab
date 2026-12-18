---
name: graph-catalyst
description: Motor de orquestração matemática MAPE-K — lê estado completo do projeto, aplica matriz de decisão (Little's Law + TOC + RAG calibration + Cynefin) e delega para a skill certa do ciclo ($graph-brainstorm → $graph-prd → $graph-analyze → … → $graph-listening). Meta-skill de entrada de sessão com acoplamento theta-gamma.
triggers:
  - graph-catalyst
version: 1.1.0
author: Diego Nogueira
date: 2026-06-20
category: lifecycle
phase: ORCHESTRATION
phases: []
toolchain:
  - agf stats
  - agf insights
  - agf gaps
  - agf savings
  - agf metrics
  - agf calibrate
  - agf heal
  - agf query
  - agf kanban
  - agf memory write
  - agf learning
---


# graph-catalyst

Meta-skill de orquestração baseada em MAPE-K (Monitor → Analyze → Plan → Execute). Lê o estado completo do projeto com scan theta (lento, abrangente), aplica a matriz de decisão matemática e delega o ciclo gamma (rápido, local) para a skill certa. **Zero código escrito aqui** — o catalyst decide, delega e mede.

**Acoplamento theta-gamma (metáfora biofísica):**
- **Theta** (~4-8Hz, longo alcance): MAPE-K scan — visão global, detecção de padrão, decisão estratégica
- **Gamma** (~30-80Hz, local): execução de skill — implementação, TDD, gate, done

## When to Use

- Início de qualquer sessão nova (entrada principal antes de qualquer trabalho)
- Backlog estagnado: não sabe por onde continuar
- Economia degradada: `agf savings` mostra taxa < 30%
- Pós-LISTENING: ciclo completo e pronto para o próximo
- `$graph-mega-brain` delegou para calibração e orquestração de entrada

**Não usar quando:**
- Já está no meio de uma task (`in_progress` ativo) — vá direto para a skill da fase atual
- Tem um objetivo específico e claro — use a skill de fase diretamente

## MAPE-K Loop

One full cycle per session — M → A → P → E → K:

| Phase | Action | Output |
|-------|--------|--------|
| **Monitor** | `agf stats` + `agf gaps` + `agf kanban` | wip, gaps, savings_rate, blocked |
| **Analyze** | Bottleneck, WIP violations, economy, graph health | Which condition fires |
| **Plan** | Decision matrix — first matching condition wins | `CATALYST DECISION` block |
| **Execute** | Delegate to selected skill; never implement directly | Skill runs its own flow |
| **Knowledge** | Capture 3 metrics → `agf learning` + session memory | Spiral tightens each cycle |

K grows each cycle: routing accuracy improves, RAG thresholds tighten, graph noise decreases (`[[kanban-in-action]]` — CFD slope should rise session over session).

## Mandatory Flow

```
[THETA] agf stats → agf savings → agf gaps → agf query → agf insights → agf heal
→ [DECISION MATRIX] → delegate to skill
→ [GAMMA] skill executa → agf done/submit
→ [CLOSE] agf calibrate? → agf memory write → agf savings → agf learning
```

## Steps

### Passo 1 — Monitor (scan theta completo)

```bash
agf stats                              # snapshot total: nodes, edges, byStatus
agf savings                            # economy: tokens poupados, taxa de reuso
agf gaps --severity required --json    # blockers: gaps required não fechados
agf query --status in_progress         # WIP: tasks ativas (deve ser ≤ 1)
agf query --type requirement --status backlog  # candidatos brainstorm pendentes
agf query --status blocked             # tasks travadas por dependências
agf kanban                             # flow: cycle time, throughput, WIP por fase
```

Capture: `wip_count` (in_progress nodes) · `required_gaps` · `savings_rate` · `brainstorm_ready` · `blocked_count`.

### Passo 2 — Analyze (diagnóstico de sistema)

```bash
agf insights bottlenecks               # gargalo: onde o fluxo para?
agf insights wip                       # violação de WIP limit?
agf insights phases                    # distribuição por fase SHAPE→BUILD→SHIP
agf metrics --economy-report           # custo real vs baseline
agf heal                               # dry-run: quantos nós precisam cura?
```

Identifique: fase dominante · gargalo primário · savings_rate / hit rate · heal issues count.

### Passo 3 — Plan (matriz de decisão)

**Composite score** (compute before evaluating conditions):
```
score = (wip_count × 40) + (required_gaps × 30) + (100 - savings_rate) × 0.3
```
Weights: WIP is the strongest lever (Little's Law `[[kanban-in-action]]`), required gaps are hard blockers, economy signal is secondary.

**Delegation confidence threshold: ≥ 70%.** If two conditions nearly tie, trigger circuit breaker (see below).

Aplique as condições **em ordem de prioridade** — a primeira que bater define a ação:

| Prioridade | Condição | Ação |
|-----------|----------|------|
| 1 | `wip_count > 0` | **Completa o WIP** — retorne à skill da fase atual; Little's Law: CT=WIP/TH |
| 2 | `required_gaps > 0` | **`agf heal --apply`** → feche os gaps → reavalie |
| 3 | `savings_rate < 30%` | **`agf calibrate`** → ajuste threshold RAG → continue |
| 4 | `brainstorm_ready ≥ 4` | **`$graph-prd`** — candidatos suficientes, evite overproduction (Lean) |
| 5 | `backlog vazio` AND `sem PRD` | **`$graph-brainstorm`** → **`$graph-prd`** |
| 6 | fase = ANALYZE, PRD importado | **`$graph-analyze`** |
| 7 | fase = DESIGN, DoR aprovado | **`$graph-design`** |
| 8 | fase = PLAN, design aprovado | **`$graph-plan`** |
| 9 | fase = IMPLEMENT, tasks `ready` | **`$graph-implement`** |
| 10 | todas tasks `done`, gate pendente | **`agf gate <fase>`** → skill da próxima fase |
| 11 | pós-LISTENING | avalie feedback → **`$graph-brainstorm`** ou **`$graph-prd`** (novo ciclo) |

**Calibração Cynefin da decisão:**
- Domínio **óbvio** → execute a skill diretamente, sem hesitação
- Domínio **complicado** → revise contexto com `agf context <id>` antes de delegar
- Domínio **complexo** → prefira `$graph-brainstorm` mesmo com backlog parcial (mais divergência)
- Domínio **caótico** → `$graph-implement` diretamente no problema mais urgente (`--priority 1`)

---

## Circuit Breaker Conditions

Stop and ask the user (do not auto-delegate) when **any** of these fires:

1. `wip_count > 1` AND `blocked_count > 0` — deadlock risk; human must prioritize or cancel
2. `required_gaps > 3` — graph structurally broken; auto-heal may cascade
3. Two phase conditions tie (same phase, multiple triggers) — ambiguous state

Output: `⚠ CIRCUIT BREAKER — Reason: <X> | Options: <A/B/C> | Waiting for user decision.`

### Passo 4 — Execute (delegação)

Declare a decisão explicitamente antes de delegar:

```
CATALYST DECISION — Condição #<N> | wip=<N> gaps=<N> savings=<N>% score=<N> confidence=<N>%
Skill: $<skill-name> | Rationale: <1 frase>
```

Execute a skill selecionada conforme seu fluxo próprio.

### Passo 5 — Calibração Condicional (pós-execução)

**Só execute se:**
- `savings_rate < 30%` no relatório pré-execução, OU
- `agf heal` (dry-run no Passo 2) encontrou ≥ 2 issues

```bash
agf calibrate                   # ajusta threshold RAG pelo lever ledger
agf heal --apply                # fecha os nós com problemas detectados
agf gaps                        # re-verifica: gaps fechados?
```

### Passo 6 — Memória de Sessão

```bash
agf memory write catalyst-session-$(date +%Y%m%d) --content \
  "Phase: <fase> | Condition: <#N> | Delegated: <skill> | wip=<N> gaps=<N> savings=<N>% | Outcome: <done/blocked>"
```

### Passo 7 — Learning Spiral (fecha o loop)

```bash
agf savings                     # economy delta desta sessão
agf metrics --economy-report    # counterfactual: o que teria custado sem otimizações?
agf learning stats              # performance por agente + routing
agf insights summary            # fluxo geral: DORA + WIP + bottlenecks
```

After each delegation cycle, capture three metrics via `agf learning` to tighten the decision matrix over time (`[[swe-at-google]]` — Sustainability as First-Class Concern):

| Metric | What it improves |
|--------|-----------------|
| Routing accuracy (skill completed without backtrack?) | Condition priority order |
| Economy delta (`agf savings` after − before) | RAG threshold via `agf calibrate` |
| Graph health delta (`agf heal` count after − before) | Heal trigger sensitivity |

## Output Format

```
CATALYST SCAN — <data>
Monitor:    nodes=<N> | in_progress=<N> | blocked=<N> | phase=<PHASE>
Economy:    savings=<N>% | hit_rate=<N>% | gaps_required=<N> | heal=<N>
Score:      composite=<N> | confidence=<N>% | bottleneck=<column>
Decision:   Condition #<N> → $<skill-name> | <rationale>
Post-exec:  calibrate=<y/n> | heal=<y/n> | routing_delta=<+/-N%>
Next:       <next action or skill>
```

**Remember:** every implementation's output to the external agent must be JSON, so it can use `--select` to reduce output→input and close the agentic loop.

## Anti-Patterns

- **NÃO pular o scan theta** — tomar decisão sem Monitor = OODA sem Observe; custo: skill errada, retrabalho
- **NÃO abrir nova task com WIP ativo** — Little's Law garante que CT sobe linearmente com WIP (`[[kanban-in-action]]`)
- **NÃO usar catalyst no meio de uma implementação** — ele é entry point de sessão, não interruptor de contexto
- **NÃO ignorar `required_gaps`** — gaps required são blockers que invalidam qualquer DoD downstream
- **NÃO calibrar toda sessão** — calibre apenas quando savings_rate < 30% ou heal > 2 issues
- **NÃO substituir a skill de fase** — catalyst decide e delega; nunca implementa diretamente
- **NÃO auto-delegar quando confidence < 70%** — acionar circuit breaker e consultar o usuário
- **NÃO ignorar os 3 circuit breaker conditions** — eles existem para evitar cascata de erros no grafo

## Related Skills

- `[[kanban-in-action]]` — Little's Law, WIP limits, CFD interpretation
- `[[swe-at-google]]` — Sustainability, policy vs. rules, automation at scale
- $graph-brainstorm — `agf skill show graph-brainstorm` (condition #5: backlog vazio)
- $graph-mega-brain — `agf skill show graph-mega-brain` (alternativa para drive autônomo end-to-end)
- $graph-prd — `agf skill show graph-prd` (condition #4 e #5)
- $graph-analyze — `agf skill show graph-analyze` (condition #6)
- $graph-implement — `agf skill show graph-implement` (condition #9)

## Constraints

- CLI-first: tudo via `agf` — zero MCP
- O catalyst **nunca escreve código** — ele decide, delega e mede
- WIP=1 é inviolável: se `wip_count > 0`, Condition #1 sempre vence
- Decisão = primeira condição que bate (prioridade de cima para baixo)
- Delegation confidence threshold: **≥ 70%** — abaixo disso, circuit breaker
- Learning spiral obrigatório ao fim de cada sessão (steps 6-7)
- Se nenhum `.ts` mudar → sem node de grafo obrigatório (skills são artefatos de conteúdo)
- Se qualquer `.ts` mudar durante execução delegada → `agf node add` → TDD → `agf done` (inviolável)
