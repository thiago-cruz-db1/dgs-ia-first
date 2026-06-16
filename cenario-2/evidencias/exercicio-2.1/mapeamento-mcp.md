# Exercício 2.1 — Mapeamento MCP: Necessidades do Projeto → Servers Locais

## Necessidades identificadas × servers escolhidos

| Necessidade do projeto | Server local | Tools expostas | Resources expostos | Escopo configurado | Quem consome |
|---|---|---|---|---|---|
| Ler e escrever código, specs e skills | `filesystem` (rw) | `write_file`, `read_file`, `list_directory`, `create_directory` | Árvore de arquivos de `./src`, `./specs`, `./skills`, `./docs/adr`, `./prompts` | Pastas mínimas do ciclo dev — sem `./infra`, sem `./docs/novatech` | Copilot (geração de código/specs/skills) |
| Ler documentação de negócio NovaTech | `filesystem-readonly` | `read_file`, `list_directory` (sem escrita) | `./docs/novatech/` (5 docs), `./data/retrieval-corpus/` (chunks.json) | Read-only explícito — fontes de verdade do domínio (ADR-0003) | Claude (contexto de resposta), Copilot (referência de domínio) |
| Ler histórico e branches do repositório | `git` | `git_log`, `git_diff`, `git_show`, `git_branch`, `git_status` | Repositório local `.` | Somente leitura — commits, diffs e branches locais | Claude/Copilot (entender histórico de decisões) |
| Memória persistente de decisões e linguagem ubíqua | `memory` | `create_entities`, `add_observations`, `search_nodes`, `open_nodes` | Grafo de conhecimento em memória local | Armazenamento local, sem acesso a FS ou rede | Claude (recall de decisões entre sessões) |

---

## Por que esses 4 servers são suficientes

O projeto não tem, nesta fase:
- Remoto GitHub (sem `github` MCP server necessário)
- Azure provisionado (sem `azure` MCP server)
- Confluence/SharePoint (sem server externo)
- Banco de dados (sem `postgres`/`sqlite` server)

Os 4 servers cobrem 100% das necessidades listadas no exercício usando apenas ferramentas locais e gratuitas (`npx`/`uvx`), sem dependências externas nem custos.

---

## Distinção Tools × Resources por server

**Tools** são ações (o agente _faz_ algo): criar arquivo, fazer commit, gravar memória.  
**Resources** são dados read-only que o agente _consulta_ sem efeito colateral: listar pasta, ler arquivo.

| Server | Principais Tools (ações) | Principais Resources (dados) |
|---|---|---|
| `filesystem` (rw) | `write_file`, `create_directory` | `read_file`, `list_directory` |
| `filesystem-readonly` | — (sem escrita) | `read_file`, `list_directory` |
| `git` | — (somente leitura) | `git_log`, `git_diff`, `git_show` |
| `memory` | `create_entities`, `add_observations` | `search_nodes`, `open_nodes` |

---

## Justificativa de least privilege por server

### `filesystem` (rw)
- **Inclui:** `./src`, `./specs`, `./skills`, `./docs/adr`, `./prompts`
- **Exclui deliberadamente:**
  - `./docs/novatech` e `./data/retrieval-corpus` → tratadas como read-only (server separado); escrita acidental corromperia a base de conhecimento
  - `./infra` → infraestrutura como código exige revisão humana antes de qualquer alteração (Bicep errado pode destruir recursos Azure)
  - `./.env`, `./node_modules`, `./dist` → segredos e artefatos de build não devem ser expostos ao agente

### `filesystem-readonly`
- Separado do server rw propositalmente, não como argumento do mesmo server
- Garante que mesmo que o agente confunda a intenção, o protocolo rechace a escrita no nível do server, não apenas da instrução

### `git`
- Escopo: repositório local `.`
- Operações de escrita git (commit, push, branch) são exclusivamente humanas — o agente sugere, o dev executa
- Não expõe credenciais git nem tokens de remoto

### `memory`
- Armazenamento local (arquivo em memória do processo) — sem acesso ao sistema de arquivos nem à rede
- Somente o agente grava, e somente o que foi explicitamente instruído a gravar

---

## ⚠️ Evidência de execução — [AÇÃO MANUAL NECESSÁRIA]

**O avaliador exige evidência de que os servers foram efetivamente iniciados e usados.** Sem essa evidência, D2 = 1.

Para coletar a evidência, siga os passos abaixo no Claude Desktop ou VS Code com MCP ativo:

1. **Abrir sessão Claude com o `.mcp/mcp.json` ativo**
2. **Teste A — Ler documento:** Peça ao agente: _"Liste os arquivos em docs/novatech e mostre o conteúdo do SLA-2024."_
3. **Teste B — Recuperar chunk:** Peça ao agente: _"Qual chunk do retrieval corpus responde a pergunta 'Qual o multiplicador de frete para o Sudeste?'?"_ — validar que retorna `PROC-042v2-B` (gabarito do Anexo B)
4. **Teste C — Histórico git:** Peça ao agente: _"Mostre os 5 últimos commits do repositório."_

Salve os outputs (print ou export da conversa) em `../evidencias/exercicio-2.1/evidencia-execucao-mcp.md` ou como imagem.
