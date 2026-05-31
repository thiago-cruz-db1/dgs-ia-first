# Evidência de uso de IA na geração do código — Exercício 1.3

> **Ferramenta:** Claude Code (assistente de código por IA, equivalente ao GitHub Copilot para fins do exercício — uso permitido pelo CTO: "usem GitHub Copilot, Claude ou Claude Code; usem a licença que tiverem").
> **Princípio:** a IA gerou rascunhos; o julgamento técnico (aceitar, ajustar, rejeitar) foi meu. Abaixo, os pontos onde a IA acelerou o trabalho e onde precisei corrigir/decidir.

---

## 1. Estratégia de chunking (`chunking.py`)

**Pedido à IA:** "gere um chunker para markdown que divida por seções (## e ###), preserve tabelas inteiras e adicione um cabeçalho de contexto a cada chunk."

**O que a IA propôs primeiro:** um `RecursiveCharacterTextSplitter` do LangChain com `chunk_size=512`.

**Decisão (REJEITADO):** rejeitei. 512 fixos corta a tabela de multiplicadores no meio — justamente o pior caso da NovaTech. Pedi a versão por seção, com `_subdivide` só acionado quando a seção excede o teto. Mantive controle manual em vez da abstração do LangChain (entender o que está acontecendo > conveniência).

**Ajuste meu:** o mapeamento seção→ref do Anexo B (`_ref_do_chunk`) e o tratamento de heading sem corpo (`## 3` antes de `### 3.1`) foram refinados por mim depois de ver chunks vazios na primeira execução.

---

## 2. Conversão distância → similaridade (`busca.py`)

**Completion da IA:** retornou direto o campo `distances` do ChromaDB como "score".

**Decisão (AJUSTADO):** isso confunde — no ChromaDB com cosseno, **menor distância = mais similar**. Reportar "score" cru deixaria o relatório invertido. Ajustei para `similaridade = 1 - distância`, deixando explícito no comentário. Validei com T4 (Platinum) que a #1 tinha a maior similaridade.

---

## 3. Re-rank por autoridade (`busca.py`)

**Pedido à IA:** "preciso dar prioridade a documentos normativos sobre o FAQ no ranking."

**O que a IA propôs:** filtrar o FAQ fora dos resultados.

**Decisão (REJEITADO + reformulado):** rejeitei filtrar o FAQ — o teste T7 (carga danificada) só é respondido pelo FAQ-38; removê-lo quebraria esse caso. Reformulei para um **bônus aditivo pequeno** (`BOOST_NORMATIVO=0.08`) sobre um pool maior de candidatos, preservando o FAQ quando ele é a única fonte. Confirmei com os testes que T7 continuou ✅.

---

## 4. Script de testes (`testes.py`)

**Uso da IA (ACEITO com ajustes):** a IA gerou rapidamente o laço de avaliação e a serialização JSON. Bom ponto de partida.

**Ajuste meu:** a classificação OK/PARCIAL/FALHA e o caso especial **SEM-COBERTURA** (pergunta sem resposta na base, onde sucesso = NÃO recuperar) foram especificados por mim — a IA tratava tudo como pass/fail binário, o que não serve para avaliar RAG (que tem graus de qualidade).

---

## 5. Onde a IA ajudou mais

- Boilerplate de ChromaDB (`PersistentClient`, `get_or_create_collection`, `query` com `include`).
- `@lru_cache` para não recarregar modelo/coleção a cada chamada de `buscar`.
- Estrutura de `dataclass` para `Chunk` e `Resultado`.

## Onde o julgamento foi meu (não delegável)

- **Estratégia de chunking** (por seção, não fixo) — decisão de arquitetura.
- **Tratar vigência no dado** (marcar v1 obsoleta) em vez de delegar ao prompt.
- **Diagnóstico dos 4 problemas** a partir dos resultados e a escolha das correções.
- **Parar de tunar** quando perceber que ia virar overfitting ao gabarito (T2/T3 ficam para busca híbrida, não para gambiarra).

> Resumo: a IA foi um acelerador de implementação. As decisões que definem a qualidade do RAG — chunking, versionamento, re-rank, critério de teste — exigiram entendimento de que **RAG é engenharia de dados**, e foram minhas.
