// Structural split (650-line rule): declarations moved verbatim from index.ts.

import type { FetchOptions } from "./types.js";


/** Scraper resource — web scraping, OCR, PDF, transcription. */
class ScraperResource {
  constructor(private readonly request: (opts: FetchOptions) => Promise<unknown>) {}

  async startScrape(opts: {
    urls: string[];
    selectors?: Record<string, unknown>;
    options?: Record<string, unknown>;
  }): Promise<any> {
    return await this.request({
      method: "POST",
      path: "/v1/scrape/start",
      body: {
        urls: opts.urls,
        ...(opts.selectors && { selectors: opts.selectors }),
        ...(opts.options && { options: opts.options }),
      },
    });
  }

  async getStatus(jobId: string): Promise<any> {
    return await this.request({ method: "GET", path: `/v1/scrape/status/${jobId}` });
  }

  async getResult(jobId: string): Promise<any> {
    return await this.request({ method: "GET", path: `/v1/scrape/result/${jobId}` });
  }

  async cancelScrape(jobId: string): Promise<any> {
    return await this.request({ method: "POST", path: "/v1/scrape/cancel", body: { job_id: jobId } });
  }

  async fetch(opts: {
    url: string;
    engine?: string;
    waitFor?: string;
    scroll?: boolean;
    timeout?: number;
    waitUntil?: string;
    settleMs?: number;
    blockResources?: boolean;
    captureJson?: boolean;
  }): Promise<any> {
    return await this.request({
      method: "POST",
      path: "/v1/scrape/fetch",
      body: {
        url: opts.url,
        engine: opts.engine ?? "playwright",
        scroll: opts.scroll ?? false,
        timeout: opts.timeout ?? 30,
        ...(opts.waitFor && { wait_for: opts.waitFor }),
        ...(opts.waitUntil && { wait_until: opts.waitUntil }),
        ...(opts.settleMs !== undefined && { settle_ms: opts.settleMs }),
        ...(opts.blockResources !== undefined && { block_resources: opts.blockResources }),
        ...(opts.captureJson && { capture_json: opts.captureJson }),
      },
    });
  }

  async extract(opts: { html: string; selectors: Record<string, unknown> }): Promise<any> {
    return await this.request({
      method: "POST",
      path: "/v1/scrape/extract",
      body: { html: opts.html, selectors: opts.selectors },
    });
  }

  async ocr(opts: { imageUrl: string; language?: string }): Promise<any> {
    return await this.request({
      method: "POST",
      path: "/v1/scrape/ocr",
      body: { image_url: opts.imageUrl, language: opts.language ?? "spa+eng" },
    });
  }

  async parsePdf(opts: { pdfUrl: string; extractTables?: boolean }): Promise<any> {
    return await this.request({
      method: "POST",
      path: "/v1/scrape/parse_pdf",
      body: { pdf_url: opts.pdfUrl, extract_tables: opts.extractTables ?? false },
    });
  }

  async transcribe(opts: { mediaUrl: string; language?: string }): Promise<any> {
    return await this.request({
      method: "POST",
      path: "/v1/scrape/transcribe",
      body: { media_url: opts.mediaUrl, language: opts.language ?? "es" },
    });
  }

  async health(): Promise<any> {
    return await this.request({ method: "GET", path: "/v1/scrape/health" });
  }
}

/** ML Platform resource — models, experiments, agents. */
class MLResource {
  constructor(private readonly request: (opts: FetchOptions) => Promise<unknown>) {}

  async listModels(opts?: { limit?: number }): Promise<any[]> {
    return (await this.request({
      method: "GET",
      path: "/v1/ml/models",
      params: { limit: opts?.limit ?? 100 },
    })) as any[];
  }

  async getModel(modelId: string): Promise<any> {
    return await this.request({ method: "GET", path: `/v1/ml/models/${modelId}` });
  }

  async createModel(opts: { name: string; description?: string }): Promise<any> {
    return await this.request({
      method: "POST",
      path: "/v1/ml/models",
      body: { name: opts.name, description: opts.description ?? "" },
    });
  }

  async listExperiments(opts?: { limit?: number }): Promise<any[]> {
    return (await this.request({
      method: "GET",
      path: "/v1/ml/experiments",
      params: { limit: opts?.limit ?? 100 },
    })) as any[];
  }

  async createExperiment(opts: { name: string }): Promise<any> {
    return await this.request({
      method: "POST",
      path: "/v1/ml/experiments",
      body: { name: opts.name },
    });
  }

  async listAgents(opts?: { limit?: number }): Promise<any[]> {
    return (await this.request({
      method: "GET",
      path: "/v1/ml/agents",
      params: { limit: opts?.limit ?? 100 },
    })) as any[];
  }

  async createAgent(opts: { name: string }): Promise<any> {
    return await this.request({
      method: "POST",
      path: "/v1/ml/agents",
      body: { name: opts.name },
    });
  }

  async deleteAgent(agentId: string): Promise<any> {
    return await this.request({ method: "DELETE", path: `/v1/ml/agents/${agentId}` });
  }

  async listEndpoints(opts?: { limit?: number }): Promise<any[]> {
    return (await this.request({
      method: "GET",
      path: "/v1/ml/endpoints",
      params: { limit: opts?.limit ?? 100 },
    })) as any[];
  }
}

/** Governance resource — lineage, schemas, quotas, policies. */
class GovernanceResource {
  constructor(private readonly request: (opts: FetchOptions) => Promise<unknown>) {}

  async search(query: string, opts?: { limit?: number }): Promise<any[]> {
    return (await this.request({
      method: "GET",
      path: "/v1/governance/search",
      params: { q: query, limit: opts?.limit ?? 20 },
    })) as any[];
  }

  async lineage(urn: string): Promise<any> {
    return await this.request({ method: "GET", path: `/v1/governance/lineage/${urn}` });
  }

  async schema(urn: string): Promise<any> {
    return await this.request({ method: "GET", path: `/v1/governance/schema/${urn}` });
  }

  async listClassifications(): Promise<any[]> {
    return (await this.request({ method: "GET", path: "/v1/governance/classifications" })) as any[];
  }

  async quotaTiers(): Promise<any[]> {
    return (await this.request({ method: "GET", path: "/v1/governance/quotas/tiers" })) as any[];
  }

  async quotaUsage(): Promise<any> {
    return await this.request({ method: "GET", path: "/v1/governance/quotas/usage" });
  }
}

/** Auth resource — login, logout, refresh, current user. */
class AuthResource {
  constructor(private readonly request: (opts: FetchOptions) => Promise<unknown>) {}

  async login(opts: { username: string; password: string }): Promise<any> {
    return await this.request({
      method: "POST",
      path: "/v1/auth/login",
      body: { username: opts.username, password: opts.password },
    });
  }

  async logout(): Promise<any> {
    return await this.request({ method: "POST", path: "/v1/auth/logout" });
  }

  async refresh(refreshToken: string): Promise<any> {
    return await this.request({
      method: "POST",
      path: "/v1/auth/refresh",
      body: { refresh_token: refreshToken },
    });
  }

  async me(): Promise<any> {
    return await this.request({ method: "GET", path: "/v1/auth/me" });
  }
}

/** Search resource — vector and full-text search. */
class SearchResource {
  constructor(private readonly request: (opts: FetchOptions) => Promise<unknown>) {}

  async index(opts: { text: string; itemId?: string; metadata?: Record<string, unknown> }): Promise<any> {
    return await this.request({
      method: "POST",
      path: "/v1/search/index",
      body: {
        text: opts.text,
        ...(opts.itemId && { item_id: opts.itemId }),
        ...(opts.metadata && { metadata: opts.metadata }),
      },
    });
  }

  async query(opts: { query: string; limit?: number }): Promise<any> {
    return await this.request({
      method: "POST",
      path: "/v1/search/query",
      body: { query: opts.query, limit: opts.limit ?? 10 },
    });
  }

  async deleteItem(itemId: string): Promise<any> {
    return await this.request({ method: "DELETE", path: `/v1/search/${itemId}` });
  }
}

/** Capsules resource — Intelligence Recipes lifecycle. */
class CapsulesResource {
  constructor(private readonly request: (opts: FetchOptions) => Promise<unknown>) {}

  async registry(): Promise<any[]> {
    return (await this.request({ method: "GET", path: "/v1/capsules/registry" })) as any[];
  }

  async create(opts: { name: string; [key: string]: unknown }): Promise<any> {
    return await this.request({ method: "POST", path: "/v1/capsules/create", body: opts });
  }

  async install(opts: { capsuleId: string; parameterOverrides?: Record<string, unknown> }): Promise<any> {
    return await this.request({
      method: "POST",
      path: "/v1/capsules/install",
      body: {
        capsule_id: opts.capsuleId,
        ...(opts.parameterOverrides && { parameter_overrides: opts.parameterOverrides }),
      },
    });
  }

  async installed(): Promise<any[]> {
    return (await this.request({ method: "GET", path: "/v1/capsules/installed" })) as any[];
  }

  async run(opts: { installationId: string; parameterValues?: Record<string, unknown> }): Promise<any> {
    return await this.request({
      method: "POST",
      path: "/v1/capsules/run",
      body: {
        installation_id: opts.installationId,
        ...(opts.parameterValues && { parameter_values: opts.parameterValues }),
      },
    });
  }

  async uninstall(installationId: string): Promise<any> {
    return await this.request({ method: "DELETE", path: `/v1/capsules/installed/${installationId}` });
  }
}

/** Admin resource — dashboard, settings, audit. */
class AdminResource {
  constructor(private readonly request: (opts: FetchOptions) => Promise<unknown>) {}

  async dashboard(): Promise<any> {
    return await this.request({ method: "GET", path: "/v1/admin/dashboard" });
  }

  async listTenants(): Promise<any[]> {
    return (await this.request({ method: "GET", path: "/v1/admin/tenants" })) as any[];
  }

  async settings(): Promise<any> {
    return await this.request({ method: "GET", path: "/v1/admin/settings" });
  }

  async auditLog(opts?: { limit?: number }): Promise<any[]> {
    return (await this.request({
      method: "GET",
      path: "/v1/admin/audit",
      params: { limit: opts?.limit ?? 50 },
    })) as any[];
  }
}

export {
    ScraperResource,
    MLResource,
    GovernanceResource,
    AuthResource,
    SearchResource,
    CapsulesResource,
    AdminResource,
};
