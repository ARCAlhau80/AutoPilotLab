---
name: graph-bug-investigation
description: >-
  Investigação estruturada de bugs com metodologia de causa raiz comprovada (5 Whys,
  Fishbone, Differential Debugging, Scientific Method). Use esta skill SEMPRE que o
  usuário reportar um bug, erro, comportamento inesperado, falha em teste, crash, ou
  qualquer coisa que "não deveria acontecer" — mesmo que o usuário não use a palavra
  "bug" explicitamente. Inclui frases como: "por que está falhando?", "quebrou de
  repente", "não entendo esse erro", "antes funcionava", "o teste está passando mas
  não deveria", "algo está errado com X". Cobre desde erros de runtime até bugs
  lógicos sutis, regressões e comportamentos não-determinísticos. Aplica a
  metodologia certa para o tipo de bug: 5 Whys para bugs lógicos, Bisect para
  regressões, Fishbone para bugs com múltiplas causas possíveis.
---


# Bug Investigator — Causa Raiz Primeiro, Sintoma Depois

Toda investigação termina com uma causa raiz identificada, uma correção no lugar
certo, e um teste que teria detectado o bug.

See also: `[[effective-debugging]]`, `[[pragmatic-programmer]]`

---

## Fase 0 — Triage

| Pergunta | Por quê importa |
|----------|-----------------|
| **O que está acontecendo?** (sintoma, stack trace) | Evita investigar o bug errado |
| **O que deveria acontecer?** | Define critério de sucesso |
| **Quando começou / é reproduzível?** | Separa regressão de bug latente |
| **O que mudou?** (código, config, deps, dados) | Ponto de partida do Differential Debugging |

Se não der para reproduzir → adicione logs e force a reprodução antes de continuar.

---

## Escolha da Metodologia

```
Bug é REGRESSÃO? → Bisect / Differential Debugging  ►  seção A
  NÃO → Múltiplas causas (>3 hipóteses)? → Fishbone  ►  seção B
            NÃO → 5 Whys  ►  seção C
```

Qualquer metodologia pode ser combinada com Scientific Method (seção D).

---

## Seção A — Bisect / Differential Debugging

1. **Confirme o baseline** — última vez que funcionou. Use `git bisect` se necessário.
2. **Compare o diff** — `git diff <bom>..<ruim> -- <arquivo>`
3. **Isole a mudança** — reverta uma mudança de cada vez se o diff for grande.
4. **5 Whys na mudança** — a mudança pode ser sintoma de um problema de design maior.
5. **Escreva o teste de regressão ANTES do fix** (seção F).

**Pergunta-chave:** "Qual mudança mínima, se revertida, faz o bug desaparecer?"

---

## Seção B — Fishbone / Ishikawa

Categorias: CÓDIGO · DADOS · DEPENDÊNCIAS · AMBIENTE · CONCORRÊNCIA · CONFIGURAÇÃO

**Passos:**
1. Liste hipóteses em cada categoria (brainstorm puro).
2. Ordene por probabilidade com base nas evidências.
3. Teste a mais provável de cada categoria antes de descartar as outras.
4. Use Scientific Method (seção D) para validar cada hipótese.

**Regra:** não descarte uma categoria por parecer improvável.

---

## Seção C — 5 Whys

```
SINTOMA → Why 1 → Why 2 → Why 3 → Why 4 → Why 5 → CAUSA RAIZ → AÇÃO
```

**Critérios para parar:** decisão de design / ausência de teste (causa real);
respostas circulares → use Fishbone; fato imutável → a causa raiz é uma camada acima.

---

## Seção D — Scientific Method

```
1. HIPÓTESE:    "O bug é causado por X"
2. PREDIÇÃO:    "Se X, ao fazer Y deveria acontecer Z"
3. EXPERIMENTO: Execute Y isolado (minimal reproduction)
4. OBSERVAÇÃO:  O que realmente aconteceu?
5. CONCLUSÃO:   Confirmado / refutado → próxima hipótese ou fix
```

---

## Seção E — Investigation Budget (30-min Rule)

| Fase | Limite | Se atingir |
|------|--------|-----------|
| Triage + escolha de método | 10 min | Peça mais dados ao usuário |
| Teste de uma hipótese | 30 min | Abandone; registre o que foi eliminado; escolha nova hipótese |
| Investigação total sem progresso | 90 min | Escale: pair debugging, rubber duck (seção G), bisect forçado |

**Regra:** sem evidência em 30 min = hipótese errada ou dados insuficientes.
Abandone e reconstrua o mapa de suspeitos do zero.

> "SELECT isn't broken." — Hunt & Thomas. Quando um bug parece impossível, verifique
> suas suposições sobre o ambiente antes de assumir que a lib está errada.

---

## Seção F — Regression Test First

Quando a causa raiz estiver identificada:

```
1. Escreva o teste → RED (falha pelo motivo correto)
2. Aplique o fix   → GREEN
3. Rode a suite    → sem regressões
```

Um teste escrito ANTES do fix captura o comportamento exato quebrado. Um teste
escrito depois valida a implementação, não o comportamento esperado. `[[effective-debugging]]` Item 42.

---

## Seção G — Rubber Duck (triage estruturado)

Use quando preso por mais de 15 minutos, antes de abrir o debugger.

1. Explique o bug em voz alta como se fosse para alguém que não conhece o código.
2. Descreva cada assunção implícita.
3. Indique o ponto exato onde o real diverge do esperado.

A maioria dos bugs é encontrada na etapa 2. `[[effective-debugging]]` Item 39.

---

## Seção H — Non-Deterministic Bug Playbook

```
ISOLE  → ambiente fixo · seed fixo · clock injetado · sem printf no caminho crítico
MINIMIZE → menor código que ainda manifesta o bug · descarte threads desnecessárias
FORCE  → stress test · chaos injection (sleeps aleatórios) · deterministic replay (rr)
         · ThreadSanitizer (-fsanitize=thread) para races
```

`[[effective-debugging]]` Items 61–63. Bug de concorrência sem teste é bug que volta.

---

## Seção I — Elimination Checklist

Antes de assumir que o bug está onde parece:

- [ ] Acontece sem cache? (limpe e reinicie)
- [ ] Acontece com dados frescos? (recrie fixtures)
- [ ] Acontece num branch limpo? (descarte mudanças não relacionadas)
- [ ] Acontece no ambiente mínimo? (reproduza fora do framework)
- [ ] Versão da lib/runtime é a esperada? (`node --version`, `pip show`)
- [ ] Variáveis de ambiente corretas? (`.env` pode ter valor antigo)
- [ ] Comportamento consistente entre runs? (se não → seção H)
- [ ] Você leu a mensagem de erro completa, incluindo o stack trace inteiro?

---

## Fase de Correção

1. Corrija na causa raiz, não no sintoma.
2. Escreva o teste primeiro (seção F).
3. Busque manifestações similares pelo padrão, não pelo sintoma.

---

## Anti-padrões

- Correção esperançosa — mudar algo sem hipótese e ver se funciona
- Symptom patching — `try/catch` em torno do erro sem investigar
- Cargo cult debug — copiar Stack Overflow sem entender se se aplica
- Viés de confirmação — testar apenas hipóteses que confirmam o que já acredita
- Fix sem teste — corrigir sem garantir que o bug não volta
- Shotgun debugging — mudanças aleatórias até algo funcionar

---

## Formato de saída

```
## Triage
Sintoma / Esperado / Reproduzível / Contexto de mudança

## Investigação ([metodologia])
[5 Whys / Fishbone / Bisect aplicado]

## Causa Raiz
[Uma frase: "O bug existe porque X, que acontece quando Y"]

## Correção
[Mudança exata no código]

## Verificação
[Teste que valida o fix + resultado]

## Prevenção
[O que mudamos para não ocorrer de novo]
```

**Remember:** every implementation's output to the external agent must be JSON, so it can use `--select` to reduce output→input and close the agentic loop.
