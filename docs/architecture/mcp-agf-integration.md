# MCP × AGF — Integração e Papéis

> Este documento define **quem faz o quê** entre o `agf` (agent-graph-flow) e os
> servidores MCP. Leia antes de mexer em `opencode.json`, `.mcp.json` ou
> `.vscode/mcp.json`.

## TL;DR

- **`agf` = motor de execução.** Grafo persistente (SQLite), tasks, lifecycle de 9
  fases, DoD, gates, learning e métricas. É a **fonte de verdade do trabalho**.
- **MCP = capacidades.** Ferramentas que o agente consome (navegador, docs,
  conhecimento). **Não** guardam estado de tarefa.
- **"Zero MCP" do `agf`** significa *zero MCP para estado de tarefa* — não a
  ausência de MCP no projeto.

## Mapa de camadas

| Camada | Ferramenta | Papel | Fonte de verdade |
|--------|-----------|-------|------------------|
| Execução / rastreio | `agf` CLI | grafo, tasks, DoD, gates, learning | `workflow-graph/graph.db` (local, gitignored) |
| Conhecimento | MCP `knowledge-hub` | reuso de soluções (Hub → Ollama → web) | `~/.iagents-factory/knowledge.db` |
| Navegador | MCP `playwright` / `browser-use` | automação e teste web | — |
| Docs de libs | MCP `context7` | documentação atualizada de bibliotecas | — |
| Visualização | MCP `mcp-graph` | dashboard/tools do grafo (mesmo DB do `agf`) | `workflow-graph/graph.db` |

`mcp-graph` e `agf` compartilham o **mesmo** `workflow-graph/graph.db`. São duas
portas para o mesmo grafo: o `agf` é a porta canônica para agentes (CLI, JSON,
`--select`); o `mcp-graph` serve dashboards e clientes que falam MCP.

## Fluxo canônico

```
agf next            # puxa a próxima task (pull, WIP=1)
agf brief <id>      # spec de delegação (intenção, AC, contrato, blast)
# ... implementa (TDD) ...
agf check <id>      # DoD + aderência TDD
agf done <id>       # fecha: DoD + testes + memória + próxima
```

MCP entra **lateralmente**: `knowledge-hub` para reusar soluções antes de gerar,
`playwright` para validar UI, `context7` para consultar docs de libs. Nenhum
desses passos escreve no grafo de tarefas — quem escreve é o `agf`.

## Onde cada cliente lê a configuração MCP

| Arquivo | Cliente | Formato |
|---------|---------|---------|
| `opencode.json` → `mcp` | opencode | `{ type, command: [], environment }` |
| `.mcp.json` → `mcpServers` | Claude/Cursor/Codex-style | `{ command, args: [], env }` |
| `.vscode/mcp.json` → `servers` | VS Code Copilot | `{ type: "stdio", command, args: [] }` |
| `config/openclaude-settings.json` → `mcpServers` | OpenClaude (template) | `{ transport, command, args: [], env }` |

Os quatro declaram **o mesmo conjunto de servidores** (`mcp-graph`,
`knowledge-hub`, `playwright`, `context7`), apenas no dialeto de cada cliente.
Ao adicionar/remover um servidor, atualize **todos**.

## Variáveis de ambiente

| Variável | Usada por | Valor |
|----------|-----------|-------|
| `MCP_GRAPH_DB_PATH` | `mcp-graph` | `workflow-graph/graph.db` |
| `MCP_GRAPH_PROJECT_NAME` | `mcp-graph` | `IAgentsFactory` |
| `IAGENTSFACTORY_DB_PATH` | `knowledge-hub` | `~/.iagents-factory/knowledge.db` |
| `IAGENTSFACTORY_MCP_GRAPH_PATH` | `iagents-factory.ps1` | checkout do `mcp-graph-workflow` (opcional; default = repo irmão) |

## Doutrina

1. **Sem node no grafo = sem código escrito.** Todo trabalho rastreado nasce de um
   `agf node add` (ou `import-prd`).
2. **MCP não é fonte de verdade.** Se um MCP guardar estado, ele é cache/ferramenta,
   nunca o registro do trabalho.
3. **Um grafo, duas portas.** `agf` e `mcp-graph` apontam para o mesmo `graph.db`.
   Nunca aponte um deles para outro arquivo.
4. **Config por dialeto.** Cada cliente tem seu formato; o conjunto de servidores
   é o mesmo.
