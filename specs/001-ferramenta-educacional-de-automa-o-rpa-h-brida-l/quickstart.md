# Quickstart - Ferramenta educacional de automação RPA híbrida (leitores/escritores de arquivos como Excel, TXT, Markdown, CSV, JSON e PDF + Playwright + PyAutoGUI) orquestrada por linguagem natural via LLM local (KingIA/Ollama) ou externo (OpenAI/OpenRouter), para treinar equipes a transformar instruções manuais em fluxos automatizados seguros

## Validation Steps

1. Confirmar que `spec.md`, `plan.md` e `tasks.md` existem (e que `specs/active-feature.json` aponta para o caminho relativo da feature).
2. Instalar dependencias: `python -m pip install -r requirements.txt && python -m pip install -e . --no-deps`.
3. Rodar os testes: `python -m pytest -q` (inclui unitarios, integracao, API/CLI e varredura de seguranca).
4. Validar o dry-run dos planos de exemplo sem efeitos colaterais:
   ```bash
   python -m autopilotlab execute examples/text_web_markdown.json --dry-run
   python -m autopilotlab execute examples/excel_web_excel.json --dry-run
   python -m autopilotlab execute examples/pdf_web_csv.json --dry-run
   ```
5. Subir a API local e verificar health check:
   ```bash
   python -m autopilotlab serve --host 127.0.0.1 --port 8000
   curl http://127.0.0.1:8000/health
   ```
6. Configurar `.env` local (a partir de `.env.example`) com LLM Ollama/KingIA ou OpenAI-compatible e executar um fluxo real com `python -m autopilotlab run "..."`.
7. Confirmar publicacao dos artefatos no Knowledge Hub local-first em `docs/knowledge/autopilotlab-mvp.md` (sem segredos ou caminhos pessoais).
