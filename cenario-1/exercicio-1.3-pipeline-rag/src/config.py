"""
Configuração central do pipeline de RAG (PoC NovaTech).

Mantém num único lugar os parâmetros que mais mudam durante a experimentação:
modelo de embedding, estratégia de chunking e parâmetros de busca. Assim, o
exercício de "ajustar chunking e ver o efeito no retrieval" não exige caçar
constantes espalhadas pelo código.
"""

from pathlib import Path

# --- Caminhos ---------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent          # .../exercicio-1.3-pipeline-rag
DADOS_DIR = BASE_DIR / "dados"                              # 5 documentos .md da NovaTech
CHROMA_DIR = BASE_DIR / "chroma_db"                         # vector store persistente
GABARITO_PATH = BASE_DIR / "gabarito.json"                 # mapa de cobertura (Anexo B)

# --- Modelo de embedding ----------------------------------------------------
# RODADA 1 (baseline): all-MiniLM-L6-v2 — sugerido no enunciado, mas treinado
#   majoritariamente em inglês. Retrieval em PT-BR ficou fraco (ver
#   resultados-rodada1-baseline-minilm.json e problemas-e-correcoes.md).
# RODADA 2 (corrigido): modelo MULTILÍNGUE, muito melhor para português.
#   Esta é a correção #1 derivada dos testes.
EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
EMBEDDING_MODEL_BASELINE = "sentence-transformers/all-MiniLM-L6-v2"  # mantido p/ comparação

# --- Estratégia de chunking -------------------------------------------------
# Chunking POR SEÇÃO (ver justificativa no README). Estes limites só entram em
# ação quando uma seção é grande demais para virar um único chunk.
CHUNK_MAX_CHARS = 1200      # ~300 tokens; teto antes de subdividir uma seção
CHUNK_OVERLAP_CHARS = 150   # sobreposição quando uma seção precisa ser quebrada
MIN_CHUNK_CHARS = 40        # corpo menor que isso é mesclado ao chunk seguinte

# --- Parâmetros de busca ----------------------------------------------------
TOP_K = 5                   # nº de chunks recuperados por query (subiu de 4 -> 5 na rodada 2)

# Correção #2: limiar mínimo de similaridade. Abaixo disso, o chunk é considerado
# pouco confiável; perguntas sem cobertura (frete < 500kg) caem aqui e o gerador
# deve responder "não encontrei" em vez de alucinar.
SIMILARIDADE_MINIMA = 0.45

# Correção #3: documentos obsoletos. PROC-042 v1 coexiste com a v2 sem hierarquia
# no SharePoint. Tratamos a vigência NO DADO: marcamos a v1 como obsoleta na
# ingestão e, por padrão, filtramos no retrieval para não misturar versões.
DOCS_OBSOLETOS = {"PROC-042"}     # doc_id da versão antiga do frete especial
FILTRAR_OBSOLETOS = True

# Correção #4: re-ranking por autoridade da fonte. O FAQ é informal e, por ser
# escrito em forma de pergunta ("Cliente perguntou se pode devolver..."), tende a
# vencer os documentos normativos na similaridade pura. Buscamos um pool maior de
# candidatos e damos um pequeno bônus aos documentos normativos antes de cortar no
# TOP_K. O bônus é pequeno de propósito: quando só o FAQ cobre o assunto
# (ex.: carga danificada), ele ainda vence.
FONTES_INFORMAIS = {"FAQ"}
BOOST_NORMATIVO = 0.08
CANDIDATOS_MULTIPLICADOR = 4       # pool = TOP_K * este fator, antes do re-rank

# --- Coleção ----------------------------------------------------------------
COLLECTION_NAME = "novatech_docs"
