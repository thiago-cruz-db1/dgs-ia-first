# Histórico de Iteração com o Claude — Exercício 1.1

> Evidência do ciclo **gerar → revisar criticamente → refinar**. A análise final (`analise-tecnica.md`) é a v2. Abaixo, o que mudou da v1 para a v2 e por quê. A revisão foi conduzida pedindo ao Claude que atuasse como revisor técnico ("o que está fraco, otimista demais ou faltando?").

---

## Rodada 1 — Rascunho inicial (v1)

**Prompt usado:**
> "Você é dev sênior. Analise a viabilidade técnica de um RAG sobre ~1.250 documentos de logística (PDFs com tabelas, PDFs escaneados, wiki Confluence, planilhas). Cubra: desafios por tipo de fonte, estimativa de tokens, orçamento de contexto (GPT-4o 128K) e estratégia de chunking. Seja específico."

**O que a v1 produziu (resumo):**
- Desafios por fonte — OK, mas genéricos ("PDFs são difíceis de extrair").
- Estimativa de tokens: deu um número único (~6 M) com a regra 0,75, **sem ajuste para PT-BR**.
- Orçamento de contexto: calculou que "cabem ~250 chunks" e sugeriu **usar bastante contexto** para "não perder informação". ⚠️
- Chunking: sugeriu "512 tokens com overlap de 50" sem amarrar ao tipo de pergunta.

---

## Rodada 2 — Revisão crítica (Claude como revisor)

**Prompt usado:**
> "Revise criticamente a análise acima como se fosse o Tech Lead. Aponte: (1) estimativas otimistas ou furadas, (2) recomendações que contrariam boas práticas de context engineering, (3) o que falta de específico ao domínio NovaTech."

**Pontos que o Claude levantou e que eu incorporei:**

| # | Crítica do Claude | Como tratei na v2 |
|---|-------------------|-------------------|
| 1 | "A estimativa ignora que **PT-BR tokeniza pior que inglês**; o número está subestimado." | Adicionei o ajuste 0,55–0,6 palavra/token → faixa 8–11 M tokens, com explicação. |
| 2 | "'Usar bastante contexto para não perder informação' está **errado**: contraria *lost in the middle* e orçamento de atenção. Mais contexto ruim piora a resposta." | Reescrevi a seção 3: separei "cabe" de "deve", justifiquei TOP_K 4–8 e a decisão de usar <10% da janela **de propósito**. |
| 3 | "Chunking de '512 fixos' **corta tabelas** — justamente o pior caso da NovaTech (tabela de frete). E não está justificado pelo tipo de pergunta." | Troquei por chunking **por seção** com tabela inteira + cabeçalho de contexto, justificado pelo padrão de pergunta "fato pontual". |
| 4 | "Falta o risco silencioso: tabela mal extraída gera **número plausível e errado**, pior que não responder." | Adicionei essa observação explícita na seção 1 e no veredito. |
| 5 | "Não conecta o volume (~10 M) à **decisão arquitetural** (por que RAG e não 'jogar tudo no contexto')." | Adicionei o box na seção 2 ligando 10 M tokens → RAG obrigatório. |

---

## Rodada 3 — Refinamento e validação cruzada (v2)

Após incorporar as críticas, pedi ao Claude um último passe focado em coerência entre seções (a recomendação de chunking da seção 4 bate com o TOP_K da seção 3?) e em remover qualquer recomendação não-acionável ("monitorar"). Resultado: as mitigações da seção 5 ganharam responsável/ação concreta, e a estratégia de chunking foi amarrada à implementação real do 1.3.

**Aprendizado do ciclo:** o maior ganho não veio do primeiro output, mas do passe de *devil's advocate*. A v1 tinha um erro conceitual (maximizar contexto) que passaria despercebido sem a revisão crítica — exatamente o tipo de armadilha que a trilha quer que a gente aprenda a pegar.
