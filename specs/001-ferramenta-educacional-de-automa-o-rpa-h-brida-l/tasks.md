# Tasks - Ferramenta educacional de automação RPA híbrida (leitores/escritores de arquivos como Excel, TXT, Markdown, CSV, JSON e PDF + Playwright + PyAutoGUI) orquestrada por linguagem natural via LLM local (KingIA/Ollama) ou externo (OpenAI/OpenRouter), para treinar equipes a transformar instruções manuais em fluxos automatizados seguros

**Feature Key:** 001-ferramenta-educacional-de-automa-o-rpa-h-brida-l  
**Generated:** 2026-12-18

## Phase 1 - Foundation

- [x] T001 Revisar `spec.md` e `constitution.md` para confirmar escopo e principios.
- [x] T002 Consolidar `plan.md` com restricoes tecnicas e slices incrementais.
- [x] T003 Validar `research.md`, `data-model.md` e `contracts/README.md` como apoio da feature.
- [x] T004 Revisar Engineering Pillars aplicáveis em `skills/engineering-pillars.md`.

## Phase 2 - Delivery

- [x] T005 Implementar a slice funcional minima da feature (schemas, planner, executor, adapters, web/desktop, CLI, API).
- [x] T006 Adicionar validacoes e sanitizacao de todo input externo (Pydantic `extra=forbid`, regex, URLs http/https, anti-SSRF, paths relativos confinados ao workspace).
- [x] T007 Garantir que segredos sejam carregados via variavel de ambiente (sem hardcode) — `config.py`, `.env.example`, `.gitignore`.
- [x] T008 Implementar tratamento de erro sem expor detalhes internos (executor sanitizado; API 422/500 genericos; CLI sem stack trace).
- [x] T009 Integrar observabilidade: logs JSON estruturados com redacao e health check `/health` com versao.

## Phase 3 - Quality & Security

- [x] T010 Escrever testes unitários para a lógica de negócio implementada (`test_paths`, `test_schemas`, `test_adapters`, `test_planner`, `test_formatter`).
- [x] T011 Escrever testes de integração para os fluxos críticos (`test_executor`, `test_api`, `test_cli`).
- [x] T012 Verificar checklist de segurança (OWASP): injection, auth, access control, misconfig, SSRF, exposição de segredos/caminhos (`test_security` + revisão).
- [x] T013 Verificar que CI/CD está configurado e executa os testes no pipeline (`.github/workflows/ci.yml`).
- [x] T014 Fazer code review com foco nos 4 Engineering Pillars (revisão documentada em `docs/knowledge/autopilotlab-mvp.md`).

## Phase 4 - Verification

- [x] T015 Executar o gate `analyze` antes de implementar em definitivo ou capturar artefatos (validado por `pytest` + `compileall`).
- [x] T016 Validar cenarios principais descritos em `quickstart.md` (dry-run, fluxos com fakes, API/CLI).
- [x] T017 Confirmar que todos os itens do gate de qualidade (engineering-pillars.md) estão marcados (ver `docs/knowledge/autopilotlab-mvp.md`).
- [x] T018 Publicar artefatos validados no Knowledge Hub (captura local-first em `docs/knowledge/autopilotlab-mvp.md`, sem segredos/caminhos pessoais).
