---
name: impeccable-standard
description: Rota todo trabalho de frontend/UI para o skill Impeccable instalado (.opencode/skills/impeccable). Use para qualquer tarefa de design, interface, landing, dashboard, componente, tema, formulário, design system ou melhoria visual em qualquer projeto da fábrica. Não usar para tarefas backend/API/data.
triggers:
  - impeccable-standard
version: 1.0.0
author: IAgentsFactory
category: FRONTEND
phase: BUILD
---

# impeccable-standard

Padrão obrigatório de frontend da fábrica. **Nenhuma UI é produzida/editada fora do skill `impeccable`.** Ele já está instalado neste repo em `.opencode/skills/impeccable/SKILL.md` (e o engine em `.opencode/skills/impeccable/scripts/`).

## Fluxo quando este skill disparar

1. **Carga** — leia `.opencode/skills/impeccable/SKILL.md` e siga seu `Setup` e `Commands` à risca. Na primeira carga do projeto, leia os `reference/*.md` do comando usado.
2. **Contexto de produto** — `PRODUCT.md` na raiz é a fonte de verdade de produto; se ausente, execute o fluxo `init` antes de qualquer visual. `DESIGN.md` registra o sistema visual vigente (crie via `document` se ainda não existir).
3. **Windows** — use `.opencode/skills/impeccable/scripts/impeccable.cmd` (não `sh`): ex. `impeccable.cmd context`, `impeccable.cmd detect --json <targets>`.
4. **Regras de execução**:
   - Refinar preserva a identidade vigente; redesenhar só em rebrand explícito (e substitui `DESIGN.md`).
   - Respeite paleta, tipografia e tom registrados no `PRODUCT.md`/`DESIGN.md`.
   - `detect` deve **zerar** findings antes de qualquer `done`/ship.
   - Fluxo mínimo: `context` → `document`/`init` (se necessário) → editar → `detect` → confirmar 0 → `audit` (a11y/perf/responsivo) → `polish` final.

## Bans (AI slop) — barrados mesmo sob orientação de "deixar bonito"

- `background-clip: text` (gradient-text) e glow cromático zero-offset (`box-shadow: 0 0 Npx cor`).
- Eyebrow/kicker acima de heading (`<p class="eyebrow">` sobre `<h1/h2>`).
- Side-tab: borda lateral > 1px em cards/alertas.
- Grid de fundo decorativo (ex.: `body::before` com linear-gradients tiled).
- Cards aninhados (meta-card dentro de card, `aria-hidden` em decorativos ✅).
- Fontes sobreusadas: Inter, Roboto, Fraunces, Geist, Plus Jakarta Sans, Space Grotesk.
- Em-dash saturado no copy e copy sem acentuação correta (pt-BR).
- Ícones: emoji são aceitos só como marca de módulo já registrada; se o sistema exigir iconografia, usar SVG consistente.

## Detector pós-edição

```pwsh
.opencode/skills/impeccable/scripts/impeccable.cmd detect --json tools/factory-dashboard/public/index.html tools/factory-dashboard/public/styles.css
```

Repita para `landing.html`/`landing.css` e para qualquer outro alvo editado. Findings residuais só com justificativa (ex.: `<img>` ocultos preenchidos via JS).

## Uso em projetos externos

Ao gerar/entregar um projeto novo pela fábrica com UI: instalar `impeccable` na raiz do projeto (`npx impeccable install --project`) e garantir `PRODUCT.md` + `DESIGN.md` + detector zerado antes de considerar o frontend pronto.