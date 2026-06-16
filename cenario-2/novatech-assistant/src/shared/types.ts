/** Domain types for the NovaTech Assistant */

export type ClientTier = 'Gold' | 'Silver' | 'Standard';

export interface SearchChunk {
  id: string;
  docId: string;
  section: string;
  ref: string;
  obsoleto: boolean;
  tipo: 'normativo' | 'faq';
  titulo: string;
  conteudo: string;
  score: number;
}

export interface QueryRequest {
  question: string;
  /** Optional client context to improve retrieval */
  clientTier?: ClientTier;
  /** Conversation history (last 3 turns per ADR-0002) */
  history?: Array<{ role: 'user' | 'assistant'; content: string }>;
}

export interface QueryResponse {
  answer: string;
  source_document: string;
  confidence: 'high' | 'medium' | 'low' | 'not_found';
  chunks_used: Array<{ ref: string; titulo: string }>;
}

export interface FeedbackRequest {
  queryId: string;
  rating: 1 | 2 | 3 | 4 | 5;
  comment?: string;
  incorrectAnswer?: boolean;
}
