import { app, HttpRequest, HttpResponseInit, InvocationContext } from '@azure/functions';
import { CosmosClient } from '@azure/cosmos'; // import estático — nunca require()
import { randomUUID } from 'crypto';
import { z } from 'zod';
import { logger } from '../../shared/logger.js';

// TODO: adicionar COSMOS_CONNECTION_STRING ao schema de src/shared/config.ts e usar loadConfig() aqui
// Por ora: validação explícita no nível de módulo (falha rápida na inicialização, não na requisição)
const cosmosConnectionString = process.env['COSMOS_CONNECTION_STRING'];
if (!cosmosConnectionString) {
  throw new Error('COSMOS_CONNECTION_STRING environment variable is required');
}

// Singleton de módulo — não instanciar por requisição
const cosmosClient = new CosmosClient(cosmosConnectionString);
const container = cosmosClient.database('novatech').container('feedbacks');

// attendantEmail intencionalmente ausente — dado pessoal, não deve ser armazenado nem logado (AGENTS.md)
const feedbackSchema = z
  .object({
    queryId: z.string().min(1),
    rating: z.number().int().min(1).max(5),
    comment: z.string().max(1000).optional(),
  })
  .strict();

type FeedbackInput = z.infer<typeof feedbackSchema>;

export async function feedbackHandler(
  request: HttpRequest,
  context: InvocationContext,
): Promise<HttpResponseInit> {
  const feedbackId = randomUUID();
  const log = logger.child({ feedbackId, functionName: context.functionName });

  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return { status: 400, jsonBody: { error: 'INVALID_JSON' } };
  }

  const parsed = feedbackSchema.safeParse(body);
  if (!parsed.success) {
    log.warn({ errors: parsed.error.errors }, 'Feedback validation failed');
    return {
      status: 400,
      jsonBody: { error: 'VALIDATION_ERROR', details: parsed.error.errors },
    };
  }

  const record: FeedbackInput & { id: string; timestamp: string } = {
    id: feedbackId,
    ...parsed.data,
    timestamp: new Date().toISOString(),
  };

  try {
    await container.items.create(record);
  } catch (error) {
    log.error({ error }, 'Cosmos DB write failed');
    return { status: 500, jsonBody: { error: 'STORAGE_ERROR' } };
  }

  // Logar apenas metadados — nunca dados do atendente
  log.info({ queryId: parsed.data.queryId }, 'Feedback saved');
  return { status: 200, jsonBody: { id: feedbackId } };
}

app.http('feedback', {
  methods: ['POST'],
  authLevel: 'function',
  route: 'feedback',
  handler: feedbackHandler,
});
