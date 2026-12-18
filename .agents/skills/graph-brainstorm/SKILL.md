---
name: graph-brainstorm
description: Ideação matemática multi-perspectiva pré-ciclo — gera ≥10 candidatos, pontua via PERT × Pareto × Cynefin × TOC, filtra top quartil e persiste como nós `requirement` (tag brainstorm) prontos para $graph-prd. Entry point para espaços de problema vagos.
triggers:
  - graph-brainstorm
version: 1.1.0
author: Diego Nogueira
date: 2026-06-21
category: lifecycle
phase: PRÉ-ANALYZE
phases: []
toolchain:
  - agf stats
  - agf query
  - agf gaps
  - agf node add
  - agf memory write
  - agf savings
---


# graph-brainstorm

Ideação matemática pré-ciclo: gera candidatos de alta entropia, descarta o ruído com PERT × Pareto × Cynefin × TOC e persiste só os vencedores como `requirement` nodes no grafo. Dirija tudo pelo CLI `agf` — **zero MCP**.

See also: `[[kanban-in-action]]` (WIP limits, Little's Law, flow metrics)

## When to Use

- Espaço de problema vago: você tem uma ideia mas nenhum PRD
- Backlog vazio ou estagnado: `agf stats` retorna `totalNodes < 4`
- Pós-LISTENING: feedback do usuário sugere pivô ou nova funcionalidade
- `$graph-catalyst` delegou para esta skill (condição: `backlog empty, no PRD`)

**Não usar quando:**
- `agf query --type requirement --status backlog` retorna ≥ 4 nós — vá direto para `$graph-prd`
- `agf query --status in_progress` retorna nó ativo — termine o WIP antes (Little's Law: CT = WIP/TH)

## Mandatory Flow

```
agf stats → cynefin → diverge (7 perspectivas) → TOC constraint ID
→ score (PERT×Pareto×Cynefin×TOC) → pareto filter → WIP gate
→ agf node add (winners) → agf memory write → agf savings
```

## Steps

### Passo 1 — Monitor (estado atual)

```bash
agf stats                          # totalNodes, byStatus
agf savings                        # economy baseline
agf gaps --severity required --json  # blockers ativos
agf query --status in_progress     # WIP check (deve ser 0)
agf query --type requirement --status backlog  # candidatos existentes
```

Se `in_progress` > 0: **PARE** — resolva o WIP antes de divergir.
Se `requirement backlog` ≥ 4: **PULE** para `$graph-prd` (Pareto aplicado previamente).

---

### Passo 2 — Classificação Cynefin

Confirme com o usuário o domínio do problema:

| Domínio | Cynefin Weight (`w`) | Critério |
|---------|----------------------|---------|
| Óbvio | 0.5 | Solução conhecida, padrão claro |
| Complicado | 1.0 | Solução identificável com expertise |
| Complexo | 2.0 | Solução emerge por experimentação |
| Caótico | 3.0 | Sem padrão, ação imediata urgente |

Domínios complexos e caóticos penalizam candidatos de alto esforço — filtrando soluções irrealistas primeiro.

---

### Passo 3 — Identificação da Constraint TOC

Antes de gerar candidatos, identifique o **gargalo sistêmico atual**:

```bash
agf gaps --kind dependency          # gaps que bloqueiam múltiplos nós
agf query --status blocked          # tasks presas por dependência
agf kanban                          # coluna com maior acumulação = bottleneck
```

**Regra de ouro TOC:** o sistema produz no ritmo do seu elo mais fraco. Candidates que desbloqueiam a constraint ativa recebem multiplicador ×2 no score final.

**Como identificar a constraint:**
1. Qual coluna do kanban acumula mais nós? → gargalo de capacidade
2. Qual gap `severity: required` bloqueia mais de 1 nó downstream? → gargalo de dependência
3. Qual módulo aparece em > 3 tasks `blocked`? → gargalo de acoplamento

Registre: `CURRENT_CONSTRAINT = "<descrição>"` para usar no Passo 4.

---

### Passo 4 — Divergência (≥ 10 candidatos)

Gere ≥ 10 ideias radicalmente diferentes usando 7 perspectivas:

| Perspectiva | Pergunta provocadora | Critério de qualidade |
|-------------|---------------------|----------------------|
| **JTBD** | Qual "trabalho" real o usuário quer realizar? | Candidato descreve outcome do usuário, não feature técnica |
| **TOC** | Qual gargalo sistêmico, se removido, libera o maior throughput? | Candidato ataca a `CURRENT_CONSTRAINT` identificada no Passo 3 |
| **Token Economy** | Qual mudança reduz input tokens > 30% com mesmo output? | Candidato tem métrica clara de redução mensurável |
| **Six Sigma** | Qual defeito recorrente está gerando retrabalho silencioso? | Candidato endereça defeito com frequência ≥ 2×/sprint |
| **Wardley** | Qual componente está maduro demais para ser customizado? | Candidato substitui código custom por commodity/OSS |
| **Risk** | Qual risco latente pode explodir como incident se não for endereçado? | Candidato tem likelihood × impact alto no horizonte de 60 dias |
| **Tech Debt** | Qual abstração está travando 3+ features em paralelo? | Candidato desacopla ≥ 3 dependências simultâneas |

Seja específico: cada candidato deve ter uma **ação** e um **resultado** mensuráveis.

---

### Passo 5 — Pontuação (PERT × Pareto × Cynefin × TOC)

#### Fórmula completa

```
# 1. PERT — esforço esperado e incerteza
E     = (O + 4×M + P) / 6        # esforço esperado (story points ou horas)
σ     = (P - O) / 6              # desvio padrão (incerteza)
PERT_norm = 1 / (E + σ)          # normalizado: maior esforço → score menor

# 2. Pareto — valor por unidade de esforço
business_value = impact × δ      # impact (1–5) × entropy gain (0–1, novidade vs grafo)
  δ = 1 - max_cosine_similarity(candidato, existing_tasks)
  # 0 = duplicata exata; 1 = totalmente novo
  # Proxy mental: 0 palavras-chave sobrepostas = δ≈1; todas sobrepostas = δ≈0
Pareto_value = business_value / (E + σ)   # impacto por ponto de esforço

# 3. Cynefin — peso de domínio (do Passo 2)
w = Cynefin_weight               # 0.5 | 1.0 | 2.0 | 3.0

# 4. TOC — multiplicador de constraint
TOC_mult = 2.0  se candidato desbloqueia CURRENT_CONSTRAINT
TOC_mult = 1.0  caso contrário

# Score final (comparável apenas dentro do mesmo domínio Cynefin)
final_score = PERT_norm × Pareto_value × w × TOC_mult
```

**Tabela de pontuação (preencha para cada candidato):**

| # | Candidato | Impact | O | M | P | E | σ | δ | w | TOC_mult | Score |
|---|-----------|--------|---|---|---|---|---|---|---|----------|-------|
| 1 | …         | …      | … | … | … | … | … | … | … | …        | …     |

---

### Passo 6 — Filtro Pareto (top 25%)

De N candidatos, aceite apenas os top **⌈N × 0.25⌉** por `final_score`, com mínimo de 3 e máximo de 5.

Exemplo: 10 candidatos → aceite top 3 (≥ percentil 75). Candidatos abaixo do corte são descartados — não os persista. O valor do brainstorm está na seletividade.

---

### Passo 7 — WIP Gate

```bash
agf query --type requirement --status backlog | jq '.data | length'
```

- ≥ 4 nós do tipo `requirement` no backlog → **PARE**, vá para `$graph-prd` com o que existe.
- < 4 → prossiga para persistência.

---

### Passo 8 — Persistência no Grafo

Para cada candidato vencedor (máximo 5), crie um nó `requirement`:

```bash
agf node add \
  --title "<verbo de ação> <resultado mensurável>" \
  --type requirement \
  --priority <1-5 baseado em score normalizado> \
  --ac "GIVEN <contexto> WHEN <ação> THEN <resultado verificável> [AND score=<score>] [AND cynefin=<domínio>]"
```

**Padrão de título:** Use verbos fortes — "Reduzir", "Eliminar", "Implementar", "Extrair", "Automatizar".

---

### Passo 9 — Memória de Sessão

```bash
agf memory write brainstorm-$(date +%Y%m%d) --content \
  "Candidatos gerados: N | Aprovados: M | Domínio: <cynefin> | Constraint: <CURRENT_CONSTRAINT> | Top score: <value> | Nodes: <ids>"
```

---

### Passo 10 — Economy Spiral

```bash
agf savings
agf metrics --economy-report
agf learning stats        # atualiza routing baseado nesta sessão
```

Reporte o delta de economy: tokens estimados poupados por filtrar candidatos ruins antes de entrar no ciclo LLM completo.

## Output Format

```
Brainstorm: <slug da ideia principal>
Domínio: <cynefin domain> (w=<weight>)
Constraint ativa: <CURRENT_CONSTRAINT>
Candidatos gerados: N | Aprovados pelo Pareto (top 25%): M
─────────────────────────────────────────────────
Top candidatos persistidos:
  #1 <id> — "<título>" | score=<value> | TOC=<mult> | priority=<N>
  #2 <id> — "<título>" | score=<value> | TOC=<mult> | priority=<N>
  …
Economy: tokens estimados poupados na divergência = <N> (vs gerar PRD direto sem filtro)
Próximo: $graph-prd → agf import-prd
```

**Remember:** every implementation's output to the external agent must be JSON, so it can use `--select` to reduce output→input and close the agentic loop.

## Anti-Patterns

- **NÃO gerar 1 ideia e ir direto para PRD** — o valor está na divergência antes da convergência (OODA: Orient)
- **NÃO criar nós do tipo `idea`** — NodeType inválido; use sempre `--type requirement`
- **NÃO persistir > 5 candidatos** — Pareto obriga a escolher; mais nós = mais WIP = maior cycle time (Little's Law: CT = WIP/TH)
- **NÃO pular Cynefin** — scores sem weight não são comparáveis entre domínios diferentes
- **NÃO pular identificação de constraint** — sem TOC_mult, candidatos que desbloqueiam gargalos são subvalorizados
- **NÃO usar brainstorm se WIP > 0** — resolva o in_progress antes de divergir

## Related Skills

- $graph-catalyst — `agf skill show graph-catalyst` (orquestrador que delega para esta skill)
- $graph-prd — `agf skill show graph-prd` (próxima skill no ciclo)
- $graph-analyze — `agf skill show graph-analyze` (pós-PRD)
- `[[kanban-in-action]]` — WIP limits, Little's Law, flow diagnosis

## Constraints

- CLI-first: tudo via `agf` — zero MCP
- WIP=1: nunca divergir com task `in_progress` ativa
- Pareto obrigatório: top 25%, mínimo 3, máximo 5 — nunca persistir todos os candidatos
- NodeType válido: `requirement` (nunca `idea`)
- Score é comparável apenas dentro do mesmo domínio Cynefin
- TOC_mult deve ser calculado após identificar `CURRENT_CONSTRAINT` no Passo 3
