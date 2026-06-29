# Exercício 3.1 — Structured Output e Verificações Determinísticas

**Papel:** Desenvolvedor  
**Tópico:** Harness Engineering  
**Ferramentas usadas:** GitHub Copilot (geração inicial do schema e do validator) + Claude (code review)

---

## 1. Schema Zod do Structured Output

Gerado com Copilot a partir da instrução:  
*"Crie o schema Zod para o structured output do assistente NovaTech com campos: answer, source_document, confidence_score"*

**Versão inicial gerada pelo Copilot:**

```typescript
const assistantResponseSchema = z.object({
  answer: z.string().min(1),
  source_document: z.string().optional(),   // BUG: campo opcional não garante o guardrail 1
  confidence_score: z.number(),              // BUG: aceita qualquer número, sem limite [0,1]
});
// Sem .strict() — aceita campos extras silenciosamente
```

**Versão final (após code review com Claude — ver seção 3):**

```typescript
export const assistantResponseSchema = z
  .object({
    answer: z.string().min(1),
    source_document: z.string().min(1),   // obrigatório — Guardrail 1
    confidence_score: z.number().min(0).max(1),
  })
  .strict(); // rejeita campos extras que o modelo não deveria incluir
```

---

## 2. Código: `response-validator.ts`

Arquivo: `cenario-3/novatech-assistant/src/services/response-validator.ts`

**Versão inicial gerada pelo Copilot** (antes do code review):

```typescript
import { z } from 'zod';
import { logger } from '../shared/logger.js';

const assistantResponseSchema = z.object({
  answer: z.string().min(1),
  source_document: z.string().optional(),
  confidence_score: z.number(),
});

// Guardrail 2 — versão simplificada do Copilot
const isDangerousReturn = (answer: string) =>
  /carga perigosa.*devolução/i.test(answer);  // BUG: regex muito restrita

export function validateResponse(rawResponse: unknown) {
  const parsed = assistantResponseSchema.safeParse(rawResponse);
  if (!parsed.success) {
    logger.warn('Response rejected');
    return { valid: false, response: SAFE_DEFAULT };
  }

  const response = parsed.data;

  if (isDangerousReturn(response.answer)) {
    logger.error('Response blocked');
    return { valid: false, response: SAFE_DEFAULT };
  }

  return { valid: true, response };
}
```

**Versão final corrigida:** ver arquivo `.../src/services/response-validator.ts`

---

## 3. Code Review com Claude — Problemas Identificados e Correções

### Problema 1: Schema aceita campos extras (ausência de `.strict()`)

**Trecho problemático:**
```typescript
const assistantResponseSchema = z.object({ ... });
// sem .strict()
```

**Por que é um problema:**  
Sem `.strict()`, o Zod ignora campos adicionais na resposta do modelo. Se o LLM incluir campos não esperados (`reasoning`, `raw_chunks`, etc.), eles passam para o resto do pipeline sem validação. Num sistema de governança, campos inesperados são um sinal de comportamento fora do esperado — não devem ser silenciados.

**Correção:**
```typescript
.strict() // adicionado — rejeita qualquer campo não declarado no schema
```

---

### Problema 2: `source_document` como campo opcional

**Trecho problemático:**
```typescript
source_document: z.string().optional()
```

**Por que é um problema:**  
O Guardrail 1 diz explicitamente: *"Toda resposta DEVE conter `source_document` — se não tiver, a resposta é rejeitada."* Um campo `.optional()` deixa o Zod aceitar respostas sem fonte, anulando o guardrail. O schema estava contradizendo o requisito que deveria impor.

**Correção:**
```typescript
source_document: z.string().min(1) // obrigatório e não-vazio
```

---

### Problema 3: Regex do Guardrail 2 não cobre variações

**Trecho problemático:**
```typescript
/carga perigosa.*devolução/i
```

**Por que é um problema:**  
A regex só detecta o exato par "carga perigosa" + "devolução" nessa ordem. Não cobre:
- Plural: "cargas perigosas"
- Verbos conjugados: "devolver", "devolvida", "devoluções"
- Ordem invertida: "A devolução de carga perigosa..."
- A negação: o Copilot nem verificava se havia uma negativa — **bloqueava mesmo respostas corretas** que dizem "carga perigosa não pode ser devolvida"

**Correção:**
```typescript
const DANGEROUS_GOODS_RE = /cargas?\s+perigosas?/i;
const RETURN_RE = /devolu[cç][aã]o|devolu[cç][oõ]es|devolver|devolvid[ao]s?/i;
const NEGATION_RE =
  /n[aã]o\s+(pode[m]?|[eé]\s+possível|...)|impossível|proibid[ao]s?/i;

// Bloqueia apenas se houver carga perigosa + devolução SEM negação
if (hasDangerousGoods && hasReturn && !NEGATION_RE.test(response.answer)) {
  // bloquear
}
```

---

## 4. Distinção: Prompt (Probabilístico) vs Código (Determinístico)

| Mecanismo | Como funciona | Garantia |
|-----------|---------------|----------|
| System prompt (Guardrail no prompt) | O modelo é instruído a não afirmar devolução de carga perigosa | Probabilística — o modelo *geralmente* segue, mas pode falhar (~12% nas métricas do cenário) |
| `validateResponse()` (Guardrail no código) | A função verifica a string da resposta com regex + schema antes de enviá-la ao atendente | Determinística — se a condição for verdadeira, a resposta é bloqueada **sempre**, independente do modelo |

O `response-validator.ts` age como **última linha de defesa**: mesmo que o model "esqueça" a instrução do prompt, o código bloqueia a resposta antes de ela chegar ao atendente.
