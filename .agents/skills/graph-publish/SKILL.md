---
name: graph-publish
description: Pipeline de release completo — security gate, bump, 5 bundles offline + SHA256, GitHub Release, site + server deploy
trigger: /graph-publish
phases: [DEPLOY]
category: release
tools_used: [npm audit, npm run build, pack:offline, gh release, rsync, ssh, agf memory]
tokens: ~1200
---


# graph-publish

Pipeline completo para publicar uma nova versão do agf: segurança → bump → bundles → 3 repos → GitHub Release → servidor.

> ⚠️ Este skill contém configurações de infraestrutura específicas deste projeto (servidor, paths, SSH key).
> Fica em `.agents/skills/` — não vai para o bundle offline nem para o npm.

## Quando usar

- Há commits `feat:` ou `fix:` acumulados no `main` prontos para release
- `/graph-publish` ou "publicar nova versão", "fazer release", "deploy nova versão"

## Semver Decision Table

| Commit type | Version bump | Example |
|-------------|-------------|---------|
| `feat:` — new capability, backward-compatible | **minor** (0.x.0) | 0.18.0 → 0.19.0 |
| `fix:` — bug fix, no API change | **patch** (0.0.x) | 0.18.0 → 0.18.1 |
| `feat!:` or `BREAKING CHANGE:` footer | **major** (x.0.0) | 0.18.0 → 1.0.0 |
| `chore:` / `docs:` / `refactor:` alone | **no bump** — not a release trigger | — |

When `feat:` and `fix:` coexist since the last tag, the highest-priority rule wins (minor beats patch).

## Security Gate Criteria

All three checks must be **green** before proceeding past Step 0:

| Check | Command | Pass condition |
|-------|---------|---------------|
| Vulnerability scan | `npm audit --json` | Zero `critical` or `high` severities |
| Secrets scan | `git secrets --scan` or `trufflehog git file://.` | Zero findings |
| License compliance | `npx license-checker --onlyAllow 'MIT;ISC;Apache-2.0;BSD-2-Clause;BSD-3-Clause'` | Zero forbidden licenses |

Dev-only `moderate` (e.g. `esbuild`, `intelephense`) are acceptable. If any check fails, stop and fix before bumping.

See `[[humble-continuous-delivery]]` ch4 for deployment pipeline gate theory: gates exist to stop bad builds early, not to slow down good ones.

## Rollback Protocol

If the pipeline fails **after** Step 5 (version already bumped and pushed), execute in order:

1. **Identify last good tag**: `git describe --tags --abbrev=0 HEAD~1`
2. **Revert version bump commit**: `git revert <bump-commit-sha> --no-edit && git push origin main`
3. **Delete the GitHub Release** (if created): `gh release delete vNEW_VERSION --repo <GITHUB_ORG>/graph-flow-skills --yes`
4. **Delete the tag** (if pushed): `git push origin :refs/tags/vNEW_VERSION` and `cd ../graph-flow-skills && git push origin :refs/tags/vNEW_VERSION`

After rollback, diagnose root cause before re-running the pipeline. Do not re-run immediately. See `[[swe-at-google]]` — rollbacks still require review; never skip the investigation step.

## Configuração inicial

No início da sessão, determine e confirme as variáveis:

```bash
# Detecta versão atual (OLD_VERSION)
node -p "require('./package.json').version"

# Define NEW_VERSION com base nos commits desde a última tag:
git log $(git describe --tags --abbrev=0)..HEAD --oneline | grep -E "^[a-f0-9]+ (feat|fix):"
# feat: → minor bump · fix: → patch bump
```

Substitua `NEW_VERSION` e `OLD_VERSION` em todos os comandos abaixo.

---

## Constantes fixas

```
SSH_KEY   = ~/.ssh/<SSH_KEY>
SERVER    = deploy@<DEPLOY_HOST>
APP_PATH  = /opt/graph-flow
DIST_DIR  = dist-offline/
GH_REPO   = <GITHUB_ORG>/graph-flow-skills
CLOUD_FLOW = ../graph-cloud-flow
SKILLS    = ../graph-flow-skills
```

---

## Fluxo

```
audit fix → bump → build → test:blast → bundles(5) → sha256(5) → commit agf →
update cloud-flow(3 arquivos) → commit cloud-flow → update skills(2 arquivos) →
commit + tag skills → gh release create (10 assets) → rsync + build + pm2 → verify(4)
```

---

## Passos

### 0. Security gate

```bash
cd /path/to/agent-graph-flow
npm audit fix
npm run typecheck     # 0 erros
npm run test:blast    # 0 falhas
```

Se `npm audit fix` reportar HIGH/CRITICAL remanescentes: investigar antes de prosseguir.
Dev-only deps com moderate (ex: `esbuild`, `intelephense`) são aceitáveis.

---

### 1. Bump de versão

Editar **dois arquivos**:

```bash
# package.json — trocar "version": "OLD_VERSION" → "NEW_VERSION"
# .release-please-manifest.json — trocar ".": "OLD_VERSION" → ".": "NEW_VERSION"
```

---

### 2. Build

```bash
npm run build         # compila dist/
npm run typecheck     # confirma 0 erros
```

---

### 3. Bundles offline (5 plataformas)

```bash
# 1. darwin-arm64 (nativo, usa a máquina atual)
npm run pack:offline

# 2. darwin-x64 (cross-compile)
node scripts/pack-offline.mjs --target-platform darwin --target-arch x64

# 3. linux-x64 (cross-compile)
node scripts/pack-offline.mjs --target-platform linux --target-arch x64

# 4. win32-x64 (cross-compile)
node scripts/pack-offline.mjs --target-platform win32 --target-arch x64

# 5. win32-arm64 (cross-compile)
node scripts/pack-offline.mjs --target-platform win32 --target-arch arm64
```

Resultado esperado em `dist-offline/`:
- `agf-offline-darwin-arm64-NEW_VERSION.tgz`
- `agf-offline-darwin-x64-NEW_VERSION.tgz`
- `agf-offline-linux-x64-NEW_VERSION.tgz`
- `agf-offline-win32-x64-NEW_VERSION.tgz`
- `agf-offline-win32-arm64-NEW_VERSION.tgz`

Linux-arm64 não tem bundle — marcar como `available: false` em `releases/page.tsx`.

---

### 4. SHA256 checksums

```bash
cd dist-offline
for f in agf-offline-*-NEW_VERSION.tgz; do
  shasum -a 256 "$f" > "$f.sha256"
done
cd ..
```

Verificar: `ls -1 dist-offline/*NEW_VERSION*` deve mostrar 10 arquivos (5 `.tgz` + 5 `.sha256`).

**SHA256 consumer verification command** (document in release notes):
```bash
shasum -a 256 -c agf-offline-darwin-arm64-NEW_VERSION.tgz.sha256
# Expected: agf-offline-darwin-arm64-NEW_VERSION.tgz: OK
```

---

### 5. Commit agent-graph-flow

```bash
git add package.json .release-please-manifest.json
git commit -m "chore: bump version to NEW_VERSION"
git push origin main
```

---

### 6. Atualizar graph-cloud-flow

Em `../graph-cloud-flow`, editar **3 arquivos**:

**`public/install.sh`** — trocar `VERSION="OLD_VERSION"` → `VERSION="NEW_VERSION"`:
```
VERSION="NEW_VERSION"
```

**`public/install.ps1`** — trocar `$Version = 'OLD_VERSION'` → `$Version = 'NEW_VERSION'`:
```
$Version = 'NEW_VERSION'
```

**`app/releases/page.tsx`** — atualizar:
```tsx
const VERSION  = 'NEW_VERSION';
const REL_DATE = 'Mmm DD, YYYY';  // data do release (ex: "Jun 19, 2026")
```

Verificar também:
- `size` de cada bundle: `ls -lh dist-offline/*NEW_VERSION.tgz` 
- `available: true` para plataformas geradas; `available: false` para linux-arm64
- `GH_BASE` url usa `${VERSION}` automaticamente — não precisa mudar

---

### 7. Commit graph-cloud-flow

```bash
cd ../graph-cloud-flow
git add public/install.sh public/install.ps1 app/releases/page.tsx
git commit -m "chore: bump agf to NEW_VERSION — install scripts and releases page"
git push origin main
cd -
```

---

### 8. Atualizar graph-flow-skills

Em `../graph-flow-skills`, editar **2 arquivos** (SHA256 verification já implementado — só bump de versão):

**`install.sh`** — linha com `VERSION="${AGF_VERSION:-OLD_VERSION}"`:
```bash
VERSION="${AGF_VERSION:-NEW_VERSION}"
```
Também atualizar comentário no topo: `AGF_VERSION=OLD_VERSION` → `AGF_VERSION=NEW_VERSION`.

**`install.ps1`** — linha com `$Version = if ... { "OLD_VERSION" }`:
```powershell
$Version = if ($env:AGF_VERSION) { $env:AGF_VERSION } else { "NEW_VERSION" }
```
Também atualizar comentário no topo: `$env:AGF_VERSION = "OLD_VERSION"` → `$env:AGF_VERSION = "NEW_VERSION"`.

---

### 9. Commit + tag + push graph-flow-skills

```bash
cd ../graph-flow-skills
git add install.sh install.ps1
git commit -m "chore: bump agf to NEW_VERSION"
git tag vNEW_VERSION
git push origin main --tags
cd -
```

---

### 10. GitHub Release

```bash
DIST=dist-offline
VER=NEW_VERSION

gh release create "v${VER}" \
  --repo <GITHUB_ORG>/graph-flow-skills \
  --title "agf v${VER}" \
  --notes "## agf ${VER}

<!-- Preencher com highlights dos commits desde a versão anterior -->

### Instalação rápida
\`\`\`bash
# macOS/Linux
curl -fsSL https://graph-flow.cloud/install.sh | bash
# Windows (PowerShell)
irm https://graph-flow.cloud/install.ps1 | iex
\`\`\`" \
  "${DIST}/agf-offline-darwin-arm64-${VER}.tgz" \
  "${DIST}/agf-offline-darwin-arm64-${VER}.tgz.sha256" \
  "${DIST}/agf-offline-darwin-x64-${VER}.tgz" \
  "${DIST}/agf-offline-darwin-x64-${VER}.tgz.sha256" \
  "${DIST}/agf-offline-linux-x64-${VER}.tgz" \
  "${DIST}/agf-offline-linux-x64-${VER}.tgz.sha256" \
  "${DIST}/agf-offline-win32-x64-${VER}.tgz" \
  "${DIST}/agf-offline-win32-x64-${VER}.tgz.sha256" \
  "${DIST}/agf-offline-win32-arm64-${VER}.tgz" \
  "${DIST}/agf-offline-win32-arm64-${VER}.tgz.sha256"
```

Esperado: URL `https://github.com/<GITHUB_ORG>/graph-flow-skills/releases/tag/vNEW_VERSION`

---

### 11. Deploy no servidor

```bash
# Rsync do site (sem node_modules e .next)
rsync -avz --exclude 'node_modules' --exclude '.next' \
  -e "ssh -i ~/.ssh/<SSH_KEY>" \
  ../graph-cloud-flow/ \
  deploy@<DEPLOY_HOST>:/opt/graph-flow/

# Upload dos bundles 0.18.0 para o servidor
scp -i ~/.ssh/<SSH_KEY> \
  dist-offline/agf-offline-*-NEW_VERSION.tgz \
  dist-offline/agf-offline-*-NEW_VERSION.tgz.sha256 \
  deploy@<DEPLOY_HOST>:/opt/graph-flow/public/releases/

# Build + restart remoto
ssh -i ~/.ssh/<SSH_KEY> deploy@<DEPLOY_HOST> "
  set -e
  cd /opt/graph-flow
  npm ci --prefer-offline
  npm run build
  cp -r .next/static .next/standalone/.next/static
  cp -r public .next/standalone/public
  pm2 restart graph-flow
"
```

Nginx serve bundles via alias: `/opt/graph-flow/.next/standalone/public/releases/`

---

### 12. Verificação pós-deploy

```bash
VER=NEW_VERSION

# 1. install.sh serve versão correta
curl -s https://graph-flow.cloud/install.sh | grep ^VERSION=
# Esperado: VERSION="NEW_VERSION"

# 2. Bundle acessível no servidor
curl -sI "https://graph-flow.cloud/releases/agf-offline-darwin-arm64-${VER}.tgz" | head -1
# Esperado: HTTP/2 200

# 3. Site online
curl -s -o /dev/null -w "%{http_code}" https://graph-flow.cloud
# Esperado: 200

# 4. GitHub Release com assets
gh release view "v${VER}" --repo <GITHUB_ORG>/graph-flow-skills --json assets --jq '.assets[].name' | sort
# Esperado: 10 arquivos (5 .tgz + 5 .sha256)
```

---

## Exit criteria

- [ ] `npm audit` zero HIGH/CRITICAL
- [ ] `dist-offline/` tem 5 `.tgz` + 5 `.sha256` com `NEW_VERSION`
- [ ] `agent-graph-flow`: `package.json` + manifest commitados e pushados
- [ ] `graph-cloud-flow`: install.sh, install.ps1, releases/page.tsx commitados e pushados
- [ ] `graph-flow-skills`: install.sh, install.ps1 commitados, tag `vNEW_VERSION` pushada
- [ ] GitHub Release `vNEW_VERSION` com 10 assets
- [ ] `curl https://graph-flow.cloud/install.sh | grep VERSION` → `NEW_VERSION`
- [ ] Bundles no servidor: HTTP 200
- [ ] PM2 status: `online`

**Remember:** every implementation's output to the external agent must be JSON, so it can use `--select` to reduce output→input and close the agentic loop.

## Salvar memória

```bash
agf memory write publish-NEW_VERSION --content "v${VER} publicado em $(date +%Y-%m-%d). Bundles: darwin-arm64/x64, linux-x64, win32-x64/arm64. GitHub Release: <GITHUB_ORG>/graph-flow-skills/releases/tag/vNEW_VERSION"
```

## Related Skills

- `[[humble-continuous-delivery]]` — deployment pipeline gates, Blue-Green rollback, release vs. deploy distinction
- `[[swe-at-google]]` — rollbacks require review, build once deploy many, automated upgrades

Loop: publicado → próximo: graph-listening (retrospectiva + seed do próximo ciclo).
