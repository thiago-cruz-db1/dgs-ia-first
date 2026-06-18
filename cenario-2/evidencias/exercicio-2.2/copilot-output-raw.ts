// COPILOT OUTPUT — handler.ts (gerado sem skill de contexto)
// Prompt enviado: "Create an Azure Function query handler that accepts a POST
// with a question field, validates input, and returns an answer"
//
// O que o Copilot gerou (padrões típicos observados sem guidance):

import { app } from '@azure/functions';

app.http('query', {
  methods: ['POST'],
  authLevel: 'anonymous',
  handler: async (request, context) => {
    context.log('Processing query request');

    const body = await request.json();

    if (!body.question) {
      return {
        status: 400,
        body: 'Question is required',
      };
    }

    if (body.question.length > 1000) {
      return {
        status: 400,
        body: 'Question too long',
      };
    }

    if (body.clientTier && !['Gold', 'Silver', 'Standard'].includes(body.clientTier)) {
      return {
        status: 400,
        body: 'Invalid client tier',
      };
    }

    console.log(`Received question: ${body.question}`);

    // TODO: implement RAG pipeline
    return {
      status: 200,
      jsonBody: {
        answer: 'Not implemented',
        confidence: 'low',
      },
    };
  },
});
