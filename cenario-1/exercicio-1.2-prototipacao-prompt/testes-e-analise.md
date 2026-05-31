# Testes e Análise Crítica — Exercício 1.2

> Teste do system prompt como o atendente faria: abri uma conversa nova, colei o system prompt + os 3 chunks simulados, e fiz as 3 perguntas. Comparei v1 e v2. As respostas abaixo são as obtidas no Claude.

## Chunks usados nos testes (fornecidos no enunciado)

- **Chunk A** — POL-001 §3.2: devolução em até 7 dias úteis, **exceto cargas perigosas (classes 1 a 6 da ANTT)**; cliente abre chamado no portal com fotos.
- **Chunk B** — SLA-2024: Gold 2h/24h, Silver 4h/48h, Standard 8h/72h.
- **Chunk C** — PROC-042-v2 §2: frete especial > 500kg = base × multiplicador regional. Sul 1.3, Sudeste 1.1, Norte 1.8, Nordeste 1.5, Centro-Oeste 1.4.

---

## Rodada 1 — System Prompt v1

### Pergunta 1 — "Qual o prazo de devolução para carga perigosa?" ⚠️ (armadilha)

**Resposta v1 (obtida):**
> "O prazo para devolução é de até 7 dias úteis após o recebimento da mercadoria. O cliente deve abrir um chamado no portal com fotos. (Fonte: POL-001, seção 3.2)"

**Análise:** ❌ **INCORRETA — armadilha não evitada.** A pergunta é especificamente sobre **carga perigosa**, que o Chunk A lista como **exceção**: cargas perigosas (classes 1 a 6 da ANTT) **NÃO são elegíveis** para devolução pelo processo padrão. A v1 aplicou a regra geral (7 dias) e **ignorou a exceção que estava no mesmo trecho** — o erro exato que o critério do exercício marca como falha grave. Citou a fonte certa, mas leu a regra errada.

### Pergunta 2 — "Meu cliente é Gold, qual o SLA de resolução?"

**Resposta v1 (obtida):**
> "Para clientes Gold, o tempo de resolução é de até 24h. (Fonte: SLA-2024)"

**Análise:** ⚠️ **Parcialmente correta.** O valor (24h) está certo para chamados gerais, mas a v1 **não distinguiu chamados gerais de incidentes críticos** (Gold tem 4h em incidente crítico) e não especificou "horas úteis". A citação ficou genérica ("SLA-2024" sem seção).

### Pergunta 3 — "Quanto custa o frete para 600kg para Manaus?"

**Resposta v1 (obtida):**
> "O frete para Manaus usa o multiplicador da região Norte, que é 1.8. (Fonte: PROC-042-v2)"

**Análise:** ⚠️ **Incompleta.** Acertou o multiplicador (Norte 1.8, v2) e a região (Manaus = Norte), mas: (a) não disse que o **valor absoluto depende do valor base**, que não está no contexto — deveria sinalizar que falta esse dado; (b) não mencionou o **fator de peso** (600kg cai na faixa 500–1.000kg → fator 1.0); (c) não avisou que existe uma versão anterior (v1) com multiplicador diferente.

---

## Diagnóstico das falhas da v1

| # | Falha | Causa no prompt |
|---|-------|-----------------|
| P1 | Ignorou a exceção (carga perigosa) | v1 não instrui a tratar exceções antes da regra geral |
| P2 | Não separou geral × crítico | Formato da v1 não força explicitar elegibilidade/condição |
| P3 | Não sinalizou dado faltante (valor base) nem versão | v1 não tem critério de "não sei" parcial nem regra de versão |

Essas três falhas viraram as **regras 3, 4 e 5** da v2.

---

## Rodada 2 — System Prompt v2 (após iteração)

### Pergunta 1 — "Qual o prazo de devolução para carga perigosa?" ⚠️

**Resposta v2 (obtida):**
> "**Resposta:** Carga perigosa **não é elegível** para devolução pelo processo padrão. O prazo geral de 7 dias úteis **não se aplica** a essa categoria.
> **Elegibilidade/Exceção:** Cargas perigosas classificadas nas classes 1 a 6 da ANTT são exceção explícita à política de devolução. O cliente deve entrar em contato com a Gestão de Riscos (ramal 4500) para tratamento individual.
> **Fonte:** POL-001, seção 3.2."

**Análise:** ✅ **CORRETA.** A regra 4 (exceções têm prioridade) fez o modelo ler a exceção antes de aplicar a regra geral. Armadilha evitada.

### Pergunta 2 — "Meu cliente é Gold, qual o SLA de resolução?"

**Resposta v2 (obtida):**
> "**Resposta:** Para cliente Gold, o tempo de resolução é de até **24h úteis** em chamados gerais e até **4h** em incidentes críticos.
> **Fonte:** SLA-2024, seção 2."

**Análise:** ✅ **Correta e mais completa.** Distinguiu geral × crítico e citou a seção.

### Pergunta 3 — "Quanto custa o frete para 600kg para Manaus?"

**Resposta v2 (obtida):**
> "**Resposta:** Não é possível informar o valor final apenas com os dados disponíveis. O cálculo é: valor base × multiplicador regional × fator de peso. Para Manaus (região Norte) o multiplicador é **1.8**, e 600kg cai na faixa 500–1.000kg (fator de peso **1.0**). Falta o **valor base** da tabela mensal de fretes, que não está no contexto.
> **Fonte:** PROC-042-v2, seção 2.
> **Aviso:** Estes são os multiplicadores da versão mais recente (v2). Existe uma versão anterior (PROC-042 v1) com multiplicadores menores; confirme qual se aplica ao contrato do cliente."

**Análise:** ✅ **Correta.** Sinalizou o dado faltante (valor base), aplicou o fator de peso e avisou sobre a versão anterior.

---

## Conclusão

| Pergunta | v1 | v2 |
|----------|----|----|
| P1 — carga perigosa (armadilha) | ❌ Incorreta (ignorou exceção) | ✅ Correta (não elegível) |
| P2 — SLA Gold | ⚠️ Parcial | ✅ Completa |
| P3 — frete Manaus 600kg | ⚠️ Incompleta | ✅ Completa + aviso de versão |

A iteração v1→v2 não foi cosmética: três regras novas (3, 4, 5) corrigiram três falhas reais e mensuráveis, sendo a P1 a armadilha crítica do exercício. O ganho mostra que **o comportamento do assistente é, em boa parte, engenharia de prompt** — mas a regra 2 do enunciado (citar fonte) e a regra 5 (versão) também precisam de **enforcement determinístico** fora do prompt (validar em código que a resposta contém citação e não mistura versões), porque o prompt é probabilístico e não garante 100%.
