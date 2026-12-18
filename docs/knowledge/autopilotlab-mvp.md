# Knowledge Capture — AutoPilotLab MVP

**Data:** 2026-12-18  
**Feature:** `001-ferramenta-educacional-de-automa-o-rpa-h-brida-l`  
**Status:** validado localmente (`pytest` e `compileall`)

## Solucao reutilizavel

### 1. DocumentAdapter + Registry (Strategy)
Interface unica (`read`, `write`, `supports_write`) por extensao, com adapters para Excel, texto/Markdown, CSV/JSON e PDF read-only. O nucleo nunca importa openpyxl diretamente; o adapter encapsula a biblioteca e erros amigaveis. Reutilizavel em qualquer projeto que precise ler/escrever multiplos formatos.

### 2. Plano JSON validado + bindings explicitos
`Plan`/`PlanStep` (Pydantic v2, `extra=forbid`) com acoes allowlisted e validacao de caminho/regex/URL. Bindings `{{step.targets}}`, `{{step.values}}`, `{{step.results}}`, `{{step.value}}` resolvem fluxos de dados sem loop imperativo no schema e sem confiar em texto livre do LLM.

### 3. Executor com dry-run e fronteira de erro
Cada passo roda isolado; falha marca o passo como `failed` e os seguintes como `skipped`; mensagens passam por `safe_error_message`. `--dry-run` valida caminho/formato/URL/regex sem efeitos colaterais.

### 4. Hardening para ferramentas agenticas locais
- Workspace confinement (`resolve_workspace_path`) bloqueia absolutos, traversal e symlink escape.
- `validate_url` bloqueia esquemas nao http(s), credenciais embutidas e IPs privados/loopback/link-local (anti-SSRF) por padrao.
- `redact_text` remove segredos e caminhos pessoais de logs/erros.
- `.gitignore` cobre `.env`, bancos/estado local (`workflow-graph/`, `*.db`).
- Teste automatizado (`tests/test_security.py`) falha se padrões de segredo/caminho pessoal aparecerem nos arquivos publicados.

### 5. Escada desktop UIA -> fallback PyAutoGUI
`DesktopRouter` tenta `UiaDesktopAdapter` (`pywinauto`, backend `uia`, import lazy/Windows-only) e só cai para `PyAutoGuiDesktopAdapter` (cego, `FAILSAFE=True` e `PAUSE=0.5` reaplicados a cada carga) quando `allow_fallback` permite, registrando o fallback. `DesktopAdapter` mantém o contrato comum (`open_app`, `focus`, `type_text`, `click`, `read_text`, `list_controls`, `notify`) e o schema expõe `desktop_action` allowlisted.

### 6. LLM opcional e planos offline
`AutoPilotService.plan` captura `PlannerUnavailableError` e, com `AUTOPILOT_LLM_OPTIONAL=true`, usa `plan_from_instruction` para cenários didáticos conhecidos (TXT/Excel/PDF -> Web e demo de treinamento). Qualquer outra instrução continua exigindo Ollama/LLM ou `--plan-file`.

## Checklist dos 4 Engineering Pillars

- [x] Security: segredos via env, inputs validados, sem caminho absoluto, anti-SSRF, PDF read-only, logs/erros sanitizados, `pyautogui.FAILSAFE=True` e `PAUSE=0.5` no fallback.
- [x] Arquitetura: separacao config/schemas/planner/offline_planner/executor/service/tools, DI, registry por extensao, escada desktop por contrato, sem acoplamento ao Excel.
- [x] Qualidade: testes unitarios + integracao + API/CLI + seguranca; `pytest` verde; `compileall` limpo.
- [x] DevOps: CI GitHub Actions, `.env.example`, `.gitignore`, logs JSON, `/health`, comando unico `autopilotlab` (incluindo `agent` / `@diretorio`).

## Como reutilizar

1. Copiar `schemas.py` + `paths.py` + `logging_config.py` como base de seguranca.
2. Implementar novos formatos estendendo `DocumentAdapter` e registrando no `DocumentRegistry`.
3. Reutilizar `DesktopAdapter`/`DesktopRouter` para novas automações desktop com fallback seguro.
4. Manter acoes allowlisted em `ActionType`/`DesktopAction` e validar no schema antes de executar.
5. Reutilizar o padrao de teste com fakes (`FakeWebTool`, `FakeDesktopTool`, `FakePlanner`).
