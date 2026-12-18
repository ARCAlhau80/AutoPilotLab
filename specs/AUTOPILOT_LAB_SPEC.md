# Projeto: AutoPilotLab — Automação Multi-Formato (Docs + Playwright + escada desktop UIA/PyAutoGUI + LLM opcional)

## Objetivo
Construir um projeto Python didático e extensível para treinamento de equipes em automação. O usuário escreve uma instrução em linguagem natural, um LLM (local via Ollama/KingIA, opcional, ou externo via API OpenAI-compatible) gera um plano estruturado em JSON, e o executor despacha para **adapters de documentos multi-formato**, **Playwright** (web) e a **escada desktop** (`pywinauto`/UIA com fallback PyAutoGUI).

Quando o LLM/Ollama não está disponível (`AUTOPILOT_LLM_OPTIONAL=true`), instruções didáticas conhecidas geram um plano offline determinístico.

## Estrutura de Pastas
AutoPilotLab/
├── .env.example
├── requirements.txt
├── README.md
├── data/
│   ├── links.xlsx
│   ├── notas.txt
│   └── relatorio.pdf
├── examples/
│   ├── training_demo.json          # demo comparativa (docs -> web -> docs -> UIA/Notepad -> alerta)
│   ├── excel_web_excel.json
│   ├── text_web_markdown.json
│   ├── pdf_web_csv.json
│   └── dry_run_desktop.json
├── scripts/
│   └── create_sample_data.py
├── specs/
└── src/
    └── autopilotlab/
        ├── main.py
        ├── config.py
        ├── schemas.py
        ├── planner.py             # LLMPlanner + PlannerUnavailableError
        ├── offline_planner.py     # build_training_demo_plan + plan_from_instruction
        ├── executor.py            # dispatch + bindings + dry-run
        ├── service.py             # fachada com fallback offline
        ├── formatter.py
        ├── paths.py
        ├── logging_config.py
        ├── cli.py                 # plan | execute | run | serve | agent + atalho @diretorio
        └── tools/
            ├── desktop_tool.py    # fachada desktop_action + ações legadas
            ├── web_tool.py
            ├── desktop/
            │   ├── base.py            # DesktopAdapter + exceções
            │   ├── uia_adapter.py     # pywinauto backend="uia" (import lazy, Windows)
            │   ├── pyautogui_adapter.py # fallback cego (FAILSAFE=True, PAUSE=0.5)
            │   └── registry.py        # DesktopRouter + log de fallback
            └── docs/
                ├── base.py          # Interface DocumentAdapter (read, write/append, extract_targets)
                ├── registry.py      # Resolve o adapter pela extensão (.xlsx, .csv, .txt, .md, .json, .pdf)
                ├── excel_adapter.py
                ├── text_adapter.py  # .txt, .md, .log (bloco de notas)
                ├── csv_json_adapter.py
                └── pdf_adapter.py   # Leitura/extração de PDF; escrita via exportação para .txt/.md/.xlsx quando aplicável

## Ações Permitidas no Plano (schemas.py)
1. `doc_read`: lê arquivo por `path` (opcionalmente `sheet`, `column`, `start_row`, `pattern/regex` ou `section`) usando o `DocumentAdapter` correspondente.
2. `web_extract`: acessa `url` com Playwright (`headless=False` por padrão no modo aula) e extrai `title`, `h1`, `text` ou `css_selector`.
3. `doc_write`: grava ou anexa o resultado no arquivo de destino (`path`, `mode`: `overwrite` | `append` | `column_update`, `sheet`, `column`, `row`, `value`). Se o formato de destino for somente leitura (ex.: `.pdf`), o adapter retorna erro explícito ou sugere salvar em `.md`/`.txt`/`.xlsx`.
4. `desktop_notify_or_open`: usa o `DesktopRouter` para alerta PyAutoGUI e/ou abre o arquivo resultante (`path` e/ou `message`).
5. `desktop_copy_paste_demo`: demonstração opcional de digitação via fallback PyAutoGUI (`value`, `pause`).
6. `desktop_action`: ação allowlisted com subação `open_app` | `click_control` | `type_text` | `read_control` | `notify` e campos `window_title` (regex), `control_name`, `automation_id`, `value`/`message`, `path`, `allow_fallback`, `pause`, `clear`.

## Escada Desktop (`tools/desktop/`)
- **Nível 1 — UIA (`UiaDesktopAdapter`)**: `pywinauto` com `backend="uia"`; conecta por `title_re`, lista controles (`list_controls`), aciona botões (`invoke`/`click_input`), digita (`set_edit_text` quando disponível ou `type_keys` com escape de caracteres especiais), lê texto (`window_text`/`get_value`) e abre apps (`Application(backend="uia").start`).
- **Nível 3 — fallback (`PyAutoGuiDesktopAdapter`)**: cego (sem árvore de controles), sempre reaplica `FAILSAFE=True` e `PAUSE=0.5`; exibe alertas, digita, clica na posição atual do cursor e foca via `pygetwindow` quando disponível; `read_text` levanta `DesktopFallbackUnsupportedError`.
- **`DesktopRouter`**: tenta UIA primeiro; qualquer `DesktopError` com `allow_fallback=True` (padrão do ambiente/passo) registra `[DESKTOP] UIA não encontrou o controle -> usando fallback PyAutoGUI.` e usa o fallback. `allow_fallback=False` relança o erro. `notify` vai direto ao PyAutoGUI.

## Demo Comparativa de Treinamento (3 minutos)
`examples/training_demo.json` == `build_training_demo_plan()` (12 passos):
1. `data/notas.txt` → títulos na web → `demo_output/resumo.md`.
2. `data/links.xlsx` (aba `Links`) → títulos na web → `demo_output/links_resultado.xlsx`.
3. Abre `demo_output/resumo.md` no Bloco de Notas via `open_app` (UIA), lê o conteúdo via `read_control`, digita uma linha via `type_text` e finaliza com `notify` usando `{{read_notepad.chars}}`.

Chamada via agente/CLI:
- `python -m autopilotlab "@src/autopilotlab\" --dry-run --json` (atalho para `agent`, executa a demo sem efeitos colaterais)
- `python -m autopilotlab "@src/autopilotlab\"` (demo real no Windows)
- `python -m autopilotlab agent "@src/autopilotlab\" --plan-file examples/training_demo.json`
- `python -m autopilotlab agent "@src/autopilotlab\" "Leia data/notas.txt, visite os links na web e salve um resumo em markdown"`

## Exemplos de Prompts para a Turma
- Excel -> Web -> Excel: "Leia as URLs da coluna A da aba Links em data/links.xlsx, abra cada uma, pegue o título e grave na coluna B."
- Bloco de notas -> Web -> Markdown: "Extraia os links de data/notas.txt, visite cada página e salve um resumo em data/resumo.md."
- PDF -> Web -> CSV: "Leia os domínios citados em data/relatorio.pdf, consulte o título de cada site e exporte para data/resultado.csv."
- Demo completa: "Quero uma demo de treinamento com o Bloco de Notas via UIA e alerta no final."

## Variáveis de Ambiente Relevantes
- `AUTOPILOT_LLM_BASE_URL`, `AUTOPILOT_LLM_MODEL`, `AUTOPILOT_LLM_API_KEY`: provedor OpenAI-compatible (Ollama local ou externo).
- `AUTOPILOT_LLM_OPTIONAL=true`: usa plano offline determinístico quando o LLM está indisponível.
- `AUTOPILOT_DESKTOP_PAUSE=0.2`: pausa padrão de digitação.
- `AUTOPILOT_DESKTOP_ALLOW_FALLBACK=true`: permite fallback PyAutoGUI quando o UIA não encontra janela/controle.
- `AUTOPILOT_WORKSPACE`, `AUTOPILOT_HEADLESS`, `AUTOPILOT_WEB_TIMEOUT_MS`, `AUTOPILOT_ALLOW_PRIVATE_URLS`, `AUTOPILOT_MAX_READ_CHARS`, `AUTOPILOT_LOG_LEVEL`.
