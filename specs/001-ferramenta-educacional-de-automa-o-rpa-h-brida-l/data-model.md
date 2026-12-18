# Data Model - Ferramenta educacional de automação RPA híbrida (leitores/escritores de arquivos como Excel, TXT, Markdown, CSV, JSON e PDF + Playwright + PyAutoGUI) orquestrada por linguagem natural via LLM local (KingIA/Ollama) ou externo (OpenAI/OpenRouter), para treinar equipes a transformar instruções manuais em fluxos automatizados seguros

## Candidate Entities (refinadas na implementacao)

### Plan
- `goal: str` (1..2000)
- `steps: list[PlanStep]` (1..50, ids explicitos unicos)

### PlanStep
- `id: str | None` (alfanumerico, unico quando presente; auto `s1`, `s2`...)
- `action: ActionType` = `doc_read` | `web_extract` | `doc_write` | `desktop_notify_or_open` | `desktop_copy_paste_demo`
- Campos por acao: `path`, `url`, `sheet`, `column`, `start_row`, `pattern`, `section`, `extract`, `css_selector`, `mode`, `row`, `value`, `headless`, `message`, `pause`, `timeout_ms`
- `model_config.extra = "forbid"` (rejeita campos desconhecidos/segredos)
- `path` sempre relativo sem `..`/drive/absoluto; `pattern` regex compilado; `url` http/https/dominio/binding.

### DocumentReadResult
- `path` (relativo ao workspace), `format` (`excel`/`text`/`csv`/`json`/`pdf`)
- `content`, `values: list`, `targets: list[str]` (URLs/dominios normalizados com `https://`), `rows: int`

### ExecutionReport / StepResult
- `ExecutionReport`: `status` (`success`/`failed`/`dry_run`), `dry_run`, `goal`, `steps`, `summary`
- `StepResult`: `index`, `step_id`, `action`, `status` (`success`/`failed`/`skipped`/`planned`), `result`, `error` (sanitizado), `duration_ms`

## Notes

- Entidades persistidas apenas em arquivos do workspace (planilhas, textos, CSV/JSON, PDFs); nao ha banco de dados proprio.
- `KnowledgeArtifactReference` = `docs/knowledge/autopilotlab-mvp.md` (captura local-first).
