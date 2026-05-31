"""
Etapa 2 do pipeline — BUSCA (retrieval).

Recebe uma pergunta, gera o embedding da pergunta com o MESMO modelo da ingestão
e busca os TOP_K chunks mais similares no ChromaDB (similaridade de cosseno).

Expõe a função `buscar(pergunta, k)` que devolve uma lista de resultados com
texto, metadados e score de similaridade.
"""

from dataclasses import dataclass
from functools import lru_cache

import chromadb
from sentence_transformers import SentenceTransformer

from config import (BOOST_NORMATIVO, CANDIDATOS_MULTIPLICADOR, CHROMA_DIR,
                    COLLECTION_NAME, EMBEDDING_MODEL, FILTRAR_OBSOLETOS,
                    FONTES_INFORMAIS, SIMILARIDADE_MINIMA, TOP_K)


@dataclass
class Resultado:
    chunk_id: str
    ref: str
    doc_id: str
    secao: str
    titulo_secao: str
    texto: str
    similaridade: float   # 1.0 = idêntico; quanto maior, mais relevante
    obsoleto: bool = False
    confiavel: bool = True   # similaridade >= SIMILARIDADE_MINIMA


@lru_cache(maxsize=1)
def _modelo() -> SentenceTransformer:
    return SentenceTransformer(EMBEDDING_MODEL)


@lru_cache(maxsize=1)
def _colecao():
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    return client.get_collection(COLLECTION_NAME)


def buscar(pergunta: str, k: int = TOP_K,
           filtrar_obsoletos: bool = FILTRAR_OBSOLETOS,
           rerank_autoridade: bool = True) -> list[Resultado]:
    emb = _modelo().encode([pergunta], normalize_embeddings=True)[0].tolist()
    # Correção #3: filtra documentos obsoletos no próprio retrieval (vigência no dado).
    where = {"obsoleto": False} if filtrar_obsoletos else None
    # Correção #4: busca um pool maior de candidatos para o re-rank por autoridade.
    n_candidatos = k * CANDIDATOS_MULTIPLICADOR if rerank_autoridade else k
    res = _colecao().query(
        query_embeddings=[emb],
        n_results=n_candidatos,
        where=where,
        include=["documents", "metadatas", "distances"],
    )
    candidatos = []
    for doc, meta, dist in zip(
        res["documents"][0], res["metadatas"][0], res["distances"][0]
    ):
        # ChromaDB devolve distância de cosseno (0 = idêntico). Convertendo para
        # similaridade legível: similaridade = 1 - distância.
        sim = round(1.0 - dist, 4)
        doc_id = meta.get("doc_id", "")
        # bônus de autoridade: documentos normativos (não-FAQ) ganham um empurrão.
        boost = 0.0 if doc_id in FONTES_INFORMAIS else BOOST_NORMATIVO
        candidatos.append((sim + boost, Resultado(
            chunk_id=f"{doc_id}#{meta.get('secao')}",
            ref=meta.get("ref", ""),
            doc_id=doc_id,
            secao=meta.get("secao", ""),
            titulo_secao=meta.get("titulo_secao", ""),
            texto=doc,
            similaridade=sim,
            obsoleto=bool(meta.get("obsoleto", False)),
            confiavel=sim >= SIMILARIDADE_MINIMA,   # correção #2: limiar de confiança
        )))

    # re-ordena pelo score com boost e corta no TOP_K
    candidatos.sort(key=lambda x: x[0], reverse=True)
    return [r for _, r in candidatos[:k]]


if __name__ == "__main__":
    import sys
    pergunta = " ".join(sys.argv[1:]) or "Qual o prazo de devolução?"
    print(f"Pergunta: {pergunta}\n")
    for i, r in enumerate(buscar(pergunta), 1):
        print(f"{i}. [{r.ref or r.chunk_id}] sim={r.similaridade}  ({r.doc_id} §{r.secao})")
        print(f"   {r.texto[:120].replace(chr(10), ' ')}...\n")
