# Contracts - Ferramenta educacional de automação RPA híbrida (leitores/escritores de arquivos como Excel, TXT, Markdown, CSV, JSON e PDF + Playwright + PyAutoGUI) orquestrada por linguagem natural via LLM local (KingIA/Ollama) ou externo (OpenAI/OpenRouter), para treinar equipes a transformar instruções manuais em fluxos automatizados seguros

## Interfaces / Boundaries

### Entrada principal
- CLI: `python -m autopilotlab plan|execute|run|serve`.
- API HTTP: `POST /plan {"instruction": str}`; `POST /execute {"instruction"?: str, "plan"?: Plan, "dry_run"?: bool}`; alias `POST /process`.
- Contrato do plano (`Plan`): `goal`, `steps[]` com `action` em `doc_read|web_extract|doc_write|desktop_notify_or_open|desktop_copy_paste_demo`; `extra=forbid`.

### Saidas observaveis
- `ExecutionReport`: `status` (`success|failed|dry_run`), `dry_run`, `goal`, `steps[{index,step_id,action,status,result,error,duration_ms}]`, `summary`.
- Arquivos gerados/atualizados dentro do workspace: `.xlsx/.xlsm`, `.csv`, `.txt/.md/.log`, `.json`; PDF nunca e sobrescrito.
- CLI: log didatico por etapa + exit code 0 (sucesso/dry-run validado) ou 1 (falha).
- API: HTTP 200 com `ExecutionReport`/`Plan`; 422 requisicao/plano invalido; 400 config LLM; 502 falha provedor LLM; 500 generico (sem stack trace).

### Dependencias externas ou internas
- LLM OpenAI-compatible: `AUTOPILOT_LLM_BASE_URL`, `AUTOPILOT_LLM_MODEL`, `AUTOPILOT_LLM_API_KEY` (env/`.env`).
- Playwright (Chromium), PyAutoGUI (import sob demanda), openpyxl, pypdf, FastAPI/Pydantic/httpx.
- Internas: `AutoPilotService` (DI de planner/registry/web_tool/desktop_tool), `Executor`, `DocumentRegistry`/`DocumentAdapter`.

### Contrato de seguranca
- `path` relativo, sem `..`/drive/absoluto; resolvido dentro de `AUTOPILOT_WORKSPACE`.
- `url` apenas http/https ou dominio (normalizado para https); sem credenciais embutidas; sem hosts privados/loopback por padrao.
- Logs/erros redigem segredos e caminhos pessoais.

## Notes

- Erros de adapter sao `DocumentAdapterError`; PDF usa `ReadOnlyDocumentError`.
- Web usa `WebToolError`/`WebSecurityError`; desktop usa `DesktopToolError`/`ToolUnavailableError`.
