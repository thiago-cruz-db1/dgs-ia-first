# Exercício 2.1 — Riscos de Segurança no Setup Local de MCP

## Risco 1 — Escopo do filesystem amplo demais expõe segredos

### Descrição
Se o server `filesystem` receber o diretório raiz do projeto (`.`) em vez de pastas específicas, ele expõe ao agente:
- `.env` e `.env.local` — contêm `AZURE_OPENAI_API_KEY`, `AZURE_SEARCH_API_KEY`
- `node_modules/.cache` — pode conter tokens em cache
- `dist/` — artefatos compilados com configurações embarcadas

Um prompt injection no contexto do agente poderia instruí-lo a ler `.env` e incluir o conteúdo numa resposta ou num arquivo gerado.

### Exemplo do problema (configuração insegura)
```json
"filesystem": {
  "command": "npx",
  "args": ["-y", "@modelcontextprotocol/server-filesystem", "."]
}
```

### Mitigação aplicada neste projeto
- Listar **explicitamente** apenas as subpastas necessárias: `./src`, `./specs`, `./skills`, `./docs/adr`, `./prompts`
- Adicionar `.env*` ao `.gitignore` e ao `.mcpignore` (se suportado pelo server)
- Nunca passar `.` como escopo do filesystem server

### Severidade
**Alta** — chaves Azure têm custo financeiro e permitem acesso a dados reais de produção.

---

## Risco 2 — Server com escrita habilitada permite que o agente altere arquivos sem revisão humana

### Descrição
O server `filesystem` (rw) expõe a tool `write_file`. Se o agente receber uma instrução — legítima ou via prompt injection — ele pode:
- Sobrescrever `specs/query-endpoint/tasks.md` com tasks incorretas que serão implementadas
- Modificar `prompts/system-prompt.md` alterando o comportamento do assistente em produção
- Criar arquivos em `skills/` com anti-padrões que outros desenvolvedores vão seguir

Diferente de código gerado pelo Copilot (que o dev vê antes de aceitar), o agente usando MCP `write_file` atua de forma assíncrona — a mudança acontece antes de qualquer revisão.

### Mitigação aplicada neste projeto
1. **Separar pastas rw de pastas ro em servers distintos** (já implementado — `filesystem` vs `filesystem-readonly`)
2. **Não expor pastas críticas no server rw:** `./prompts/` poderia ser movida para o server readonly se o agente só precisar ler o system prompt
3. **Validation gate obrigatório antes de usar arquivos gerados por agente** (definido no AGENTS.md): nenhum arquivo gerado por MCP vai para `main` sem code review humano
4. **Usar `git diff` após sessões do agente** para auditar o que foi alterado antes de commitar

### Severidade
**Média** — o risco é real mas mitigável pelo processo de revisão. O perigo aumenta em ambientes com CI/CD automático que faz deploy de `main` sem gate.

---

## Resumo

| # | Risco | Vetor | Impacto | Mitigação principal |
|---|---|---|---|---|
| 1 | Escopo amplo expõe `.env`/segredos | Prompt injection ou instrução legítima ao agente | Vazamento de API keys Azure (custo + dados) | Escopos explícitos e mínimos no `mcp.json` |
| 2 | Escrita sem gate altera artefatos críticos | Instrução direta ao agente ou prompt injection | Specs/prompts corrompidos sem revisão | Validation gate + `git diff` pós-sessão |
