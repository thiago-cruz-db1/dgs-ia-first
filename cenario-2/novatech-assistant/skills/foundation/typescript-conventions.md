# Skill: TypeScript Conventions — NovaTech Assistant

> **Nível:** Foundation  
> **Frase-ativação:** "Gere código TypeScript seguindo as convenções do projeto NovaTech Assistant"  
> **Criada por:** Dev Sênior  
> **Consumida por:** Todos os Devs, Tech Lead, Copilot (geração de código)  
> **Dependências:** Nenhuma (skill de base)

---

## Contexto

Este projeto usa TypeScript 5.4+ com `strict: true` e `noUncheckedIndexedAccess: true`. O compilador é a primeira linha de defesa contra bugs. Toda geração de código deve passar em `tsc --noEmit` sem erros ou supressões (`// @ts-ignore`, `as any`).

Stack relevante: Azure Functions v4, Zod (validação), pino (logging), Vitest (testes), msw (mocks HTTP).

---

## Regras prescritivas

### Tipagem

**DEVE** usar tipos explícitos em assinaturas de funções públicas e exportadas.  
**NÃO DEVE** usar `any`. Se o tipo é desconhecido, usar `unknown` + narrowing. Para funções de ordem superior (callbacks, wrappers), usar **generics** (`<T>`).  
**NÃO DEVE** usar cast `as T` sem um type guard real — é suppressor silencioso de erro.

```typescript
// ✅ DO — tipo explícito, sem any
function parseChunk(raw: unknown): SearchChunk {
  if (!isSearchChunk(raw)) throw new ValidationError('Invalid chunk shape');
  return raw;
}

// ✅ DO — generic para funções de ordem superior
export async function withRetry<T>(fn: () => Promise<T>, options: RetryOptions): Promise<T> {
  // ...
}

// ❌ DON'T — any esconde o problema
function parseChunk(raw: any): SearchChunk {
  return raw as SearchChunk; // compilador não verifica nada
}

// ❌ DON'T — any em função de ordem superior perde o tipo de retorno
async function retry(fn: any): Promise<any> { /* ... */ }
```

---

### Imports

**DEVE** usar imports de módulo com extensão `.js` (Node16 module resolution).  
**NÃO DEVE** usar `require()` — projeto é ESM.  
**NÃO DEVE** usar imports circulares (`shared` importa de `functions`, `functions` importa de `shared`).  
**DEVE** importar apenas o necessário — não importar o módulo inteiro se só usa uma função.

```typescript
// ✅ DO
import { logger } from '../../shared/logger.js';
import { queryRequestSchema } from './validator.js';

// ❌ DON'T — require é CommonJS
const logger = require('../../shared/logger');

// ❌ DON'T — extensão .ts em runtime (Node resolve .js)
import { logger } from '../../shared/logger.ts';
```

---

### Logging

**DEVE** usar `pino` via `logger` de `src/shared/logger.ts`.  
**NUNCA** usar `console.log`, `console.error` ou `console.warn` — não produzem logs estruturados.  
**DEVE** criar child logger com contexto no início de cada função de entry point.  
**DEVE** em funções utilitárias reutilizáveis, receber o `service` como parâmetro e criar child logger internamente (`logger.child({ service })`).  
**NÃO DEVE** logar dados sensíveis (conteúdo de pergunta, dados de cliente) — logar apenas metadados (`queryId`, `confidence`, `duration_ms`).

```typescript
// ✅ DO
const log = logger.child({ queryId, functionName: context.functionName });
log.info({ clientTier }, 'Query received');
log.warn({ validationErrors }, 'Input validation failed');

// ❌ DON'T
console.log('Query received:', question);    // não estruturado
console.error(error);                         // não indexável no Application Insights
log.info({ question }, 'Query received');    // ❌ não logar conteúdo da pergunta (privacidade)
```

---

### Tratamento de erros

**DEVE** usar as classes de `src/shared/errors.ts`: `ValidationError`, `NotFoundError`, `UpstreamError`.  
**NÃO DEVE** lançar `new Error('mensagem genérica')` — use a classe de erro correta.  
**DEVE** fazer retry com exponential backoff em chamadas a serviços externos (Azure OpenAI, Azure AI Search).  
**NÃO DEVE** silenciar erros com `catch {}` vazio.

```typescript
// ✅ DO
try {
  const result = await azureSearch.search(query);
  return result;
} catch (error) {
  throw new UpstreamError('AzureAISearch', error);
}

// ❌ DON'T — erro genérico sem contexto
throw new Error('Search failed');

// ❌ DON'T — erro silenciado
try {
  await azureSearch.search(query);
} catch {}
```

---

### Variáveis de ambiente

**DEVE** acessar variáveis de ambiente **sempre** via `loadConfig()` de `src/shared/config.ts`.  
**NUNCA** usar `process.env.VARIAVEL` diretamente no código de negócio.  
**DEVE** passar a config como parâmetro de funções (injeção de dependência), não importar o singleton globalmente em funções testáveis.

```typescript
// ✅ DO
import { loadConfig } from '../../shared/config.js';

export function createSearchService(config = loadConfig()) {
  return new SearchService(config.AZURE_SEARCH_ENDPOINT, config.AZURE_SEARCH_API_KEY);
}

// ❌ DON'T — acesso direto ao process.env
const endpoint = process.env.AZURE_SEARCH_ENDPOINT!; // non-null assertion sem validação
```

---

### Nomenclatura

| Construto | Convenção | Exemplo |
|---|---|---|
| Funções e variáveis | `camelCase` | `searchChunks`, `queryId` |
| Tipos e interfaces | `PascalCase` | `SearchChunk`, `QueryRequest` |
| Constantes de módulo | `UPPER_SNAKE_CASE` | `CLIENT_TIERS`, `MAX_HISTORY_TURNS` |
| Arquivos | `kebab-case.ts` | `response-builder.ts` |
| Testes | `[modulo].test.ts` | `handler.test.ts` |

---

## Anti-padrões que o Copilot gera sem esta skill

| Anti-padrão | Por que é gerado | Impacto |
|---|---|---|
| `as any` em retorno de `JSON.parse()` | Copilot não sabe o schema esperado | Erros de runtime que TypeScript deveria pegar |
| `console.log` para debug | Padrão universal de JS | Logs sem estrutura no Azure, dificulta rastreabilidade |
| `process.env.VAR!` direto | Forma mais curta | Config não validada — falha silenciosa se var ausente |
| `require()` em vez de `import` | Copilot treinado em muito código CommonJS | Erro em runtime (projeto é ESM) |
| `catch (e) {}` vazio | Copilot "resolve" o erro sem tratá-lo | Erros engolidos, comportamento imprevisível |
| `// @ts-ignore` para suprimir erro | Copilot evita o erro de compilação pelo caminho mais curto | TypeScript ignorado, bug potencial escondido |
