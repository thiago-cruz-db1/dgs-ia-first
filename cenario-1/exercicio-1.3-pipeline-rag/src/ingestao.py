"""
Etapa 1 do pipeline — INGESTÃO.

Lê os 5 documentos da NovaTech (pasta dados/), divide em chunks por seção,
gera embeddings com all-MiniLM-L6-v2 e armazena no ChromaDB (persistente).

Uso:
    python src/ingestao.py
"""

import json

import chromadb
from sentence_transformers import SentenceTransformer

from config import (CHROMA_DIR, COLLECTION_NAME, DADOS_DIR, EMBEDDING_MODEL,
                    GABARITO_PATH)
from chunking import chunk_documento


def carrega_mapa_refs() -> dict:
    dados = json.loads(GABARITO_PATH.read_text(encoding="utf-8"))
    return dados["mapa_secao_para_ref"]


def coleta_chunks() -> list:
    mapa = carrega_mapa_refs()
    todos = []
    for arquivo in sorted(DADOS_DIR.glob("*.md")):
        chunks = chunk_documento(arquivo, mapa)
        print(f"  {arquivo.name}: {len(chunks)} chunks")
        todos.extend(chunks)
    return todos


def ingerir(reset: bool = True) -> int:
    print(f"[1/3] Lendo documentos de {DADOS_DIR} e gerando chunks...")
    chunks = coleta_chunks()
    print(f"  total: {len(chunks)} chunks")

    print(f"[2/3] Carregando modelo de embedding ({EMBEDDING_MODEL})...")
    modelo = SentenceTransformer(EMBEDDING_MODEL)
    textos = [c.texto for c in chunks]
    embeddings = modelo.encode(textos, show_progress_bar=False, normalize_embeddings=True)

    print(f"[3/3] Persistindo no ChromaDB em {CHROMA_DIR}...")
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    if reset:
        try:
            client.delete_collection(COLLECTION_NAME)
        except Exception:
            pass
    colecao = client.get_or_create_collection(
        name=COLLECTION_NAME, metadata={"hnsw:space": "cosine"}
    )
    colecao.add(
        ids=[c.id for c in chunks],
        documents=[c.texto for c in chunks],
        embeddings=[e.tolist() for e in embeddings],
        metadatas=[c.metadados for c in chunks],
    )
    print(f"OK — {colecao.count()} chunks indexados na coleção '{COLLECTION_NAME}'.")
    return colecao.count()


if __name__ == "__main__":
    ingerir(reset=True)
