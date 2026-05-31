"""
Avaliação do retrieval contra o gabarito do Anexo B.

Para cada pergunta do gabarito:
- executa a busca (TOP_K chunks)
- coleta os refs recuperados
- compara com os refs esperados (mapa de cobertura do Anexo B)
- classifica: OK (todos esperados presentes), PARCIAL (alguns), FALHA (nenhum)

Gera dois artefatos:
- resultados-testes.json  (dados crus, para auditoria)
- imprime um resumo no console

Uso (com o venv ativo e após a ingestão):
    python testes.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from config import GABARITO_PATH, TOP_K          # noqa: E402
from busca import buscar                          # noqa: E402


def refs_recuperados(resultados) -> list[str]:
    """Expande refs (um chunk pode mapear para mais de um ref do Anexo B)."""
    out = []
    for r in resultados:
        if r.ref:
            out.extend(r.ref.split(","))
        else:
            out.append(r.chunk_id)
    return out


def avaliar():
    gab = json.loads(GABARITO_PATH.read_text(encoding="utf-8"))
    testes = gab["testes"]
    relatorio = []

    print(f"\n=== Avaliação de retrieval (TOP_K={TOP_K}) ===\n")
    for t in testes:
        resultados = buscar(t["pergunta"])
        recuperados = refs_recuperados(resultados)
        esperados = t["esperados"]

        encontrados = [e for e in esperados if e in recuperados]
        if not esperados:
            # pergunta sem cobertura: sucesso = NÃO recuperar nada com alta confiança
            status = "SEM-COBERTURA"
        elif len(encontrados) == len(esperados):
            status = "OK"
        elif encontrados:
            status = "PARCIAL"
        else:
            status = "FALHA"

        item = {
            "id": t["id"],
            "pergunta": t["pergunta"],
            "esperados": esperados,
            "aceitaveis": t.get("aceitaveis", []),
            "recuperados": [
                {"ref": r.ref or r.chunk_id, "doc": r.doc_id, "secao": r.secao,
                 "similaridade": r.similaridade}
                for r in resultados
            ],
            "encontrados": encontrados,
            "status": status,
        }
        relatorio.append(item)

        print(f"[{t['id']}] {status}  — {t['pergunta']}")
        print(f"     esperados:   {esperados}")
        print(f"     recuperados: {[r.ref or r.chunk_id for r in resultados]}")
        print(f"     scores:      {[r.similaridade for r in resultados]}\n")

    # resumo
    contagem = {}
    for r in relatorio:
        contagem[r["status"]] = contagem.get(r["status"], 0) + 1
    print("Resumo:", contagem)

    saida = Path(__file__).parent / "resultados-testes.json"
    saida.write_text(json.dumps(
        {"top_k": TOP_K, "resumo": contagem, "testes": relatorio},
        ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nRelatório salvo em {saida}")
    return relatorio


if __name__ == "__main__":
    avaliar()
