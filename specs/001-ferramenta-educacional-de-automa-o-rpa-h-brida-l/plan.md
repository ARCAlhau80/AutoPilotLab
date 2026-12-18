# Implementation Plan - Ferramenta educacional de automação RPA híbrida (leitores/escritores de arquivos como Excel, TXT, Markdown, CSV, JSON e PDF + Playwright + PyAutoGUI) orquestrada por linguagem natural via LLM local (KingIA/Ollama) ou externo (OpenAI/OpenRouter), para treinar equipes a transformar instruções manuais em fluxos automatizados seguros

**Project:** AutoPilotLab  
**Feature Key:** 001-ferramenta-educacional-de-automa-o-rpa-h-brida-l  
**Date:** 2026-12-18

## Summary

**Project:** AutoPilotLab — implementacao completa do MVP em Python com FastAPI + CLI:
- `schemas.py` com `Plan`/`PlanStep`/`ExecutionReport` validados por Pydantic.
- `planner.py` com `LLMPlanner` e `OpenAICompatibleClient` (httpx) para LLM local/externo.
- `executor.py` com dispatch de acoes, bindings `{{step.*}}`, validacao estatica em `--dry-run`, parada segura em erro e logs estruturados.
- `tools/docs/*` com `DocumentAdapter` (base), registry e adapters Excel, texto/Markdown, CSV/JSON e PDF read-only.
- `tools/web_tool.py` (Playwright + anti-SSRF) e `tools/desktop_tool.py` (PyAutoGUI `FAILSAFE=True`).
- `main.py` (FastAPI: `/health`, `/plan`, `/execute`, `/process`), `cli.py`, `service.py`, `formatter.py`, `logging_config.py`, `paths.py`.
- `data/` com arquivos de exemplo, `examples/` com planos JSON, testes e CI.

## Technical Context

Stack: FastAPI (Python) + Pydantic v2 + httpx + openpyxl + pypdf + Playwright + PyAutoGUI; testes com pytest. Arquitetura: CLI + Command Handler + Service Layer + Output Formatter. Entrada: Instrução em linguagem natural referenciando arquivos de qualquer formato suportado (ex.: .xlsx, .txt, .md, .csv, .pdf, .json), URLs/ações web e saída desejada, além da configuração de LLM via .env.. Saida: Plano JSON validado pelo LLM, execução modular por adapters (documento, Playwright, PyAutoGUI), artefato atualizado/gerado no formato solicitado e log didático com status por etapa.. Restricoes: Não acoplar o núcleo ao Excel; usar DocumentAdapter por extensão/formato; suportar --dry-run; manter pyautogui.FAILSAFE = True; alternar entre LLM local e externo apenas por .env (base_url OpenAI-compatible).

## Architecture Notes

- Preferir simplicidade e baixo acoplamento.
- Integrar com o Knowledge Hub quando fizer sentido.
- Manter compatibilidade com operacao local-first.
- Clean Architecture: regras de negocio desacopladas de detalhes tecnicos (DB, HTTP, frameworks).
- Dependencias sempre injetadas (DI), nunca instanciadas diretamente (`AutoPilotService`/`Executor` aceitam planner, registry, web_tool e desktop_tool).
- Documentos resolvidos por `DocumentRegistry`/`DocumentAdapter` (Strategy + Registry).
- Bindings explicitos (`{{step.targets}}`, `.values`, `.results`, `.value`, `.content`) para composicao sem logica oculta no LLM.

## Security Design

- Superfície de ataque: API HTTP local (`/plan`, `/execute`, `/process`), instrucao de texto livre, plano JSON, caminhos de arquivo, URLs de `web_extract`, entrada de arquivos (xlsx/csv/json/txt/md/pdf) e acoes desktop.
- Autenticação/Autorização: ferramenta local-first; CLI sem auth; API deve ser exposta apenas em loopback (`127.0.0.1` por padrao no `serve`). Nao ha multiusuario.
- Segredos: `AUTOPILOT_LLM_API_KEY`/`LLM_API_KEY` somente via env ou `.env` local (ignorado no Git); `.env.example` sem valores; `Settings` usa `repr=False` para a chave; logs/erros redigem tokens.
- Validação de input: Pydantic com `extra="forbid"`, regex validada, limites de tamanho; `path` relativo sem `..`/drive/absoluto; `resolve_workspace_path` bloqueia traversal e symlink de escape; `validate_url` aceita apenas http/https, rejeita credenciais embutidas e hosts privados/loopback/link-local (anti-SSRF) por padrao.
- Criptografia: TLS em transito quando o provedor LLM usa https; nao ha armazenamento de senhas neste escopo.
- Erros: API retorna 422 generico sem ecoar `input`, 500 generico sem stack trace; executor sanitiza mensagens por passo (`safe_error_message`).
- Formato: PDF somente leitura (`ReadOnlyDocumentError`); nenhuma acao executa shell a partir do plano.
- Logs: `JsonFormatter` + `redact_text` removem caminhos pessoais, tokens, Bearer e chaves.

## Observability Plan

- Logs: JSON estruturado em stderr com timestamp UTC, nivel, logger, mensagem e campos `event`, `step_id`, `action`, `status`, `duration_ms`, `error_type`. Eventos: `step_executed`, `step_failed`, `unhandled_error`.
- Health check: `GET /health` retorna `{"status":"ok","service":"AutoPilotLab","version":...}` (sem caminhos/segredos).
- Monitoramento: metricas de tempo por passo (`duration_ms`) na resposta `ExecutionReport`; CLI formata log didatico por etapa (`formatter.py`).

## Test Strategy

- Unitários: `test_paths.py` (confinamento, redacao), `test_schemas.py` (validacao de plano/ações/paths/regex), `test_adapters.py` (texto, CSV/JSON, Excel, PDF read-only), `test_planner.py` (parse JSON, schema, erros sem vazar chave), `test_formatter.py`.
- Integração: `test_executor.py` (fluxos Excel→Web→Excel, TXT→Web→Markdown, CSV/JSON, dry-run, bindings, falhas, desktop fake, URL anti-SSRF), `test_api.py` (endpoints, dry-run, alias `/process`, erro 500 sanitizado), `test_cli.py` (execute dry-run/real, plano invalido).
- Segurança/regressão: `test_security.py` (varredura de padrões de segredos/caminhos pessoais/nome de usuário nos arquivos publicados; redacao no formatter JSON).
- CI: `.github/workflows/ci.yml` instala `requirements.txt`, compila `src/` e roda `pytest` em push/PR.

## Implementation Slices

1. Slice 1 - Fundacao funcional minima: schemas, config, paths, adapters base + registry, planner, executor, service, CLI, API.
2. Slice 2 - Integracoes, validacoes e seguranca: anti-SSRF, confinamento de workspace, redacao, PDF read-only, erros sanitizados, `.env.example`, `.gitignore`.
3. Slice 3 - Observabilidade, testes e captura: logs JSON, health check com versao, suite completa, dados/exemplos, CI, documentacao e artefato de conhecimento.

## Validation Gate

- Spec sem placeholders.
- Plan sem lacunas estruturais.
- Tasks em formato checklist.
- Engineering Pillars verificados (security-basics.md + engineering-pillars.md).
- Publicacao no Knowledge Hub somente apos `analyze` aprovado.
- Status: aprovado — `pytest` 100% verde e `compileall` sem erros; artefato capturado em `docs/knowledge/autopilotlab-mvp.md`.
