// Structural split (650-line rule): declarations moved verbatim from index.ts.

import type { FetchOptions } from "./types.js";


// ===================================================================
// Resource classes
// ===================================================================

/** Sources resource — manage data connectors. */
class SourcesResource {
  constructor(private readonly request: (opts: FetchOptions) => Promise<unknown>) {}

  /** List all data sources. */
  async list(opts?: { limit?: number; offset?: number }): Promise<any[]> {
    return (await this.request({
      method: "GET",
      path: "/v1/sources",
      params: { limit: opts?.limit ?? 100, offset: opts?.offset ?? 0 },
    })) as any[];
  }

  /** Get a single source by ID. */
  async get(sourceId: string): Promise<any> {
    return await this.request({ method: "GET", path: `/v1/sources/${sourceId}` });
  }

  /** Create a new data source. */
  async create(opts: {
    name: string;
    sourceType: string;
    connectionConfig: Record<string, unknown>;
    credentials?: Record<string, unknown>;
    syncSchedule?: string;
  }): Promise<any> {
    return await this.request({
      method: "POST",
      path: "/v1/sources",
      body: {
        name: opts.name,
        source_type: opts.sourceType,
        connection_config: opts.connectionConfig,
        ...(opts.credentials && { credentials: opts.credentials }),
        ...(opts.syncSchedule && { sync_schedule: opts.syncSchedule }),
      },
    });
  }

  /** Update a source. */
  async update(sourceId: string, body: Record<string, unknown>): Promise<any> {
    return await this.request({ method: "PUT", path: `/v1/sources/${sourceId}`, body });
  }

  /** Delete a source. */
  async delete(sourceId: string): Promise<any> {
    return await this.request({ method: "DELETE", path: `/v1/sources/${sourceId}` });
  }

  /** Discover source type from a hint. */
  async discover(hint: string): Promise<any> {
    return await this.request({ method: "POST", path: "/v1/sources/discover", body: { hint } });
  }

  /** Provision an Airbyte source connector. */
  async connect(opts: {
    sourceId: string;
    sourceDefinitionId: string;
    connectionConfig: Record<string, unknown>;
    destinationConfig?: Record<string, unknown>;
  }): Promise<any> {
    return await this.request({
      method: "POST",
      path: "/v1/ingestion/connect",
      body: {
        source_id: opts.sourceId,
        source_definition_id: opts.sourceDefinitionId,
        connection_config: opts.connectionConfig,
        ...(opts.destinationConfig && { destination_config: opts.destinationConfig }),
      },
    });
  }
}

/** Jobs resource — manage async data jobs. */
class JobsResource {
  constructor(private readonly request: (opts: FetchOptions) => Promise<unknown>) {}

  async list(opts?: { status?: string; jobType?: string; limit?: number; offset?: number }): Promise<any[]> {
    return (await this.request({
      method: "GET",
      path: "/v1/jobs",
      params: {
        limit: opts?.limit ?? 50,
        offset: opts?.offset ?? 0,
        ...(opts?.status && { status: opts.status }),
        ...(opts?.jobType && { job_type: opts.jobType }),
      },
    })) as any[];
  }

  async get(jobId: string): Promise<any> {
    return await this.request({ method: "GET", path: `/v1/jobs/${jobId}` });
  }

  async cancel(jobId: string): Promise<any> {
    return await this.request({ method: "POST", path: `/v1/jobs/${jobId}/cancel` });
  }

  async ingest(opts: { sourceId: string; tables?: string[]; mode?: string }): Promise<any> {
    return await this.request({
      method: "POST",
      path: "/v1/jobs/ingest",
      body: {
        source_id: opts.sourceId,
        mode: opts.mode ?? "full",
        ...(opts.tables && { tables: opts.tables }),
      },
    });
  }

  async profile(opts: { sourceId: string; table?: string; sampleSize?: number }): Promise<any> {
    return await this.request({
      method: "POST",
      path: "/v1/jobs/profile",
      body: {
        source_id: opts.sourceId,
        sample_size: opts.sampleSize ?? 10000,
        ...(opts.table && { table: opts.table }),
      },
    });
  }

  async quality(opts: { sourceId: string; table?: string; checks?: string[] }): Promise<any> {
    return await this.request({
      method: "POST",
      path: "/v1/jobs/quality",
      body: {
        source_id: opts.sourceId,
        ...(opts.table && { table: opts.table }),
        ...(opts.checks && { checks: opts.checks }),
      },
    });
  }

  async analyze(opts: {
    sourceId?: string;
    table?: string;
    tables?: string[];
    analyzers?: string[];
    kpis?: Array<{ name: string; sql: string }>;
    sampleSize?: number;
  }): Promise<any> {
    return await this.request({
      method: "POST",
      path: "/v1/analyze",
      body: {
        sample_size: opts.sampleSize ?? 10000,
        profile: true,
        run_analyzers: true,
        generate_artifacts: true,
        ...(opts.sourceId && { source_id: opts.sourceId }),
        ...(opts.table && { table: opts.table }),
        ...(opts.tables && { tables: opts.tables }),
        ...(opts.analyzers && { analyzers: opts.analyzers }),
        ...(opts.kpis && { kpis: opts.kpis }),
      },
    });
  }
}

/** SQL resource — execute queries and explore tables. */
class SQLResource {
  constructor(private readonly request: (opts: FetchOptions) => Promise<unknown>) {}

  async tables(): Promise<any[]> {
    return (await this.request({ method: "GET", path: "/v1/sql/tables" })) as any[];
  }

  async columns(table: string): Promise<any[]> {
    return (await this.request({ method: "GET", path: `/v1/sql/tables/${table}/columns` })) as any[];
  }

  async query(sql: string, opts?: { limit?: number }): Promise<any> {
    return await this.request({
      method: "POST",
      path: "/v1/sql/query",
      body: { sql, limit: opts?.limit ?? 1000 },
    });
  }
}

/** Ontology resource — manage types, objects, links, actions, functions. */
class OntologyResource {
  constructor(private readonly request: (opts: FetchOptions) => Promise<unknown>) {}

  async listTypes(opts?: { limit?: number }): Promise<any[]> {
    return (await this.request({
      method: "GET",
      path: "/v1/ontology/types",
      params: { limit: opts?.limit ?? 100 },
    })) as any[];
  }

  async getType(typeId: string): Promise<any> {
    return await this.request({ method: "GET", path: `/v1/ontology/types/${typeId}` });
  }

  async createType(opts: { name: string; description?: string; properties?: any[] }): Promise<any> {
    return await this.request({
      method: "POST",
      path: "/v1/ontology/types",
      body: {
        name: opts.name,
        description: opts.description ?? "",
        ...(opts.properties && { properties: opts.properties }),
      },
    });
  }

  async updateType(typeId: string, body: Record<string, unknown>): Promise<any> {
    return await this.request({ method: "PUT", path: `/v1/ontology/types/${typeId}`, body });
  }

  async deleteType(typeId: string): Promise<any> {
    return await this.request({ method: "DELETE", path: `/v1/ontology/types/${typeId}` });
  }

  async listObjects(opts?: { typeId?: string; limit?: number }): Promise<any[]> {
    return (await this.request({
      method: "GET",
      path: "/v1/ontology/objects",
      params: {
        limit: opts?.limit ?? 100,
        ...(opts?.typeId && { object_type_id: opts.typeId }),
      },
    })) as any[];
  }

  async getObject(objectId: string): Promise<any> {
    return await this.request({ method: "GET", path: `/v1/ontology/objects/${objectId}` });
  }

  async createObject(opts: { objectTypeId: string; properties?: Record<string, unknown> }): Promise<any> {
    return await this.request({
      method: "POST",
      path: "/v1/ontology/objects",
      body: {
        object_type_id: opts.objectTypeId,
        ...(opts.properties && { properties: opts.properties }),
      },
    });
  }

  async updateObject(objectId: string, body: Record<string, unknown>): Promise<any> {
    return await this.request({ method: "PUT", path: `/v1/ontology/objects/${objectId}`, body });
  }

  async deleteObject(objectId: string): Promise<any> {
    return await this.request({ method: "DELETE", path: `/v1/ontology/objects/${objectId}` });
  }

  async listLinks(opts?: { limit?: number }): Promise<any[]> {
    return (await this.request({
      method: "GET",
      path: "/v1/ontology/links",
      params: { limit: opts?.limit ?? 100 },
    })) as any[];
  }

  async createLink(opts: {
    linkTypeId: string;
    sourceObjectId: string;
    targetObjectId: string;
    properties?: Record<string, unknown>;
  }): Promise<any> {
    return await this.request({
      method: "POST",
      path: "/v1/ontology/links",
      body: {
        link_type_id: opts.linkTypeId,
        source_object_id: opts.sourceObjectId,
        target_object_id: opts.targetObjectId,
        ...(opts.properties && { properties: opts.properties }),
      },
    });
  }

  async deleteLink(linkId: string): Promise<any> {
    return await this.request({ method: "DELETE", path: `/v1/ontology/links/${linkId}` });
  }

  async listLinkTypes(opts?: { limit?: number }): Promise<any[]> {
    return (await this.request({
      method: "GET",
      path: "/v1/ontology/link-types",
      params: { limit: opts?.limit ?? 100 },
    })) as any[];
  }

  async listActions(opts?: { limit?: number }): Promise<any[]> {
    return (await this.request({
      method: "GET",
      path: "/v1/ontology/actions",
      params: { limit: opts?.limit ?? 100 },
    })) as any[];
  }

  async listFunctions(opts?: { limit?: number }): Promise<any[]> {
    return (await this.request({
      method: "GET",
      path: "/v1/ontology/functions",
      params: { limit: opts?.limit ?? 100 },
    })) as any[];
  }

  async listInterfaces(opts?: { limit?: number }): Promise<any[]> {
    return (await this.request({
      method: "GET",
      path: "/v1/ontology/interfaces",
      params: { limit: opts?.limit ?? 100 },
    })) as any[];
  }
}

export {
    SourcesResource,
    JobsResource,
    SQLResource,
    OntologyResource,
};
