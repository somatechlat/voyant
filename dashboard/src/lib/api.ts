/**
 * Voyant Admin API Client
 *
 * Handles authentication, request/response, and error handling
 * for all /v1/admin/* endpoints.
 *
 * M0 wiring (PLAN-M0-03 · AC-00-002/003/011): every request carries the bound
 * `X-Tenant-ID` and an `X-Request-ID`; a 403 becomes the hard-denial state
 * (server reason + request id verbatim — never an empty table, never
 * substituted data); policy-store failure markers surface the fail-closed
 * degraded plane (ONE banner, writes denied, reads unverified); offline writes
 * queue as "pending review" with zero silent retries, and reads fall back to
 * the last synced cache under the offline banner.
 */

import {
    clearToken,
    getBoundTenant,
    getActiveDenial,
    clearDenial,
    reportDenial,
    refreshSession,
    resolveTokenTenant,
    getToken,
    type Denial,
} from './auth';

const API_BASE = (import.meta.env.VITE_API_URL as string) || '/v1';

export { getToken, setToken, clearToken, isAuthenticated } from './auth';

export class ApiError extends Error {
    constructor(
        public status: number,
        message: string,
        public body?: unknown,
        public context?: { requestId?: string; kind?: Denial['kind']; queued?: boolean },
    ) {
        super(message);
    }
}

// ── request ids (X-Request-ID echoes through the request middleware) ───────

function makeRequestId(): string {
    if (typeof crypto !== 'undefined' && 'randomUUID' in crypto) return crypto.randomUUID();
    return `req_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 10)}`;
}

// ── request plane state (degraded · offline · pending writes) ──────────────

export interface PendingWrite {
    id: string;
    method: string;
    path: string;
    body?: unknown;
    queuedAt: number;
    requestId: string;
    /** AC-00-011: queued writes are exactly "pending review" — never auto-sent. */
    status: 'pending-review';
}

export interface PlaneState {
    /** Policy-store outage (deny-overrides; writes denied + audited). */
    degraded: boolean;
    /** Connectivity lost — reads show the last synced state. */
    offline: boolean;
    /** Epoch ms of the last successful exchange (null = never synced). */
    lastSyncAt: number | null;
    pendingWrites: PendingWrite[];
}

type PlaneListener = (state: PlaneState) => void;

const PENDING_KEY = 'voyant_pending_writes';
const LAST_SYNC_KEY = 'voyant_last_sync';
const READ_CACHE_KEY = 'voyant_read_cache';
const READ_CACHE_CAP = 200;

const planeListeners = new Set<PlaneListener>();
let degraded = false;
let offline = typeof navigator !== 'undefined' && navigator.onLine === false;
let lastSyncAt: number | null = Number(localStorage.getItem(LAST_SYNC_KEY)) || null;
let lastPlaneFailure: { method: string; path: string; body?: unknown } | null = null;

function readPending(): PendingWrite[] {
    try {
        const raw = localStorage.getItem(PENDING_KEY);
        const parsed = raw ? (JSON.parse(raw) as PendingWrite[]) : [];
        return Array.isArray(parsed) ? parsed : [];
    } catch {
        return [];
    }
}

let pendingWrites: PendingWrite[] = readPending();

function emitPlane(): void {
    const state: PlaneState = { degraded, offline, lastSyncAt, pendingWrites };
    for (const listener of planeListeners) listener(state);
}

export function getPlaneState(): PlaneState {
    return { degraded, offline, lastSyncAt, pendingWrites };
}

export function onPlaneChange(listener: PlaneListener): () => void {
    planeListeners.add(listener);
    return () => planeListeners.delete(listener);
}

/** Wake the ONE fail-closed banner / denial card when a state activates. */
function ensureSurface(kind: 'banner' | 'denial'): void {
    if (kind === 'banner') {
        void import('../components/failclosed/voyant-failclosed-banner').then((m) => m.ensureFailclosedBanner());
    } else {
        void import('../components/auth/voyant-denial-card').then((m) => m.ensureDenialCard());
    }
}

// Region F governance strip (PLAN-M0-01: theme + language toggles reachable on
// every surface; PLAN-M0-03: the tenant-binding chip). Singleton + dedupe
// guarded — safe if the shell or a view mounts any of these elements itself.
void import('../components/auth/voyant-governance-strip').then((m) => m.ensureGovernanceStrip());

/** Policy-store failure markers — the backend's own vocabulary (verbatim). */
const POLICY_STORE_MARKERS = /PolicyStoreError|policy state unresolvable/;

function activateDegraded(failure: { method: string; path: string; body?: unknown }): void {
    lastPlaneFailure = failure;
    const wasDegraded = degraded;
    degraded = true;
    if (!wasDegraded) {
        ensureSurface('banner');
        emitPlane();
    }
}

/**
 * Clear the degraded plane only on evidence: re-issue the request that hit the
 * policy-store failure and clear when it completes without the failure
 * markers (never on a bare timer — fail-closed until proven recovered).
 */
export async function retryPolicyStore(): Promise<boolean> {
    const failure = lastPlaneFailure;
    if (!failure) return false;
    try {
        await request(failure.method, failure.path, failure.body, { planeEvidence: true });
    } catch {
        emitPlane();
        return false;
    }
    degraded = false;
    lastPlaneFailure = null;
    emitPlane();
    return true;
}

function markSynced(): void {
    lastSyncAt = Date.now();
    localStorage.setItem(LAST_SYNC_KEY, String(lastSyncAt));
}

function setOffline(next: boolean): void {
    if (offline === next) return;
    offline = next;
    if (next) ensureSurface('banner');
    emitPlane();
}

if (typeof window !== 'undefined') {
    window.addEventListener('online', () => setOffline(false));
    window.addEventListener('offline', () => setOffline(true));
}

// ── pending writes ("pending review", zero silent retries) ────────────────

function queueWrite(method: string, path: string, body: unknown, requestId: string): PendingWrite {
    const entry: PendingWrite = {
        id: makeRequestId(),
        method,
        path,
        body,
        queuedAt: Date.now(),
        requestId,
        status: 'pending-review',
    };
    pendingWrites = [...pendingWrites, entry];
    localStorage.setItem(PENDING_KEY, JSON.stringify(pendingWrites));
    ensureSurface('banner');
    emitPlane();
    return entry;
}

function persistPending(): void {
    localStorage.setItem(PENDING_KEY, JSON.stringify(pendingWrites));
    emitPlane();
}

/**
 * Explicit human resend of one queued write (the ONLY send path for queued
 * writes — there is no automatic flush). Keeps the entry on failure.
 */
export async function resubmitPendingWrite(id: string): Promise<{ ok: boolean; error?: string }> {
    const entry = pendingWrites.find((item) => item.id === id);
    if (!entry) return { ok: false };
    if (offline || getPlaneState().offline) return { ok: false, error: 'offline' };
    try {
        await request(entry.method, entry.path, entry.body, { fromQueue: true });
    } catch (err) {
        return { ok: false, error: err instanceof Error ? err.message : String(err) };
    }
    pendingWrites = pendingWrites.filter((item) => item.id !== id);
    persistPending();
    return { ok: true };
}

/** Explicit human discard of one queued write (review outcome). */
export function discardPendingWrite(id: string): void {
    pendingWrites = pendingWrites.filter((item) => item.id !== id);
    persistPending();
}

// ── last synced read cache (offline = honest stale, never fabricated) ─────

interface CachedRead {
    at: number;
    text: string;
}

function readCache(): Record<string, CachedRead> {
    try {
        const raw = sessionStorage.getItem(READ_CACHE_KEY);
        return raw ? (JSON.parse(raw) as Record<string, CachedRead>) : {};
    } catch {
        return {};
    }
}

function cacheRead(key: string, text: string): void {
    const cache = readCache();
    cache[key] = { at: Date.now(), text };
    const keys = Object.keys(cache);
    if (keys.length > READ_CACHE_CAP) {
        keys.sort((a, b) => (cache[a]?.at ?? 0) - (cache[b]?.at ?? 0));
        for (const stale of keys.slice(0, keys.length - READ_CACHE_CAP)) delete cache[stale];
    }
    try {
        sessionStorage.setItem(READ_CACHE_KEY, JSON.stringify(cache));
    } catch {
        // Cache is best-effort; the offline banner always shows the honest state.
    }
}

// ── token refresh (401) ────────────────────────────────────────────────────

let _refreshing: Promise<boolean> | null = null;

async function tryRefreshToken(): Promise<boolean> {
    if (_refreshing) return _refreshing;
    _refreshing = (async () => {
        try {
            return await refreshSession();
        } finally {
            _refreshing = null;
        }
    })();
    return _refreshing;
}

// ── request pipeline ──────────────────────────────────────────────────────

async function request<T>(
    method: string,
    path: string,
    body?: unknown,
    options?: { fromQueue?: boolean; planeEvidence?: boolean },
): Promise<T> {
    const headers: Record<string, string> = { 'Content-Type': 'application/json' };
    const requestId = makeRequestId();
    const boundTenant = getBoundTenant();
    headers['X-Request-ID'] = requestId;
    if (boundTenant) headers['X-Tenant-ID'] = boundTenant;

    const token = getToken();
    if (token) headers['Authorization'] = `Bearer ${token}`;

    const opts: RequestInit = { method, headers };
    if (body) opts.body = JSON.stringify(body);
    const url = `${API_BASE}${path}`;
    const isWrite = method !== 'GET';

    if (isWrite && !options?.fromQueue && !options?.planeEvidence && (offline || navigator.onLine === false)) {
        queueWrite(method, path, body, requestId);
        setOffline(true);
        throw new ApiError(0, 'Offline — write queued for review', body, { requestId, queued: true });
    }

    let res: Response;
    try {
        res = await fetch(url, opts);
    } catch {
        // Network failure = offline plane. Writes queue ("pending review",
        // never silently retried); reads serve the last synced cache only.
        setOffline(true);
        if (isWrite && !options?.fromQueue && !options?.planeEvidence) {
            queueWrite(method, path, body, requestId);
            throw new ApiError(0, 'Offline — write queued for review', body, { requestId, queued: true });
        }
        const cached = readCache()[`${method} ${url}`];
        if (!isWrite && cached) {
            markSynced();
            return JSON.parse(cached.text) as T;
        }
        throw new ApiError(0, 'Offline — no synced state for this request', undefined, { requestId });
    }

    // Try token refresh on 401 (existing session behavior)
    if (res.status === 401) {
        const refreshed = await tryRefreshToken();
        if (refreshed) {
            headers['Authorization'] = `Bearer ${getToken()}`;
            res = await fetch(url, { ...opts, headers });
        }
    }

    const responseRequestId = res.headers.get('X-Request-ID') || requestId;

    if (res.status === 401) {
        clearToken();
        localStorage.removeItem('voyant_refresh_token');
        localStorage.removeItem('voyant_user');
        window.location.href = '/admin/login';
        throw new ApiError(401, 'Unauthorized', undefined, { requestId: responseRequestId });
    }

    const text = await res.text();
    if (POLICY_STORE_MARKERS.test(text)) {
        activateDegraded({ method, path, body });
    }

    if (res.status === 403) {
        let errBody: unknown;
        try { errBody = JSON.parse(text); } catch { errBody = text; }
        const detail =
            typeof errBody === 'object' && errBody !== null && 'detail' in errBody
                ? String((errBody as { detail: unknown }).detail)
                : text;
        const kind: Denial['kind'] = /x-tenant-id|tenant claim|token's tenant/i.test(detail)
            ? 'tenant-binding'
            : 'permission';
        reportDenial({
            status: 403,
            kind,
            reason: detail,
            requestId: responseRequestId,
            tenant: getBoundTenant() ?? resolveTokenTenant(),
            method,
            path,
            body,
            at: Date.now(),
        });
        ensureSurface('denial');
        throw new ApiError(403, detail, errBody, { requestId: responseRequestId, kind });
    }

    if (!res.ok) {
        let errBody: unknown;
        try { errBody = JSON.parse(text); } catch { errBody = text; }
        throw new ApiError(res.status, `API error ${res.status}: ${text}`, errBody, { requestId: responseRequestId });
    }

    // A successful exchange on the denied path resolves the hard-denial state.
    const denial = getActiveDenial();
    if (denial && denial.method === method && denial.path === path) clearDenial();

    markSynced();
    if (offline) setOffline(false);
    if (!isWrite) cacheRead(`${method} ${url}`, text);
    if (!text) return undefined as T;
    return JSON.parse(text) as T;
}

/**
 * Explicit human retry of the denied request (error grammar §5 "what to do
 * next"): re-issues it and clears the hard-denial state only on success.
 */
export async function retryDeniedRequest(): Promise<boolean> {
    const denial = getActiveDenial();
    if (!denial) return false;
    try {
        await request(denial.method, denial.path, denial.body);
    } catch {
        return false;
    }
    clearDenial();
    return true;
}

/**
 * AC-13-002 / AC-13-005 — a failed list fetch renders the `unavailable`
 * denial state (what/why/next + no substituted data), never a silent empty
 * list. The card replaces the table until a retry succeeds.
 */
export function reportUnavailable(path: string, err: unknown): void {
    reportDenial({
        status: 0,
        kind: 'unavailable',
        reason: err instanceof Error ? err.message : String(err),
        requestId: '',
        tenant: getBoundTenant() ?? resolveTokenTenant(),
        method: 'GET',
        path,
        at: Date.now(),
    });
    ensureSurface('denial');
}

// ── HTTP verbs ────────────────────────────────────────────────────────────

export const api = {
    get: <T>(path: string) => request<T>('GET', path),
    post: <T>(path: string, body?: unknown) => request<T>('POST', path, body),
    put: <T>(path: string, body?: unknown) => request<T>('PUT', path, body),
    del: <T>(path: string) => request<T>('DELETE', path),
};

// ── Type exports matching admin_panel/schemas.py ────────────────────────────

export interface DashboardStats {
    total_jobs: number;
    jobs_running: number;
    jobs_queued: number;
    jobs_failed: number;
    jobs_completed: number;
    total_sources: number;
    sources_active: number;
    total_artifacts: number;
    total_capsules: number;
    total_tenants: number;
    active_tenants: number;
    audit_events_24h: number;
    policy_violations_24h: number;
}

export interface ServiceHealth {
    name: string;
    status: string;
    details: string;
    circuit_breaker_state: string;
    last_check: string;
}

export interface SystemOverview {
    version: string;
    env: string;
    debug: boolean;
    uptime_seconds: number;
    services: ServiceHealth[];
    stats: DashboardStats;
}

export interface JobListItem {
    job_id: string;
    tenant_id: string;
    job_type: string;
    status: string;
    progress: number;
    source_id: string | null;
    created_at: string;
    started_at: string | null;
    completed_at: string | null;
    error_message: string | null;
}

export interface JobDetail extends JobListItem {
    soma_session_id: string | null;
    parameters: Record<string, unknown>;
    result_summary: Record<string, unknown> | null;
    artifacts: Array<{
        artifact_id: string;
        artifact_type: string;
        format: string;
        storage_path: string;
        size_bytes: number | null;
    }>;
}

export interface SourceListItem {
    source_id: string;
    tenant_id: string;
    name: string;
    source_type: string;
    status: string;
    created_at: string;
    datahub_urn: string | null;
}

export interface CapsuleListItem {
    id: string;
    name: string;
    version: string;
    status: string;
    capsule_type: string;
    tenant_id: string;
    install_count: number;
    execution_count: number;
    created_at: string;
}

export interface AuditLogItem {
    id: string;
    actor: string;
    action: string;
    resource_type: string;
    resource_id: string;
    outcome: string;
    details: Record<string, unknown>;
    ip_address: string | null;
    created_at: string;
}

export interface TenantInfo {
    tenant_id: string;
    realm: string;
    job_count: number;
    source_count: number;
    artifact_count: number;
    last_activity: string | null;
}

export interface TableInfo {
    name: string;
    table_schema: string | null;
    type: string;
}
