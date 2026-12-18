# Project Intake - AutoPilotLab

## Resumo do negocio

- Tipo: cli-tool
- Problema: Ferramenta educacional de automação RPA híbrida (leitores/escritores de arquivos como Excel, TXT, Markdown, CSV, JSON e PDF + Playwright + PyAutoGUI) orquestrada por linguagem natural via LLM local (KingIA/Ollama) ou externo (OpenAI/OpenRouter), para treinar equipes a transformar instruções manuais em fluxos automatizados seguros.
- Entrada: Instrução em linguagem natural referenciando arquivos de qualquer formato suportado (ex.: .xlsx, .txt, .md, .csv, .pdf, .json), URLs/ações web e saída desejada, além da configuração de LLM via .env.
- Saida: Plano JSON validado pelo LLM, execução modular por adapters (documento, Playwright, PyAutoGUI), artefato atualizado/gerado no formato solicitado e log didático com status por etapa.
- Restricoes: Não acoplar o núcleo ao Excel; usar DocumentAdapter por extensão/formato; suportar --dry-run; manter pyautogui.FAILSAFE = True; alternar entre LLM local e externo apenas por .env (base_url OpenAI-compatible).

## Recomendacao da Factory

- Stack recomendada: FastAPI (Python)
- Motivo: Melhor opcao para MVP de microservico JSON com entrega rapida e baixo atrito.
- Arquitetura: CLI + Command Handler + Service Layer + Output Formatter
- Patterns: command-pattern, service-pattern, strategy-pattern
- Riscos: Validacao de argumentos; Tratamento de erros e exit codes; Logging estruturado; Compatibilidade de SO
- Agentes iniciais: ARCHITECT, BACKEND, QA, OBSERVABILITY, KNOWLEDGE

## Consulta local

- Nenhum match relevante encontrado no bootstrap inicial.
