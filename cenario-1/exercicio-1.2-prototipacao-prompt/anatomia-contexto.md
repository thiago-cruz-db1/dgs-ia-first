# Anatomia do Contexto — Exercício 1.2

> Decomposição do que o modelo realmente recebe a cada query, separando o que é **estático** (vai em toda chamada, raramente muda) do que é **dinâmico** (muda a cada pergunta). Isto é engenharia de contexto: o "prompt" não é só o system prompt — é todo o contexto montado, com um orçamento por parte.

## Partes do contexto

| Parte | Estático/Dinâmico | Muda quando | Tokens (estimativa) |
|-------|-------------------|-------------|---------------------|
| System prompt + guardrails (v2) | **Estático** | Só em deploy de nova versão do prompt | ~450 |
| Metadados do cliente (tier, contrato) | **Dinâmico** | A cada cliente/chamado | ~50 |
| Chunks recuperados (TOP_K = 4) | **Dinâmico** | A cada pergunta (retrieval) | ~2.000 (4 × ~500) |
| Pergunta do atendente | **Dinâmico** | A cada pergunta | ~30 |
| Histórico da conversa (Teams) | **Dinâmico, crescente** | Acumula a cada turno da sessão | 0 → ~4.000+ |
| Reserva para a resposta do modelo | (saída) | — | ~1.500 |

## Orçamento total por query

```
Estático (system):                       ~450 tokens   (fixo)
Dinâmico (cliente + chunks + pergunta): ~2.080 tokens   (por pergunta)
Histórico (cresce na sessão):          0–4.000 tokens   (variável)
Reserva de resposta:                   ~1.500 tokens
---------------------------------------------------------------
Pico típico por query:                 ~8.000 tokens   (<7% de 128K)
```

## Decisões de engenharia de contexto

1. **System prompt é estático e pequeno (~450 tokens):** cabe em toda query sem pesar. Por ser estático, é candidato a **prompt caching** — economiza custo/latência em produção, já que não muda entre chamadas.
2. **Chunks são o maior bloco dinâmico:** por isso TOP_K é deliberadamente baixo (4). Cada chunk a mais é custo recorrente em toda query e risco de *lost in the middle*.
3. **O histórico é o componente perigoso:** cresce a cada turno e pode empurrar os chunks (informação mais relevante) para o "meio" do contexto, onde o modelo presta menos atenção. **Mitigação:** tratar cada pergunta como independente por padrão (resetar/resumir histórico entre perguntas não relacionadas), em vez de acumular tudo.
4. **Ordem importa:** system prompt no topo (instruções), chunks logo após (informação), pergunta por último (perto do fim, zona de alta atenção). Isso posiciona pergunta e instruções fora da zona morta do meio.

## Ligação com o exercício 1.3

A parte estática (system prompt v2) e a montagem do bloco dinâmico (chunks numerados + fonte + pergunta no fim) estão implementadas em `../exercicio-1.3-pipeline-rag/src/montagem_prompt.py`.
