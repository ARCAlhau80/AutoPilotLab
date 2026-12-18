# Agent Session Plan — AutoPilotLab

**Criado em:** 2026-12-18 12:24
**Stack:** FastAPI (Python)
**Arquitetura:** CLI + Command Handler + Service Layer + Output Formatter
**Tipo:** cli-tool

---

## Tarefas e paralelismo — Sprint inicial

| # | Agente       | Tarefa                                    | Depende de | Paralelo com |
|---|--------------|-------------------------------------------|------------|--------------|
| 1 | KNOWLEDGE    | Busca no Hub: `cli-tool FastAPI`              | —          | —            |
| 2 | ARCHITECT    | Valida design CLI + Command Handler + Service Layer + Output Formatter / FastAPI                 | 1          | 3, 4         |
| 3 | QA           | Plano de testes (pytest)                   | 1          | 2, 4         |
| 4 | OBSERVABILITY| Estrategia logs/metricas (Python)          | 1          | 2, 3         |
| 5 | BACKEND      | Implementa primeiro slice                 | 2          | —            |
| 6 | QA           | Gera testes unitarios                     | 5          | 7            |
| 7 | REFACTOR     | Analisa code smells                       | 5          | 6            |
| 8 | BUILD        | Executa: pip install -r requirements.txt && pytest                  | 5, 6       | —            |
| 9 | COMMIT       | Commit semantico                          | 8          | —            |
|10 | DEPLOY       | Deploy local/dev + health check           | 9          | —            |

---

## Hub queries por agente

| Agente       | Query sugerida                                      |
|--------------|-----------------------------------------------------|
| KNOWLEDGE    | `cli-tool Python FastAPI CLI + Command Handler + Service Layer + Output Formatter`                          |
| BACKEND      | `FastAPI service pattern Python`                       |
| QA           | `FastAPI test Python unit integration`                 |
| BUILD        | `Python build FastAPI ci pipeline`                     |
| DEPLOY       | `Python FastAPI deploy docker health`                  |
| OBSERVABILITY| `Python logging metrics FastAPI`                       |

---

## Captura de aprendizados no Hub

Ao concluir qualquer tarefa relevante, registre a solucao:

```powershell
# IAgentsFactory — capture-pipeline
.\capture-pipeline.ps1 -FromFile "caminho\solucao.solution.md" -Project "AutoPilotLab"
```

O parametro -Project "AutoPilotLab" vincula o aprendizado a este projeto.
Futuras buscas no Hub retornarao esta solucao com contexto de origem.
