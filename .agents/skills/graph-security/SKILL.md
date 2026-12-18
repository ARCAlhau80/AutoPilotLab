---
name: graph-security
description: Security audit (OWASP / STRIDE / secrets)
triggers:
  - graph-security
version: 2.0.0
author: auto-generated
date: 2026-06-21
category: REVIEW
phase: REVIEW
tokens: ~566
phases: [REVIEW, DEPLOY]
---

<!-- shared:principles,errors -->

# graph-security

Security + dependency audit. OWASP Top 10, STRIDE, secrets scan, SBOM, license, supply chain.

## When
- Before DEPLOY — security gate mandatory
- After IMPLEMENT for auth, input handling, file I/O features
- `$graph-security` or "security audit", "check vulnerabilities", "dependency audit"

## Flow
```
npm audit → OWASP → secrets scan → STRIDE → input validation → path traversal → [deps: license → freshness → SBOM → supply chain] → report → agf memory write
```

## Steps

### 1. Dependency Vuln Scan
`npm audit --audit-level=high` — count CVEs by severity; flag no-fix packages.

**CVE Remediation SLA** (from [[swe-at-google]] Ch18/Ch23 gate policy):
| Severity | Action | Deadline |
|----------|--------|----------|
| Critical | Block deploy immediately | Fix before any merge |
| High | Fix required | Within 24 hours |
| Medium | Scheduled fix | Next sprint |
| Low | Backlog | Track in issues |

### 2. OWASP Top 10
| # | Category | Check |
|---|----------|-------|
| A01 | Broken Access Control | Auth guards on all routes? |
| A02 | Cryptographic Failures | Sensitive data in plaintext? |
| A03 | Injection | SQL/string interpolation in queries? |
| A04 | Insecure Design | Threat model? Input validation? |
| A05 | Misconfiguration | Security headers? Debug off? |
| A06 | Vulnerable Components | npm audit passed? |
| A07 | Auth Failures | Password strength? Rate limiting? |
| A08 | Integrity Failures | CI/CD supply chain? Checksums? |
| A09 | Logging & Monitoring | Audit trail? Alerts? |
| A10 | SSRF | URL fetching validates hosts? |

### 3. Secrets Detection
Run all three passes:
```bash
git secrets --scan
trufflehog filesystem .
grep -rn "sk-\|pk-\|ghp_\|gho_\|BEGIN.*PRIVATE KEY\|[A-Za-z0-9+/]{40,}" . \
  --include="*.ts" --include="*.js" --include="*.env*" --exclude-dir=node_modules
```
Patterns to flag: `(sk-|pk-|ghp_|gho_)`, `BEGIN.*PRIVATE KEY`, base64 blobs ≥ 40 chars, connection strings with embedded credentials.

### 4. STRIDE Binary Checklist
Each row requires Y/N — not open questions. (From [[pragmatic-programmer]] Tip 31: make implicit assumptions explicit.)
| Threat | Property | Y/N Check |
|--------|----------|-----------|
| Spoofing | Authentication | Is identity verified before every privileged action? |
| Tampering | Integrity | Are all writes validated and signed/checksummed? |
| Repudiation | Non-repudiation | Does an immutable audit log cover every critical action? |
| Info Disclosure | Confidentiality | Are logs, errors, and responses scrubbed of secrets? |
| Denial of Service | Availability | Is rate limiting enforced at every public entry point? |
| Elevation of Privilege | Authorization | Is privilege escalation blocked at the data layer? |

Any N = finding. All six must be Y to pass.

### 5. Input Validation
User input sanitization, XSS (escaping), SQL injection (parameterized queries), file upload (type/size/path traversal).

### 6. Path Traversal
Grep `path.join`, `path.resolve`, `fs.readFile` with user input. Flag vulns.

### 7. License Compliance
`npx license-checker --summary`. Allow: MIT, Apache-2.0, ISC, BSD-2/3. Deny: GPL (if incompatible), unlicensed, unauthorized proprietary.

### 8. Dependency Freshness
Score: latest 100, 1 major behind 70, 2+ behind 20, unmaintained 0. Target avg ≥ 70.

### 9. SBOM
`agf insights` — SPDX or CycloneDX. Include package, version, license, deps.

### 10. Supply Chain Defense
Four mandatory rules (from [[swe-at-google]] Ch18/Ch21 — One-Version Rule + hermetic builds):
1. **Pin versions**: exact versions in lockfile; no `"1.+"` or `"latest"` ranges in production deps.
2. **SBOM present**: generated SBOM includes package, version, license, hash for every dependency.
3. **Hermetic build check**: CI build must not fetch from the internet at build time; all deps resolved from lockfile.
4. **Maintainer risk**: flag packages with a single maintainer and no recent activity (unmaintained + typosquatting risk).

Also check: dependency confusion (private package names published to public npm), transitive dep with no owner on file.

### 11. Security Debt Policy
From [[pragmatic-programmer]] Tip 4 (Broken Windows): known security issues must be fixed or formally documented — never silently ignored.

Decision rule:
- **Fix it now** if severity is Critical or High (see CVE SLA above).
- **Document it** if Medium or Low: open a tracked issue with severity, description, affected surface, and mitigation plan. A comment in code pointing to the issue is required.
- **Never ignore**: undocumented known vulnerabilities are Broken Windows — they signal "nobody cares" and accelerate further decay.

## Exit
- [ ] npm audit: no Critical/High CVEs unaddressed
- [ ] OWASP Top 10 checklist complete
- [ ] 0 exposed secrets
- [ ] STRIDE binary checklist: all 6 = Y
- [ ] Supply chain: versions pinned, SBOM generated, maintainer risk assessed
- [ ] Security debt: all known issues fixed or formally tracked
- [ ] Report saved via `agf memory write`

Loop: security clean → next: graph-review.

**Remember:** every implementation's output to the external agent must be JSON, so it can use `--select` to reduce output→input and close the agentic loop.
