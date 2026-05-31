# Exercício 1.3 — Pipeline de RAG (PoC open-source)

> **Papel:** Desenvolvedor · **Tópicos:** RAG (ingestão → embedding → retrieval), Engenharia de Contexto (chunk como unidade de contexto)
> **Stack (100% gratuita/open-source):** Python · ChromaDB (vector store local) · sentence-transformers (`all-MiniLM-L6-v2`) · geração via Claude (chat).

Prova de conceito funcional do pipeline de RAG sobre os 5 documentos da NovaTech, **antes** de investir em licenças Azure. Ingere os documentos, gera embeddings, armazena no ChromaDB, busca por similaridade e monta o prompt para o LLM.

---

## Estrutura

```
exercicio-1.3-pipeline-rag/
├── dados/                      # 5 documentos .md da NovaTech (fonte de ingestão)
├── src/
│   ├── config.py               # parâmetros (modelo, chunking, TOP_K)
│   ├── chunking.py             # chunking por seção (preserva tabelas)
│   ├── ingestao.py             # ETAPA 1: lê docs, gera embeddings, indexa no Chroma
│   ├── busca.py                # ETAPA 2: pergunta -> embedding -> top-K chunks
│   └── montagem_prompt.py      # ETAPA 3: chunks + pergunta -> prompt final p/ LLM
├── gabarito.json               # mapa de cobertura do Anexo B (pergunta -> chunks)
├── testes.py                   # avalia retrieval contra o gabarito
├── resultados-testes.json      # saída do testes.py (gerado)
├── resultados-testes.md        # relatório legível dos 5 testes (gerado)
├── problemas-e-correcoes.md    # 2+ problemas reais encontrados + correções
└── requirements.txt
```

---

## Como rodar

```powershell
# 1. (opcional) criar venv
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. instalar dependências
pip install -r requirements.txt

# 3. ingestão (lê dados/, gera embeddings, popula chroma_db/)
python src/ingestao.py

# 4. avaliar retrieval contra o gabarito do Anexo B
python testes.py

# 5. ver o prompt montado para uma pergunta (cole no Claude para gerar a resposta)
python src/montagem_prompt.py "Qual o prazo de devolução para carga perigosa?"
```

---

## As 3 etapas do pipeline

1. **Ingestão (`ingestao.py`):** lê os `.md`, aplica chunking por seção, gera embeddings normalizados com `all-MiniLM-L6-v2` e persiste no ChromaDB com métricas de cosseno. Cada chunk guarda metadados (`doc_id`, `secao`, `ref` do Anexo B).
2. **Busca (`busca.py`):** embeda a pergunta com o **mesmo modelo** e recupera os `TOP_K` chunks mais similares (similaridade = 1 − distância de cosseno).
3. **Montagem de prompt (`montagem_prompt.py`):** monta `system prompt (v2 do exercício 1.2)` + `chunks numerados com fonte` + `pergunta`, pronto para enviar ao LLM. A geração em si é feita colando esse prompt no Claude (chat), conforme o enunciado.

---

## Estratégia de chunking (e por que não "512 tokens fixos")

**Decisão: chunking por seção semântica, tabela inteira, com cabeçalho de contexto.**

Justificativa:
- **O padrão de pergunta é "fato pontual"** ("qual o multiplicador do Sudeste?", "prazo de devolução?"). A resposta vive numa seção/tabela específica. A seção é a unidade natural de recuperação.
- **Tabelas nunca são cortadas.** A tabela de multiplicadores e a tabela de SLA são o coração do domínio; 512-fixos as cortaria, separando cabeçalho dos valores → número errado. O chunker trata a seção inteira (com a tabela) como um chunk.
- **Cabeçalho de contexto** (`[PROC-042-v2 | seção 2.1: Multiplicadores]`) é prefixado a cada chunk. Isso ancora o embedding e resolve o **chunk órfão**: recuperado isolado, o trecho ainda diz de qual documento/versão é — essencial porque PROC-042 v1 e v2 têm conteúdo quase idêntico.
- **Overlap só sob demanda:** seções pequenas já são autocontidas; overlap (~150 chars) só é aplicado quando uma seção excede o teto e precisa ser subdividida por parágrafo.

Parâmetros em `config.py`: `CHUNK_MAX_CHARS=1200`, `CHUNK_OVERLAP_CHARS=150`, `TOP_K=4`.

---

## Evidência de uso de IA na geração do código

Ver `../evidencias/uso-ia-codegen-1.3.md` — registra os prompts/decisões na geração do código (chunker, conversão distância→similaridade, re-rank, script de testes) e o que foi aceito, ajustado ou rejeitado com julgamento próprio. Ferramenta usada: **Claude Code** (permitido pelo CTO junto a GitHub Copilot/Claude).

## Resultados

Ver `resultados-testes.md` (5+ testes vs gabarito) e `problemas-e-correcoes.md` (problemas reais + correções).
