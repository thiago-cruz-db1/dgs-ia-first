# DGS AI First — Entregáveis da Trilha de Certificação

Repositório de entrega das atividades práticas da **Trilha de Certificação AI First** (DGS / DB1 Global Software).

- **Participante:** Thiago Cruz
- **Papel:** Desenvolvedor
- **Cenário em andamento:** Cenário 1 — Fase de Entendimento e Contexto
- **Tópicos do Cenário 1:** Fundamentos de IA Generativa · Engenharia de Prompt · Engenharia de Contexto · RAG e MCP
- **Ferramentas de IA usadas:** Claude / Claude Code (chat + assistente de código)

> Convenção de entrega (mensagem do CTO): cada cenário em sua branch (`cenario-1`, `cenario-2`, `cenario-3`). Este conteúdo deve ser entregue na branch **`cenario-1`**.

---

## Estrutura

```
DGS-IA-FIRST/
└── cenario-1/
    ├── anexos/                                   # material de apoio (fonte de verdade)
    │   ├── anexo-b-chunks-referencia-rag.md      # gabarito de retrieval
    │   └── anexo-a-documentos-individuais/       # 5 docs da NovaTech (UTF-8 limpo)
    │
    ├── exercicio-1.1-analise-viabilidade-tecnica/
    │   ├── analise-tecnica.md                    # entregável final (v2)
    │   └── iteracao-com-claude.md                # histórico v1 → crítica → v2
    │
    ├── exercicio-1.2-prototipacao-prompt/
    │   ├── system-prompt-v1.md                   # versão inicial
    │   ├── system-prompt-v2.md                   # versão refinada (usada no 1.3)
    │   ├── anatomia-contexto.md                  # estático vs dinâmico + tokens
    │   └── testes-e-analise.md                   # 3 perguntas, v1 vs v2, armadilha
    │
    ├── exercicio-1.3-pipeline-rag/               # pipeline RAG FUNCIONAL
    │   ├── src/  (config, chunking, ingestao, busca, montagem_prompt)
    │   ├── dados/  (5 docs da NovaTech)
    │   ├── testes.py + resultados-*.json/md
    │   ├── problemas-e-correcoes.md
    │   └── README.md  (como rodar)
    │
    └── evidencias/
        ├── uso-ia-codegen-1.3.md                 # evidência de IA na geração de código
        └── exemplo-prompt-montado.txt            # prompt montado + resposta gerada
```

---

## Resumo dos entregáveis (Desenvolvedor)

| Exercício | Entregável | Destaque |
|-----------|-----------|----------|
| **1.1** — Viabilidade técnica | Análise de extração por tipo de fonte, estimativa de ~10M tokens, orçamento de contexto, chunking justificado | Ciclo gerar → revisão crítica (devil's advocate) → v2 |
| **1.2** — Prototipação de prompt | System prompt v1→v2, anatomia de contexto estático/dinâmico, 3 testes | Armadilha da **carga perigosa** (não elegível) identificada e corrigida no v2 |
| **1.3** — Pipeline de RAG | Pipeline open-source **rodando** (ChromaDB + sentence-transformers), 8 testes vs gabarito | 4 problemas reais diagnosticados + correções com medição antes/depois |

## Como rodar o pipeline (1.3)

```powershell
cd cenario-1\exercicio-1.3-pipeline-rag
python -m venv .venv ; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python src/ingestao.py      # ingere + embeddings + ChromaDB
python testes.py            # avalia retrieval vs gabarito do Anexo B
```

## Auto-avaliação

Os entregáveis foram estruturados para serem avaliados com as skills de avaliação do Cenário 1 (`cenario-1-avaliacao-foundation.md` + `cenario-1-avaliacao-desenvolvedor.md`) usando o prompt padrão `cenario-1-prompt-avaliacao.md`.
