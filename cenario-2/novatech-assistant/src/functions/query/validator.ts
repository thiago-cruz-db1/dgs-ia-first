import { z } from 'zod';

const CLIENT_TIERS = ['Gold', 'Silver', 'Standard'] as const;

export const queryRequestSchema = z.object({
  question: z
    .string({ required_error: 'O campo "question" é obrigatório.' })
    .min(1, 'O campo "question" não pode ser vazio.')
    .max(1000, 'A pergunta não pode exceder 1.000 caracteres.'),
  clientTier: z
    .enum(CLIENT_TIERS, {
      errorMap: () => ({
        message: `"clientTier" deve ser um dos valores: ${CLIENT_TIERS.join(', ')}.`,
      }),
    })
    .optional(),
  history: z
    .array(
      z.object({
        role: z.enum(['user', 'assistant']),
        content: z.string().max(4000),
      }),
    )
    .max(6, 'Histórico limitado a 3 turnos (6 mensagens).')
    .optional(),
});

export type QueryRequestInput = z.infer<typeof queryRequestSchema>;
