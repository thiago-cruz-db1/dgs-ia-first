# Exercício 1.1 — Análise de Viabilidade Técnica (Desenvolvedor)

> **Projeto:** Assistente de IA para o time de atendimento da NovaTech (logística)
> **Autor:** Thiago Cruz (Desenvolvedor) — produzido com apoio do Claude (Claude Code)
> **Tópicos:** Fundamentos de LLM (tokens, context window), Engenharia de Contexto (orçamento de atenção, *lost in the middle*), RAG (desafios de extração)

Esta análise responde à pergunta do Tech Lead: *o assistente é tecnicamente viável dada a documentação da NovaTech, e qual o impacto do gerenciamento de contexto na arquitetura?* O documento é a versão **v2**, já refinada após uma rodada de revisão crítica com o Claude (ver `iteracao-com-claude.md`).

---

## 1. Desafios de extração e chunking por tipo de fonte

A qualidade de um sistema RAG é limitada pela qualidade da extração: **o modelo nunca vê o documento, só vê o texto que o pipeline conseguiu extrair**. Cada tipo de fonte da NovaTech tem um modo de falha próprio.

| Fonte | Desafio para o pipeline | Como afeta a resposta | Estratégia de tratamento |
|-------|-------------------------|-----------------------|--------------------------|
| **PDFs com tabelas complexas** (tabela de frete, 15+ colunas) | Extratores de PDF "achatam" tabelas: lêem por coluna ou misturam células, perdendo a relação linha↔coluna. O multiplicador do Sudeste pode acabar associado à linha errada. | O assistente cita um número de frete **plausível mas errado** — pior que não responder, porque parece confiável. | Extrair tabelas com ferramenta dedicada (`camelot`/`pdfplumber`/Azure Document Intelligence *Layout*), converter cada tabela em Markdown/HTML preservando cabeçalhos, e **nunca cortar uma tabela entre chunks** (chunk = tabela inteira + seu título). |
| **PDFs escaneados** (~15% da base, exige OCR) | Sem camada de texto. OCR introduz erros (1 vs l, 0 vs O), e números de SLA/frete são exatamente onde erro de OCR é mais danoso. | Valores numéricos corrompidos → respostas factualmente erradas e não detectáveis pelo modelo. | OCR com Azure Document Intelligence (melhor que Tesseract para PT-BR), **flag de confiança por documento**; documentos com baixa confiança de OCR vão para revisão humana antes de indexar; marcar metadado `origem=ocr` para rastrear. |
| **Wiki Confluence** (links internos + macros) | Conteúdo real mora em páginas linkadas e em macros (ex.: "incluir página"). Exportar uma página isolada traz texto incompleto ("ver página X"). | Respostas com lacunas: o chunk recuperado referencia informação que não foi indexada. | Exportar via API do Confluence resolvendo *includes*/macros para texto final; preservar o link de origem como metadado de citação; achatar a hierarquia de páginas em documentos autocontidos. |
| **Planilhas XLSX** (fórmulas interdependentes) | O valor de uma célula é uma fórmula (`=B2*1.1`); ler o arquivo cru traz a fórmula, não o resultado. Relações entre abas se perdem ao linearizar. | O assistente "lê" `=B2*1.1` como texto e não sabe o multiplicador real. | Ler os **valores calculados** (não as fórmulas) via `openpyxl data_only=True` / `pandas`; serializar cada linha como frase ("Região Norte: multiplicador 1.8") em vez de despejar a grade; uma linha lógica = uma unidade de chunk. |

**Conclusão da seção:** não existe "converter tudo para texto" — cada formato exige um extrator e uma estratégia de chunking própria. Tabelas e planilhas são os maiores riscos porque o erro é silencioso (número errado com aparência correta).

---

## 2. Estimativa do tamanho da base em tokens

Regra prática usada: **1 token ≈ 0,75 palavra** (logo, `tokens ≈ palavras ÷ 0,75`).

| Fonte | Volume | Palavras (estimativa) | Tokens (÷ 0,75) |
|-------|--------|----------------------|-----------------|
| PDFs SharePoint | 800 docs × 10 pág. × ~600 palavras/pág. | 4.800.000 | **~6,4 M** |
| Wiki Confluence | 400 pág. × ~1.500 palavras | 600.000 | **~0,8 M** |
| Planilhas | 50 × ~15.000 palavras-equivalentes (linhas linearizadas) | 750.000 | **~1,0 M** |
| **Total (regra 0,75)** | | **~6,15 M palavras** | **≈ 8,2 M tokens** |

**Ajuste para PT-BR (nuance importante):** a regra de 0,75 palavra/token é calibrada para inglês. O português tokeniza pior (palavras mais longas, acentuação, sufixos), tipicamente **~0,55–0,6 palavra/token**. Recalculando com 0,6: **≈ 10–11 M tokens**. Por isso trabalho com a faixa **8–11 M tokens** e adoto ~10 M como número de planejamento — coerente com a estimativa de ~12 M citada pelo Tech Lead.

> **Por que isso importa para a arquitetura:** 10 M tokens **não cabem** em nenhuma janela de contexto (a maior hoje é ~1 M tokens, e ainda assim seria caríssimo e degradado). Isso **confirma a necessidade de RAG**: indexamos tudo no vector store e só trazemos para o contexto os poucos chunks relevantes por query. A base inteira nunca entra no prompt.

---

## 3. Análise de orçamento de contexto (context budget)

Premissa do enunciado: GPT-4o, janela de **128K tokens**; system prompt + instruções ≈ **2K tokens**.

**Quanto sobra e quantos chunks cabem (teórico):**
```
Janela total:                       128.000 tokens
(-) System prompt + guardrails:      -2.000
(-) Reserva para a resposta:         -1.500   (saída do modelo)
(-) Histórico de conversa (Teams):   -4.000   (sessão com várias perguntas)
---------------------------------------------
Orçamento útil p/ chunks:          ~120.500 tokens
Chunks de ~500 tokens que "cabem":   ~241 chunks
```

**Mas "cabe" ≠ "deve".** Encher o contexto com 240 chunks é o caminho mais rápido para **piorar** a resposta, por dois motivos:

- **Lost in the middle:** modelos processam bem o início e o fim do contexto, mas "esquecem" o que está no meio. Com 240 chunks, o chunk decisivo provavelmente cai na zona morta.
- **Orçamento de atenção:** cada chunk irrelevante compete por atenção com o relevante e dilui o sinal. Mais contexto ruim afoga o pouco contexto bom.

**Decisão de engenharia — TOP_K entre 4 e 8 chunks:**
```
8 chunks × 500 tokens = 4.000 tokens de contexto recuperado
+ 2.000 (system) + 1.500 (resposta) + 4.000 (histórico) ≈ 11.500 tokens/query
```
Isso usa **<10% da janela** — de propósito. O objetivo é maximizar relevância, não ocupação. Sobra folga para perguntas multi-domínio (que precisam de chunks de SLA + frete + devolução ao mesmo tempo) sem estourar o orçamento.

| Cenário | TOP_K sugerido | Racional |
|---------|----------------|----------|
| Pergunta simples e específica | 3–4 | Resposta vive em 1–2 seções; mais chunks só adicionam ruído. |
| Pergunta multi-domínio | 6–8 | Precisa cobrir 3 assuntos; ainda longe do limite de atenção. |
| Conversa longa no Teams | reduzir histórico, manter chunks | O risco é o histórico crescer e empurrar os chunks para o "meio". |

---

## 4. Estratégia de chunking recomendada

**Recomendação: chunking por seção semântica, com cabeçalho de contexto e tabelas inteiras** — e **não** "512 tokens fixos".

Justificativa ligada ao tipo de pergunta e ao *lost in the middle*:

1. **O tipo de pergunta é "fato pontual".** O atendente pergunta "qual o multiplicador do Sudeste?" — a resposta é uma seção/linha específica. Chunk por seção entrega a unidade de informação completa (a tabela inteira), enquanto 512-fixos cortariam a tabela no meio e separariam o cabeçalho dos valores.
2. **Cabeçalho de contexto em cada chunk.** Prefixar `[PROC-042-v2 | seção 2.1: Multiplicadores]` ao chunk ancora o embedding e evita o chunk órfão (um trecho que, recuperado sozinho, não diz de que documento/versão é — crítico quando há PROC-042 v1 e v2).
3. **Overlap só quando necessário.** Seções pequenas não precisam de overlap (já são autocontidas). Overlap de ~10–15% só entra quando uma seção é grande demais e precisa ser subdividida, para não perder contexto na fronteira.
4. **Mitiga lost in the middle pela quantidade, não pela posição:** como cada chunk é uma unidade densa e relevante, bastam poucos (4–8) — e com poucos chunks não existe "meio" perigoso.

> Esta estratégia está implementada no exercício 1.3 (`src/chunking.py`) e validada contra o gabarito do Anexo B.

---

## 5. Riscos técnicos transversais (não só de extração)

| Risco | Probabilidade | Impacto | Mitigação acionável |
|-------|---------------|---------|---------------------|
| **Contradição PROC-042 vs v2** chega ao contexto e o modelo mistura multiplicadores (1.0 vs 1.1 para Sudeste) | Alta | Resposta com valor de frete errado | Metadado de **vigência/data** por documento no pipeline; instrução no system prompt para priorizar a versão mais recente e sinalizar a anterior; idealmente filtrar a v1 obsoleta do índice. |
| **FAQ informal recuperado para pergunta crítica** (FAQ-32 carga perigosa + expresso) sem respaldo normativo | Média | Assistente afirma com confiança algo não-oficial | Marcar fonte como `informal` no metadado; system prompt: normativo prevalece sobre FAQ; ranquear documentos normativos acima do FAQ. |
| **Pergunta sem cobertura** (frete < 500kg) → modelo inventa | Média | Alucinação factual | Limiar de similaridade mínimo: abaixo dele, responder "não encontrei" em vez de gerar. |
| **Context rot em sessões longas no Teams** (5+ perguntas) | Média | Respostas tardias ignoram chunks e repetem o histórico | Limpar/resumir histórico entre perguntas independentes; cada pergunta reabre retrieval; não acumular chunks de perguntas anteriores. |

---

## 6. Veredito de viabilidade

**Viável**, com três condições inegociáveis:
1. A qualidade depende mais do **pipeline de ingestão** (extração de tabelas, OCR, versionamento) do que do modelo. É um projeto de **engenharia de dados** com um LLM no fim, não "plugar um LLM".
2. **Versionamento de documentos** (PROC-042 vs v2) precisa ser resolvido no dado, não delegado ao modelo.
3. O contexto deve ser **gerenciado, não maximizado**: poucos chunks de alta relevância, com folga de orçamento.

O volume (~10 M tokens) confirma RAG como arquitetura correta. Os maiores riscos são silenciosos (tabela mal extraída, versão errada) — exigem validação automatizada de retrieval (feita no exercício 1.3) e não só "testar algumas perguntas".
