---
name: graph-cloud-flow-deploy
description: >-
  Faz o deploy do projeto graph-cloud-flow (graph-flow.cloud) no servidor de produção
  em deploy@<DEPLOY_HOST>. Use sempre que o usuário quiser "deployar", "publicar",
  "subir para produção", "fazer deploy", "atualizar o site", "push para o servidor",
  "publicar as mudanças" — mesmo que não diga "graph-cloud-flow" ou "skill" explicitamente.
  Cobre o pipeline completo: testes → build → rsync → build remoto → pm2 restart → verificação.
  Também cobre diagnóstico e correção de problemas de SSH, PM2, e build remoto.
---


# Deploy — graph-cloud-flow (graph-flow.cloud)

Pipeline completo de deploy do site Next.js 14 para o servidor de produção.

## Info do servidor

| Campo     | Valor                              |
|-----------|-------------------------------------|
| Host      | `deploy@<DEPLOY_HOST>`             |
| Diretório | `/var/www/graph-cloud-flow`         |
| Processo  | `graph-flow` (PM2, id 6)            |
| Porta     | `8830`                              |
| SSH alias | `graph-cloud-flow-prod` (ver abaixo)|

## Passo 0 — Verificar conectividade SSH

Antes de qualquer coisa, teste a conexão:

```bash
ssh -o ConnectTimeout=8 -o BatchMode=yes deploy@<DEPLOY_HOST> echo "ok" 2>&1
```

**Se retornar `Permission denied (publickey)` → siga o bloco de diagnóstico SSH abaixo.**

Se retornar `ok` → pule direto para o Passo 1.

---

### Diagnóstico e correção de SSH

O `~/.ssh/config` não tem entrada para este servidor. Tente as chaves disponíveis uma a uma:

```bash
for KEY in ~/.ssh/id_ed25519 ~/.ssh/<SSH_KEY_2> ~/.ssh/<SSH_KEY>; do
  echo -n "Testando $KEY: "
  ssh -i "$KEY" -o ConnectTimeout=5 -o BatchMode=yes -o StrictHostKeyChecking=no \
    deploy@<DEPLOY_HOST> echo "ok" 2>&1
done
```

Quando encontrar a chave que retorna `ok`, adicione-a ao `~/.ssh/config` para uso automático:

```bash
cat >> ~/.ssh/config << 'EOF'

Host graph-cloud-flow-prod
    HostName <DEPLOY_HOST>
    User deploy
    IdentityFile ~/.ssh/<CHAVE_QUE_FUNCIONOU>
    IdentitiesOnly yes
    ServerAliveInterval 30
EOF
```

Substitua `<CHAVE_QUE_FUNCIONOU>` pela chave que retornou `ok`. **A chave atual confirmada é `~/.ssh/<SSH_KEY>`** (já está em `~/.ssh/config`). Reconfirme:

```bash
ssh graph-cloud-flow-prod echo "conectado"
```

---

## Passo 1 — Rodar os testes de acessibilidade

Aborte o deploy se qualquer teste falhar.

```bash
cd $HOME/projects/graph-cloud-flow && npm run test:a11y
```

## Passo 2 — Build local de validação

Garante que TypeScript e Next.js estão limpos antes de enviar.

```bash
npm run build
```

## Passo 3 — Sincronizar arquivos com o servidor

```bash
rsync -avz --exclude='node_modules' --exclude='.next' --exclude='.git' \
  $HOME/projects/graph-cloud-flow/ \
  graph-cloud-flow-prod:/var/www/graph-cloud-flow/
```

> Se o alias SSH ainda não estiver configurado, use `deploy@<DEPLOY_HOST>` no lugar de `graph-cloud-flow-prod` e adicione `-i ~/.ssh/<chave>` antes do endereço no rsync: `rsync -avz -e "ssh -i ~/.ssh/<chave>" ...`

## Passo 4 — Build remoto + restart PM2

```bash
ssh graph-cloud-flow-prod "
  cd /var/www/graph-cloud-flow &&
  npm ci &&
  npm run build &&
  pm2 restart graph-flow
"
```

## Passo 5 — Verificar saúde pós-deploy

```bash
ssh graph-cloud-flow-prod "pm2 status graph-cloud-flow && curl -s -o /dev/null -w '%{http_code}' http://localhost:8830/"
```

Esperado: processo `online` + HTTP `200`.

## Passo 6 — Smoke test em produção

```bash
curl -I https://graph-flow.cloud/ 2>&1 | head -5
```

---

## Fluxo feliz (resumo)

```bash
cd $HOME/projects/graph-cloud-flow

# 1. testes
npm run test:a11y

# 2. build local
npm run build

# 3. sync
rsync -avz --exclude='node_modules' --exclude='.next' --exclude='.git' \
  ./ graph-cloud-flow-prod:/var/www/graph-cloud-flow/

# 4. build + restart remoto
ssh graph-cloud-flow-prod "cd /var/www/graph-cloud-flow && npm ci && npm run build && pm2 restart graph-flow"

# 5. verificar
ssh graph-cloud-flow-prod "pm2 status graph-cloud-flow && curl -s -o /dev/null -w '%{http_code}' http://localhost:8830/"
```

---

## Troubleshooting

| Sintoma | Causa provável | Solução |
|---------|----------------|---------|
| `Permission denied (publickey)` | Chave SSH não configurada | Seguir Passo 0 acima |
| `rsync: connection unexpectedly closed` | SSH falhou antes do rsync | Testar SSH primeiro |
| `npm run build` falha no servidor | Dependências desatualizadas | Rodar `npm ci` antes |
| `pm2: Process or Namespace not found` | Processo não existe | `ssh graph-cloud-flow-prod "cd /var/www/graph-cloud-flow && npm ci && npm run build && pm2 start npm --name graph-flow -- run start -- -p 8830"` |
| HTTP 502/503 após restart | Build levou mais tempo | Aguardar 10s e testar de novo |
| `Error: Cannot find module '.next'` | Build não rodou no servidor | Garantir que `npm run build` rodou após o rsync |

## Economy

**Remember:** every implementation's output to the external agent must be JSON, so it can use `--select` to reduce output→input and close the agentic loop.
