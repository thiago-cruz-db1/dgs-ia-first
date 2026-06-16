# Exercício 2.3 — Árvore de Skills do Projeto NovaTech Assistant

## Hierarquia: Foundation → Domain → Artifact

```
skills/
├── foundation/
│   ├── typescript-conventions.md      ← criado neste exercício
│   ├── error-handling.md
│   └── project-structure.md
├── domain/
│   ├── azure-functions-endpoint.md
│   ├── azure-ai-search-integration.md
│   ├── react-components.md
│   └── testing-patterns.md
└── artifact/
    ├── create-rag-endpoint.md
    ├── create-integration-test.md
    └── create-react-card.md
```

---

## Mapeamento: criação × consumo por papel

| Skill | Nível | Descrição (frase-ativação) | Criada por | Consumida por | Agentes | Frequência |
|---|---|---|---|---|---|---|
| `typescript-conventions` | Foundation | "Gere código TypeScript seguindo as convenções do projeto" | Dev Sênior | Todos os Devs, Tech Lead | Copilot (geração de código) | Toda geração de código |
| `error-handling` | Foundation | "Implemente tratamento de erros conforme o padrão do projeto" | Dev Sênior | Todos os Devs | Copilot | Alta — todo módulo tem erros |
| `project-structure` | Foundation | "Crie a estrutura de pastas e arquivos para o módulo X" | Tech Lead | Devs, onboarding de novos membros | Copilot, Claude | Baixa — usada no início de módulos |
| `azure-functions-endpoint` | Domain | "Crie um Azure Function endpoint seguindo o padrão do projeto" | Dev Sênior / TL | Devs Pleno e Sênior | Copilot | Alta — todo endpoint usa |
| `azure-ai-search-integration` | Domain | "Integre com o Azure AI Search para busca de chunks" | Dev Sênior | Devs | Copilot | Média — módulos de busca |
| `react-components` | Domain | "Crie um componente React seguindo os padrões do painel web" | Dev Sênior / TL | Devs (web) | Copilot | Média — desenvolvimento do painel |
| `testing-patterns` | Domain | "Escreva testes para este módulo seguindo os padrões do projeto" | QA + Dev Sênior | Todos os Devs, QA | Copilot, Claude | Alta — todo módulo tem testes |
| `create-rag-endpoint` | Artifact | "Crie um endpoint RAG completo: search + prompt + completion + validation" | Dev Sênior (após validação TL) | Devs Pleno | Copilot | Média — novos endpoints RAG |
| `create-integration-test` | Artifact | "Crie testes de integração para este endpoint com mocks MSW" | QA + Dev Sênior | Devs, QA | Copilot | Alta — todo endpoint precisa |
| `create-react-card` | Artifact | "Crie um card de resposta React para o painel web" | Dev Sênior (web) | Devs web | Copilot | Baixa — componentes do painel |

---

## Notas de design

### Por que `testing-patterns` é co-criada por QA + Dev?
A skill define tanto o padrão de código (responsabilidade do Dev) quanto os critérios de suficiência dos testes (responsabilidade do QA). Uma skill criada só pelo Dev tenderia a subestimar cobertura de casos de borda. Uma skill criada só pelo QA tenderia a ignorar a ergonomia do código gerado.

### Por que `project-structure` tem frequência baixa?
Skills de estrutura são usadas no início de novos módulos — acontece ~5 vezes no projeto (um por módulo). Mas quando usada é crítica: estrutura errada gerada pelo Copilot sem guidance cria débito técnico difícil de corrigir.

### Por que Product Specialist consome `testing-patterns`?
Para escrever critérios de aceite verificáveis no `requirements.md`, o PS precisa entender quais cenários o QA consegue testar automaticamente. A skill serve de referência de linguagem compartilhada entre papéis técnicos e não técnicos.

---

## ⚠️ [AÇÃO MANUAL NECESSÁRIA — evidência para D2]

Após criar o SKILL.md de `typescript-conventions`:
1. Abra um arquivo TypeScript novo no VS Code com Copilot ativo
2. Adicione o SKILL.md ao contexto do Copilot (referência via `#file` ou colando no chat)
3. Peça ao Copilot: _"Implemente uma função utilitária que faz retry com exponential backoff seguindo as convenções do projeto"_
4. Documente: o que o Copilot gerou, o que estava correto, o que violou as regras da skill
5. Ajuste a skill com base no resultado e teste novamente
6. Salve antes/depois em `../evidencias/exercicio-2.3/copilot-skill-test.md`
