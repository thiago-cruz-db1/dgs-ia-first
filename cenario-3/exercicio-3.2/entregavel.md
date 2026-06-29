# Exercício 3.2 — Revisão Crítica de Código Gerado por IA

**Papel:** Desenvolvedor  
**Tópico:** Revisão Crítica de Outputs de IA  
**Ferramentas usadas:** Revisão própria → Claude (segunda revisão) → GitHub Copilot (reescrita)

---

## 1. Minha Revisão (antes de usar o Claude)

Código analisado: `feedback-handler.ts` gerado pelo Copilot.

### Problema 1 — `as any` sem validação Zod

```typescript
const body = await request.json() as any;
```

**Classificação:** Violação do AGENTS.md  
**Impacto:** O `request.json()` retorna `unknown`. O `as any` descarta essa proteção sem nenhuma verificação. Qualquer payload malformado (campos ausentes, tipos errados) passa direto para o Cosmos DB. O AGENTS.md exige `unknown + narrowing via Zod`.

---

### Problema 2 — `console.log` em vez de pino

```typescript
console.log('Feedback recebido:', JSON.stringify(feedback));
```

**Classificação:** Violação do AGENTS.md + Problema de Segurança  
**Impacto:** Duplo problema. Primeiro, `console.log` não produz log estruturado — no Azure Application Insights, esses logs não são indexáveis nem rastreáveis por `queryId`. Segundo (ver Problema 4), o objeto logado contém `attendantEmail`. O AGENTS.md proíbe `console.log` explicitamente.

---

### Problema 3 — `require` dinâmico

```typescript
const { CosmosClient } = require('@azure/cosmos');
```

**Classificação:** Violação do AGENTS.md  
**Impacto:** O projeto é ESM (`"type": "module"` no package.json implícito no uso de `.js` com Node16 module resolution). `require()` falha em runtime em ESM. Além disso, o `require` está **dentro do handler** — o `CosmosClient` é instanciado a cada requisição, criando uma nova conexão TCP por chamada. O AGENTS.md exige imports estáticos no topo.

---

### Problema 4 — `attendantEmail` (dado pessoal) sendo logado

```typescript
const feedback = {
  ...
  attendantEmail: body.attendantEmail,  // dado pessoal
};
console.log('Feedback recebido:', JSON.stringify(feedback));  // loga o e-mail
```

**Classificação:** Violação do AGENTS.md + Problema de Segurança  
**Impacto:** O AGENTS.md proíbe logar dados pessoais (e-mail, nome). O `attendantEmail` é PII. Mesmo que o log fosse feito com pino, logar o e-mail seria violação. Pior: o JSON.stringify expõe o dado em qualquer sistema de log downstream. Na NovaTech, os logs de atendimento podem ser acessados por time de operações sem necessidade de saber qual atendente fez o quê.

---

### Problemas Adicionais Identificados

**Problema 5 — `process.env` direto:**
```typescript
const client = new CosmosClient(process.env.COSMOS_CONNECTION_STRING);
```
AGENTS.md: usar `loadConfig()` de `src/shared/config.ts`. Aqui não há validação — se a variável não estiver configurada, o CosmosClient recebe `undefined` e falha silenciosamente (ou com erro críptico do SDK).

**Problema 6 — Sem tratamento de erro no Cosmos:**
```typescript
await container.items.create(feedback);
return { status: 200, body: 'OK' };
```
Se o Cosmos falhar (timeout, throttling, conflito de ID), a exceção não tratada sobe pelo Azure Functions runtime como HTTP 500 sem corpo útil. AGENTS.md: não silenciar erros.

**Problema 7 — `body: 'OK'` é string, não JSON:**  
A resposta deveria usar `jsonBody` para consistência com os outros handlers do projeto.

**Problema 8 — Assinatura do handler incompleta (Azure Functions v4):**
```typescript
export async function feedbackHandler(request: HttpRequest): Promise<HttpResponseInit>
```
Azure Functions v4 requer `(request: HttpRequest, context: InvocationContext)`. Sem `context`, não é possível criar child logger com `functionName`.

---

## 2. Revisão do Claude

Ao apresentar o código ao Claude com o contexto do AGENTS.md, ele identificou:

**Concordâncias com minha revisão:**
- `as any` sem Zod — identificado. Claude foi mais explícito sobre o vetor de segurança: "qualquer cliente pode enviar `rating: 'cinco'` e isso vai para o banco sem erro".
- `console.log` → pino — identificado. Claude focou na rastreabilidade: "sem `queryId` no log, é impossível correlacionar feedback com a pergunta original".
- `require` dinâmico — identificado. Claude chamou atenção para o ESM/CommonJS conflict especificamente.
- `attendantEmail` logado — identificado. Claude classificou como "LGPD risk" e sugeriu não apenas não logar, mas questionar se o campo deveria existir no payload.

**Pontos que o Claude enfatizou além da minha análise:**
- O `require` dentro do handler (não só dinâmico, mas dentro da função) cria **N conexões TCP** em N requests — problema de performance/resource leak que eu mencionei mas não detalhe.
- A ausência de `authLevel: 'function'` na declaração `app.http` — o endpoint fica acessível publicamente sem API key.
- Sugestão de usar `.strict()` no schema de feedback para evitar campos extras como `attendantEmail` chegarem pelo payload.

**Divergências:**
- Claude não identificou o problema da assinatura incompleta do handler (Problema 8). Eu peguei por ter visto o padrão nos outros handlers.
- Claude sugeriu adicionar rate limiting — válido, mas fora do escopo do AGENTS.md para este exercício.

---

## 3. Comparação: Humano vs Claude

| Problema | Eu identifiquei | Claude identificou | Quem foi mais preciso |
|----------|-----------------|--------------------|----------------------|
| `as any` sem Zod | Sim | Sim | Claude (detalhou vetor de segurança) |
| `console.log` → pino | Sim | Sim | Claude (foco em rastreabilidade) |
| `require` dinâmico | Sim | Sim | Eu (identifiquei o problema de conexão por request) |
| `attendantEmail` logado | Sim | Sim | Claude (trouxe perspectiva LGPD) |
| `process.env` direto | Sim | Sim | Empate |
| Sem try/catch no Cosmos | Sim | Sim | Empate |
| `body: 'OK'` não é JSON | Sim | Não | Eu |
| Assinatura do handler | Sim | Não | Eu |
| `authLevel` ausente | Não | Sim | Claude |
| `.strict()` no schema | Não | Sim | Claude |

**Conclusão:** Para os 4 problemas obrigatórios, ambos convergiram. A revisão humana prévia foi mais precisa em questões de estrutura de código (assinatura do handler, retorno JSON). O Claude complementou bem na dimensão de segurança e compliance (LGPD, authLevel).

---

## 4. Código Reescrito

Arquivo: `cenario-3/novatech-assistant/src/functions/feedback/handler.ts`

Resumo das correções aplicadas:

| Violação original | Correção |
|-------------------|----------|
| `request.json() as any` | `request.json()` → `unknown` + `feedbackSchema.safeParse()` |
| `console.log(...)` | `logger.child({ feedbackId, functionName: context.functionName })` com pino |
| `require('@azure/cosmos')` | `import { CosmosClient } from '@azure/cosmos'` (topo do arquivo) |
| `attendantEmail` no log | Campo removido do schema + ausente do objeto salvo e logado |
| CosmosClient por request | Singleton de módulo inicializado uma vez |
| `process.env` direto | Validação explícita no nível de módulo com fail-fast |
| Sem try/catch no Cosmos | `try/catch` com `log.error` e retorno HTTP 500 tratado |
| `body: 'OK'` | `jsonBody: { id: feedbackId }` |
| Assinatura incompleta | `(request: HttpRequest, context: InvocationContext)` |
| `authLevel` ausente | `authLevel: 'function'` adicionado |
| Schema sem `.strict()` | `.strict()` adicionado — `attendantEmail` no payload agora causa erro 400 |
