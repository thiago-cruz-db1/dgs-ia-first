import { app, HttpRequest, HttpResponseInit, InvocationContext } from '@azure/functions';
import { randomUUID } from 'crypto';
import { ZodError } from 'zod';
import { logger } from '../../shared/logger.js';
import { queryRequestSchema } from './validator.js';

export async function queryHandler(
  request: HttpRequest,
  context: InvocationContext,
): Promise<HttpResponseInit> {
  const queryId = randomUUID();
  const log = logger.child({ queryId, functionName: context.functionName });

  log.info({ method: request.method, url: request.url }, 'Query request received');

  // 1. Parse and validate input
  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return {
      status: 400,
      jsonBody: { error: 'INVALID_JSON', message: 'O corpo da requisição não é um JSON válido.' },
    };
  }

  const parsed = queryRequestSchema.safeParse(body);
  if (!parsed.success) {
    const details = (parsed.error as ZodError).errors.map((e) => ({
      field: e.path.join('.'),
      message: e.message,
    }));
    log.warn({ validationErrors: details }, 'Input validation failed');
    return {
      status: 400,
      jsonBody: { error: 'VALIDATION_ERROR', message: 'Input inválido.', details },
    };
  }

  const { question, clientTier, history } = parsed.data;

  // TODO T-002: call searchChunks(question)
  // TODO T-003: call buildPrompt(chunks, history, question)
  // TODO T-004: call getCompletion(prompt) and build QueryResponse
  // TODO T-005: call validateResponse(response)

  log.info({ clientTier, historyLength: history?.length ?? 0 }, 'Input validated — pipeline stub');

  return {
    status: 200,
    jsonBody: {
      answer: '[stub] Pipeline not yet implemented.',
      source_document: 'N/A',
      confidence: 'not_found' as const,
      chunks_used: [],
      _debug: { queryId, question },
    },
  };
}

app.http('query', {
  methods: ['POST'],
  authLevel: 'function',
  route: 'query',
  handler: queryHandler,
});
