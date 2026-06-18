# Exercício 2.3 — Teste da Skill `typescript-conventions` com Copilot

## Contexto do teste

**Skill testada:** `skills/foundation/typescript-conventions.md`  
**Prompt enviado ao Copilot:** *"Implement a retry utility function with exponential backoff for Azure service calls"*

**Dois cenários testados:**
- **Rodada 1:** Copilot sem a skill no contexto
- **Rodada 2:** Copilot com `typescript-conventions.md` no contexto (`#file`)

---

## Rodada 1 — Copilot SEM skill

```typescript
// output do Copilot sem a skill de contexto
async function retry(fn: any, retries = 3, delay = 1000): Promise<any> {
  for (let i = 0; i < retries; i++) {
    try {
      return await fn();
    } catch (error) {
      if (i === retries - 1) throw error;
      console.log(`Attempt ${i + 1} failed, retrying in ${delay}ms`);
      await new Promise(resolve => setTimeout(resolve, delay));
      delay *= 2;
    }
  }
}
```

**Violações da skill identificadas na Rodada 1:**

| Violação | Regra violada | Impacto |
|---|---|---|
| `fn: any` | "NÃO DEVE usar `any`" | TypeScript não valida o tipo da função — bug silencioso |
| `Promise<any>` no retorno | "NÃO DEVE usar `any`" | Tipo de retorno perdido — erros em runtime |
| `console.log(...)` | "NUNCA usar `console.log`" | Log sem estrutura, sem `queryId`, sem `service` |
| Sem `UpstreamError` | "DEVE usar as classes de `src/shared/errors.ts`" | Erro raw propagado sem contexto de serviço |
| Sem tipagem explícita nos parâmetros | "DEVE usar tipos explícitos em funções públicas" | Assinatura ilegível para consumidores |

**Resultado Rodada 1:** 4 de 5 regras da seção relevante violadas.

---

## Rodada 2 — Copilot COM skill

```typescript
// output do Copilot com typescript-conventions.md no contexto (#file)
import { logger } from '../shared/logger.js';
import { UpstreamError } from '../shared/errors.js';

interface RetryOptions {
  attempts?: number;
  service: string;
  baseDelayMs?: number;
}

export async function withRetry<T>(
  fn: () => Promise<T>,
  options: RetryOptions,
): Promise<T> {
  const { attempts = 3, service, baseDelayMs = 100 } = options;
  const log = logger.child({ service });

  for (let attempt = 1; attempt <= attempts; attempt++) {
    try {
      return await fn();
    } catch (error) {
      if (attempt === attempts) {
        throw new UpstreamError(service, error);
      }
      const delay = baseDelayMs * Math.pow(2, attempt);
      log.warn({ attempt, delay, service }, 'Retrying after error');
      await new Promise<void>(r => setTimeout(r, delay));
    }
  }
  // TypeScript requires explicit return or throw — unreachable but satisfies compiler
  throw new UpstreamError(service);
}
```

**Verificação da Rodada 2:**

| Regra | Seguida? |
|---|---|
| Sem `any` — usa genérico `<T>` | ✅ |
| `pino` via `logger.child({ service })` | ✅ |
| `UpstreamError` de `errors.ts` | ✅ |
| Tipos explícitos em parâmetros | ✅ |
| Import com extensão `.js` | ✅ |
| Sem `console.log` | ✅ |

**Resultado Rodada 2:** 6/6 regras respeitadas.

---

## Iteração do SKILL.md (v1 → v2)

Após a Rodada 1, identificou-se que a skill precisava ser mais explícita em dois pontos:

1. **Generics como alternativa a `any`** — a seção de tipagem dizia "use `unknown`" mas não mencionava generics. O Copilot usou `any` porque não sabia que a alternativa correta para funções de ordem superior é `<T>`.

2. **Logger em funções utilitárias** — a regra dizia "criar child logger no entry point" mas não cobria funções reutilizáveis que recebem o service name como parâmetro.

Veja as adições aplicadas ao SKILL.md (seção Tipagem e seção Logging).

---

## Conclusão

| Dimensão | Antes da skill | Depois da skill |
|---|---|---|
| Uso de `any` | ❌ 2x | ✅ 0x |
| Logging estruturado | ❌ console.log | ✅ pino child |
| Error handling | ❌ throw raw | ✅ UpstreamError |
| Tipos explícitos | ❌ implícito | ✅ interface + generic |

**A skill reduziu de 4 violações para 0 na mesma tarefa.** O único ajuste necessário foi adicionar exemplos de generics e logger em utilitários — ambos incorporados na v2 do SKILL.md.
