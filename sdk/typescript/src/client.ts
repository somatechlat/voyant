// Structural split (650-line rule): declarations moved verbatim from index.ts.

import { VoyantAPIError } from "./types.js";
import type { FetchOptions, VoyantClientOptions } from "./types.js";
import { SourcesResource, JobsResource, SQLResource, OntologyResource } from "./resources-core.js";
import { ScraperResource, MLResource, GovernanceResource, AuthResource, SearchResource, CapsulesResource, AdminResource } from "./resources-platform.js";


// ===================================================================
// Main Client
// ===================================================================

/**
 * Voyant API client.
 *
 * @example
 * ```ts
 * const client = new VoyantClient({
 *   baseUrl: "http://localhost:8000",
 *   token: "your-bearer-token",
 * });
 *
 * const sources = await client.sources.list();
 * ```
 */
export class VoyantClient {
  private readonly baseUrl: string;
  private readonly token: string;
  private readonly timeout: number;
  private readonly tenantId: string;

  /** Data sources. */
  public readonly sources: SourcesResource;
  /** Async jobs. */
  public readonly jobs: JobsResource;
  /** SQL queries. */
  public readonly sql: SQLResource;
  /** Ontology (types, objects, links). */
  public readonly ontology: OntologyResource;
  /** Web scraper. */
  public readonly scraper: ScraperResource;
  /** ML platform. */
  public readonly ml: MLResource;
  /** Data governance. */
  public readonly governance: GovernanceResource;
  /** Authentication. */
  public readonly auth: AuthResource;
  /** Vector/full-text search. */
  public readonly search: SearchResource;
  /** Intelligence Recipes / Capsules. */
  public readonly capsules: CapsulesResource;
  /** Admin panel. */
  public readonly admin: AdminResource;

  constructor(options: VoyantClientOptions = {}) {
    this.baseUrl = (options.baseUrl ?? "http://localhost:8000").replace(/\/+$/, "");
    this.token = options.token ?? "";
    this.timeout = options.timeout ?? 60_000;
    this.tenantId = options.tenantId ?? "";

    const req = this._request.bind(this);
    this.sources = new SourcesResource(req);
    this.jobs = new JobsResource(req);
    this.sql = new SQLResource(req);
    this.ontology = new OntologyResource(req);
    this.scraper = new ScraperResource(req);
    this.ml = new MLResource(req);
    this.governance = new GovernanceResource(req);
    this.auth = new AuthResource(req);
    this.search = new SearchResource(req);
    this.capsules = new CapsulesResource(req);
    this.admin = new AdminResource(req);
  }

  /** Build headers for each request. */
  private _headers(): Record<string, string> {
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
    };
    if (this.token) {
      headers["Authorization"] = `Bearer ${this.token}`;
    }
    if (this.tenantId) {
      headers["X-Tenant-ID"] = this.tenantId;
    }
    return headers;
  }

  /** Core request method using fetch. */
  private async _request(opts: FetchOptions): Promise<unknown> {
    let url = `${this.baseUrl}${opts.path}`;

    // Append query params
    if (opts.params) {
      const filtered = Object.fromEntries(
        Object.entries(opts.params).filter(([, v]) => v !== undefined),
      );
      if (Object.keys(filtered).length > 0) {
        const qs = new URLSearchParams(
          Object.entries(filtered).map(([k, v]) => [k, String(v)]),
        ).toString();
        url += `?${qs}`;
      }
    }

    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), this.timeout);

    try {
      const resp = await fetch(url, {
        method: opts.method,
        headers: this._headers(),
        body: opts.body ? JSON.stringify(opts.body) : undefined,
        signal: controller.signal,
      });

      if (resp.status === 204) return null;

      const data = await resp.json().catch(() => null);

      if (!resp.ok) {
        throw new VoyantAPIError(
          `API error ${resp.status}: ${JSON.stringify(data)}`,
          resp.status,
          data,
        );
      }

      return data;
    } finally {
      clearTimeout(timer);
    }
  }

  /** Check API health. */
  async health(): Promise<any> {
    const resp = await fetch(`${this.baseUrl}/health`);
    return resp.json();
  }
}

