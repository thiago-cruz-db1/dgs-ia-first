"""
Etapa 3 do pipeline — MONTAGEM DE PROMPT.

Recebe os chunks recuperados + a pergunta e monta o prompt completo
(system prompt + contexto numerado com fontes + pergunta) pronto para enviar a
um LLM (Claude via chat, ou um modelo local via Ollama).

O system prompt incorpora os guardrails definidos pelo Product Specialist e a
regra de priorização de versões (PROC-042-v2 > PROC-042 v1), que é o ponto
crítico do domínio NovaTech.
"""

from busca import Resultado

SYSTEM_PROMPT = """Você é o assistente de atendimento da NovaTech, uma transportadora.
Seu papel é responder dúvidas do time de atendimento usando EXCLUSIVAMENTE os
trechos de documentação fornecidos no CONTEXTO abaixo.

REGRAS (não negociáveis):
1. Use apenas informação presente no CONTEXTO. Nunca invente prazos, valores,
   multiplicadores, tiers ou procedimentos que não estejam nos trechos.
2. Sempre cite a fonte (documento e seção) ao final de cada afirmação relevante.
3. Se a informação não estiver no CONTEXTO, responda exatamente:
   "Não encontrei essa informação na documentação. Sugiro escalar para o supervisor."
   Não tente completar com conhecimento geral.
4. Quando houver DUAS versões do mesmo procedimento (ex.: PROC-042 e PROC-042-v2),
   priorize a versão mais recente (v2) e avise explicitamente que existe uma versão
   anterior com valores diferentes. Nunca misture valores das duas versões.
5. Documentos informais (FAQ) NÃO substituem documentos normativos (POL, PROC, SLA).
   Se o FAQ contradiz um documento normativo, prevalece o normativo; sinalize a divergência.
6. Responda em português formal, claro e objetivo.
"""


def montar_prompt(pergunta: str, resultados: list[Resultado]) -> str:
    """Monta o prompt final (system + contexto + pergunta)."""
    if not resultados:
        contexto = "(nenhum trecho recuperado)"
    else:
        blocos = []
        for i, r in enumerate(resultados, 1):
            fonte = f"{r.doc_id}, seção {r.secao}" + (f" — {r.titulo_secao}" if r.titulo_secao else "")
            blocos.append(
                f"[Trecho {i} | Fonte: {fonte} | similaridade {r.similaridade}]\n{r.texto}"
            )
        contexto = "\n\n".join(blocos)

    return (
        f"{SYSTEM_PROMPT}\n"
        f"===== CONTEXTO (trechos recuperados da base) =====\n"
        f"{contexto}\n"
        f"===== FIM DO CONTEXTO =====\n\n"
        f"PERGUNTA DO ATENDENTE: {pergunta}\n\n"
        f"RESPOSTA (siga as regras e cite as fontes):"
    )


if __name__ == "__main__":
    import sys
    from busca import buscar
    pergunta = " ".join(sys.argv[1:]) or "Qual o prazo de devolução para carga perigosa?"
    print(montar_prompt(pergunta, buscar(pergunta)))
