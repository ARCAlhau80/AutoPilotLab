# Projeto: AutoPilotLab — Automação Multi-Formato (Docs + Playwright + PyAutoGUI + LLM)

## Objetivo
Construir um projeto Python didático e extensível para treinamento de equipes em automação. O usuário escreve uma instrução em linguagem natural, um LLM (local via KingIA/Ollama ou externo via API OpenAI-compatible) gera um plano estruturado em JSON, e o executor despacha para **adapters de documentos multi-formato**, **Playwright** (web) e **PyAutoGUI** (desktop).

## Estrutura de Pastas
AutoPilotLab/
├── .env.example
├── requirements.txt
├── README.md
├── data/
│   ├── links.xlsx
│   ├── notas.txt
│   └── relatorio.pdf
└── src/
    └── autopilot_lab/
        ├── main.py
        ├── config.py
        ├── schemas.py
        ├── planner.py
        ├── executor.py
        └── tools/
            ├── desktop_tool.py
            ├── web_tool.py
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
4. `desktop_notify_or_open`: usa PyAutoGUI (`FAILSAFE=True`) para abrir o arquivo resultante ou exibir alerta de conclusão.
5. `desktop_copy_paste_demo`: demonstração opcional de teclado/mouse com `PAUSE` configurável.

## Exemplos de Prompts para a Turma
- Excel -> Web -> Excel: "Leia as URLs da coluna A da aba Links em data/links.xlsx, abra cada uma, pegue o título e grave na coluna B."
- Bloco de notas -> Web -> Markdown: "Extraia os links de data/notas.txt, visite cada página e salve um resumo em data/resumo.md."
- PDF -> Web -> CSV: "Leia os domínios citados em data/relatorio.pdf, consulte o título de cada site e exporte para data/resultado.csv."