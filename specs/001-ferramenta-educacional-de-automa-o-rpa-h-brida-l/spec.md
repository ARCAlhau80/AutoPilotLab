# Ferramenta educacional de automação RPA híbrida (leitores/escritores de arquivos como Excel, TXT, Markdown, CSV, JSON e PDF + Playwright + PyAutoGUI) orquestrada por linguagem natural via LLM local (KingIA/Ollama) ou externo (OpenAI/OpenRouter), para treinar equipes a transformar instruções manuais em fluxos automatizados seguros

**Project:** AutoPilotLab  
**Feature Key:** 001-ferramenta-educacional-de-automa-o-rpa-h-brida-l  
**Created:** 2026-12-18

## Overview

Ferramenta educacional de automação RPA híbrida (leitores/escritores de arquivos como Excel, TXT, Markdown, CSV, JSON e PDF + Playwright + PyAutoGUI) orquestrada por linguagem natural via LLM local (KingIA/Ollama) ou externo (OpenAI/OpenRouter), para treinar equipes a transformar instruções manuais em fluxos automatizados seguros.

## Goals

- Entregar valor claro para o usuario ou operador.
- Permitir implementacao incremental.
- Preservar alinhamento com a factory e com o Knowledge Hub.

## Non-Goals

- Nao detalhar implementacao de baixo nivel nesta etapa.
- Nao introduzir dependencias ou fluxos fora do escopo da feature.

## User Stories

### Story 1

Como operador da factory, quero utilizar a feature para reduzir retrabalho e aumentar previsibilidade.

### Story 2

Como mantenedor do produto, quero que a feature tenha fronteiras claras para evolucao posterior.

## Functional Requirements

- A feature deve cumprir o objetivo descrito no overview.
- A feature deve ser compativel com um fluxo incremental de entrega.
- A feature deve considerar observabilidade e validacao minima.
- Acoes suportadas no plano: `doc_read`, `web_extract`, `doc_write`, `desktop_notify_or_open`, `desktop_copy_paste_demo`.
- Adapters por extensao via `DocumentAdapter`/registry: `.xlsx`/`.xlsm`, `.csv`, `.txt`, `.md`/`.markdown`, `.log`, `.json`, `.pdf` (PDF somente leitura).
- Planejamento via endpoint OpenAI-compatible configuravel por `.env` (local ou externo), com contrato JSON validado por schema.
- Execucao com `--dry-run`, bindings de dados entre passos e logs didaticos por etapa.
- API FastAPI com `/health`, `/plan`, `/execute` e CLI (`plan`, `execute`, `run`, `serve`).

## Engineering Pillars Applicability

| Pilar | Relevância | Notas |
|-------|-----------|-------|
| 🔒 Security | Alta | Sem segredos hardcoded (somente env/`.env` local); caminhos confinados ao workspace; bloqueio anti-SSRF para hosts privados/loopback; validacao de URL/plano; PDF read-only; redacao de logs/erros; API sem stack trace; `pyautogui.FAILSAFE=True`. |
| 🏗️ Arquitetura | Alta | Clean Architecture leve: schemas, config, planner, executor, service, formatters e tools/adapters injetaveis; registry por extensao; sem acoplamento do nucleo ao Excel. |
| 🧪 Qualidade | Alta | Testes unitarios (adapters, planner, schemas, paths), integracao (executor, API, CLI) e seguranca (segredos/caminhos/SSRF/redacao); CI executa `pytest` e `compileall`. |
| 🚀 DevOps | Média/Alta | `.env.example`, `.gitignore` de segredos/estado local, workflow GitHub Actions, logs JSON estruturados, health check `/health`, CLI/uvicorn com bind local por padrao. |

## Non-Functional Requirements

- Segurança: autenticacao nao aplicavel a CLI local; segredos somente por variaveis de ambiente; inputs validados por Pydantic e sanitizados; caminhos e URLs restritos; erros sem detalhes internos.
- Observabilidade: logs JSON estruturados com redacao de segredos e caminhos; health check `/health` com versao; log didatico por etapa na CLI.
- Testabilidade: suite automatizada com foco em logica de negocio, adapters, API, CLI e seguranca; execucao local/CI sem rede real (fakes para web/desktop/LLM).
- Portabilidade: funciona em Windows/macOS/Linux; caminhos relativos; dependencias opcionais importadas sob demanda.

## Success Criteria

- A equipe consegue entender o que precisa ser entregue sem ambiguidade excessiva.
- O plano tecnico pode ser derivado sem reescrever o objetivo funcional.
- As tarefas geradas podem ser executadas por partes.
- Os 4 Engineering Pillars foram considerados e os aplicáveis estão cobertos.
- Os fluxos Excel → Web → Excel, TXT → Web → Markdown e PDF → Web → CSV funcionam com bindings e `--dry-run`.
- Nenhum caminho pessoal, senha ou token real existe nos arquivos publicados (verificado por teste automatizado).

## Assumptions

- O contexto tecnico detalhado sera refinado em `plan.md`.
- O gate de analise validara completude antes da publicacao no Knowledge Hub.
- O usuario fornecera um LLM local (Ollama/KingIA) ou credencial externa apenas via ambiente local.
