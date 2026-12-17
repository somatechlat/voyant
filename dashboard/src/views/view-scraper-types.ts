// Structural split (650-line rule): declarations moved verbatim from view-scraper.ts.

// ── Interfaces ──────────────────────────────────────────────────────────────

interface Template {
    id: string;
    name: string;
    category: string;
    description: string;
    site_pattern: string;
    engine: string;
    language?: string;
    use_count: number;
    success_rate: number;
    selectors?: Record<string, unknown>;
    workflow?: WorkflowStep[];
    parameters?: TemplateParam[];
    output_fields?: string[];
}

interface TemplateParam {
    name: string;
    type: string;
    required?: boolean;
    description?: string;
    default?: string;
}

interface Category { category: string; count: number; }

interface AuditStep {
    step: number;
    action: string;
    status: string;
    duration_ms: number;
    details: Record<string, unknown>;
    error: string;
}

interface ScraperJob {
    job_id: string;
    status: string;
    urls: string[];
    pages_fetched: number;
    bytes_processed: number;
    artifact_count: number;
    error_message: string;
    created_at: string;
    started_at: string;
    finished_at: string;
}

interface WorkflowStep {
    id?: string;
    action: string;
    url?: string;
    selector?: string;
    text?: string;
    times?: number;
    wait_ms?: number;
    amount?: number;
    direction?: string;
    selectors?: Record<string, string>;
    label?: string;
}

interface DetectedElement {
    tag: string;
    selector: string;
    text: string;
    is_clickable: boolean;
    is_input: boolean;
}

/** Console tabs (06 §2 merged strip + the deep-linked 06c lane). */
type ScraperTab = 'hub' | 'templates' | 'builder' | 'jobs' | 'runs' | 'schedules' | 'results' | 'agent';

// ── PLAN-M4-01 surfaces (06/06b/06c/06d §4 — /scraper/v2 read contract) ────

/**
 * Fail-closed surface state (SR-08 · §9 state matrix): every feed renders
 * `loading | ready | unavailable` with a reason and a retry — never a silent
 * empty list and never client-side derivation of server truth.
 */
type SurfaceStatus = 'loading' | 'ready' | 'unavailable';

interface SurfaceState<T> {
    status: SurfaceStatus;
    rows: T[];
    reason: string;
}

/** `GET /scraper/v2/runs` row — `RunResponseSchema` (`apps/scraper/api_runs.py`). */
interface ScrapeRunRow {
    id: string;
    task_id: string;
    status: string;
    rows_extracted: number;
    duration_ms: number | null;
    trace_id: string;
    started_at: string | null;
    completed_at: string | null;
    created_at: string;
    updated_at: string;
}

/** `enable_approval` — the ONE enable-approval linkage, fail-closed. */
type EnableApproval = 'none' | 'pending' | 'approved' | 'rejected';

/**
 * `GET /scraper/v2/schedules` row — `ScheduleResponseSchema`
 * (`apps/scraper/api_schedules.py`). `next_fire_utc` is the real computed
 * slot (ISO-8601 UTC) or null; `enable_approval` is the ONE approval
 * linkage. Both travel as optional here so an older payload degrades to the
 * honest `no configurado` / `—` cells instead of a fabricated value.
 */
interface ScheduleRow {
    id: string;
    task_id: string;
    cron_expr: string;
    timezone: string;
    enabled: boolean;
    next_fire_utc?: string | null;
    enable_approval?: EnableApproval;
    created_at: string;
    updated_at: string;
}

/** `GET /scraper/v2/schedules/{id}/firings` row — `FiringResponseSchema`. */
interface FiringRow {
    slot_utc: string;
    status: string;
    fired_at: string | null;
    run_id: string | null;
    job_id: string;
}

/** `GET /scraper/v2/workflows` row — `WorkflowResponseSchema`. */
interface WorkflowRow {
    id: string;
    name: string;
    description: string;
    steps: Array<Record<string, unknown>>;
    input_schema: Record<string, unknown>;
    output_schema: Record<string, unknown>;
    tenant_id: string;
    created_at: string;
    updated_at: string;
}

/** `GET /scraper/v2/exports` row — CRUD-only config record (O-31). */
interface ExportRow {
    id: string;
    name: string;
    format: string;
    destination: string;
    created_at: string;
}


export type {
    Template,
    TemplateParam,
    Category,
    AuditStep,
    ScraperJob,
    WorkflowStep,
    DetectedElement,
    ScraperTab,
    SurfaceStatus,
    SurfaceState,
    ScrapeRunRow,
    EnableApproval,
    ScheduleRow,
    FiringRow,
    WorkflowRow,
    ExportRow,
};
