# Problemas Encontrados e Correções — Exercício 1.3

> Problemas **derivados dos testes reais** (não hipotéticos), com a correção aplicada e o efeito medido. Os números vêm dos arquivos `resultados-rodada*.json`.

---

## Problema 1 — Embedding EN-only recupera mal em PT-BR

**Sintoma (rodada 1, baseline `all-MiniLM-L6-v2`):** perguntas em português recuperaram a seção errada.
- T1 "Qual o prazo de devolução?" → **não trouxe** POL-001 §3.1 nem §3.2; trouxe §3.3, §3.5 e um item de FAQ sobre seguro.
- T3 "SLA do cliente Gold?" → trouxe seção de medição e penalidades, não a tabela de SLAs.

**Causa raiz:** `all-MiniLM-L6-v2` é treinado majoritariamente em inglês. Em PT-BR, a similaridade semântica fica ruidosa — frases corretas ficam com score parecido ao de trechos irrelevantes.

**Correção aplicada (#1):** trocar para `paraphrase-multilingual-MiniLM-L12-v2` (multilíngue, inclui PT). Parâmetro em `config.py: EMBEDDING_MODEL`.

**Efeito medido:** T1 passou a recuperar **POL-001-A em 1º lugar** (sim 0.69). T5 passou a recuperar a versão correta (v2) em 1º. Foi a correção de maior impacto.

---

## Problema 2 — Contradição de versões: pipeline recupera PROC-042 v1 (obsoleta)

**Sintoma (rodada 1):**
- T5 "Frete 600kg Manaus?" → recuperou chunks da **PROC-042 v1** (multiplicador Norte 1.6), a versão antiga.
- T6 "Multiplicador do Sudeste?" → recuperou **as duas versões juntas** (v1 = 1.0 e v2 = 1.1). Se ambos vão para o contexto, o LLM pode responder o número errado ou misturar — exatamente a armadilha #1 do Anexo B.

**Causa raiz:** é um **problema de dados**, não de modelo. As duas versões coexistem no acervo sem marcação de vigência. O retriever, corretamente, acha as duas relevantes.

**Correção aplicada (#2):** tratar a vigência **no dado**. Na ingestão (`chunking.py`), os chunks da PROC-042 v1 recebem `obsoleto=true` (config `DOCS_OBSOLETOS`). No retrieval (`busca.py`), por padrão filtramos `where={"obsoleto": False}` (`FILTRAR_OBSOLETOS`).

**Efeito medido:** na rodada 3, **nenhum** chunk da v1 aparece em T5/T6. T6 ficou ✅ (só PROC-042v2-B). A contradição foi eliminada na origem.

> Observação de produto: em produção isso deveria vir de metadado de vigência/data no pipeline de ingestão (e idealmente arquivar a v1 no SharePoint), não de uma lista fixa no código — alinhado com a ADR-0003 do Tech Lead.

---

## Problema 3 — FAQ informal vence documento normativo no ranking

**Sintoma (rodadas 2 e 3):**
- T2 "Posso devolver carga perigosa?" → o topo é **FAQ-38/FAQ-03** (informais); o normativo POL-001-B (que diz "NÃO é elegível") não entra no TOP_K.

**Causa raiz:** o FAQ é escrito em **forma de pergunta** ("Cliente perguntou se pode devolver carga perigosa..."), o que dá altíssima similaridade léxica/semântica com a pergunta do atendente — maior que a do documento normativo, que usa linguagem formal.

**Correção aplicada (#3 - parcial):** re-ranking por **autoridade da fonte** (`busca.py`). Busca-se um pool maior de candidatos (TOP_K × 4) e aplica-se um pequeno bônus (`BOOST_NORMATIVO = 0.08`) aos documentos normativos antes de cortar no TOP_K. O bônus é pequeno **de propósito**: quando só o FAQ cobre o assunto (T7, carga danificada), ele ainda vence.

**Efeito medido:** ganho parcial — em T7 o normativo POL-001-B passou a aparecer ao lado do FAQ-38. Mas **T2 ainda falha**: o POL-001-B nem entra no pool de candidatos porque sua similaridade bruta é baixa demais (chunk dominado pela enumeração de classes da ANTT). Re-rank não cria relevância que o embedding não enxergou.

**Correção proposta (roadmap, não implementada):**
- **Busca híbrida (BM25 + vetorial):** BM25 pega o match léxico de "carga perigosa" + "devolução" no POL-001-B, que o vetor perdeu. É a correção certa para este caso.
- **Marcar a fonte no metadado** (`normativo`/`informal`) e expor isso ao LLM, para ele saber que FAQ não é autoritativo (já previsto na regra 5 do system prompt v2).

---

## Problema 4 — Pergunta sem cobertura ainda retorna chunks "quase confiáveis"

**Sintoma:** T8 "Frete para 300kg para Salvador?" (frete padrão < 500kg, **não documentado**) retorna chunks de frete especial com similaridade ~0.47.

**Causa raiz:** todo vector store sempre devolve "os N mais próximos", mesmo quando nada é realmente relevante. Sem um piso de confiança, o LLM recebe contexto enganoso.

**Correção aplicada (#2 complementar):** limiar `SIMILARIDADE_MINIMA` em `config.py`; cada `Resultado` recebe `confiavel = similaridade >= limiar`. O gerador deve responder "não encontrei" quando não há chunk confiável.

**Efeito medido:** os scores de T8 (≤0.475) ficam logo acima do limiar atual (0.45), então o ajuste fino do limiar ainda é necessário — calibrar com um conjunto maior de perguntas sem cobertura. Registrado como ajuste pendente (evita tanto falso-"não sei" quanto alucinação).

---

## Resumo

| # | Problema | Correção | Status |
|---|----------|----------|--------|
| 1 | Embedding EN-only em base PT-BR | Modelo multilíngue | ✅ resolvido (maior impacto) |
| 2 | Contradição de versões (PROC-042 v1/v2) | Vigência no dado + filtro de obsoletos | ✅ resolvido |
| 3 | FAQ informal vence normativo | Re-rank por autoridade | ⚠️ parcial → roadmap: busca híbrida BM25 |
| 4 | Pergunta sem cobertura retorna ruído | Limiar de confiança | ⚠️ implementado, calibração pendente |

**Conclusão de engenharia:** os dois problemas que o modelo sozinho **não** resolve (versões contraditórias e FAQ vs normativo) são problemas de **dados e arquitetura de retrieval**, não de prompt — reforçando que RAG é um sistema de engenharia de dados. Trocar o modelo deu o maior ganho de uma tacada, mas os ganhos finais exigem curadoria (vigência) e busca híbrida.
