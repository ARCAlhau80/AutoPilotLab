# AutoPilotLab

Ferramenta educacional de automação RPA híbrida: o aluno escreve uma instrução em linguagem natural, um LLM (local via Ollama/KingIA ou externo via API OpenAI-compatible) gera um plano JSON validado, e o executor despacha o plano para adapters de documentos (`.xlsx`, `.csv`, `.txt`, `.md`, `.log`, `.json`, `.pdf`), Playwright (web) e a escada desktop (`pywinauto`/UIA com fallback PyAutoGUI). O Ollama local é opcional: se o provedor não estiver disponível, cenários didáticos conhecidos usam um plano offline determinístico.

## Destaques

- **Plano validado por schema** (Pydantic v2): ações permitidas, campos obrigatórios, regex e caminhos relativos seguros.
- **Adapters por extensão** (`DocumentAdapter` + registry), sem acoplar o núcleo ao Excel.
- **PDF somente leitura** com sugestão explícita de saída em `.md`/`.txt`/`.csv`/`.json`/`.xlsx`.
- **Data flow por bindings** (`{{step.targets}}`, `{{step.values}}`, `{{step.results}}`, `{{step.value}}`) para os fluxos Excel → Web → Excel, TXT → Web → Markdown e PDF → Web → CSV.
- **Escada desktop** (`tools/desktop/`): `DesktopRouter` tenta **UIA** (`pywinauto`, backend `uia`) primeiro; se a janela/controle não existir e `allow_fallback=true`, registra `[DESKTOP] UIA não encontrou o controle -> usando fallback PyAutoGUI.` e cai para **PyAutoGUI** (`FAILSAFE=True`, `PAUSE=0.5`).
- **Demo comparativa de 3 minutos** (`examples/training_demo.json`): TXT → Web → `demo_output/resumo.md`; XLSX → Web → `demo_output/links_resultado.xlsx`; abre o Markdown no Bloco de Notas, lê e digita via UIA e termina com alerta PyAutoGUI.
- **Chamada via agente** (`@diretorio`): `python -m autopilotlab "@src/autopilotlab\"` executa a demo no workspace; `agent` aceita instrução, `--plan-file`, `--dry-run` e `--json`.
- **Ollama local opcional**: sem LLM disponível, instruções didáticas reconhecidas geram plano offline; qualquer outra instrução continua exigindo Ollama/`--plan-file`.
- **`--dry-run`** que valida o plano sem efeitos colaterais.
- **Segurança por padrão**: segredos apenas via variáveis de ambiente, confinamento de caminhos ao workspace, bloqueio de URLs privadas/loopback (anti-SSRF), redação de logs/erros, `pyautogui.FAILSAFE = True`.
- **API FastAPI + CLI didática** com logs JSON estruturados e health check.
- **Testes** unitários, integração e verificação de segurança/segredos no CI.

## Estrutura

```text
AutoPilotLab/
├── .env.example
├── pyproject.toml
├── requirements.txt
├── examples/                      # planos JSON de demonstração
├── data/                          # arquivos de exemplo (notas, xlsx, pdf)
├── scripts/create_sample_data.py
├── specs/                         # spec, plan, tasks, contratos e quickstart
├── src/autopilotlab/
│   ├── config.py                  # Settings via ambiente/.env (sem segredos hardcoded)
│   ├── schemas.py                 # Plan, PlanStep, ExecutionReport, requests
│   ├── planner.py                 # LLM OpenAI-compatible -> Plan JSON validado
│   ├── offline_planner.py         # planos determinísticos (Ollama opcional) + demo
│   ├── executor.py                # dispatch + bindings + dry-run
│   ├── service.py                 # fachada planner + executor (DI) com fallback offline
│   ├── formatter.py               # log didático por etapa
│   ├── logging_config.py          # logs JSON com redação
│   ├── main.py                    # FastAPI (/health, /plan, /execute, /process)
│   ├── cli.py                     # autopilotlab plan|execute|run|serve|agent e atalho @diretorio
│   ├── paths.py                   # workspace confinement + redação
│   └── tools/
│       ├── web_tool.py            # Playwright + validação anti-SSRF
│       ├── desktop_tool.py        # fachada desktop_action + ações legadas
│       └── desktop/               # escada desktop UIA -> fallback PyAutoGUI
│       │   ├── base.py            # DesktopAdapter + exceções
│       │   ├── uia_adapter.py     # pywinauto backend="uia" (import lazy)
│       │   ├── pyautogui_adapter.py # fallback cego (FAILSAFE=True, PAUSE=0.5)
│       │   └── registry.py        # DesktopRouter + log de fallback
│       └── docs/
│           ├── base.py            # interface DocumentAdapter + extração de alvos
│           ├── registry.py        # resolução por extensão
│           ├── excel_adapter.py   # .xlsx/.xlsm
│           ├── text_adapter.py    # .txt/.md/.markdown/.log
│           ├── csv_json_adapter.py# .csv/.json
│           └── pdf_adapter.py     # .pdf (somente leitura)
└── tests/
```

## Instalação

Requisitos: Python 3.11+.

```bash
python -m pip install -r requirements.txt
python -m pip install -e . --no-deps
# Para uso real do Playwright (web):
python -m playwright install chromium
```

> Com a instalacao editavel, os comandos `python -m autopilotlab ...` e `autopilotlab ...` funcionam diretamente a partir do repositorio.

> PyAutoGUI é importado sob demanda e exige ambiente com interface gráfica. O adapter UIA (`pywinauto`) só roda no Windows e também é importado sob demanda (lazy), então Linux/CI instalam e testam sem interface gráfica. Em servidores/CI os testes usam fakes e não abrem janelas.

## Configuração

Copie `.env.example` para `.env` (o `.env` é ignorado pelo Git) e ajuste:

```bash
AUTOPILOT_LLM_BASE_URL=http://localhost:11434/v1
AUTOPILOT_LLM_MODEL=qwen2.5:7b
AUTOPILOT_LLM_API_KEY=
AUTOPILOT_HEADLESS=false
AUTOPILOT_ALLOW_PRIVATE_URLS=false
AUTOPILOT_DESKTOP_PAUSE=0.2
AUTOPILOT_DESKTOP_ALLOW_FALLBACK=true
AUTOPILOT_LLM_OPTIONAL=true
```

- **Ollama/KingIA local**: mantenha `AUTOPILOT_LLM_BASE_URL=http://localhost:11434/v1` (chave pode ficar vazia).
- **Provedor externo OpenAI-compatible** (OpenRouter/OpenAI etc.): ajuste `AUTOPILOT_LLM_BASE_URL`, `AUTOPILOT_LLM_MODEL` e defina `AUTOPILOT_LLM_API_KEY` somente no ambiente local/secret manager. Nunca commite o `.env`.
- Variáveis equivalentes sem prefixo também são aceitas: `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`.
- **`AUTOPILOT_LLM_OPTIONAL=true`** (padrão): se o LLM/Ollama estiver fora do ar, instruções didáticas conhecidas (TXT→Web→MD, Excel→Web→Excel, PDF→Web→CSV e a demo) usam plano offline determinístico. Com `false`, falha explícita.
- **`AUTOPILOT_DESKTOP_ALLOW_FALLBACK`**: permite cair para PyAutoGUI quando o UIA não encontrar a janela/controle (também ajustável por passo com `allow_fallback`).
- **`AUTOPILOT_DESKTOP_PAUSE`**: pausa padrão entre ações de digitação (`0.2`s padrão). No fallback PyAutoGUI o `PAUSE` é fixado em `0.5`s por segurança.

## Uso via CLI

```bash
# 1) Gerar plano a partir de linguagem natural (usa o LLM configurado)
python -m autopilotlab plan "Leia as URLs da coluna A da aba Links em data/links.xlsx, abra cada uma, pegue o título e grave na coluna B"

# 2) Executar um plano JSON salvo (dry-run valida sem efeitos colaterais)
python -m autopilotlab execute examples/text_web_markdown.json --dry-run
python -m autopilotlab execute examples/text_web_markdown.json

# 3) Gerar e executar em um passo
python -m autopilotlab run "Extraia os links de data/notas.txt, visite cada página e salve um resumo em data/resumo.md"

# 4) Subir a API (por padrão em 127.0.0.1:8000)
python -m autopilotlab serve --host 127.0.0.1 --port 8000
```

Opções úteis: `--workspace <dir>` (diretório confinado para os arquivos), `--json` (saída JSON), `--dry-run`, `--plan-file`.

Se o projeto for instalado com `pip install -e .`, o comando `autopilotlab` fica disponível.

### Chamada via agente (`@diretorio`)

O atalho `@<diretorio>` equivale ao subcomando `agent` e executa o AutoPilot para o diretório alvo dentro do workspace. Sem instrução, roda a **demo comparativa de treinamento**; com instrução ou `--plan-file`, executa o plano correspondente. Entre aspas no PowerShell (o `@` é sintaxe especial):

```bash
# Valida a demo sem efeitos colaterais (o diretório alvo precisa existir)
python -m autopilotlab "@src/autopilotlab\" --dry-run --json

# Executa a demo de 3 minutos (abre o Bloco de Notas via UIA no Windows)
python -m autopilotlab "@src/autopilotlab\"

# Forma explícita + plano de exemplo ou instrução
python -m autopilotlab agent "@src/autopilotlab\" --plan-file examples/training_demo.json
python -m autopilotlab agent "@src/autopilotlab\" "Leia data/notas.txt, visite os links na web e salve um resumo em markdown"
```

O diretório alvo é relativo ao workspace (ou absoluto, mas confinado a ele); se não existir, o comando retorna código 1 com `Diretorio alvo nao encontrado.`. Para a demo real, rode no Windows com `data/notas.txt`, `data/links.xlsx` e Bloco de Notas disponíveis.

### Demo comparativa de treinamento (3 minutos)

`examples/training_demo.json` (idêntico a `build_training_demo_plan()` em `offline_planner.py`) encadeia 12 passos:

1. Lê `data/notas.txt` → extrai títulos na web → grava `demo_output/resumo.md`.
2. Lê as URLs de `data/links.xlsx` (aba `Links`) → extrai títulos na web → monta `demo_output/links_resultado.xlsx` com URLs e títulos.
3. Abre `demo_output/resumo.md` no Bloco de Notas (`open_app`), lê o conteúdo via UIA (`read_control`), digita uma linha extra (`type_text`) e finaliza com alerta PyAutoGUI (`notify`) usando o total de caracteres lidos via binding `{{read_notepad.chars}}`.

Quando o controle/janela não é encontrado pelo UIA e `allow_fallback=true`, o log mostra `[DESKTOP] UIA não encontrou o controle -> usando fallback PyAutoGUI.` e o fallback cego assume. Com `allow_fallback=false`, o passo falha com erro explícito.

### Exemplos incluídos

- `examples/excel_web_excel.json`: Excel → Web → Excel.
- `examples/text_web_markdown.json`: TXT → Web → Markdown.
- `examples/pdf_web_csv.json`: PDF → Web → CSV.
- `examples/dry_run_desktop.json`: leitura → escrita → notificação desktop.
- `examples/training_demo.json`: demo comparativa completa (docs → web → docs → UIA/Notepad → alerta).

Os arquivos de exemplo em `data/` são gerados por `python scripts/create_sample_data.py`.

## API FastAPI

```bash
python -m autopilotlab serve
```

| Método | Rota | Descrição |
|--------|------|-----------|
| GET | `/health` | Health check (`status`, `service`, `version`) |
| POST | `/plan` | Gera plano validado a partir de `{"instruction": "..."}` |
| POST | `/execute` | Executa `{"plan": {...}, "dry_run": false}` ou `{"instruction": "...", "dry_run": true}` |
| POST | `/process` | Alias de compatibilidade para `/execute` |

Exemplo com `curl`:

```bash
curl -X POST http://127.0.0.1:8000/execute \
  -H "Content-Type: application/json" \
  -d "{\"plan\": $(cat examples/text_web_markdown.json), \"dry_run\": true}"
```

Erros de validação retornam 422 com mensagem genérica; erros internos retornam 500 sem stack trace, caminhos locais ou segredos.

## Ações do plano

| Ação | Campos principais |
|------|-------------------|
| `doc_read` | `path` (relativo), opcionais `sheet`, `column`, `start_row`, `pattern`, `section` |
| `web_extract` | `url` (ou binding `{{step.targets}}`), `extract` = `title`\|`h1`\|`text`\|`css_selector`, `css_selector`, `headless` |
| `doc_write` | `path`, `mode` = `overwrite`\|`append`\|`column_update`, `value`, opcionais `sheet`, `column`, `row`, `start_row` |
| `desktop_notify_or_open` | `path` e/ou `message` |
| `desktop_copy_paste_demo` | `value` (texto), `pause` |
| `desktop_action` | `desktop_action` = `open_app`\|`click_control`\|`type_text`\|`read_control`\|`notify`, `window_title` (regex), `control_name`/`automation_id`, `value`/`message`, `path`, `allow_fallback`, `pause`, `clear` |

Subações de `desktop_action` (via `DesktopRouter`: UIA → fallback PyAutoGUI):

| Subação | Campos obrigatórios | Comportamento |
|---------|---------------------|---------------|
| `open_app` | `value` (aplicativo, ex.: `notepad.exe`) e opcional `path` | Abre o app/arquivo; opcionalmente foca `window_title` |
| `click_control` | `window_title` + `control_name` ou `automation_id` | Aciona o controle UIA (`invoke`/`click_input`) |
| `type_text` | `window_title`, `value`; opcionais `control_name`/`automation_id`, `clear`, `pause` | Foca o controle editável, limpa se `clear=true` e digita |
| `read_control` | `window_title`; opcionais `control_name`/`automation_id` | Lê o texto do controle (ou do primeiro editável) |
| `notify` | `value` ou `message` | Exibe alerta via PyAutoGUI (`FAILSAFE=True`, `PAUSE=0.5`) |

Bindings disponíveis: `{{id}}`, `{{id.targets}}`, `{{id.values}}`, `{{id.results}}`, `{{id.value}}`, `{{id.content}}`; `web_extract` aceita lista em `url` para iterar sobre os alvos de um `doc_read`.

## Testes e qualidade

```bash
python -m pytest -q
python -m compileall -q src
```

O CI em `.github/workflows/ci.yml` executa compilação e a suíte completa (unitários, integração, CLI, API e verificação de segurança/segredos) em cada push/PR. O `tests/test_security.py` falha se caminhos pessoais, nomes de usuário ou padrões de segredos reais forem adicionados aos arquivos publicados.

## Segurança

- **Segredos**: somente via variáveis de ambiente/`.env` local; `.env` está no `.gitignore`; `.env.example` contém apenas placeholders.
- **Caminhos**: todo `path` é relativo e validado dentro do workspace; caminhos absolutos, `..` e symlinks que escapam são rejeitados.
- **Web**: somente `http/https`, sem credenciais embutidas; hosts privados/loopback bloqueados por padrão (`AUTOPILOT_ALLOW_PRIVATE_URLS=true` apenas para aulas locais).
- **Arquivos**: PDF é somente leitura; não há execução de shell a partir do plano.
- **Logs/erros**: redação de tokens, senhas e caminhos pessoais; API retorna mensagem genérica em erro interno.
- **Desktop**: `DesktopRouter` tenta UIA (`pywinauto`, Windows) primeiro e só cai para o fallback PyAutoGUI quando permitido (`allow_fallback`), mantendo `pyautogui.FAILSAFE = True` e `PAUSE = 0.5` reaplicados a cada carga; o fallback cego não lista nem lê a árvore de controles.

Mais detalhes em [SECURITY.md](SECURITY.md).

## Licença

MIT — veja [LICENSE](LICENSE).
