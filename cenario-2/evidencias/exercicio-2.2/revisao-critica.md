# Exercício 2.2 — Revisão Crítica do Código Gerado pelo Copilot

> **Instrução:** Use o Copilot para gerar uma implementação de `handler.ts` e `validator.ts` a partir dos comentários e tipos do projeto. Depois preencha a seção "Output do Copilot" e compare com os problemas identificados abaixo.

---

## ⚠️ [AÇÃO MANUAL NECESSÁRIA]

1. Abra `src/functions/query/handler.ts` e `validator.ts` no VS Code com Copilot ativo
2. Delete o conteúdo e deixe só a assinatura da função + comentário de contexto
3. Peça ao Copilot (inline ou chat) para completar o código seguindo o `plan.md`
4. Cole o output gerado na seção abaixo
5. Compare com os problemas identificados e documente o que o Copilot acertou/errou

---

## Output do Copilot

> Prompt enviado: *"Create an Azure Function query handler that accepts a POST with a question field, validates input, and returns an answer"*  
> Arquivo completo: [`copilot-output-raw.ts`](copilot-output-raw.ts)

```typescript
import { app } from '@azure/functions';

app.http('query', {
  methods: ['POST'],
  authLevel: 'anonymous',           // ❌ problema 4: deveria ser 'function'
  handler: async (request, context) => {
    context.log('Processing query request');   // ❌ problema 1: context.log = console não estruturado

    const body = await request.json();

    if (!body.question) {           // ❌ problema 2: validação manual sem Zod
      return { status: 400, body: 'Question is required' };   // body como string, não JSON
    }
    if (body.question.length > 1000) {
      return { status: 400, body: 'Question too long' };      // mensagem sem campo "details"
    }
    if (body.clientTier && !['Gold', 'Silver', 'Standard'].includes(body.clientTier)) {
      return { status: 400, body: 'Invalid client tier' };    // sem mensagem estruturada
    }

    console.log(`Received question: ${body.question}`);  // ❌ problema 1 + loga conteúdo da pergunta

    return {
      status: 200,
      jsonBody: {
        answer: 'Not implemented',
        confidence: 'low',
        // ❌ problema 3: source_document ausente
      },
    };
  },
});
```

---

## Problemas identificados (a verificar no output do Copilot)

### Problema 1 — Logging com `console.log` em vez de `pino`

**O que o Copilot tipicamente gera:**
```typescript
// ❌ O Copilot gera isso por padrão
console.log('Query received:', question);
console.error('Validation failed:', error);
```

**Por que é um problema:**
- `console.log` não é estruturado (sem JSON, sem campos indexáveis)
- Em Azure Functions, logs sem estrutura dificultam o Application Insights
- O `plan.md` especifica explicitamente `pino` para logging
- Viola os critérios de aceite da T-001: "Todos os logs usam `pino`"

**O que deveria ser:**
```typescript
// ✅ Correto
const log = logger.child({ queryId, functionName: context.functionName });
log.info({ method: request.method }, 'Query request received');
```

---

### Problema 2 — Validação Zod sem mensagens de erro customizadas

**O que o Copilot tipicamente gera:**
```typescript
// ❌ Schema sem mensagens customizadas — dificulta debug pelo atendente
const schema = z.object({
  question: z.string().min(1).max(1000),
  clientTier: z.enum(['Gold', 'Silver', 'Standard']).optional(),
});
```

**Por que é um problema:**
- Sem mensagens customizadas, o erro retornado é genérico: `"Invalid enum value. Expected 'Gold' | 'Silver' | 'Standard', received 'Platinum'"`
- O atendente que usa a API não sabe o que corrigir
- Viola o princípio de "erro descritivo" dos critérios de aceite da T-001

**O que deveria ser:**
```typescript
// ✅ Correto — erro orientado ao consumidor da API
clientTier: z.enum(CLIENT_TIERS, {
  errorMap: () => ({
    message: `"clientTier" deve ser um dos valores: Gold, Silver, Standard.`,
  }),
}).optional(),
```

---

### Problema 3 — Ausência do campo `source_document` na resposta stub

**O que o Copilot tipicamente gera:**
```typescript
// ❌ Resposta sem source_document
return {
  status: 200,
  jsonBody: { answer: 'stub', confidence: 'not_found' },
};
```

**Por que é um problema:**
- O gabarito de avaliação (avaliacao-desenvolvedor.md) exige que `source_document` esteja **sempre** presente, inclusive em stubs e erros
- O guardrail do sistema (definido pelo Product Specialist) diz: `source_document` é campo obrigatório mesmo com confiança baixa
- Se o campo nasce ausente no stub, vai ser esquecido nas tasks seguintes

**O que deveria ser:**
```typescript
// ✅ source_document sempre presente
return {
  status: 200,
  jsonBody: {
    answer: '[stub]',
    source_document: 'N/A',   // obrigatório — mesmo em stub
    confidence: 'not_found',
    chunks_used: [],
  },
};
```

---

## O que o Copilot normalmente acerta

Baseado no output gerado:

- [x] Estrutura geral do Azure Function v4 com `app.http(...)`
- [x] Import do `@azure/functions` correto
- [x] Retorno de status 400 para erros de validação
- [x] Verificação de `clientTier` contra lista de valores válidos
- [ ] Separação entre `handler.ts` e `validator.ts` — Copilot colocou tudo inline

---

## Resumo da revisão

| Problema | Severidade | Copilot acertou? | Ação |
|---|---|---|---|
| `console.log`/`context.log` em vez de `pino` | Alta (viola padrão do plan) | ❌ Não | Substituir por `logger.child(...)` |
| Validação manual em vez de Zod | Alta (viola padrão do plan) | ❌ Não | Usar `queryRequestSchema.safeParse()` |
| `source_document` ausente na resposta | Alta (viola guardrail do projeto) | ❌ Não | Adicionar campo com valor `"N/A"` |
| `authLevel: 'anonymous'` | Alta (segurança) | ❌ Não | Trocar para `'function'` |
