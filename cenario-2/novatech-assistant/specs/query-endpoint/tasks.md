# Tasks — Query Endpoint

> Gerado a partir do `plan.md` do Query Endpoint. Cada task é atômica: pode ser implementada e testada independentemente.  
> **Referência:** `specs/query-endpoint/plan.md` | **ADRs:** ADR-0002 (context budget), ADR-0003 (versões contraditórias)

---

## Tasks

### T-001 — Setup do endpoint com validação de input *(este exercício implementa esta task)*

| Campo | Valor |
|---|---|
| **ID** | T-001 |
| **Tamanho** | P |
| **Dependências** | Nenhuma (task inicial) |
| **Arquivo alvo** | `src/functions/query/handler.ts`, `src/functions/query/validator.ts` |

**Descrição:**  
Criar o Azure Function HTTP trigger para `POST /api/query`. O endpoint recebe a pergunta do atendente, valida o input com Zod, e retorna 400 para requests inválidos antes de qualquer chamada a serviços externos.

**Critérios de aceite:**
- [ ] `POST /api/query` com body `{ "question": "..." }` retorna 200 (sem chamar Azure ainda — stub)
- [ ] `POST /api/query` com body vazio retorna 400 com mensagem de erro descritiva
- [ ] `POST /api/query` com `question` acima de 1.000 caracteres retorna 400
- [ ] `POST /api/query` com `clientTier` inválido (ex: `"Platinum"`) retorna 400
- [ ] Todos os logs usam `pino` — nenhum `console.log` no código
- [ ] Schema Zod exportado separadamente em `validator.ts` (testável isoladamente)

---

### T-002 — Integração com Azure AI Search (retrieval)

| Campo | Valor |
|---|---|
| **ID** | T-002 |
| **Tamanho** | M |
| **Dependências** | T-001 |
| **Arquivo alvo** | `src/services/search.ts` |

**Descrição:**  
Implementar o serviço de busca que converte a pergunta em embedding via Azure OpenAI e busca top-K chunks no Azure AI Search. Deve filtrar chunks com `obsoleto: true` nos metadados (ADR-0003).

**Critérios de aceite:**
- [ ] Função `searchChunks(question, topK)` retorna array de `SearchChunk` ordenado por score
- [ ] Chunks com `obsoleto: true` nunca aparecem no resultado (filtro aplicado no query, não no código)
- [ ] `topK` respeita o limite definido em `SEARCH_TOP_K` da config (padrão: 5, per ADR-0002)
- [ ] Erros da API Azure lançam `UpstreamError`, não propagam erro raw
- [ ] Retry com exponential backoff em caso de 429 (rate limit) ou 503

---

### T-003 — Montagem do prompt respeitando context budget

| Campo | Valor |
|---|---|
| **ID** | T-003 |
| **Tamanho** | M |
| **Dependências** | T-002 |
| **Arquivo alvo** | `src/services/prompt-builder.ts` |

**Descrição:**  
Montar o prompt final combinando system prompt (de `prompts/system-prompt.md`) + chunks recuperados + histórico (máximo 3 turnos) + pergunta. Deve respeitar o context budget definido na ADR-0002: ~4K tokens system + ~8K tokens chunks.

**Critérios de aceite:**
- [ ] System prompt lido de `prompts/system-prompt.md` em runtime (não hardcoded)
- [ ] Chunks incluídos numerados com ref e título (ex: `[1] PROC-042v2-B — Multiplicadores regionais`)
- [ ] Histórico truncado a 3 turnos — turnos mais antigos descartados silenciosamente
- [ ] Total de tokens estimado não ultrapassa 14K (4K system + 8K chunks + 2K margem)
- [ ] Se um chunk tem `obsoleto: true`, ele é rejeitado mesmo que tenha chegado do search (defense in depth)

---

### T-004 — Chamada ao GPT-4o e montagem da resposta

| Campo | Valor |
|---|---|
| **ID** | T-004 |
| **Tamanho** | M |
| **Dependências** | T-003 |
| **Arquivo alvo** | `src/services/completion.ts`, `src/functions/query/response-builder.ts` |

**Descrição:**  
Enviar o prompt montado ao Azure OpenAI (GPT-4o) e montar o objeto de resposta `QueryResponse` com os campos `answer`, `source_document`, `confidence` e `chunks_used`. O campo `source_document` é obrigatório mesmo em casos de baixa confiança.

**Critérios de aceite:**
- [ ] Resposta sempre inclui `source_document` no JSON (nunca `null` ou ausente)
- [ ] Quando o modelo indica que não encontrou a informação, `confidence` = `"not_found"` e `answer` instrui o atendente a escalar
- [ ] Timeout de 30s na chamada ao OpenAI — retorna 504 para o cliente se exceder
- [ ] Erros do OpenAI lançam `UpstreamError` com o nome do serviço
- [ ] A resposta é logada com `pino` incluindo `queryId`, `confidence` e tempo de resposta (sem logar o conteúdo da pergunta por privacidade)

---

### T-005 — Validação determinística de respostas (harness)

| Campo | Valor |
|---|---|
| **ID** | T-005 |
| **Tamanho** | G |
| **Dependências** | T-004 |
| **Arquivo alvo** | `src/services/response-validator.ts` |

**Descrição:**  
Implementar validações determinísticas (código, não prompt) que detectam respostas claramente incorretas antes de retornar ao cliente. Exemplos: resposta afirma que carga perigosa pode ser devolvida pelo processo padrão; resposta menciona tier "Platinum"; resposta contém multiplicadores da v1 desatualizada.

**Critérios de aceite:**
- [ ] Se resposta contém "carga perigosa" + "pode ser devolvida" (sem negação), flag `validation_warning: true`
- [ ] Se resposta menciona "Platinum" como tier válido, flag `validation_warning: true`
- [ ] Se resposta contém multiplicadores da v1 (Sul 1.2, Sudeste 1.0, Norte 1.6), flag `validation_warning: true`
- [ ] Respostas com `validation_warning: true` são logadas para revisão mas ainda retornadas (não bloqueadas — decisão de produto)
- [ ] Validações são unitariamente testáveis com strings de entrada

---

### T-006 — Testes de integração do endpoint completo

| Campo | Valor |
|---|---|
| **ID** | T-006 |
| **Tamanho** | G |
| **Dependências** | T-001, T-002, T-003, T-004, T-005 |
| **Arquivo alvo** | `tests/integration/query-endpoint.test.ts` |

**Descrição:**  
Testes de integração end-to-end do endpoint usando mocks MSW para Azure AI Search e Azure OpenAI. Cobrir os cenários do gabarito do Anexo B (especialmente as armadilhas: carga perigosa, versão v1 vs v2).

**Critérios de aceite:**
- [ ] Teste: pergunta sobre "devolução de carga perigosa" → resposta NOT elegível (não "7 dias")
- [ ] Teste: pergunta sobre "multiplicador Sudeste" → resposta usa v2 (1.1), nunca v1 (1.0)
- [ ] Teste: pergunta sem cobertura → `confidence: "not_found"`, `answer` instrui escalar
- [ ] Todos os mocks em `tests/fixtures/` (reutilizáveis por outros testes)
- [ ] Coverage da pasta `src/functions/query/` ≥ 80% de linhas
