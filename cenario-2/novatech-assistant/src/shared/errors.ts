export class AppError extends Error {
  constructor(
    message: string,
    public readonly code: string,
    public readonly statusCode: number = 500,
  ) {
    super(message);
    this.name = 'AppError';
  }
}

export class ValidationError extends AppError {
  constructor(message: string) {
    super(message, 'VALIDATION_ERROR', 400);
    this.name = 'ValidationError';
  }
}

export class NotFoundError extends AppError {
  constructor(resource: string) {
    super(`${resource} not found`, 'NOT_FOUND', 404);
    this.name = 'NotFoundError';
  }
}

export class UpstreamError extends AppError {
  constructor(service: string, cause?: unknown) {
    super(`Upstream error from ${service}`, 'UPSTREAM_ERROR', 502);
    this.name = 'UpstreamError';
    if (cause instanceof Error) this.cause = cause;
  }
}
