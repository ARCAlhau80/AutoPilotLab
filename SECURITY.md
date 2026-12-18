# Security Policy

## Princípios obrigatórios

- Nenhum segredo (`API key`, token, senha) deve ser commitado. Use `.env` local (ignorado pelo Git) ou variáveis de ambiente; `.env.example` contém apenas placeholders.
- Caminhos de arquivo são relativos ao workspace e confinados por `resolve_workspace_path`. Caminhos absolutos, `..` e symlinks que escapam do workspace são bloqueados.
- URLs são validadas (apenas `http/https`, sem credenciais embutidas) e hosts privados/loopback são bloqueados por padrão (anti-SSRF), configurável apenas para aulas locais via `AUTOPILOT_ALLOW_PRIVATE_URLS=true`.
- Logs e respostas de erro são sanitizados por `redact_text`/`safe_error_message` (remove segredos e caminhos pessoais).
- PDF é somente leitura; o executor nunca sobrescreve `.pdf`.
- `--dry-run` não executa efeitos colaterais (escrita, navegador, desktop).
- A API não expõe stack traces; exceções não tratadas retornam mensagem genérica.

## Reportar vulnerabilidades

Abra uma issue privada em **Security → Report a vulnerability** no repositório do GitHub. Inclua passos de reprodução, impacto e versão afetada, sem anexar segredos reais.
