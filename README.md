# AutoPilotLab

Ferramenta educacional de automação RPA híbrida: o aluno escreve uma instrução em linguagem natural, um LLM (local via Ollama/KingIA ou externo via API OpenAI-compatible) gera um plano JSON validado, e o executor despacha o plano para adapters de documentos (`.xlsx`, `.csv`, `.txt`, `.md`, `.log`, `.json`, `.pdf`), Playwright (web) e PyAutoGUI (desktop).

## Destaques

- **Plano validado por schema** (Pydantic v2): ações permitidas, campos obrigatórios, regex e caminhos relativos seguros.
- **Adapters por extensão** (`DocumentAdapter` + registry), sem acoplar o núcleo ao Excel.
- **PDF somente leitura** com sugestão explícita de saída em `.md`/`.txt`/`.csv`/`.json`/`.xlsx`.
- **Data flow por bindings** (`{{step.targets}}`, `{{step.values}}`, `{{step.results}}`, `{{step.value}}`) para os fluxos Excel → Web → Excel, TXT → Web → Markdown e PDF → Web → CSV.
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
│   ├── executor.py                # dispatch + bindings + dry-run
│   ├── service.py                 # fachada planner + executor (DI)
│   ├── formatter.py               # log didático por etapa
│   ├── logging_config.py          # logs JSON com redação
│   ├── main.py                    # FastAPI (/health, /plan, /execute, /process)
│   ├── cli.py                     # autopilotlab plan|execute|run|serve
│   ├── paths.py                   # workspace confinement + redação
│   └── tools/
│       ├── web_tool.py            # Playwright + validação anti-SSRF
│       ├── desktop_tool.py        # PyAutoGUI (FAILSAFE=True) + abrir arquivo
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

> PyAutoGUI é importado sob demanda e exige ambiente com interface gráfica. Em servidores/CI os testes usam fakes e não abrem janelas.

## Configuração

Copie `.env.example` para `.env` (o `.env` é ignorado pelo Git) e ajuste:

```bash
AUTOPILOT_LLM_BASE_URL=http://localhost:11434/v1
AUTOPILOT_LLM_MODEL=qwen2.5:7b
AUTOPILOT_LLM_API_KEY=
AUTOPILOT_HEADLESS=false
AUTOPILOT_ALLOW_PRIVATE_URLS=false
```

- **Ollama/KingIA local**: mantenha `AUTOPILOT_LLM_BASE_URL=http://localhost:11434/v1` (chave pode ficar vazia).
- **Provedor externo OpenAI-compatible** (OpenRouter/OpenAI etc.): ajuste `AUTOPILOT_LLM_BASE_URL`, `AUTOPILOT_LLM_MODEL` e defina `AUTOPILOT_LLM_API_KEY` somente no ambiente local/secret manager. Nunca commite o `.env`.
- Variáveis equivalentes sem prefixo também são aceitas: `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`.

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

### Exemplos incluídos

- `examples/excel_web_excel.json`: Excel → Web → Excel.
- `examples/text_web_markdown.json`: TXT → Web → Markdown.
- `examples/pdf_web_csv.json`: PDF → Web → CSV.
- `examples/dry_run_desktop.json`: leitura → escrita → notificação desktop.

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
- **Desktop**: `pyautogui.FAILSAFE = True` e pausa configurável.

Mais detalhes em [SECURITY.md](SECURITY.md).

## Licença

MIT — veja [LICENSE](LICENSE).
