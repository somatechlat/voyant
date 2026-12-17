import { test, expect, type Page } from '@playwright/test';
import * as fs from 'fs';
import * as path from 'path';
import {
    SCREEN_TOOL_AFFORDANCES,
    chipKindFor,
    chipTextFor,
    resolveTool,
    parseGatewayCatalog,
    CHIP_TEXT,
    REGISTERED_TOOL_COUNT_PIN,
} from '../src/lib/tool-map';

/**
 * PLAN-M3-01 — tool-affordance → registered-MCP-tool mapping (screens 07 · 08
 * · 24). Contract under test:
 *
 *   Every tool affordance of these screens maps 1:1 to a registered MCP tool
 *   name — exactly the names the gateway registers (`GET
 *   /mcp-gateway/tools/list`, the permission-filtered payload of the 80
 *   `@mcp_app.tool` registrations in `apps/mcp/tools_*.py`). Unregistered or
 *   renamed tools render an honest `spec-only · gap` chip — never a fake tool
 *   name or a fake permission state (RFP-S07 §4 markers 1/2/4 · RFP-S08 §4
 *   markers 1–3 · RFP-S24 §4).
 *
 * The registered-name set is PARSED from the backend source of record at test
 * time (`apps/mcp/tools_*.py`) — no hand-copied list — and served as the
 * mocked `GET /v1/mcp-gateway/tools/list` payload. Assertions then prove, for
 * every rendered affordance row: name ∈ payload ⇒ honest registered/simulated
 * state; name ∉ payload ⇒ `spec-only · gap`; catalog unreachable ⇒
 * `unavailable` (AC-07-001 — never a guessed permission state). All /v1
 * traffic is mocked — these are affordance-rendering assertions, never live
 * backend ones. Zero model-brand strings (D-02).
 */

/** Repo root — walk up until the backend registry directory is visible. */
function findRepoRoot(): string {
    let dir = process.cwd();
    for (let i = 0; i < 6; i++) {
        if (fs.existsSync(path.join(dir, 'apps', 'mcp'))) return dir;
        dir = path.dirname(dir);
    }
    throw new Error(`apps/mcp not found walking up from ${process.cwd()}`);
}

/**
 * The registered tool names, parsed from the backend source of record:
 * every `@mcp_app.tool(name="…")` in `apps/mcp/tools_*.py`.
 */
function registeredToolNames(): string[] {
    const dir = path.join(findRepoRoot(), 'apps', 'mcp');
    const names = new Set<string>();
    for (const file of fs.readdirSync(dir)) {
        if (!/^tools_.*\.py$/.test(file)) continue;
        const src = fs.readFileSync(path.join(dir, file), 'utf8');
        for (const m of src.matchAll(/@mcp_app\.tool\(\s*name\s*=\s*["']([^"']+)["']/g)) {
            const name = m[1];
            if (name) names.add(name);
        }
    }
    return [...names].sort();
}

const REGISTERED = registeredToolNames();
const REGISTERED_SET = new Set(REGISTERED);

/** The mock payload: field-for-field the `tools/list` shape (`{tools:[{name,…}]}`). */
function toolsListPayload(names: string[]): string {
    return JSON.stringify({
        tools: names.map((name) => ({
            name,
            description: `e2e fixture for ${name}`,
            inputSchema: { type: 'object', properties: {} },
        })),
    });
}

/** Opaque governed config ids — brand-free by construction (D-02). */
const AGENT_FIXTURE = {
    id: 'ag-e2e-1',
    name: 'Analyst One',
    description: 'Fixture agent',
    status: 'active',
    model_provider: 'org-config',
    model_name: 'cfg-org-7f3a-91b2-longref-0042',
    temperature: 0.1,
    max_tokens: 4096,
    system_prompt: 'Fixture prompt',
    tools: ['voyant.sql'],
    guardrails: {},
    created_at: '2026-12-01T00:00:00Z',
    evaluations: [],
};

/** A real-shape `InvokeResult.as_dict()` per tool name (gateway contract). */
function invokeResult(name: string): string {
    if (name === 'voyant.sources.delete') {
        return JSON.stringify({
            tool: name, status: 'denied', outcome: 'blocked', result: null,
            required_permission: 'execute:tool:voyant.sources.delete',
            reasons: ['grant not held by this caller'], policy_refs: ['abac'],
            error_type: 'PermissionDenied', error_message: 'MCP gateway: denied',
            receipt_id: 'rcp-e2e-1', audit_id: 'aud-e2e-1',
        });
    }
    return JSON.stringify({
        tool: name, status: 'allowed', outcome: 'success', result: { rows: [{ ok: 1 }] },
        required_permission: `execute:tool:${name}`, reasons: ['tool executed'], policy_refs: [],
        receipt_id: 'rcp-e2e-0', audit_id: 'aud-e2e-0',
    });
}

async function mockApi(page: Page, opts: { failCatalog?: boolean; tools?: string[] } = {}) {
    await page.route('**/v1/**', (route) => {
        const req = route.request();
        const url = new URL(req.url());
        if (url.pathname.endsWith('/mcp-gateway/tools/list')) {
            if (opts.failCatalog) {
                return route.fulfill({ status: 500, contentType: 'application/json', body: '{"detail":"catalog unavailable"}' });
            }
            return route.fulfill({ status: 200, contentType: 'application/json', body: toolsListPayload(opts.tools ?? REGISTERED) });
        }
        if (url.pathname.endsWith('/mcp-gateway/tools/call')) {
            const body = req.postDataJSON() as { name?: string };
            const name = body?.name ?? '';
            if (name === 'scrape.fetch') {
                return route.fulfill({ status: 500, contentType: 'application/json', body: '{"detail":"gateway timeout"}' });
            }
            return route.fulfill({ status: 200, contentType: 'application/json', body: invokeResult(name) });
        }
        if (url.pathname.endsWith('/ml/agents')) {
            return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify([AGENT_FIXTURE]) });
        }
        if (/\/ml\/agents\/[^/]+$/.test(url.pathname)) {
            return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(AGENT_FIXTURE) });
        }
        if (req.method() === 'GET') {
            return route.fulfill({ status: 200, contentType: 'application/json', body: '[]' });
        }
        return route.fulfill({ status: 200, contentType: 'application/json', body: '{}' });
    });
}

async function seedSession(page: Page) {
    await page.addInitScript(() => {
        window.localStorage.setItem('voyant_token', 'e2e-tool-map-token');
        window.localStorage.setItem('voyant_user', JSON.stringify({
            user_id: 'user-tool-map-1',
            email: 'toolmap@example.com',
            username: 'toolmap-1',
            tenant_id: 'default',
            realm: 'default',
            roles: ['voyant-admin'],
            permissions: ['*'],
        }));
    });
}

/** One rendered affordance row (the sheet's mapping block). */
interface RenderedRow {
    affordance: string;
    tool: string;
    state: string;
}

async function readRows(page: Page, screen: string): Promise<RenderedRow[]> {
    const block = page.locator(`[data-screen-tools="${screen}"]`);
    await expect(block).toBeVisible({ timeout: 15_000 });
    return block.locator('[data-tool-affordance]').evaluateAll((rows) =>
        rows.map((row) => ({
            affordance: (row as HTMLElement).dataset.toolAffordance ?? '',
            tool: (row as HTMLElement).dataset.toolName ?? '',
            state: (row as HTMLElement).dataset.toolState ?? '',
        })),
    );
}

/**
 * The core law, asserted on rendered rows: a mapped tool name is EITHER in
 * the payload and honestly registered/simulated, OR the row renders
 * `spec-only · gap` — never a fake name, never a fake permission state.
 */
function assertMappingLaw(rows: RenderedRow[]) {
    expect(rows.length).toBeGreaterThan(0);
    for (const row of rows) {
        const inPayload = row.tool !== '' && REGISTERED_SET.has(row.tool);
        if (inPayload) {
            expect(
                ['registered', 'simulated', 'deterministic'],
                `${row.affordance} (${row.tool}) must not gap a registered name`,
            ).toContain(row.state);
        } else if (row.tool === '') {
            // No tool exists for this affordance: human-only or permanent gap.
            expect(
                ['solo humano', 'spec-only · gap'],
                `${row.affordance} (no tool) must be honest`,
            ).toContain(row.state);
        } else {
            expect(
                row.state,
                `${row.affordance} (${row.tool}) is unregistered — must render spec-only · gap`,
            ).toBe('spec-only · gap');
        }
    }
}

test.describe('PLAN-M3-01 · tool-map registry (source of record)', () => {
    test('backend registry parses to 80 registered names and every mapping row is honest against it', () => {
        // The catalog pin: 80 `@mcp_app.tool` registrations (07 §9 "80 tools
        // verificados"). A drift here is reported, never smoothed over.
        expect(REGISTERED.length).toBe(REGISTERED_TOOL_COUNT_PIN);

        // Every mapped tool name is either registered or its row resolves
        // `spec-only · gap` — including the permanent-gap rows.
        for (const row of SCREEN_TOOL_AFFORDANCES) {
            const kind = chipKindFor(row, REGISTERED_SET);
            if (row.tool && REGISTERED_SET.has(row.tool)) {
                expect(
                    ['registered', 'simulated', 'deterministic'],
                    `${row.id} (${row.tool}) resolves registered`,
                ).toContain(kind);
            } else if (row.tool) {
                expect(kind, `${row.id} (${row.tool}) unregistered → gap`).toBe('spec-only · gap');
            } else {
                expect(
                    ['solo humano', 'spec-only · gap'],
                    `${row.id} (no tool) is honest`,
                ).toContain(kind);
            }
            // Never a fake permission state: `registrado` iff the name is in
            // the catalog.
            if (chipTextFor(row, REGISTERED_SET) === CHIP_TEXT.registered) {
                expect(REGISTERED_SET.has(row.tool ?? '')).toBe(true);
            }
        }

        // The unregistered names the mockups/annex reference — the honest gap
        // is the ONLY legal rendering for them.
        for (const name of ['voyant.agent.grant.draft', 'voyant.inbox.list', 'voyant.eval.compare', 'voyant.ops.spend', 'agents.list']) {
            expect(REGISTERED_SET.has(name), `${name} must stay unregistered in the 80`).toBe(false);
            expect(resolveTool(name, REGISTERED_SET)).toBe('spec-only · gap');
        }

        // Permanent simulated / zero-LLM badges (RFP-S07 §4 marker 2).
        expect(resolveTool('voyant.scraper.skill.execute', REGISTERED_SET)).toBe('simulated');
        expect(resolveTool('voyant.scraper.ai.generate', REGISTERED_SET)).toBe('deterministic');
        expect(resolveTool('voyant.scraper.ai.match', REGISTERED_SET)).toBe('deterministic');

        // Catalog parsing is fail-closed on any unusable payload.
        expect(parseGatewayCatalog({ tools: 'nope' })).toBeNull();
        expect(parseGatewayCatalog(null)).toBeNull();
        expect(parseGatewayCatalog({ tools: [{ name: 'a' }] })).toEqual(new Set(['a']));
    });
});

test.describe('PLAN-M3-01 · screen 07 tool sheet (/admin/agents)', () => {
    test.beforeEach(async ({ page }) => {
        await seedSession(page);
        await mockApi(page);
    });

    test('every affordance maps to a registered name or renders the honest gap chip', async ({ page }) => {
        await page.goto('/admin/agents', { waitUntil: 'domcontentloaded' });
        const rows = await readRows(page, '07');
        assertMappingLaw(rows);

        // The mockup's unregistered affordances render the gap chip verbatim.
        for (const id of ['07.sheet.grant-request', '07.lane.grant-draft-card', '07.lane.inbox-list', '07.sheet.simulate-permissions']) {
            const row = rows.find(r => r.affordance === id);
            expect(row, `${id} must render`).toBeTruthy();
            expect(row!.state).toBe('spec-only · gap');
        }
        // Human-only affordances never claim a tool.
        for (const id of ['07.sheet.new-agent', '07.sheet.break-glass', '07.sheet.revoke']) {
            expect(rows.find(r => r.affordance === id)?.state).toBe('solo humano');
        }
        // The permission-lattice + tool-catalog panels map registered names.
        for (const name of ['voyant.sql', 'voyant.search', 'voyant.ontology.actions.execute', 'scrape.fetch', 'voyant.sources.delete', 'voyant.quotas.set_tier']) {
            const row = rows.find(r => r.tool === name && r.affordance.startsWith('07.panel.'));
            expect(row, `07 panel row for ${name} must render`).toBeTruthy();
            expect(['registered', 'simulated', 'deterministic']).toContain(row!.state);
        }
        // The catalog count foot reads the live payload (80 verificados).
        await expect(page.locator('[data-tool-catalog-count="80"]')).toBeVisible();
    });
});

test.describe('PLAN-M3-01 · screen 08 tool sheet (/admin/models)', () => {
    test.beforeEach(async ({ page }) => {
        await seedSession(page);
        await mockApi(page);
    });

    test('every affordance maps to a registered name or renders the honest gap chip', async ({ page }) => {
        await page.goto('/admin/models', { waitUntil: 'domcontentloaded' });
        const rows = await readRows(page, '08');
        assertMappingLaw(rows);

        // Permanent gaps (RFP-S08 §4 markers 1–3): tune · compare · scorecard.
        for (const id of ['08.sheet.run-suite', '08.sheet.compare-runs', '08.sheet.export-scorecard', '08.panel.generate-synthetic', '08.panel.run-tuning', '08.lane.compare-card']) {
            const row = rows.find(r => r.affordance === id);
            expect(row, `${id} must render`).toBeTruthy();
            expect(row!.state).toBe('spec-only · gap');
        }
        // 08 §9 — the granted agent lane maps real registered names.
        for (const name of ['voyant.analyze', 'voyant.kpi', 'voyant.sql', 'voyant.search', 'voyant.vector.search', 'voyant.profile', 'voyant.quality', 'voyant.status', 'voyant.jobs.list']) {
            const row = rows.find(r => r.tool === name);
            expect(row, `08 lane row for ${name} must render`).toBeTruthy();
            expect(row!.state).toBe('registered');
        }
        // Human-only: scorer authorship + REJECT-SELF promotion.
        for (const id of ['08.sheet.new-evaluator', '08.sheet.promote-model']) {
            expect(rows.find(r => r.affordance === id)?.state).toBe('solo humano');
        }
    });
});

test.describe('PLAN-M3-01 · screen 24 tool sheet (no shipped view — registry rows)', () => {
    test.beforeEach(async ({ page }) => {
        await seedSession(page);
        await mockApi(page);
    });

    test('registry rows + sheet render the permanent 24 honesty markers', async ({ page }) => {
        // Screen 24 has no shipped route (24 §9: no backend API) — the block
        // renders through the shell-tool-sheet `screen` property. This is the
        // honest mounting the lead's route/nav work must not fake.
        await page.goto('/admin/agents', { waitUntil: 'domcontentloaded' });
        await page.evaluate(() => {
            const sheet = document.querySelector('shell-tool-sheet');
            if (sheet) (sheet as unknown as { screen: string }).screen = '24';
        });
        const rows = await readRows(page, '24');
        assertMappingLaw(rows);

        // Ops verbs are human-only (AC-24-008) and the agent lane is all gap.
        for (const id of ['24.sheet.freeze-agent', '24.sheet.set-rate-limit', '24.sheet.edit-guardrails', '24.sheet.close-anomaly']) {
            expect(rows.find(r => r.affordance === id)?.state).toBe('solo humano');
        }
        for (const id of ['24.sheet.open-trace', '24.panel.per-tool-cost', '24.lane.ops-spend-card', '24.lane.inbox-list']) {
            expect(rows.find(r => r.affordance === id)?.state).toBe('spec-only · gap');
        }
        // The spend ledger maps registered tool rows (voyant.sql · scrape.fetch).
        for (const name of ['voyant.sql', 'scrape.fetch']) {
            const row = rows.find(r => r.tool === name && r.affordance.startsWith('24.panel.'));
            expect(row, `24 spend row for ${name} must render`).toBeTruthy();
            expect(row!.state).toBe('registered');
        }

        // Verbatim permanent markers (RFP-S24 §4): the per-tool cost gap and
        // the 80-vs-82 catalog discrepancy stay visible.
        const block = page.locator('[data-screen-tools="24"]');
        await expect(block.getByText('spec-only · gap: gasto por tool aún no facturable')).toBeVisible();
        await expect(block.getByText(/80 tools verificados/)).toBeVisible();
        await expect(block.getByText(/\[unverified\]/)).toBeVisible();
    });
});

test.describe('PLAN-M3-01 · fail-closed (catalog unreachable)', () => {
    test('nothing claims registration when GET /mcp-gateway/tools/list fails (AC-07-001)', async ({ page }) => {
        await seedSession(page);
        await mockApi(page, { failCatalog: true });
        await page.goto('/admin/agents', { waitUntil: 'domcontentloaded' });
        const rows = await readRows(page, '07');
        for (const row of rows) {
            if (row.tool === '') continue;
            expect(
                row.state,
                `${row.affordance} (${row.tool}) may not claim registration without the catalog`,
            ).not.toBe('registered');
            expect(['unavailable', 'spec-only · gap']).toContain(row.state);
        }
        // The foot admits the catalog is unavailable instead of counting.
        await expect(page.locator('[data-tool-catalog-unavailable]')).toBeVisible();
    });
});

test.describe('M3b · MCP Playground binds the REAL gateway (AC-07-001 REQUIRED re-point)', () => {
    // The mocked payload is DELIBERATELY smaller than the 80: rows must equal
    // the payload exactly — the pre-re-point static catalog must not leak rows.
    const PLAYGROUND_TOOLS = ['voyant.sql', 'voyant.scraper.skill.execute', 'voyant.scraper.ai.generate', 'voyant.sources.delete', 'scrape.fetch'];

    test.beforeEach(async ({ page }) => {
        await seedSession(page);
        await mockApi(page, { tools: PLAYGROUND_TOOLS });
    });

    async function openTool(page: Page, name: string) {
        await page.locator(`view-mcp button[aria-label^="MCP tool: ${name} - "]`).click();
    }

    async function runTool(page: Page) {
        await page.locator('view-mcp button[aria-label="Run tool"]').click();
    }

    test('rows render exactly the GET /mcp-gateway/tools/list payload — never the static catalog', async ({ page }) => {
        await page.goto('/admin/mcp', { waitUntil: 'domcontentloaded' });
        const rows = page.locator('view-mcp button[aria-label^="MCP tool: "]');
        await expect(rows.first()).toBeVisible({ timeout: 15_000 });
        const names = await rows.evaluateAll((nodes) =>
            nodes.map((n) => (n.getAttribute('aria-label') ?? '').slice('MCP tool: '.length).split(' - ')[0]).sort(),
        );
        expect(names).toEqual([...PLAYGROUND_TOOLS].sort());
        // A static-catalog-only name never appears (AC-07-001: denied/absent
        // tools are invisible — not greyed, not counted).
        await expect(page.locator('view-mcp button[aria-label^="MCP tool: voyant.search"]')).toHaveCount(0);
        // Honest badges: marker-2 behaviours permanent; rows otherwise
        // `registered` (they ARE the live payload since the re-point).
        const states = await page.locator('view-mcp [data-tool-badge]').evaluateAll((nodes) =>
            nodes.map((n) => ({
                badge: (n as HTMLElement).dataset.toolState ?? '',
                nameState: (n as HTMLElement).dataset.toolNameState ?? '',
            })),
        );
        expect(states.filter(s => s.badge === 'registered')).toHaveLength(3);
        expect(states.filter(s => s.badge === 'simulated')).toHaveLength(1);
        expect(states.filter(s => s.badge === 'deterministic')).toHaveLength(1);
        for (const s of states) expect(s.nameState).toBe('registered');
        // The binding marker states the real endpoints (RFP-S07-006).
        await expect(page.locator('view-mcp [data-tool-bound]').first()).toBeVisible();
        await expect(page.getByText(/POST \/mcp-gateway\/tools\/call/).first()).toBeVisible();
    });

    test('Run invokes POST /mcp-gateway/tools/call with {name, arguments} and renders the gateway result + receipts', async ({ page }) => {
        await page.goto('/admin/mcp', { waitUntil: 'domcontentloaded' });
        await openTool(page, 'voyant.sql');
        const [request] = await Promise.all([
            page.waitForRequest((r) => r.url().includes('/v1/mcp-gateway/tools/call')),
            runTool(page),
        ]);
        expect(request.method()).toBe('POST');
        const body = request.postDataJSON() as { name: string; arguments: Record<string, unknown> };
        expect(body.name).toBe('voyant.sql');
        expect(typeof body.arguments).toBe('object');
        // The ALLOWED path renders the real gateway result (never a guessed
        // one) plus its receipt ids (receipts-or-it-did-not-happen).
        await expect(page.locator('view-mcp [data-tool-result]')).toBeVisible({ timeout: 15_000 });
        await expect(page.locator('view-mcp [data-tool-receipts]')).toContainText('rcp-e2e-0');
        await expect(page.locator('view-mcp [data-tool-receipts]')).toContainText('aud-e2e-0');
    });

    test('a gateway DENY renders the fail-closed card with reason + retry — never a guessed tool result', async ({ page }) => {
        await page.goto('/admin/mcp', { waitUntil: 'domcontentloaded' });
        await openTool(page, 'voyant.sources.delete');
        await runTool(page);
        const card = page.locator('view-mcp [data-tool-failclosed]');
        await expect(card).toBeVisible({ timeout: 15_000 });
        await expect(card).toContainText('grant not held by this caller');
        await expect(card).toContainText('execute:tool:voyant.sources.delete');
        await expect(card).toContainText('rcp-e2e-1');
        await expect(page.locator('view-mcp [data-tool-retry]')).toBeVisible();
        // The denied result payload is not rendered as a tool result.
        await expect(page.locator('view-mcp [data-tool-result]')).toHaveCount(0);
    });

    test('gateway unreachable/5xx renders the fail-closed card with reason + retry (AC-07-001)', async ({ page }) => {
        await page.goto('/admin/mcp', { waitUntil: 'domcontentloaded' });
        await openTool(page, 'scrape.fetch');
        await runTool(page);
        const card = page.locator('view-mcp [data-tool-failclosed]');
        await expect(card).toBeVisible({ timeout: 15_000 });
        await expect(card).toContainText('gateway no disponible');
        await expect(page.locator('view-mcp [data-tool-retry]')).toBeVisible();
        await expect(page.locator('view-mcp [data-tool-result]')).toHaveCount(0);
    });

    test('catalog unreachable fails CLOSED: zero rows and no static fallback list (AC-07-001)', async ({ page }) => {
        await mockApi(page, { failCatalog: true });
        await page.goto('/admin/mcp', { waitUntil: 'domcontentloaded' });
        await expect(page.locator('view-mcp [data-tool-catalog-unavailable]').first()).toBeVisible({ timeout: 15_000 });
        await expect(page.locator('view-mcp button[aria-label^="MCP tool: "]')).toHaveCount(0);
        // AC-13-002 silent-empty-list law: when the failure clears the list,
        // the ERROR STATE is the surface's truth — reason + retry — never a
        // bare empty list that would read as "this caller has zero tools".
        await expect(page.locator('view-mcp [data-tool-catalog-unavailable]').first()).toContainText('catálogo del gateway no disponible');
        await expect(page.locator('view-mcp [data-tool-retry]')).toBeVisible();
        await expect(page.locator('view-mcp [data-tool-failreason]')).toBeVisible();
        // Zero rows, zero registration badges.
        await expect(page.locator('view-mcp [data-tool-badge]')).toHaveCount(0);
        // The bare-empty claim is never made (header count and tree are state-aware).
        await expect(page.getByText(/Explore and test 0 MCP tools/)).toHaveCount(0);
        await expect(page.locator('view-mcp [data-tool-tree-unavailable]')).toBeVisible();
    });

    test('the fail-closed retry re-attempts the REAL catalog (AC-07-001)', async ({ page }) => {
        await mockApi(page, { failCatalog: true });
        await page.goto('/admin/mcp', { waitUntil: 'domcontentloaded' });
        await expect(page.locator('view-mcp [data-tool-retry]')).toBeVisible({ timeout: 15_000 });
        await mockApi(page); // the gateway is back
        await page.locator('view-mcp [data-tool-retry]').click();
        await expect(page.locator('view-mcp button[aria-label^="MCP tool: "]').first()).toBeVisible({ timeout: 15_000 });
        await expect(page.locator('view-mcp [data-tool-catalog-unavailable]')).toHaveCount(0);
    });
});

test.describe('PLAN-M3-01 · agent tool picker (view-agents)', () => {
    test.beforeEach(async ({ page }) => {
        await seedSession(page);
        await mockApi(page);
    });

    test('every picker tool name carries its honest registration chip', async ({ page }) => {
        await page.goto('/admin/agents', { waitUntil: 'domcontentloaded' });
        const view = page.locator('view-agents');
        await expect(view).toBeAttached({ timeout: 15_000 });
        const newBtn = view.locator('button', { hasText: /new agent/i });
        await expect(newBtn).toBeVisible({ timeout: 15_000 });
        await newBtn.click();
        const chips = view.locator('[data-tool-chip]');
        await expect(chips.first()).toBeVisible({ timeout: 15_000 });
        const states = await chips.evaluateAll((nodes) =>
            nodes.map((n) => (n as HTMLElement).dataset.toolNameState ?? ''),
        );
        expect(states.length).toBeGreaterThan(0);
        for (const s of states) {
            // Each name is judged against the served payload — registered
            // only because the payload contains the name, never by default.
            expect(['registered', 'simulated', 'deterministic', 'spec-only · gap', 'unavailable']).toContain(s);
        }
        // 2026-12-16 RESOLVED (picker half, 07 §10): rows bind the real
        // gateway — the dated marker carries the pre-fix record.
        await expect(view.getByText(/2026-12-16 RESUELTO · picker/)).toBeVisible();
        await expect(view.getByText(/el picker usaba la lista estática MCP_TOOLS/)).toBeVisible();
    });

    test('picker rows come from the REAL tools/list payload — a name outside it never appears (AC-07-001)', async ({ page }) => {
        await mockApi(page, { tools: ['voyant.sql', 'scrape.fetch'] });
        await page.goto('/admin/agents', { waitUntil: 'domcontentloaded' });
        const view = page.locator('view-agents');
        await expect(view).toBeAttached({ timeout: 15_000 });
        await view.locator('button[aria-label="Create new agent definition"]').click();
        const rows = view.locator('[data-tool-picker] [data-tool-name]');
        await expect(rows.first()).toBeVisible({ timeout: 15_000 });
        // Exactly the served payload — the static catalog is gone.
        await expect(rows).toHaveCount(2);
        expect(await rows.evaluateAll((ns) => ns.map((n) => (n as HTMLElement).dataset.toolName ?? '')))
            .toEqual(['voyant.sql', 'scrape.fetch']);
        await expect(view.locator('[data-tool-picker]')).toContainText('/ 2 total');
        // Names that only ever existed in the old static catalog — never rendered.
        expect(await view.locator('[data-tool-picker]').innerText()).not.toContain('voyant.search');
    });

    test('picker catalog 5xx fails CLOSED: reason + retry and zero rows (AC-07-001)', async ({ page }) => {
        await mockApi(page, { failCatalog: true });
        await page.goto('/admin/agents', { waitUntil: 'domcontentloaded' });
        const view = page.locator('view-agents');
        await expect(view).toBeAttached({ timeout: 15_000 });
        await view.locator('button[aria-label="Create new agent definition"]').click();
        const card = view.locator('[data-tool-catalog-unavailable]');
        await expect(card).toBeVisible({ timeout: 15_000 });
        await expect(card).toContainText('catálogo del gateway no disponible');
        await expect(view.locator('[data-tool-retry]')).toBeVisible();
        // Zero rows, zero chips — never a guessed/static tool list.
        await expect(view.locator('[data-tool-picker] [data-tool-name]')).toHaveCount(0);
        await expect(view.locator('[data-tool-chip]')).toHaveCount(0);
    });
});

test.describe('M3b · D-02 zero model-brand strings — agent Model field = governed config id', () => {
    /** The brand sweep over rendered surfaces (RFP-NF-005 · VOY-UIUX-D-02). */
    const BRANDS = /(groq|gpt-?\d|claude|llama|ollama|openai|anthropic|mistral|deepseek|gemini|whisper|sonnet|haiku|bedrock)/i;

    test.beforeEach(async ({ page }) => {
        await seedSession(page);
        await mockApi(page);
    });

    test('create form: no model catalog, honest no-config state + screen-18 config home', async ({ page }) => {
        await page.goto('/admin/agents', { waitUntil: 'domcontentloaded' });
        const view = page.locator('view-agents');
        await expect(view).toBeAttached({ timeout: 15_000 });
        await view.locator('button[aria-label="Create new agent definition"]').click();
        const field = view.locator('[data-d02-model-field]');
        await expect(field).toBeVisible({ timeout: 15_000 });
        // The law label (RFP-S18-013, verbatim) + honest no-config state —
        // never a default model, never a provider picker.
        await expect(field).toContainText('LLM (configurable, System Settings)');
        await expect(field.locator('[data-d02-no-config]')).toContainText('no configurado');
        await expect(field.locator('select')).toHaveCount(0);
        // Config home chip points at the shipped System Settings surface.
        const home = field.locator('[data-d02-config-home]');
        await expect(home).toHaveAttribute('href', '/admin/settings');
        // Zero model-brand strings anywhere on the rendered surface (D-02).
        expect(await view.innerText()).not.toMatch(BRANDS);
    });

    test('agent detail: governed config id per the ID display law (truncate middle + copy + full in title)', async ({ page }) => {
        await page.goto('/admin/agents', { waitUntil: 'domcontentloaded' });
        const view = page.locator('view-agents');
        await expect(view).toBeAttached({ timeout: 15_000 });
        await view.locator('tr[role="button"][aria-label="Agent: Analyst One"]').click();
        // The Model display is the governed config id only — no provider echo.
        const id = view.locator('[data-d02-config-id] [title="cfg-org-7f3a-91b2-longref-0042"]').first();
        await expect(id).toBeVisible({ timeout: 15_000 });
        // ID display law: middle-truncated shown value, full value in title.
        await expect(id).toContainText('…');
        await expect(id).toHaveAttribute('aria-label', AGENT_FIXTURE.model_name);
        // Zero model-brand strings on the rendered detail (D-02).
        expect(await view.innerText()).not.toMatch(BRANDS);
    });
});
