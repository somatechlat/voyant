/**
 * PLAN-M4-01 — scraper-v2 data access + honest cell helpers.
 *
 * Every §4 control of the 06-family (06/06b/06c/06d) either calls a live
 * `/scraper/v2/*` (or `/scraper/*`, `/scrape/*`, `/approvals`) endpoint through
 * the ONE request layer (`lib/api` — X-Tenant-ID bound) or renders an honest
 * label. This module is the only place those calls are made; the renderers
 * consume `SurfaceState<T>` rows and the cell helpers below.
 *
 * Fail-closed law (SR-08 · 06 §4/§8): each feed resolves to
 * `loading | ready | unavailable` + reason + retry ON ITS OWN SURFACE — one
 * failing tile never blanks the strip and never stacks the app-wide denial
 * takeover over its own retry. A failed fetch is never a silent empty list,
 * never a substituted value (F-06A-04 / VOY-UIUX-F-06A-04).
 *
 * Scheduler honesty (Kestra flip 2026-12-26): `next_fire_utc` renders the REAL
 * computed slot or `—` (never a guessed time), and every schedule surface
 * carries `implementado · motor Kestra (ScheduleFiring exactamente-una vez)` +
 * `engine: Kestra v2.1.2`.
 */

import { api } from '../lib/api';
import type {
    ExportRow,
    FiringRow,
    ScheduleRow,
    ScrapeRunRow,
    SurfaceState,
    WorkflowRow,
} from './view-scraper-types';
import { t } from './view-scraper-strings';

// ── Fail-closed surface machine ───────────────────────────────────────────

export function loadingSurface<T>(): SurfaceState<T> {
    return { status: 'loading', rows: [], reason: '' };
}

export function readySurface<T>(rows: T[]): SurfaceState<T> {
    return { status: 'ready', rows, reason: '' };
}

export function unavailableSurface<T>(reason: string): SurfaceState<T> {
    return { status: 'unavailable', rows: [], reason };
}

/**
 * Fetch one feed fail-closed. `label` is the request identity shown to the
 * user (`GET /scraper/v2/schedules`, …). The §9 state matrix is the surface:
 * `unavailable` + verbatim reason + retry — one fail-closed surface per feed,
 * never stacked under the app-wide denial takeover (which would make the
 * per-surface retry unreachable).
 */
export async function fetchSurface<T>(path: string, _label: string): Promise<SurfaceState<T>> {
    try {
        const res = await api.get<T[]>(path);
        return readySurface(Array.isArray(res) ? res : []);
    } catch (err) {
        return unavailableSurface<T>(err instanceof Error ? err.message : String(err));
    }
}

/** Fetch one object fail-closed (single-record reads, drafts). */
export async function fetchOne<T>(path: string, _label: string): Promise<SurfaceState<T>> {
    try {
        const res = await api.get<T>(path);
        return { status: 'ready', rows: res ? [res] : [], reason: '' };
    } catch (err) {
        return unavailableSurface<T>(err instanceof Error ? err.message : String(err));
    }
}

// ── Feed loaders (the §4 read surfaces) ───────────────────────────────────

export function loadRuns(): Promise<SurfaceState<ScrapeRunRow>> {
    return fetchSurface<ScrapeRunRow>('/scraper/v2/runs', 'GET /scraper/v2/runs');
}

export function loadSchedules(): Promise<SurfaceState<ScheduleRow>> {
    return fetchSurface<ScheduleRow>('/scraper/v2/schedules', 'GET /scraper/v2/schedules');
}

/** The firing ledger of one schedule — newest claimed slot first. */
export function loadFirings(scheduleId: string): Promise<SurfaceState<FiringRow>> {
    return fetchSurface<FiringRow>(
        `/scraper/v2/schedules/${encodeURIComponent(scheduleId)}/firings`,
        `GET /scraper/v2/schedules/${scheduleId}/firings`,
    );
}

export function loadWorkflows(): Promise<SurfaceState<WorkflowRow>> {
    return fetchSurface<WorkflowRow>('/scraper/v2/workflows', 'GET /scraper/v2/workflows');
}

export function loadExports(): Promise<SurfaceState<ExportRow>> {
    return fetchSurface<ExportRow>('/scraper/v2/exports', 'GET /scraper/v2/exports');
}

export function loadWorkflow(workflowId: string): Promise<SurfaceState<WorkflowRow>> {
    return fetchOne<WorkflowRow>(
        `/scraper/v2/workflows/${encodeURIComponent(workflowId)}`,
        `GET /scraper/v2/workflows/${workflowId}`,
    );
}

// ── Write calls (each one maps to exactly one §4 control) ─────────────────

export interface SaveWorkflowPayload {
    name: string;
    description?: string;
    steps: Array<Record<string, unknown>>;
}

export type WriteResult<T> =
    | { ok: true; row: T }
    | { ok: false; reason: string };

function failure(err: unknown): { ok: false; reason: string } {
    return { ok: false, reason: err instanceof Error ? err.message : String(err) };
}

/** O-37 — THE workflow Save of the suite (`POST /scraper/v2/workflows`). */
export async function createWorkflow(payload: SaveWorkflowPayload): Promise<WriteResult<WorkflowRow>> {
    try {
        const row = await api.post<WorkflowRow>('/scraper/v2/workflows', {
            name: payload.name,
            description: payload.description ?? '',
            steps: payload.steps,
            input_schema: {},
            output_schema: {},
        });
        return { ok: true, row };
    } catch (err) {
        return failure(err);
    }
}

/** Re-save of an opened draft (`PUT /scraper/v2/workflows/{id}`). */
export async function updateWorkflow(workflowId: string, payload: SaveWorkflowPayload): Promise<WriteResult<WorkflowRow>> {
    try {
        const row = await api.put<WorkflowRow>(`/scraper/v2/workflows/${encodeURIComponent(workflowId)}`, {
            name: payload.name,
            description: payload.description ?? '',
            steps: payload.steps,
        });
        return { ok: true, row };
    } catch (err) {
        return failure(err);
    }
}

export async function deleteWorkflow(workflowId: string): Promise<WriteResult<{ deleted: boolean; id: string }>> {
    try {
        const row = await api.del<{ deleted: boolean; id: string }>(
            `/scraper/v2/workflows/${encodeURIComponent(workflowId)}`,
        );
        return { ok: true, row };
    } catch (err) {
        return failure(err);
    }
}

/** 06b review-queue publish → the ONE approvals queue (O-11 / 14). */
export async function requestTemplatePublish(templateId: string, templateName: string): Promise<WriteResult<Record<string, unknown>>> {
    try {
        const row = await api.post<Record<string, unknown>>('/approvals', {
            request_type: 'action_execution',
            resource_type: 'scraper.template.publish',
            resource_id: templateId,
            reason: `publish template ${templateName}`,
            metadata: { source: '06b', review: 'catalog publish (O-38)' },
        });
        return { ok: true, row };
    } catch (err) {
        return failure(err);
    }
}

/**
 * 06 `Export` — the J4 human-approval gate: an agent-drafted export
 * appears as `pending-approval` until a human decision lands in `/approvals`
 * (AC-06-008). The button never executes an export directly.
 */
export async function requestExportApproval(
    exportName: string,
    exportId: string,
): Promise<WriteResult<Record<string, unknown>>> {
    try {
        const row = await api.post<Record<string, unknown>>('/approvals', {
            request_type: 'action_execution',
            resource_type: 'scraper.export',
            resource_id: exportId || exportName,
            reason: `export ${exportName}`,
            metadata: { gate: 'J4 — Export exige aprobación humana' },
        });
        return { ok: true, row };
    } catch (err) {
        return failure(err);
    }
}

/**
 * 06d `Run draft` — the J4 human-approval gate: one `action_execution` item
 * in the ONE approvals queue (14) before anything touches production. The
 * button never executes a run directly.
 */
export async function requestRunDraftApproval(
    workflowName: string,
    workflowId: string,
    source: '06d' | '06c' = '06d',
): Promise<WriteResult<Record<string, unknown>>> {
    try {
        const row = await api.post<Record<string, unknown>>('/approvals', {
            request_type: 'action_execution',
            resource_type: 'scraper.workflow.run_draft',
            resource_id: workflowId || workflowName,
            reason: `run draft workflow ${workflowName}`,
            metadata: { source, gate: 'J4 — Run draft exige aprobación humana' },
        });
        return { ok: true, row };
    } catch (err) {
        return failure(err);
    }
}

// ── Schedules CRUD (live `/scraper/v2/schedules`) ─────────────────────────

export interface ScheduleFormValue {
    task_id: string;
    cron_expr: string;
    timezone: string;
}

/** Schedules are created `disabled: true` server-side (VOY-19-013). */
export async function createSchedule(value: ScheduleFormValue): Promise<WriteResult<ScheduleRow>> {
    try {
        const row = await api.post<ScheduleRow>('/scraper/v2/schedules', {
            task_id: value.task_id,
            cron_expr: value.cron_expr,
            timezone: value.timezone,
        });
        return { ok: true, row };
    } catch (err) {
        return failure(err);
    }
}

export async function updateSchedule(
    scheduleId: string,
    changes: { cron_expr?: string; timezone?: string; enabled?: boolean },
): Promise<WriteResult<ScheduleRow>> {
    try {
        const row = await api.put<ScheduleRow>(
            `/scraper/v2/schedules/${encodeURIComponent(scheduleId)}`,
            changes,
        );
        return { ok: true, row };
    } catch (err) {
        return failure(err);
    }
}

/**
 * Trigger-enable (J4 / VOY-19-013): `enabled: true` opens the ONE approval
 * item (14) server-side; only a granted human decision applies the enable.
 * The UI NEVER flips a schedule on locally — a refused enable is rendered as
 * `rechazado · nunca habilitado` / stays disabled, fail-closed.
 */
export function requestScheduleEnable(scheduleId: string): Promise<WriteResult<ScheduleRow>> {
    return updateSchedule(scheduleId, { enabled: true });
}

export function disableSchedule(scheduleId: string): Promise<WriteResult<ScheduleRow>> {
    return updateSchedule(scheduleId, { enabled: false });
}

export async function deleteSchedule(scheduleId: string): Promise<WriteResult<Record<string, unknown>>> {
    try {
        const row = await api.del<Record<string, unknown>>(
            `/scraper/v2/schedules/${encodeURIComponent(scheduleId)}`,
        );
        return { ok: true, row };
    } catch (err) {
        return failure(err);
    }
}

// ── Honest cell helpers (server truth or `—`, never fabricated) ────────────

/** `next run` = the REAL `next_fire_utc` or `—` (never a guessed time). */
export function nextFireCell(row: ScheduleRow): string {
    const value = row.next_fire_utc;
    return typeof value === 'string' && value ? value : t('scraper.scheduler.noNextRun');
}

/**
 * `enable_approval` honesty — the enum travels from the server; a payload
 * without the field degrades to `no configurado`, never to a claimed state.
 */
export function enableApprovalCell(row: ScheduleRow): string {
    switch (row.enable_approval) {
        case 'pending':
            return t('scraper.schedules.approval.pending');
        case 'approved':
            return t('scraper.schedules.approval.approved');
        case 'rejected':
            return t('scraper.schedules.approval.rejected');
        case 'none':
            return t('scraper.schedules.approval.none');
        default:
            return t('scraper.gap.notConfigured');
    }
}

/** ScrapeRun state matrix label (06 §6 / 06e) — server status verbatim. */
export function runStateLabel(status: string): string {
    switch (status) {
        case 'queued':
            return t('scraper.runs.state.queued');
        case 'running':
            return t('scraper.runs.state.running');
        case 'succeeded':
            return t('scraper.runs.state.succeeded');
        case 'failed':
            return t('scraper.runs.state.failed');
        case 'cancelled':
            return t('scraper.runs.state.cancelled');
        case 'timeout':
            return t('scraper.runs.state.timeout');
        default:
            return status;
    }
}

/** Token-bound state color (tokens law — no raw hex anywhere). */
export function runStateColor(status: string): string {
    switch (status) {
        case 'succeeded':
            return 'var(--vy-success)';
        case 'failed':
        case 'timeout':
            return 'var(--vy-danger)';
        case 'running':
            return 'var(--vy-info)';
        case 'queued':
            return 'var(--vy-warning)';
        default:
            return 'var(--vy-text-muted)';
    }
}

// ── Deep-links (06 family seams — never a second state machine) ───────────

/** O-37 — `Editar workflow → 06d`: the builder tab, optionally one workflow. */
export function editWorkflowHref(workflowId?: string): string {
    return workflowId
        ? `/admin/scraper?tab=builder&edit=${encodeURIComponent(workflowId)}`
        : '/admin/scraper?tab=builder';
}

/** 06c intake — prefilled task statement (Hub quick-start chips). */
export function webAgentHref(intent: string): string {
    return `/admin/scraper?tab=agent&intent=${encodeURIComponent(intent)}`;
}

/** 06b gallery — category-filtered deep-link. */
export function templatesHref(category?: string): string {
    return category
        ? `/admin/scraper?tab=templates&category=${encodeURIComponent(category)}`
        : '/admin/scraper?tab=templates';
}

export function tabHref(tab: string): string {
    return `/admin/scraper?tab=${encodeURIComponent(tab)}`;
}

/** Screen 15 — receipts/lineage deep-link from run evidence. */
export function receiptHref(run: ScrapeRunRow): string {
    return `/admin/audit?trace=${encodeURIComponent(run.trace_id || run.id)}`;
}

/** Screen 14 — the ONE approvals queue. */
export const APPROVALS_QUEUE_HREF = '/admin/approvals';
