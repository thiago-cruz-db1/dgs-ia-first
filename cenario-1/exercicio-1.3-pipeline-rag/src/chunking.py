"""
Chunking por seção para os documentos da NovaTech.

Estratégia (justificada no README):
- Os documentos são estruturados em seções numeradas (## 3, ### 3.1, "Item 8 —").
  Uma seção é uma unidade semântica completa: a tabela de multiplicadores, o prazo
  de devolução, a definição de incidente crítico. Quebrar no meio de uma seção
  separaria a tabela do seu cabeçalho e degradaria o retrieval.
- Por isso o chunk-base é a SEÇÃO. Tabelas markdown nunca são cortadas, porque
  vivem inteiras dentro de uma seção.
- Cada chunk recebe um cabeçalho de contexto (título do documento + caminho da
  seção) prefixado ao texto. Isso ancora o embedding e evita o "chunk órfão"
  (um trecho que perde o assunto quando recuperado fora do documento).
- Só quando uma seção excede CHUNK_MAX_CHARS ela é subdividida por parágrafos,
  com sobreposição (CHUNK_OVERLAP_CHARS) para não perder contexto na fronteira.

Cada chunk carrega metadados: doc_id, secao (número/identificador) e ref
(código do Anexo B, quando aplicável) para permitir comparação com o gabarito.
"""

import re
from dataclasses import dataclass, field
from pathlib import Path

from config import (CHUNK_MAX_CHARS, CHUNK_OVERLAP_CHARS, DOCS_OBSOLETOS,
                    MIN_CHUNK_CHARS)

# doc_id de cada arquivo (usado em metadados e no mapa do gabarito)
ARQUIVO_PARA_DOC_ID = {
    "POL-001-politica-devolucao.md": "POL-001",
    "PROC-042-frete-especial-v1.md": "PROC-042",
    "PROC-042-v2-frete-especial-revisado.md": "PROC-042-v2",
    "SLA-2024-tabela-sla-clientes.md": "SLA-2024",
    "FAQ-atendimento.md": "FAQ",
}


@dataclass
class Chunk:
    id: str
    texto: str          # texto com cabeçalho de contexto, pronto para embedding
    doc_id: str
    secao: str          # "3.2", "2.1", "Item 8" ...
    ref: str            # código Anexo B ("POL-001-B") ou "" se não mapeado
    titulo_secao: str = ""
    metadados: dict = field(default_factory=dict)


def _detecta_secao(linha_heading: str, doc_id: str) -> str:
    """
    Extrai o identificador de seção a partir da linha de heading.
    - Documentos POL/PROC/SLA: '### 3.2. Exceções' -> '3.2'; '## 2. Fórmula' -> '2'
    - FAQ: '### Item 8 — ...' -> 'Item 8'
    """
    texto = linha_heading.lstrip("#").strip()
    m_item = re.match(r"Item\s+(\d+)", texto)
    if m_item:
        return f"Item {m_item.group(1)}"
    m_num = re.match(r"(\d+(?:\.\d+)*)", texto)
    if m_num:
        return m_num.group(1)
    return texto[:40]


def _ref_do_chunk(doc_id: str, secao: str, mapa_secao_para_ref: dict) -> str:
    """Resolve o código do Anexo B a partir de (doc_id, secao)."""
    # FAQ: 'Item 8' -> chave 'FAQ|8'
    m_item = re.match(r"Item\s+(\d+)", secao)
    chave_secao = m_item.group(1) if m_item else secao
    chave = f"{doc_id}|{chave_secao}"
    refs = mapa_secao_para_ref.get(chave, [])
    return ",".join(refs)


def _subdivide(texto: str) -> list[str]:
    """Subdivide um texto grande por parágrafos com sobreposição."""
    paragrafos = [p.strip() for p in texto.split("\n\n") if p.strip()]
    pedacos, atual = [], ""
    for p in paragrafos:
        if len(atual) + len(p) + 2 <= CHUNK_MAX_CHARS:
            atual = f"{atual}\n\n{p}" if atual else p
        else:
            if atual:
                pedacos.append(atual)
            # inicia novo pedaço com cauda de sobreposição do anterior
            cauda = atual[-CHUNK_OVERLAP_CHARS:] if atual else ""
            atual = f"{cauda}\n\n{p}" if cauda else p
    if atual:
        pedacos.append(atual)
    return pedacos


def chunk_documento(caminho: Path, mapa_secao_para_ref: dict) -> list[Chunk]:
    """Lê um documento markdown e devolve a lista de chunks por seção."""
    doc_id = ARQUIVO_PARA_DOC_ID.get(caminho.name, caminho.stem)
    linhas = caminho.read_text(encoding="utf-8").splitlines()

    # título do documento = primeiro heading de nível 1 (linha "# ...")
    titulo_doc = next((l.lstrip("# ").strip() for l in linhas if l.startswith("# ")), doc_id)

    # 1) Quebra o documento em blocos por heading de seção (## ou ###)
    blocos: list[tuple[str, str, list[str]]] = []  # (secao, titulo_secao, linhas_corpo)
    secao_atual, titulo_atual, corpo = "preambulo", titulo_doc, []
    for linha in linhas:
        if re.match(r"^#{2,3}\s+", linha):
            if corpo:
                blocos.append((secao_atual, titulo_atual, corpo))
            secao_atual = _detecta_secao(linha, doc_id)
            titulo_atual = linha.lstrip("#").strip()
            corpo = []
        else:
            corpo.append(linha)
    if corpo:
        blocos.append((secao_atual, titulo_atual, corpo))

    # 2) Constrói chunks; mescla blocos com corpo curto (ex: '## 3' antes de '### 3.1')
    chunks: list[Chunk] = []
    pendente_curto = ""
    for secao, titulo_secao, corpo_linhas in blocos:
        corpo_txt = "\n".join(corpo_linhas).strip()
        if not corpo_txt:
            pendente_curto = ""  # heading sem corpo (ex.: '## 3. Regras'): vira só contexto
            continue

        cabecalho_ctx = f"[{titulo_doc} | seção {secao}: {titulo_secao}]"
        corpo_final = (pendente_curto + "\n\n" + corpo_txt).strip() if pendente_curto else corpo_txt
        pendente_curto = ""

        if len(corpo_txt) < MIN_CHUNK_CHARS:
            # guarda para mesclar no próximo bloco
            pendente_curto = corpo_txt
            continue

        ref = _ref_do_chunk(doc_id, secao, mapa_secao_para_ref)
        partes = _subdivide(corpo_final) if len(corpo_final) > CHUNK_MAX_CHARS else [corpo_final]
        for i, parte in enumerate(partes):
            sufixo = f"-{i}" if len(partes) > 1 else ""
            chunk_id = f"{doc_id}#{secao}{sufixo}"
            texto_embed = f"{cabecalho_ctx}\n{parte}"
            chunks.append(Chunk(
                id=chunk_id,
                texto=texto_embed,
                doc_id=doc_id,
                secao=secao,
                ref=ref,
                titulo_secao=titulo_secao,
                metadados={"doc_id": doc_id, "secao": secao, "ref": ref,
                           "titulo_secao": titulo_secao, "arquivo": caminho.name,
                           "obsoleto": doc_id in DOCS_OBSOLETOS},
            ))
    return chunks
