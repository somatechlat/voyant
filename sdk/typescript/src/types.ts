// Structural split (650-line rule): declarations moved verbatim from index.ts.


// ===================================================================
// Types
// ===================================================================

/** Configuration options for the Voyant client. */
export interface VoyantClientOptions {
  /** Base URL of the Voyant API (e.g. "http://localhost:8000"). */
  baseUrl?: string;
  /** Bearer token for authentication. */
  token?: string;
  /** Default request timeout in milliseconds. */
  timeout?: number;
  /** Tenant ID (sent as X-Tenant-ID header). */
  tenantId?: string;
}

/** Error returned by the Voyant API. */
export class VoyantAPIError extends Error {
  public readonly statusCode: number;
  public readonly detail: unknown;

  constructor(message: string, statusCode: number, detail?: unknown) {
    super(message);
    this.name = "VoyantAPIError";
    this.statusCode = statusCode;
    this.detail = detail;
  }
}

// ===================================================================
// Internal fetch helpers
// ===================================================================

interface FetchOptions {
  method: string;
  path: string;
  params?: Record<string, string | number | boolean | undefined>;
  body?: unknown;
}

export type {
    FetchOptions,
};
