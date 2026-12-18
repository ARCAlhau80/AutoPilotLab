---
name: rea-standard
description: Rota todo trabalho de engenharia reversa / análise de software fechado para o MCP+CLI do REA (rea-agents). Use quando o pedido for de entender como um app/binário/feature funciona sem fonte, portar/reconstruir uma feature de app fechado, inspecionar binários, JS/Electron, .NET, APK, site, HAR/pacotes de rede ou firmware, ou reproduzir um comportamento observado. Não usar para código-fonte já disponível no repo.
triggers:
  - rea-standard
version: 1.0.0
author: IAgentsFactory
category: ANALYSIS
phase: ANALYZE
---

# rea-standard

Padrão de **engenharia reversa dirigida por agente** da fábrica. O REA é o mecanismo MCP local (`npx -y rea-agents@6.4.0 mcp` — registrado no `opencode.json`) que entrega pseudocódigo, módulos, endereços e **evidência** para o agente explicar ou reconstruir uma feature. Nenhuma conclusão é "achismo": resultados vêm com provas e, quando há limitações, elas são declaradas.

## Regras de uso (integração com a fábrica)

1. **`agf` primeiro** — antes de qualquer código, crie o node no grafo (`agf node add`) e registre a investigação como análise da feature/artifact alvo. A investigação em si (descobrir COMO funciona) é parte do trabalho rastreado; a implementação seguinte segue `agf start → implement → done`.
2. **Rastreio de escopo** — REA analisa **localmente** e retorna o que encontrou; o provedor de modelo do agente recebe esses resultados (política de dados do provedor se aplica). Nunca assuma que o alvo pode ser analisado — confirme autorização/uso legal.
3. **Evidência → conhecimento** — ao fim, capture a conclusão reconstruída no **Knowledge Hub** (knowledge-hub MCP) como solução reutilizável (`capture`) com o domínio/pattern do que foi descoberto. Isso transforma a investigação pontual em acervo da fábrica.
4. **CLI para CI/scripting** — o mesmo fluxo que o MCP expõe roda por CLI, útil em pipelines e em headless:
   `npx -y rea-agents@6.4.0 analyze-javascript-application <path> --json`
5. **Verificação** — rode `npx -y rea-agents@6.4.0 doctor --json` para readiness antes de uma sessão que dependa de engine (Ghidra etc.).

## O que usar por tipo de alvo

| Alvo | Como | Engine necessária |
|---|---|---|
| JS / Electron / site / .NET | MCP/CLI estático | Nenhuma (roda direto) |
| HAR / SAZ / pacotes | `analyze_network_capture` | Nenhuma |
| APK / Android | JADX + JDK | Sim (Linux/macOS/Win x64) |
| Binário nativo (PE/ELF/Mach-O) | `open_binary` (Ghidra/Hopper/IDA) | **Sim** — no Windows, Ghidra é experimental (P0), IDA é BYO; Hopper não instala em Windows |

## Windows (host atual)

- Node 24 aceito (>=24.11). Use `rea-agents@6.4.0` na forma `npx` (setup pinaria a mesma).
- **Nativos x64 PE/DLL**: só via Ghidra P0 (experimental, read-only) ou IDA. Não bloquear a tarefa nisso — priorizar alvos estáticos (JS/Electron/.NET/APK/HAR/sites).
- Se o cliente for Windows, tanto o MCP quanto o CLI do REA podem ser envolvidos pelo runner do `npx`; aguarde o servidor iniciar antes de chamadas pesadas (deadlines: `REA_GHIDRA_STARTUP_TIMEOUT_MS` etc.).

## Fluxo de investigação (playbook)

1. **Pedido do usuário** → traduzir em pergunta reversível, ex.: "como o app X calcula Y? quero reproduzir em Z".
2. Chamar o REA (via MCP `rea_*` tools; CLI equivalente na falta delas) para inspecionar o alvo e traçar o código relevante.
3. Colecionar evidências: código/pseudocódigo, endereços, chamadas, constantes, e as **limitações/desconhecidos** relatados.
4. Explicar o comportamento ao usuário com base nas provas; só então, com autorização, escrever/testar a implementação equivalente (via `agf`).
5. Capturar a solução reconstruída no Knowledge Hub com domínio/pattern.

## Bans de qualidade

- **Não inventar** comportamento: se o REA reporta `unknown` ou limitação, diga isso ao usuário.
- **Não apresentar** pseudocódigo de engine como "fonte original"; indicar o tipo de prova.
- **Sem trabalho fora do grafo** — toda análise com follow-up de implementação é rastreada no `agf`.
- **Legal**: apenas software que o usuário possui ou está autorizado a examinar.