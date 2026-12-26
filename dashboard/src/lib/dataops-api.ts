/**
 * dataops-api — the Data-ops (PKG-D) binding adapter for dashboard screens 02–05.
 *
 * Two jobs, both honest-by-construction:
 *
 *  1. ENDPOINT BINDING — every screen 02–05 data call goes through the typed
 *     helpers below, and each helper is bound to a route that is **verified
 *     mounted** in `apps/core/api.py` (the [R7] live spine). No helper invents a
 *     route: a capability with no mounted endpoint is never fetched, it renders
 *     `spec-only · gap` via the honesty constants in part 2. Where the milestone
 *     forbids inventing a missing endpoint, the gap is reported, never faked.
 *
 *  2. HONESTY LAW — the canonical, verbatim strings the milestone requires every
 *     non-live surface to render. Centralising them here means the strings are
 *     declared exactly once and the AC tests can bind to one source of truth:
 *       · the `spec-only · gap` marker (never `Coming soon`);
 *       · the scheduler storage-only gap + its Kestra clause (02/05);
 *       · the freshness-contract vocabulary (VOY-02-903/907): `target lag` /
 *         `current lag` / `last refresh` with honest states `al día` / `rezago` /
 *         `unavailable` — `unknown` never renders `0`, stale never renders green;
 *       · credential-bind stays human-only (PLAN-M2-02): agents never see a
 *         secret value and no agent affordance exists.
 *
 * This module only reads/writes through `lib/api.ts` (peer-owned, untouched) and
 * never fabricates a value: a fetch either returns server truth or the caller
 * renders `unavailable`.
 */

import { api } from './api';

// ─────────────────────────────────────────────────────────────────────────────
// 1. Verified [R7] endpoint bindings (screens 02–05)
//
// Each constant is the literal, mounted path (relative to the `/v1` base that
// `lib/api.ts` prefixes). Verified against the router registries:
//   admin_router  apps/admin_panel/api_*.py
//   sources/discovery_router apps/discovery/api.py
//   sql_router    apps/sql/api.py        search_router apps/search/api.py
//   ontology_router apps/ontology/api_*.py
//   pipelines_router apps/pipelines/api.py   versioning_router apps/versioning/api.py
// ─────────────────────────────────────────────────────────────────────────────

export const DATAOPS_ENDPOINTS = {
    // screen 02 — sources & jobs
    adminSources: '/admin/sources', // GET list · POST create (G7: no PUT)
    adminSourceDelete: (id: string) => `/sources/${id}`, // DELETE (sources_router)
    sourceCreate: '/sources', // POST (sources_router root)
    adminJobs: '/admin/jobs', // GET list
    adminJob: (id: string) => `/admin/jobs/${id}`, // GET detail (per-run logs)
    adminJobCancel: (id: string) => `/admin/jobs/${id}/cancel`, // POST
    adminJobReset: (id: string) => `/admin/jobs/${id}/reset`, // POST
    adminSqlExecute: '/admin/sql/execute', // POST (ad-hoc query in 02 detail)
    searchQuery: '/search/query', // POST (search_router)
    searchIndex: '/search/index', // POST (search_router)

    // screen 03 — sql & search
    sqlQuery: '/sql/query', // POST — read-only engine; executed text = buffer
    sqlSaved: '/sql/saved', // GET list · POST create
    sqlSavedOne: (id: string) => `/sql/saved/${id}`, // PUT · DELETE
    adminSqlTables: '/admin/sql/tables', // GET schema
    adminSearchQuery: '/admin/search/query', // GET
    adminSearchIndex: '/admin/search/index', // POST
    adminSearchOne: (id: string) => `/admin/search/${id}`, // DELETE

    // screen 04 — ontology
    adminOntologyTypes: '/admin/ontology/types', // GET
    adminOntologyLinks: '/admin/ontology/links', // GET
    ontologyObjects: '/ontology/objects', // GET list
    ontologyObject: (id: string) => `/ontology/objects/${id}`, // PUT · DELETE
    ontologyTypes: '/ontology/types', // GET · POST
    ontologyType: (id: string) => `/ontology/types/${id}`, // GET · DELETE
    ontologyLinks: '/ontology/links', // GET
    ontologyActions: '/ontology/actions', // GET · POST
    ontologyFunctions: '/ontology/functions', // GET · POST

    // screen 05 — pipelines
    pipelines: '/pipelines', // GET list · POST create
    pipeline: (id: string) => `/pipelines/${id}`, // DELETE
    pipelineSteps: (id: string) => `/pipelines/${id}/steps`, // GET · POST
    pipelineStep: (id: string) => `/pipelines/steps/${id}`, // DELETE
    pipelineImport: '/pipelines/import', // POST
    transformsCatalog: '/pipelines/transforms/catalog', // GET (live)
} as const;

// ─────────────────────────────────────────────────────────────────────────────
// 2. Honesty-law constants (canonical, verbatim)
// ─────────────────────────────────────────────────────────────────────────────

/** The one non-live marker. Never `Coming soon` (AC-02-011 rejects that). */
export const GAP_MARKER = 'spec-only · gap';

/**
 * Canonical scheduler label (O-23 one string, screen 19 owner; Kestra flip
 * 2026-12-26). Kestra v2.1.2 is the ONE trigger engine; a schedule flow calls
 * the service-auth callback and the firing ledger claims each slot exactly
 * once. Pre-fix records (kept): `spec-only · gap: scheduler not implemented
 * (storage-only)` and the W1 in-repo runner wording — both superseded.
 * Rendered verbatim on ScrapeSchedule-backed schedule surfaces (02 · 06 · 19).
 * `ScrapeSchedule` still has exactly one writer (screen 19) and nothing fires
 * without a human enable decision (AC-19-015).
 */
export const SCHEDULER_GAP =
    'implemented · Kestra engine (ScheduleFiring exactly-once unique slot)';

/**
 * Pipeline/embedding schedules (05 `Pipeline.schedule`, 27) are NOT wired to
 * the execution engine (`ScrapeSchedule`-only): they keep an honest gap —
 * T-03, no affordance may imply a cron fires.
 */
export const PIPELINE_SCHEDULER_GAP =
    'spec-only · gap: pipeline schedules not wired to the execution engine (ScrapeSchedule-only)';
export const SCHEDULER_CLAUSE =
    'engine: Kestra v2.1.2 · flows created disabled: true · trigger-enable = approval item';
/**
 * Fail-closed next-fire default: `—` until a human enable decision is applied
 * (AC-19-015). Granted schedules render the wire `next_fire_utc` — never a
 * fabricated time (SR-08).
 */
export const SCHEDULER_NEXT_FIRE = '—';

/**
 * Freshness-contract vocabulary (VOY-02-903/907 · AC-02-903/907). Labels are the
 * contract; states are honest — `unknown` never renders `0`, `stale`/`rezago`
 * never renders green, and a missing value renders `unavailable` (never a
 * fabricated watermark).
 */
export const FRESHNESS_LABELS = {
    targetLag: 'target lag',
    currentLag: 'current lag',
    lastRefresh: 'last refresh',
} as const;

export const FRESHNESS_STATES = {
    onTime: 'al día',
    stale: 'rezago',
    unavailable: 'unavailable',
} as const;

/** Sentinel for a value the server did not verify — rendered instead of `0`. */
export const UNKNOWN_VALUE = 'unknown';

// ─────────────────────────────────────────────────────────────────────────────
// 3. Pure honesty render helpers (strings; the view wraps them in `html`)
// ─────────────────────────────────────────────────────────────────────────────

/**
 * A `spec-only · gap` badge for one non-live row/panel. `label` names the
 * capability honestly (e.g. `pipe health`, `connector catalog`).
 */
export function gapBadge(label: string): string {
    return `${label} · ${GAP_MARKER}`;
}

/**
 * A watermark/freshness row using the contract vocabulary. Any value the caller
 * could not verify is passed as `null` and renders `unavailable` — never `0`,
 * never a fabricated number. A `stale`/`rezago` state is never decorated green
 * (the caller supplies the colour class; the state token here is the truth).
 */
export function freshnessRow(input: {
    targetLag?: string | null;
    currentLag?: string | null;
    lastRefresh?: string | null;
    state: keyof typeof FRESHNESS_STATES;
}): string {
    const val = (v: string | null | undefined) => v ?? FRESHNESS_STATES.unavailable;
    return (
        `${FRESHNESS_LABELS.targetLag}: ${val(input.targetLag)} · ` +
        `${FRESHNESS_LABELS.currentLag}: ${val(input.currentLag)} · ` +
        `${FRESHNESS_LABELS.lastRefresh}: ${val(input.lastRefresh)} · ` +
        `${FRESHNESS_STATES[input.state]}`
    );
}

/**
 * The pipeline-schedule gap line, verbatim (05 graph schedule column).
 * Composed from `PIPELINE_SCHEDULER_GAP` — pipeline crons never fire (T-03).
 */
export function pipelineSchedulerGapRow(): string {
    return `${PIPELINE_SCHEDULER_GAP} · next fire ${SCHEDULER_NEXT_FIRE} · ${SCHEDULER_CLAUSE}`;
}

// ─────────────────────────────────────────────────────────────────────────────
// 4. Credential bind — human-only (PLAN-M2-02)
//
// Agents never see, set, rotate or export a credential (`09 §6`). There is **no
// credential vault/bind endpoint** in the verified inventory (annex gap G5), so
// the bind action is itself `spec-only · gap`; the *control* is human-only and
// carries only ids/actors — never a secret value.
// ─────────────────────────────────────────────────────────────────────────────

export const CREDENTIAL_BIND = {
    /** The human-only control label (the agent lane renders no such affordance). */
    controlLabel: 'Bind credentials & register',
    /** The bind action has no mounted vault endpoint — gap G5. */
    gap: `${GAP_MARKER}: credential bind (no vault/bind endpoint — gap G5)`,
    /** Field names that may be *typed* by a human but whose values are never echoed, logged or sent to an agent. */
    secretFieldNames: ['api_key', 'client_secret', 'token'] as const,
} as const;

/**
 * True when `name` is a credential field whose value must never be rendered to
 * an agent, written to an audit payload or emitted to telemetry. Used by the
 * 02 secret-handling law (AC-02-006).
 */
export function isSecretField(name: string): boolean {
    return (CREDENTIAL_BIND.secretFieldNames as readonly string[]).includes(name);
}

/**
 * The only shape a credential bind may carry onward (audit/telemetry): ids and
 * actors, never a secret value (`voyant.conn.secret_bind` carries only these).
 */
export function secretBindPayload(input: { sourceId: string; actor: string }): {
    source_id: string;
    actor: string;
} {
    return { source_id: input.sourceId, actor: input.actor };
}

/**
 * Redact every credential field before rendering/logging a config object
 * (AC-02-006): a secret value never appears in the UI, an audit payload or
 * telemetry. Returns a copy with secret values replaced by a fixed marker.
 */
export function redactSecrets<T extends Record<string, unknown>>(config: T): T {
    const SECRET_REDACTED = '•••';
    const out: Record<string, unknown> = {};
    for (const [key, value] of Object.entries(config)) {
        out[key] =
            isSecretField(key) && value != null && value !== ''
                ? SECRET_REDACTED
                : value && typeof value === 'object' && !Array.isArray(value)
                  ? redactSecrets(value as Record<string, unknown>)
                  : value;
    }
    return out as T;
}

// ─────────────────────────────────────────────────────────────────────────────
// 5. Typed read/write helpers (thin wrappers over `lib/api.ts`)
//
// Screens 02–05 fetch only through these so every path is bound in one place.
// A helper is only declared for a **mounted** route; capabilities without one
// (expedition record, semantics layer, target-state compiler, drift engine,
// expectation CRUD, compare-set diff, …) have no helper and render `spec-only ·
// gap` instead.
// ─────────────────────────────────────────────────────────────────────────────

export const dataops = {
    // screen 02
    listSources: () => api.get(DATAOPS_ENDPOINTS.adminSources),
    createSource: (body: Record<string, unknown>) => api.post(DATAOPS_ENDPOINTS.sourceCreate, body),
    deleteSource: (id: string) => api.del(DATAOPS_ENDPOINTS.adminSourceDelete(id)),
    listJobs: () => api.get(DATAOPS_ENDPOINTS.adminJobs),
    getJob: (id: string) => api.get(DATAOPS_ENDPOINTS.adminJob(id)),
    cancelJob: (id: string) => api.post(DATAOPS_ENDPOINTS.adminJobCancel(id)),
    resetJob: (id: string) => api.post(DATAOPS_ENDPOINTS.adminJobReset(id)),
    executeSql: (sql: string) => api.post(DATAOPS_ENDPOINTS.adminSqlExecute, { sql }),
    search: (query: string, limit = 10) =>
        api.post(DATAOPS_ENDPOINTS.searchQuery, { query, limit }),
    indexText: (text: string, metadata: Record<string, unknown>) =>
        api.post(DATAOPS_ENDPOINTS.searchIndex, { text, metadata }),

    // screen 03
    runQuery: (sql: string, limit = 1000) => api.post(DATAOPS_ENDPOINTS.sqlQuery, { sql, limit }),
    listSaved: () => api.get(DATAOPS_ENDPOINTS.sqlSaved),
    saveQuery: (body: Record<string, unknown>) => api.post(DATAOPS_ENDPOINTS.sqlSaved, body),
    updateQuery: (id: string, body: Record<string, unknown>) =>
        api.put(DATAOPS_ENDPOINTS.sqlSavedOne(id), body),
    deleteQuery: (id: string) => api.del(DATAOPS_ENDPOINTS.sqlSavedOne(id)),
    listTables: () => api.get(DATAOPS_ENDPOINTS.adminSqlTables),

    // screen 04
    listOntologyTypes: () => api.get(DATAOPS_ENDPOINTS.adminOntologyTypes),
    listOntologyLinks: () => api.get(DATAOPS_ENDPOINTS.adminOntologyLinks),
    listObjects: (qs = '') => api.get(`${DATAOPS_ENDPOINTS.ontologyObjects}${qs}`),
    deleteObject: (id: string) => api.del(DATAOPS_ENDPOINTS.ontologyObject(id)),
    updateObject: (id: string, properties: unknown) =>
        api.put(DATAOPS_ENDPOINTS.ontologyObject(id), { properties }),

    // screen 05
    listPipelines: () => api.get(DATAOPS_ENDPOINTS.pipelines),
    deletePipeline: (id: string) => api.del(DATAOPS_ENDPOINTS.pipeline(id)),
    pipelineSteps: (id: string) => api.get(DATAOPS_ENDPOINTS.pipelineSteps(id)),
    transformsCatalog: () => api.get(DATAOPS_ENDPOINTS.transformsCatalog),
};
