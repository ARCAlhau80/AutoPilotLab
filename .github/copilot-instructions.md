# Copilot Instructions — AutoPilotLab

> Gerado automaticamente pela IAgentsFactory em 2026-12-18.
> Multi-agent session ATIVA POR PADRAO. Tarefas independentes rodam em paralelo.

---

## Stack deste projeto

| Item       | Valor             |
|------------|-------------------|
| Linguagem  | Python             |
| Framework  | FastAPI               |
| Arquitetura| CLI + Command Handler + Service Layer + Output Formatter             |
| Patterns   | command-pattern, service-pattern, strategy-pattern         |
| Build      | pip install -r requirements.txt            |
| Test       | pytest             |
| Run        | uvicorn src.autopilotlab.main:app --reload              |

---

## Fluxo de orquestracao paralela

`
[FASE 1] SEQUENCIAL
  KNOWLEDGE → busca no Hub por: "cli-tool Python FastAPI"

[FASE 2] PARALELO (iniciar simultaneamente)
  ├── ARCHITECT    → validar design de CLI + Command Handler + Service Layer + Output Formatter para FastAPI
  ├── QA           → plano de testes (pytest)
  └── OBSERVABILITY → estrategia de logs/metricas (Python)

[FASE 3] SEQUENCIAL (aguarda FASE 2)
  BACKEND → implementa slice com contexto de ARCHITECT + KNOWLEDGE

[FASE 4] PARALELO
  ├── QA      → gera testes unitarios
  └── REFACTOR → analisa code smells

[FASE 5] SEQUENCIAL — gate obrigatorio
  BUILD  → pip install -r requirements.txt && pytest
  COMMIT → commit semantico (Conventional Commits)
  DEPLOY → local/dev + health check
`

---

## Contexto por agente

### ARCHITECT
- Validar: CLI + Command Handler + Service Layer + Output Formatter — separacao de camadas, DI, DTOs, sem logica no controller
- Patterns esperados: command-pattern, service-pattern, strategy-pattern
- Stack: FastAPI (Python)

### BACKEND
- Framework: FastAPI (Python)
- Entrada/Saida: Pydantic BaseModel (InputPayload / OutputPayload)
- Endpoint padrao: POST /process
- Service layer: src/autopilotlab/service.py
- Async: usar async/await para qualquer I/O
- Validacao: Pydantic v2 com field_validator
- Run: uvicorn src.autopilotlab.main:app --reload
### QA
- Framework de teste: pytest + pytest-asyncio
- Pasta: tests/
- Comando: pytest
- Client: httpx.AsyncClient(app=app) para testes de endpoint
- Cobertura: pytest-cov (meta >= 80%)
- Focar: InputPayload invalido, OutputPayload correto, service logic
### BUILD
- Stack detectada: FastAPI (Python)
- Linguagem: Python | Framework: FastAPI
- Comando de build: pip install -r requirements.txt
- Comando de test: pytest
- GATE obrigatorio: 0 erros de compilacao + 0 falhas de teste
- Lint: verificar antes do commit
### DEPLOY
- Stack: FastAPI (Python) | Linguagem: Python
- Comando run (local/dev): uvicorn src.autopilotlab.main:app --reload
- Pre-condicao: BUILD passou + git status clean + env vars verificados
- Health check: GET /health ou verificacao de processo apos start
- Rollback: documentar procedimento antes de cada deploy em producao
### KNOWLEDGE
- Query inicial: `cli-tool Python FastAPI CLI + Command Handler + Service Layer + Output Formatter`
- Tag de projeto: `AutoPilotLab`
- Capturar solucoes novas: `.\capture-pipeline.ps1 -FromFile <arquivo.solution.md> -Project "AutoPilotLab"`

---

## Regras da sessao

1. BUILD deve passar (0 erros + 0 falhas) ANTES de COMMIT
2. Segredos NUNCA hardcoded — usar variaveis de ambiente
3. Todo novo padrao descoberto deve ser capturado no Hub com -Project "AutoPilotLab"
4. Logs estruturados obrigatorios — sem print/console.log direto em producao
5. KNOWLEDGE sempre primeiro — consultar Hub antes de gerar codigo novo
