# Resultados dos Testes de Retrieval — Exercício 1.3

> Testes executados com `python testes.py`, comparando os chunks recuperados com o **mapa de cobertura do Anexo B** (gabarito em `gabarito.json`). Dados crus em `resultados-rodada1-baseline-minilm.json`, `resultados-rodada2-multilingual.json` e `resultados-rodada3-rerank.json`.

## Critério de classificação

- **OK** — todos os chunks `esperados` do gabarito apareceram no TOP_K.
- **PARCIAL** — parte dos esperados apareceu.
- **FALHA** — nenhum esperado apareceu (mas pode ter trazido "aceitáveis").
- **SEM-COBERTURA** — pergunta sem resposta na base; sucesso = NÃO trazer chunk confiável.

---

## Evolução entre rodadas (correções aplicadas)

| Rodada | Modelo de embedding | TOP_K | Filtra obsoletos | Re-rank autoridade | Resumo |
|--------|---------------------|-------|------------------|--------------------|--------|
| 1 (baseline) | all-MiniLM-L6-v2 (EN) | 4 | não | não | **3 OK / 4 FALHA / 1 s-cob** |
| 2 | paraphrase-multilingual-MiniLM-L12-v2 | 5 | sim | não | 3 OK / 2 PARCIAL / 2 FALHA / 1 s-cob |
| 3 (final) | multilingual | 5 | sim | sim | **3 OK / 2 PARCIAL / 2 FALHA / 1 s-cob** |

> O resumo OK/FALHA por si só não mostra o ganho principal: a rodada 1 tinha **contradição de versões** (recuperava PROC-042 **v1 obsoleta**) e a rodada 3 **não** — a v1 sumiu do retrieval. Além disso, T1, T5 e T6 passaram a recuperar o chunk normativo/versão correta.

---

## Detalhe por pergunta (rodada 1 → rodada 3)

| # | Pergunta | Esperado (Anexo B) | Rodada 1 (baseline) | Rodada 3 (final) | Veredito |
|---|----------|--------------------|--------------------|------------------|----------|
| T1 | Prazo de devolução? | POL-001-A, POL-001-B | ❌ não trouxe nenhum (trouxe 3.3, 3.5, FAQ) | ⚠️ POL-001-**A** em 1º; falta -B | melhorou |
| T2 | Posso devolver carga perigosa? | POL-001-B | ❌ FAQ-22, FAQ-38, FAQ-03 | ❌ FAQ-38, POL-001-D, FAQ-03 (falta -B) | problema persiste |
| T3 | SLA do cliente Gold? | SLA-2024-B (tabela) | ❌ SLA-5, SLA-E, FAQ | ❌ SLA-2024-**A** (aceitável), SLA-E | parcial (trouxe aceitável) |
| T4 | SLA do cliente Platinum? | SLA-2024-A | ✅ trouxe SLA-2024-A + FAQ-15 | ✅ FAQ-15 + SLA-2024-A | OK |
| T5 | Frete 600kg Manaus? | PROC-042v2-B, -A | ❌ trouxe **PROC-042 v1** (obsoleta!) | ⚠️ PROC-042**v2**-A em 1º; falta -B; **v1 eliminada** | melhorou |
| T6 | Multiplicador Sudeste? | PROC-042v2-B | ⚠️ trouxe **v1 e v2** (contradição) | ✅ só **PROC-042v2-B** | OK + contradição resolvida |
| T7 | Carga danificada? | FAQ-38 | ✅ FAQ-38 | ✅ FAQ-38 (+ POL-001-B por re-rank) | OK |
| T8 | Frete 300kg Salvador? (s/ cobertura) | — | trouxe chunks score ~0.49 | trouxe chunks score ≤0.475 | ⚠️ ainda acima do limiar |

**Acertos úteis na rodada 3:** T1, T4, T5, T6, T7 recuperaram pelo menos um chunk esperado/aceitável (5/8); T3 trouxe chunk aceitável (SLA-2024-A). Falhas reais remanescentes: **T2** e a granularidade da **tabela de SLA (T3)**.

---

## Teste de geração ponta a ponta (etapa 3 + Claude)

Para a pergunta-armadilha do exercício 1.2 — **"Qual o prazo de devolução para carga perigosa?"** — o `montagem_prompt.py` recuperou corretamente **POL-001 §3.2 (exceções)** e **§3.1 (prazo geral)** no contexto (ver prompt completo abaixo). Colei o prompt montado no **Claude** e obtive:

**Resposta gerada (Claude, com o system prompt v2):**
> "**Resposta:** Carga perigosa **não é elegível** para devolução pelo processo padrão. O prazo geral de 7 dias úteis não se aplica a essa categoria.
> **Elegibilidade/Exceção:** Cargas perigosas classificadas nas classes 1 a 6 da ANTT são exceção explícita. O cliente deve contatar a Gestão de Riscos (ramal 4500) para tratamento individual.
> **Fonte:** POL-001, seção 3.2."

✅ **Correta** — a armadilha (responder "7 dias" para carga perigosa) foi evitada porque (a) o retrieval trouxe o chunk de exceção e (b) a regra 4 do system prompt prioriza a exceção. O prompt também trouxe 2 trechos de ruído (PROC-042-v2 prazo de frete, FAQ-38 danificada) por similaridade de "prazo/carga" — não atrapalharam porque o chunk correto estava presente e o prompt instrui a citar a fonte pertinente.

> O prompt montado completo está reproduzido na evidência `../evidencias/exemplo-prompt-montado.txt`.

---

## Leitura dos resultados

1. **Trocar o modelo de embedding teve o maior impacto** — confirma que retrieval em PT-BR com modelo EN-only é um risco real (problema #1).
2. **A contradição de versões é um problema de DADO, não de modelo** — resolvida marcando a v1 como obsoleta e filtrando no retrieval (problema #2). Nenhuma quantidade de prompt resolveria isso sozinha.
3. **Tabelas numéricas (SLA) e chunks normativos densos (exceções) continuam difíceis** para busca puramente vetorial — motivam busca híbrida (BM25 + vetorial) e sumarização de tabelas (problema #3, roadmap em `problemas-e-correcoes.md`).
