// PLAN-M4-01 — Web Data Console (06 family) e2e fixtures + API mock router.
//
// Every payload here is field-for-field from the real backend shapes:
//   Template/Category/ScraperJob/AuditStep — `apps/scraper/template_api.py`
//   ScrapeRunRow  — `RunResponseSchema` (`apps/scraper/api_runs.py`)
//   ScheduleRow   — `ScheduleResponseSchema` (`apps/scraper/api_schedules.py`)
//   FiringRow     — `FiringResponseSchema` (`apps/scraper/api_schedules.py`)
//   WorkflowRow   — `WorkflowResponseSchema` (`apps/scraper/api_workflows.py`)
//   ExportRow     — `ExportResponseSchema` (`apps/scraper/api_schedules.py`)
//   approvals     — `_serialize_request` (`apps/approvals/api.py`)
//   intent plan   — `IntentPlan.to_dict()` (`apps/intent/engine_plan.py`)
//   gateway call  — `InvokeResult.as_dict()` (MCP tools/call contract)
//   generate/match results — `apps/mcp/tools_scraper_ops_ai.py`
//
// All `/v1` traffic is mocked — these are UI-wiring assertions (which control
// hits which endpoint, and what honesty text renders), never live-backend
// ones. Zero model-brand strings (D-02).

import type { Page, Route } from '@playwright/test';

export const ISO = '2026-12-16T03:00:00Z';

/** One captured request for endpoint-wiring assertions. */
export interface Captured {
    method: string;
    path: string;
    query: string;
    body: Record<string, unknown> | null;
}

export interface MockOpts {
    failRuns?: boolean;
    failSchedules?: boolean;
    failTemplates?: boolean;
    failPreview?: boolean;
    failJobs?: boolean;
    failResults?: boolean;
    emptyTemplates?: boolean;
    intentDown?: boolean;
    denyGateway?: boolean;
}

// ── Fixtures (real backend shapes) ─────────────────────────────────────────

export const FIXTURE_TEMPLATES = [
    {
        id: 'tpl-1',
        name: 'Precios E-commerce',
        category: 'E-commerce',
        description: 'Extrae precios de fichas de producto',
        site_pattern: 'shop.example',
        engine: 'playwright',
        language: 'es',
        use_count: 12,
        success_rate: 0.94,
        selectors: { price: '.price' },
        workflow: [
            { action: 'navigate', url: 'https://shop.example/prices' },
            { action: 'extract', selector: '.price' },
        ],
        parameters: [{ name: 'query', type: 'string', required: false, description: 'consulta' }],
        output_fields: ['price'],
    },
    {
        id: 'tpl-2',
        name: 'SERP Monitor',
        category: 'SERP',
        description: 'Monitorea posiciones de resultados de búsqueda',
        site_pattern: 'search.example',
        engine: 'playwright',
        use_count: 3,
        success_rate: 0.8,
        selectors: { result: '.g' },
        workflow: [{ action: 'navigate', url: 'https://search.example/?q={{query}}' }],
        parameters: [],
        output_fields: ['position', 'url'],
    },
];

export const FIXTURE_CATEGORIES = [
    { category: 'E-commerce', count: 1 },
    { category: 'SERP', count: 1 },
];

export const FIXTURE_JOBS = [
    {
        job_id: 'job-1',
        status: 'succeeded',
        urls: ['https://shop.example/prices'],
        pages_fetched: 3,
        bytes_processed: 2048,
        artifact_count: 1,
        error_message: '',
        created_at: ISO,
        started_at: ISO,
        finished_at: ISO,
    },
    {
        job_id: 'job-2',
        status: 'running',
        urls: ['https://search.example/?q=laptops'],
        pages_fetched: 1,
        bytes_processed: 512,
        artifact_count: 0,
        error_message: '',
        created_at: ISO,
        started_at: ISO,
        finished_at: '',
    },
];

/** `RunResponseSchema` — real ScrapeRun state matrix rows. */
export const FIXTURE_RUNS = [
    {
        id: 'run-1',
        task_id: 'job-1',
        status: 'succeeded',
        rows_extracted: 42,
        duration_ms: 1200,
        trace_id: 'trace-abc-001',
        started_at: ISO,
        completed_at: ISO,
        created_at: ISO,
        updated_at: ISO,
    },
    {
        id: 'run-2',
        task_id: 'job-2',
        status: 'failed',
        rows_extracted: 0,
        duration_ms: null,
        trace_id: 'trace-def-002',
        started_at: ISO,
        completed_at: null,
        created_at: ISO,
        updated_at: ISO,
    },
];

/**
 * `ScheduleResponseSchema` — covers every `enable_approval` honesty cell and
 * the real-or-`—` `next_fire_utc` law: sch-1 carries a real next slot; the
 * others carry null; sch-5 omits the field entirely (`no configurado`).
 */
export const FIXTURE_SCHEDULES = [
    {
        id: 'sch-1',
        task_id: 'job-1',
        cron_expr: '0 3 * * *',
        timezone: 'UTC',
        enabled: true,
        next_fire_utc: '2026-12-17T03:00:00Z',
        enable_approval: 'approved',
        created_at: ISO,
        updated_at: ISO,
    },
    {
        id: 'sch-2',
        task_id: 'job-2',
        cron_expr: '*/15 * * * *',
        timezone: 'America/Guayaquil',
        enabled: false,
        next_fire_utc: null,
        enable_approval: 'rejected',
        created_at: ISO,
        updated_at: ISO,
    },
    {
        id: 'sch-3',
        task_id: 'job-1',
        cron_expr: '0 0 * * 0',
        timezone: 'UTC',
        enabled: false,
        next_fire_utc: null,
        enable_approval: 'pending',
        created_at: ISO,
        updated_at: ISO,
    },
    {
        id: 'sch-4',
        task_id: 'job-2',
        cron_expr: '0 6 * * *',
        timezone: 'UTC',
        enabled: false,
        next_fire_utc: null,
        enable_approval: 'none',
        created_at: ISO,
        updated_at: ISO,
    },
    {
        id: 'sch-5',
        task_id: 'job-1',
        cron_expr: '30 1 * * *',
        timezone: 'UTC',
        enabled: false,
        next_fire_utc: null,
        created_at: ISO,
        updated_at: ISO,
    },
];

/** `FiringResponseSchema` — the exactly-once ledger, newest slot first. */
export const FIXTURE_FIRINGS = [
    {
        slot_utc: '2026-12-16T03:00:00Z',
        status: 'fired',
        fired_at: '2026-12-16T03:00:01Z',
        run_id: 'run-1',
        job_id: 'job-1',
    },
    {
        slot_utc: '2026-12-15T03:00:00Z',
        status: 'missed',
        fired_at: null,
        run_id: null,
        job_id: 'job-1',
    },
];

/** `WorkflowResponseSchema` — the persisted draft hydrated into 06d. */
export const FIXTURE_WORKFLOWS = [
    {
        id: 'wf-1',
        name: 'Flujo monitoreo precios',
        description: 'borrador persistido',
        steps: [
            { order: 0, action: 'navigate', url: 'https://shop.example/prices', execution_scope: 'executes' },
            { order: 1, action: 'click', selector: '.more', execution_scope: 'stored-only' },
            { order: 2, action: 'extract', selector: '.price', execution_scope: 'executes' },
        ],
        input_schema: {},
        output_schema: {},
        tenant_id: 'default',
        created_at: ISO,
        updated_at: ISO,
    },
];

export const FIXTURE_EXPORTS = [
    {
        id: 'exp-1',
        name: 'Evidencia auditoría',
        format: 'json',
        destination: 's3://voyant-evidence',
        created_at: ISO,
    },
];

/** `IntentPlan.to_dict()` (`apps/intent/engine_plan.py`). */
export const FIXTURE_INTENT_PLAN = {
    intent_type: 'scrape_prices',
    confidence: 0.82,
    steps: [
        { description: 'Abrir la página de precios', action: 'navigate', url: 'https://shop.example/prices' },
        { description: 'Extraer el precio de cada ficha', action: 'extract', selector: '.price' },
    ],
    assumptions: ['la página es pública'],
    cached: false,
    status: 'ok',
    error: '',
};

/** `voyant.scraper.ai.generate` result (`tools_scraper_ops_ai.py`). */
export const FIXTURE_GENERATE_RESULT = {
    description: 'precios shop.example',
    extracted_keywords: ['precios', 'shop.example'],
    generated_config: {
        urls: ['https://shop.example/prices'],
        selectors: { price: '.price' },
        workflow: [
            { action: 'navigate', url: 'https://shop.example/prices' },
            { action: 'scroll', times: 3 },
            { action: 'extract', selector: '.price' },
        ],
        parameters: [],
        engine: 'playwright',
        suggested_values: {},
    },
    matched_template: {
        template_id: 'tpl-1',
        name: 'Precios E-commerce',
        category: 'E-commerce',
        site_pattern: 'shop.example',
        match_score: 12,
    },
    alternative_templates: [],
};

/** `voyant.scraper.ai.match` result (`tools_scraper_ops_ai.py`). */
export const FIXTURE_MATCH_RESULT = {
    url: 'https://shop.example/prices',
    domain: 'shop.example',
    matched: true,
    best_match: {
        template_id: 'tpl-1',
        name: 'Precios E-commerce',
        category: 'E-commerce',
        site_pattern: 'shop.example',
        description: 'Extrae precios de fichas de producto',
        engine: 'playwright',
        confidence: 0.91,
        use_count: 12,
        success_rate: 0.94,
        parameters: [],
    },
    alternatives: [],
};

/** `GET /scraper/templates/validate` (`template_api.py`). */
export const FIXTURE_VALIDATE = {
    total_definitions: 52,
    total_in_db: 2,
    categories: { 'E-commerce': 1, SERP: 1 },
    errors: [],
    valid: true,
};

/** `GET /scraper/templates/{id}/preview` (`template_api.py`). */
export const FIXTURE_PREVIEW = {
    template_id: 'tpl-1',
    template_name: 'Precios E-commerce',
    resolved_workflow: [{ action: 'navigate', url: 'https://shop.example/prices' }],
    selectors: { price: '.price' },
    parameters: [],
    output_fields: ['price'],
};

/** `GET /scraper/jobs/{id}/audit` + `/audit/live` (`template_api.py`). */
export const FIXTURE_AUDIT = {
    steps: [
        { step: 1, action: 'navigate', status: 'succeeded', duration_ms: 120, details: {}, error: '' },
        { step: 2, action: 'extract', status: 'succeeded', duration_ms: 80, details: {}, error: '' },
    ],
};
export const FIXTURE_AUDIT_LIVE = {
    feed: ['[00:00:01] navigate https://shop.example/prices', '[00:00:02] extract .price'],
};

// ── Mock router ────────────────────────────────────────────────────────────

function json(route: Route, body: unknown, status = 200) {
    return route.fulfill({ status, contentType: 'application/json', body: JSON.stringify(body) });
}

/** `_serialize_request` (`apps/approvals/api.py`) — the approvals POST reply. */
function approvalReceipt(body: Record<string, unknown>): Record<string, unknown> {
    return {
        id: 'apr-e2e-1',
        request_type: body.request_type ?? '',
        resource_type: body.resource_type ?? '',
        resource_id: body.resource_id ?? '',
        requester_id: 'user-e2e-1',
        approver_id: null,
        status: 'pending',
        reason: body.reason ?? '',
        approved_at: null,
        expires_at: null,
        metadata: body.metadata ?? {},
        can_decide: true,
        decide_block_reason: null,
        created_at: ISO,
        updated_at: ISO,
    };
}

/** `InvokeResult.as_dict()` (MCP tools/call contract). */
function invokeResult(name: string, result: unknown, denied = false): Record<string, unknown> {
    return {
        tool: name,
        status: denied ? 'denied' : 'allowed',
        outcome: denied ? 'blocked' : 'success',
        result: denied ? null : result,
        required_permission: `execute:tool:${name}`,
        reasons: [denied ? 'grant not held by this caller' : 'tool executed'],
        policy_refs: denied ? ['abac'] : [],
        receipt_id: 'rcp-e2e-0',
        audit_id: 'aud-e2e-0',
    };
}

/**
 * Install the `/v1` mock router. Every request is captured so specs can
 * assert which live endpoint a control hit — and that a forbidden endpoint
 * was NEVER hit (J4 gate: no `POST /scrape/start` from approval affordances).
 */
export async function mockScraperApi(page: Page, opts: MockOpts = {}): Promise<Captured[]> {
    const seen: Captured[] = [];
    await page.route('**/v1/**', (route) => {
        const req = route.request();
        const url = new URL(req.url());
        const path = url.pathname.replace(/^\/v1/, '');
        let body: Record<string, unknown> | null = null;
        if (req.method() !== 'GET') {
            try { body = req.postDataJSON() as Record<string, unknown>; } catch { body = null; }
        }
        seen.push({ method: req.method(), path, query: url.search, body });

        // Fail-closed failure injection (reason + retry assertions).
        if (opts.failRuns && path === '/scraper/v2/runs') {
            return json(route, { detail: 'runs feed down' }, 500);
        }
        if (opts.failSchedules && path === '/scraper/v2/schedules' && req.method() === 'GET') {
            return json(route, { detail: 'schedules feed down' }, 500);
        }
        if (opts.failTemplates && path === '/scraper/templates') {
            return json(route, { detail: 'templates feed down' }, 500);
        }
        if (opts.intentDown && path === '/intent/intent/query') {
            return json(route, { detail: 'intent engine unavailable' }, 500);
        }

        // ── Templates / jobs (template_api.py) ────────────────────────────
        if (path === '/scraper/templates') {
            return json(route, opts.emptyTemplates ? [] : FIXTURE_TEMPLATES);
        }
        if (path === '/scraper/templates/categories') {
            return json(route, opts.emptyTemplates ? [] : FIXTURE_CATEGORIES);
        }
        if (path === '/scraper/templates/search') {
            return json(route, FIXTURE_TEMPLATES);
        }
        if (path === '/scraper/templates/validate') {
            return json(route, FIXTURE_VALIDATE);
        }
        if (/^\/scraper\/templates\/[^/]+\/preview$/.test(path)) {
            if (opts.failPreview) {
                return json(route, { detail: 'preview unavailable' }, 500);
            }
            return json(route, FIXTURE_PREVIEW);
        }
        if (/^\/scraper\/templates\/[^/]+\/run$/.test(path) && req.method() === 'POST') {
            return json(route, { ...FIXTURE_JOBS[0], job_id: 'job-1', status: 'running' });
        }
        if (path === '/scraper/jobs') {
            if (opts.failJobs && req.method() === 'GET') {
                return json(route, { detail: 'jobs feed down' }, 500);
            }
            const running = url.searchParams.get('status') === 'running';
            return json(route, running ? [FIXTURE_JOBS[1]] : FIXTURE_JOBS);
        }
        if (/^\/scraper\/jobs\/[^/]+\/audit\/live$/.test(path)) {
            return json(route, FIXTURE_AUDIT_LIVE);
        }
        if (/^\/scraper\/jobs\/[^/]+\/audit$/.test(path)) {
            return json(route, FIXTURE_AUDIT);
        }
        if (/^\/scraper\/jobs\/[^/]+\/results$/.test(path)) {
            if (opts.failResults) {
                return json(route, { detail: 'results feed down' }, 500);
            }
            return json(route, { status: 'succeeded', pages_fetched: 3, bytes_processed: 2048, results: { price: '9.99' } });
        }

        // ── Scrape surface (api_core scrape_router) ────────────────────────
        if (/^\/scrape\/status\/[^/]+$/.test(path)) {
            return json(route, { status: 'succeeded', pages_fetched: 3, bytes_processed: 2048 });
        }
        if (path === '/scrape/start' && req.method() === 'POST') {
            return json(route, { job_id: 'job-1', status: 'queued' });
        }
        if (path === '/scrape/cancel' && req.method() === 'POST') {
            return json(route, { job_id: 'job-1', status: 'cancelled' });
        }

        // ── /scraper/v2 (api_runs · api_schedules · api_workflows) ─────────
        if (path === '/scraper/v2/runs') {
            return json(route, FIXTURE_RUNS);
        }
        if (path === '/scraper/v2/schedules') {
            return json(route, req.method() === 'POST'
                ? { ...FIXTURE_SCHEDULES[3], id: 'sch-new', enabled: false, next_fire_utc: null, enable_approval: 'none' }
                : FIXTURE_SCHEDULES);
        }
        if (/^\/scraper\/v2\/schedules\/[^/]+\/firings$/.test(path)) {
            return json(route, FIXTURE_FIRINGS);
        }
        if (/^\/scraper\/v2\/schedules\/[^/]+$/.test(path)) {
            return json(route, { ...FIXTURE_SCHEDULES[3], id: path.split('/').pop(), enabled: false, next_fire_utc: null, enable_approval: 'pending' });
        }
        if (path === '/scraper/v2/workflows') {
            return json(route, req.method() === 'POST'
                ? { ...FIXTURE_WORKFLOWS[0], id: 'wf-new', name: (body?.name as string) ?? 'workflow', steps: (body?.steps as unknown[]) ?? [] }
                : FIXTURE_WORKFLOWS);
        }
        if (/^\/scraper\/v2\/workflows\/[^/]+$/.test(path)) {
            return json(route, { ...FIXTURE_WORKFLOWS[0], id: path.split('/').pop() });
        }
        if (path === '/scraper/v2/exports') {
            return json(route, FIXTURE_EXPORTS);
        }

        // ── Approvals (apps/approvals/api.py) ──────────────────────────────
        if (path === '/approvals' && req.method() === 'POST') {
            return json(route, approvalReceipt(body ?? {}));
        }

        // ── Intent engine (apps/intent/api.py) ─────────────────────────────
        if (path === '/intent/intent/query') {
            return json(route, { plan: FIXTURE_INTENT_PLAN });
        }

        // ── MCP gateway (tools/call contract) ─────────────────────────────
        if (path === '/mcp-gateway/tools/call') {
            const name = String((body?.name as string) ?? '');
            if (name === 'voyant.scraper.ai.generate') {
                return json(route, invokeResult(name, FIXTURE_GENERATE_RESULT, opts.denyGateway));
            }
            if (name === 'voyant.scraper.ai.match') {
                return json(route, invokeResult(name, FIXTURE_MATCH_RESULT, opts.denyGateway));
            }
            return json(route, invokeResult(name, {}, opts.denyGateway));
        }

        // ── Default: empty reads, empty writes (route exists, no fixture) ─
        return json(route, req.method() === 'GET' ? [] : {});
    });
    return seen;
}

/** Seed an authenticated session (the established e2e pattern). */
export async function seedSession(page: Page) {
    await page.addInitScript(() => {
        window.localStorage.setItem('voyant_token', 'e2e-scraper-token');
        window.localStorage.setItem('voyant_user', JSON.stringify({
            user_id: 'user-e2e-1',
            email: 'scraper@example.com',
            username: 'scraper-e2e-1',
            tenant_id: 'default',
            realm: 'default',
            roles: ['voyant-admin'],
            permissions: ['*'],
        }));
    });
}

/**
 * The global shell chrome floats two overlay surfaces above the page: the
 * agent FAB (`shell-agent-fab`) and the tool sheet (`shell-tool-sheet`, open
 * by default). Over a right-docked detail panel they can swallow clicks — a
 * chrome/06 parity issue outside this lane. Hide both for tests that click
 * inside the detail panel so the click lands on the real control.
 */
export async function quietShellChrome(page: Page) {
    await page.addStyleTag({
        content: 'shell-agent-fab, shell-tool-sheet { display: none !important; }',
    });
}

/** Paths (post `/v1` strip) hit at least once. */
export function hitPaths(seen: Captured[], method: string, matcher: RegExp | string): boolean {
    return seen.some(c => c.method === method
        && (typeof matcher === 'string' ? c.path === matcher : matcher.test(c.path)));
}

/** Path + query hit at least once (server-filtered feeds carry their filter). */
export function hitUrl(seen: Captured[], method: string, path: string, query = ''): boolean {
    return seen.some(c => c.method === method && c.path === path && c.query === query);
}

/** The unique captured request matching method + path (asserts its body). */
export function captured(seen: Captured[], method: string, matcher: RegExp | string): Captured | undefined {
    return seen.find(c => c.method === method
        && (typeof matcher === 'string' ? c.path === matcher : matcher.test(c.path)));
}
