# Research - Ferramenta educacional de automação RPA híbrida (leitores/escritores de arquivos como Excel, TXT, Markdown, CSV, JSON e PDF + Playwright + PyAutoGUI) orquestrada por linguagem natural via LLM local (KingIA/Ollama) ou externo (OpenAI/OpenRouter), para treinar equipes a transformar instruções manuais em fluxos automatizados seguros

## Context

**Project:** AutoPilotLab

## Constraints

- Stack: FastAPI (Python). Arquitetura: CLI + Command Handler + Service Layer + Output Formatter. Entrada: Instrução em linguagem natural referenciando arquivos de qualquer formato suportado (ex.: .xlsx, .txt, .md, .csv, .pdf, .json), URLs/ações web e saída desejada, além da configuração de LLM via .env.. Saida: Plano JSON validado pelo LLM, execução modular por adapters (documento, Playwright, PyAutoGUI), artefato atualizado/gerado no formato solicitado e log didático com status por etapa.. Restricoes: Não acoplar o núcleo ao Excel; usar DocumentAdapter por extensão/formato; suportar --dry-run; manter pyautogui.FAILSAFE = True; alternar entre LLM local e externo apenas por .env (base_url OpenAI-compatible).

## Decisions To Validate

- Quais integracoes sao realmente necessarias nesta feature?
  - Validadas: LLM OpenAI-compatible via httpx; adapters locais (openpyxl, pypdf, csv/json/texto nativos); Playwright para web; PyAutoGUI para desktop (import sob demanda).
- O que deve virar artefato reutilizavel no Knowledge Hub?
  - Validadas: padrao `DocumentAdapter` + registry por extensao; schema de plano com bindings `{{step.*}}`; hardening (workspace confinement, anti-SSRF, redacao de logs); exemplos de planos e testes. Captura em `docs/knowledge/autopilotlab-mvp.md`.
- Quais partes podem ficar fora do MVP?
  - Validadas: autenticacao multiusuario, banco de dados proprio, execucao de shell, edicao de PDF e OCR de PDF escaneado.
