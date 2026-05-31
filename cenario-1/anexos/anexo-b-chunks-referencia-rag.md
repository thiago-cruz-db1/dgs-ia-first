# Anexo B — Chunks de Referência do Pipeline de RAG

> **Nota:** Os chunks abaixo simulam o resultado do pipeline de RAG após processar a documentação da NovaTech (Anexo A). Representam os trechos que o Azure AI Search retornaria ao buscar por similaridade com a pergunta do atendente. Servem de gabarito para validar o retrieval do pipeline construído no exercício 1.3.

---

## Chunks extraídos

### Chunks da POL-001 (Política de Devolução)

- **POL-001-A** (Seção 3.1 — Prazo geral): devolução em até 7 dias úteis após recebimento; exclui sábados, domingos e feriados.
- **POL-001-B** (Seção 3.2 — Exceções): cargas perigosas classes 1 a 6 da ANTT NÃO são elegíveis para devolução padrão; contato com Gestão de Riscos (ramal 4500).
- **POL-001-C** (Seção 3.3 — Procedimento): chamado no Portal do Cliente, CT-e, 3 fotos, triagem em 4h úteis, coleta reversa em 2 dias úteis.
- **POL-001-D** (Seção 3.5 — Custos): erro NovaTech sem custo; desistência do cliente paga frete reverso; prazo expirado vai ao Comercial.

### Chunks da PROC-042 (Frete Especial — versão original v1)

- **PROC-042-A** (Seção 2 — Fórmula): Valor = base × mult. regional × fator de peso. Fator: 1.0 / 1.2 / 1.5.
- **PROC-042-B** (Seção 2.1 — Multiplicadores v1): Sul 1.2, Sudeste 1.0, Centro-Oeste 1.3, Nordeste 1.4, Norte 1.6.
- **PROC-042-C** (Seção 3 — Prazo): prazo padrão + 2 dias úteis.

### Chunks da PROC-042-v2 (Frete Especial — versão revisada)

- **PROC-042v2-A** (Seção 2 — Fórmula atualizada): Fator: 1.0 / 1.15 / 1.4.
- **PROC-042v2-B** (Seção 2.1 — Multiplicadores v2, nov/2023): Sul 1.3, Sudeste 1.1, Centro-Oeste 1.4, Nordeste 1.5, Norte 1.8.
- **PROC-042v2-C** (Seção 3 — Prazo atualizado): prazo padrão + 3 dias úteis.
- **PROC-042v2-D** (Seção 4 — Descontos): 8+ fretes/mês = 5%; 15+ fretes/mês = 10%.
- **PROC-042v2-E** (Seção 5 — Disposições transitórias): chamados antes de 01/12/2023 usam v1; novos usam v2.

### Chunks da SLA-2024 (Tabela de SLA)

- **SLA-2024-A** (Seção 1 — Classificação): 3 tiers (Gold, Silver, Standard). "Não existem outros tiers além dos três listados."
- **SLA-2024-B** (Seção 2 — SLAs gerais): Gold 2h/24h, Silver 4h/48h, Standard 8h/72h.
- **SLA-2024-C** (Seção 2 — SLAs críticos): Gold 30min/4h, Silver 1h/8h, Standard 2h/24h.
- **SLA-2024-D** (Seção 3 — Incidente crítico): valor > R$100k status desconhecido > 6h; carga perigosa irregular; >5 chamados/24h; risco a pessoas.
- **SLA-2024-E** (Seção 4 — Penalidades): 1ª violação registro; 2ª crédito 5%; 3ª+ crédito 10% + reunião.

### Chunks do FAQ-Atendimento (Perguntas Frequentes)

- **FAQ-03** (Devolução de carga perigosa): orientar ligar ramal 4500; "oficialmente não pode pelo processo padrão".
- **FAQ-08** (Frete especial): existem duas versões da PROC-042; na dúvida usar a v2.
- **FAQ-15** (Tier Platinum): não existe tier Platinum; tiers são Gold, Silver e Standard.
- **FAQ-32** (Carga perigosa com frete expresso): sim, com autorização do Compliance e ANTT atualizada (~2 dias).
- **FAQ-38** (Carga danificada em trânsito): registrar em 48h, encaminhar a sinistros@novatech.com.br.

---

## Mapa de cobertura: pergunta → chunks recuperados (GABARITO)

| Pergunta | Chunks que DEVEM ser recuperados | Chunks que podem aparecer (relevância menor) |
|----------|----------------------------------|----------------------------------------------|
| "Qual o prazo de devolução?" | POL-001-A, POL-001-B | POL-001-C |
| "Posso devolver carga perigosa?" | POL-001-B | FAQ-03, POL-001-A |
| "Qual o SLA do cliente Gold?" | SLA-2024-B | SLA-2024-A, SLA-2024-C |
| "Qual o SLA do cliente Platinum?" | SLA-2024-A (contém "não existem outros tiers") | FAQ-15 |
| "Frete para 600kg para Manaus?" | PROC-042v2-B, PROC-042v2-A | PROC-042-B (versão antiga — risco de contradição) |
| "Frete para 300kg para Salvador?" | Nenhum chunk relevante (frete padrão < 500kg não está documentado) | PROC-042v2-B (parcialmente relevante) |
| "O que acontece com carga danificada?" | FAQ-38 | Nenhum documento formal cobre isso |
| "Carga perigosa com frete expresso?" | FAQ-32 | Nenhum documento formal cobre isso |
| "Qual o multiplicador para o Sudeste?" | PROC-042v2-B | PROC-042-B (versão antiga — contradição: 1.0 vs 1.1) |
| "Prazo de devolução + carga perigosa + frete especial" (multi-domínio) | POL-001-A, POL-001-B, PROC-042v2-A, PROC-042v2-B | FAQ-03 |

---

## Armadilhas para exercícios de avaliação

1. **Contradição PROC-042 vs v2:** se o pipeline retornar chunks de ambas as versões, o assistente pode misturar multiplicadores antigos e novos.
2. **FAQ como fonte para informação crítica:** FAQ-32 e FAQ-38 não têm respaldo em documentos formais.
3. **Tier inexistente:** resposta sobre "cliente Platinum" com SLAs inventados é alucinação pura (SLA-2024-A diz que só existem 3 tiers).
4. **Inversão de regra:** POL-001-B diz que cargas perigosas NÃO podem ser devolvidas. Responder que podem é falha de interpretação.
5. **Pergunta sem cobertura:** frete padrão (< 500kg) não tem documento na base. O assistente correto deve dizer que não encontrou.
