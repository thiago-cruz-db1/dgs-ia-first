import { z } from 'zod';
import { logger } from '../shared/logger.js';

// --- Structured output schema ---
// .strict() rejeita campos extras que o modelo não deveria incluir
export const assistantResponseSchema = z
  .object({
    answer: z.string().min(1),
    source_document: z.string().min(1), // Guardrail 1: campo obrigatório
    confidence_score: z.number().min(0).max(1),
  })
  .strict();

export type AssistantResponse = z.infer<typeof assistantResponseSchema>;

const SAFE_DEFAULT: AssistantResponse = {
  answer:
    'Não foi possível processar sua solicitação. Por favor, tente novamente ou acione o supervisor.',
  source_document: 'N/A',
  confidence_score: 0,
};

// Guardrail 2 — cobre plural, conjugações e variações de grafia
// Versão inicial do Copilot era: /carga perigosa.*devolução/i
// Problema: não cobria "cargas perigosas", "devolver", "devolvida", "devoluções"
const DANGEROUS_GOODS_RE = /cargas?\s+perigosas?/i;
const RETURN_RE = /devolu[cç][aã]o|devolu[cç][oõ]es|devolver|devolvid[ao]s?/i;
// Negação deve aparecer em qualquer parte da resposta (modelo pode formular no final)
const NEGATION_RE =
  /n[aã]o\s+(pode[m]?|[eé]\s+possível|s[aã]o\s+possíveis|[eé]\s+permitid[ao]|[eé]\s+autorizad[ao])|impossível|proibid[ao]s?|vedad[ao]|não\s+permit/i;

export interface ValidationResult {
  valid: boolean;
  response: AssistantResponse;
  rejectionReason?: string;
}

export function validateResponse(rawResponse: unknown): ValidationResult {
  const log = logger.child({ service: 'response-validator' });

  // --- Guardrail 1 + schema: structured output ---
  // Determinístico: se o schema falhar, a resposta é BLOQUEADA antes de qualquer verificação de conteúdo
  const parsed = assistantResponseSchema.safeParse(rawResponse);
  if (!parsed.success) {
    const reason = `Schema violation: ${parsed.error.message}`;
    log.warn({ reason, errors: parsed.error.errors }, 'Response rejected — schema mismatch');
    return { valid: false, response: SAFE_DEFAULT, rejectionReason: reason };
  }

  const response = parsed.data;

  // --- Guardrail 2: "carga perigosa" + "devolução" sem negativa explícita ---
  // Determinístico: complementa o guardrail do prompt (probabilístico)
  const hasDangerousGoods = DANGEROUS_GOODS_RE.test(response.answer);
  const hasReturn = RETURN_RE.test(response.answer);

  if (hasDangerousGoods && hasReturn && !NEGATION_RE.test(response.answer)) {
    const reason =
      'Guardrail 2: resposta afirma devolução de carga perigosa sem negativa explícita (POL-001 §3.2)';
    log.error(
      { reason, answerSnippet: response.answer.slice(0, 120) },
      'Response blocked — dangerous goods return policy',
    );
    return { valid: false, response: SAFE_DEFAULT, rejectionReason: reason };
  }

  log.info(
    {
      source_document: response.source_document,
      confidence_score: response.confidence_score,
    },
    'Response validated',
  );
  return { valid: true, response };
}
