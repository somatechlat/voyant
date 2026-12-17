// PLAN-M4-01 — 06 Web Data Console shell + Hub (06/06a) e2e.
//
// Contract under test:
//   · the route renders ONE console with the spec's SEVEN strip tabs (Hub ·
//     Templates · Builder · Jobs · Runs · Schedules · Results); the 06c Web
//     Agent workspace is a deep-linked lane (`?tab=agent`), not a strip tab;
//   · hub KPI tiles render LIVE feed values or the honest `no configurado` —
//     never a fabricated counter (SR-08: no client-side derivation of server
//     truth; `Trabajos en ejecución` is the length of the SERVER-filtered
//     `GET /scraper/jobs?status=running` payload);
//   · the stealth pillar is `solo humano` + `spec-only · gap` (PLAN-M4-03),
//     CAPTCHA is `ausente por diseño`, and the scheduler FLIP honesty renders
//     VERBATIM;
//   · every deep-link seam (?tab=…, ?tab=builder&edit=…, ?tab=agent&intent=…,
//     ?tab=templates&category=…) lands on real wired console state.
//
// All /v1 traffic is mocked field-for-field from real backend shapes. Zero
// model-brand strings (D-02) — asserted on the rendered page.

import { test, expect } from '@playwright/test';
import {
    mockScraperApi,
    seedSession,
    hitPaths,
    hitUrl,
    FIXTURE_INTENT_PLAN,
    type MockOpts,
} from './scraper-fixtures';

/** Honesty vocabulary verbatim (RFP-00 law 7). */
const SPEC_ONLY = 'spec-only · gap';
const NOT_CONFIGURED = 'no configurado';
const HUMAN_ONLY = 'solo humano';
const CAPTCHA_ABSENT = 'ausente por diseño';
const FLIP_LINE = 'implementado · runner en repo (SchedulerRunner.tick · exactamente-una vez vía ScheduleFiring)';
const FLIP_CLAUSE = 'target: Kestra via PKG-W1 adapter (not shipped)';

/** D-02: zero model-brand strings on the rendered console. */
const MODEL_BRANDS = ['gpt', 'claude', 'gemini', 'llama', 'mistral', 'deepseek', 'anthropic', 'openai', 'qwen', 'kimi'];

test.describe('PLAN-M4-01 · 06 console shell', () => {
    test('renders the Spanish shell with exactly the seven strip tabs (06c is a deep-linked lane)', async ({ page }) => {
        const seen = await mockScraperApi(page);
        await seedSession(page);
        await page.goto('/admin/scraper', { waitUntil: 'domcontentloaded' });

        await expect(page.locator('h1')).toHaveText('Motor de extracción web');
        // Spanish copy resolves through the ONE locale engine.
        await expect(page.locator('main')).toContainText('plantillas');

        // The strip is the spec's seven — hub first, no `agent` strip tab.
        const tabs = page.locator('.voyant-tabs [data-tab]');
        await expect(tabs).toHaveCount(7);
        await expect(tabs.evaluateAll((nodes) => nodes.map((n) => (n as HTMLElement).dataset.tab)))
            .resolves.toEqual(['hub', 'templates', 'builder', 'jobs', 'runs', 'schedules', 'results']);
        await expect(page.locator('.voyant-tabs [data-tab="agent"]')).toHaveCount(0);

        // The shell wires its feeds live (never static placeholders).
        expect(hitPaths(seen, 'GET', '/scraper/templates')).toBe(true);
        expect(hitPaths(seen, 'GET', '/scraper/v2/runs')).toBe(true);
        expect(hitPaths(seen, 'GET', '/scraper/v2/schedules')).toBe(true);
    });

    test('hub KPIs render live feed values or the honest no configurado — never fabricated', async ({ page }) => {
        const seen = await mockScraperApi(page);
        await seedSession(page);
        await page.goto('/admin/scraper', { waitUntil: 'domcontentloaded' });

        // No server feed carries rows-today or success-rate (SR-08): the tiles
        // render the honest `no configurado`, never a guessed number.
        const rowsTile = page.locator('[data-kpi="scraper.hub.kpi.rowsToday"]');
        await expect(rowsTile.locator('[data-kpi-value="unknown"]')).toHaveText('—');
        await expect(rowsTile).toContainText(NOT_CONFIGURED);

        const rateTile = page.locator('[data-kpi="scraper.hub.kpi.successRate"]');
        await expect(rateTile.locator('[data-kpi-value="unknown"]')).toHaveText('—');
        await expect(rateTile).toContainText(NOT_CONFIGURED);

        // Templates = live count from GET /scraper/templates.
        const tplTile = page.locator('[data-kpi="scraper.hub.kpi.templates"]');
        await expect(tplTile.locator('[data-kpi-value="live"]')).toHaveText('2');
        expect(hitPaths(seen, 'GET', '/scraper/templates')).toBe(true);

        // Running jobs = length of the SERVER-filtered feed, not a client filter.
        await expect(page.locator('[data-kpi="scraper.hub.kpi.running"] [data-kpi-value="live"]')).toHaveText('1');
        expect(hitUrl(seen, 'GET', '/scraper/jobs', '?status=running')).toBe(true);
    });

    test('hub honesty: stealth solo humano + spec-only · gap, CAPTCHA ausente por diseño, scheduler FLIP verbatim', async ({ page }) => {
        await mockScraperApi(page);
        await seedSession(page);
        await page.goto('/admin/scraper', { waitUntil: 'domcontentloaded' });

        // PLAN-M4-03: stealth/proxy/fingerprint are human-only and unwired.
        await expect(page.locator(`[data-human-only="${HUMAN_ONLY}"]`).first()).toBeVisible();
        await expect(page.locator(`[data-honesty="${SPEC_ONLY}"]`).first()).toBeVisible();
        await expect(page.locator(`[data-captcha="${CAPTCHA_ABSENT}"]`)).toContainText(CAPTCHA_ABSENT);

        // Scheduler FLIP honesty renders verbatim (lead ruling — never re-worded).
        await expect(page.locator('[data-scheduler-flip-line]').first()).toHaveText(FLIP_LINE);
        await expect(page.locator('[data-scheduler-clause]').first()).toHaveText(FLIP_CLAUSE);

        // D-02: zero model-brand strings on the page.
        const text = (await page.locator('body').innerText()).toLowerCase();
        for (const brand of MODEL_BRANDS) {
            expect(text, `page must not brand a model (${brand})`).not.toContain(brand);
        }
    });
});

test.describe('PLAN-M4-01 · 06 family deep-links', () => {
    test('?tab=runs lands on the wired runs surface with real ScrapeRun state', async ({ page }) => {
        const seen = await mockScraperApi(page);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=runs', { waitUntil: 'domcontentloaded' });

        const runs = page.locator('[data-scraper-surface="runs"]');
        await expect(runs).toBeVisible({ timeout: 15_000 });
        await expect(runs.locator('[data-run-row="run-1"]')).toBeVisible();
        // Real ScrapeRun state matrix labels (Spanish, via the engine).
        await expect(runs.locator('[data-run-status="succeeded"]')).toContainText('completado');
        await expect(runs.locator('[data-run-status="failed"]')).toContainText('fallido');
        expect(hitPaths(seen, 'GET', '/scraper/v2/runs')).toBe(true);
    });

    test('?tab=builder&edit=<id> hydrates the builder from persisted storage (O-37 Editar workflow → 06d)', async ({ page }) => {
        const seen = await mockScraperApi(page);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=builder&edit=wf-1', { waitUntil: 'domcontentloaded' });

        const builder = page.locator('[data-scraper-surface="builder"]');
        await expect(builder).toBeVisible({ timeout: 15_000 });
        // Hydrated from GET /scraper/v2/workflows/wf-1 (server truth).
        expect(hitPaths(seen, 'GET', /^\/scraper\/v2\/workflows\/wf-1$/)).toBe(true);
        await expect(builder.locator('input.voyant-input').first()).toHaveValue('Flujo monitoreo precios');
        await expect(builder.locator('[data-saved-workflow-id="wf-1"]')).toBeVisible();
    });

    test('?tab=agent&intent=… opens the 06c lane with the prefilled task statement', async ({ page }) => {
        await mockScraperApi(page);
        await seedSession(page);
        await page.goto(`/admin/scraper?tab=agent&intent=${encodeURIComponent('Rastrea precios de la competencia')}`, {
            waitUntil: 'domcontentloaded',
        });

        await expect(page.locator('[data-scraper-surface="agent"]')).toBeVisible({ timeout: 15_000 });
        await expect(page.locator('[data-agent-statement]')).toHaveValue('Rastrea precios de la competencia');
        // Provenance lane chip + REJECT-SELF law travel with the workspace.
        await expect(page.locator('[data-provenance-lane]').first()).toContainText('intent engine (LLM-planned)');
        await expect(page.locator('[data-reject-self]')).toContainText('REJECT-SELF: quien solicita nunca aprueba su propia solicitud (AC-AG-003)');
    });

    test('hub quick-start chips and governed assets deep-link the family', async ({ page }) => {
        await mockScraperApi(page);
        await seedSession(page);
        await page.goto('/admin/scraper', { waitUntil: 'domcontentloaded' });

        // Quick-start chip → category-filtered 06b gallery (?tab=templates&category=SERP).
        await page.locator('[data-quickstart="SERP"]').click();
        await expect(page).toHaveURL(/\?tab=templates&category=SERP/);
        await expect(page.locator('[data-scraper-surface="templates"]')).toBeVisible({ timeout: 15_000 });
        await expect(page.locator('[data-templates-grid] [data-template-preview="tpl-2"]')).toBeVisible();
        await expect(page.locator('[data-templates-grid] [data-template-preview="tpl-1"]')).toHaveCount(0);

        // Back to hub, then the agent lane chip.
        await page.locator('[data-tab="hub"]').click();
        await page.locator('[data-quickstart="agent"]').click();
        await expect(page.locator('[data-scraper-surface="agent"]')).toBeVisible({ timeout: 15_000 });

        // Governed asset rows deep-link runs + schedules surfaces.
        await page.goto('/admin/scraper', { waitUntil: 'domcontentloaded' });
        await page.locator('[data-asset="schedules"]').click();
        await expect(page.locator('[data-scraper-surface="schedules"]')).toBeVisible({ timeout: 15_000 });
    });

    test('the intent lane renders the real plan payload — never a fabricated draft', async ({ page }) => {
        const seen = await mockScraperApi(page);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=agent', { waitUntil: 'domcontentloaded' });

        await page.locator('[data-agent-statement]').fill('Extrae los precios de shop.example');
        await page.locator('[data-generate-plan]').click();

        // POST /intent/intent/query — plan-only: `execute` is NEVER sent (O-11).
        const step1 = FIXTURE_INTENT_PLAN.steps[0]?.description ?? '';
        const step2 = FIXTURE_INTENT_PLAN.steps[1]?.description ?? '';
        await expect(page.locator('[data-plan-step="1"]')).toHaveText(step1, { timeout: 15_000 });
        await expect(page.locator('[data-plan-step="2"]')).toHaveText(step2);
        const call = seen.find((c) => c.method === 'POST' && c.path === '/intent/intent/query');
        expect(call, 'Generar plan must POST /intent/intent/query').toBeTruthy();
        expect(call?.body?.intent).toBe('Extrae los precios de shop.example');
        expect(call?.body, 'plan-only lane never sends execute').not.toHaveProperty('execute');
    });
});

test.describe('PLAN-M4-01 · SR-08 fail-closed law (jobs + results surfaces)', () => {
    test('the jobs table fails CLOSED with reason + retry — never `no jobs` for a dead feed', async ({ page }) => {
        const opts: MockOpts = { failJobs: true };
        const seen = await mockScraperApi(page, opts);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=jobs', { waitUntil: 'domcontentloaded' });

        const surface = page.locator('[data-scraper-surface="jobs"] [data-surface-state="unavailable"]');
        await expect(surface).toBeVisible({ timeout: 15_000 });
        await expect(surface.locator('[data-surface-reason]')).toContainText('jobs feed down');
        // A dead feed is `unavailable` — never the `Aún no hay trabajos` state.
        await expect(page.locator('[data-scraper-surface="jobs"] [role="table"]')).toHaveCount(0);

        // The retry re-attempts the REAL endpoint once the feed recovers.
        opts.failJobs = false;
        await surface.locator('[data-surface-retry="jobs"]').click();
        await expect(page.locator('[data-scraper-surface="jobs"] [role="table"]')).toBeVisible({ timeout: 15_000 });
        expect(seen.filter((c) => c.method === 'GET' && c.path === '/scraper/jobs').length)
            .toBeGreaterThanOrEqual(2);
    });

    test('the results surface fails CLOSED with reason + retry when the job payload dies', async ({ page }) => {
        const opts: MockOpts = { failResults: true };
        await mockScraperApi(page, opts);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=jobs', { waitUntil: 'domcontentloaded' });

        await expect(page.locator('[data-scraper-surface="jobs"] [role="table"]')).toBeVisible({ timeout: 15_000 });
        await page.getByRole('button', { name: /Resultados/ }).first().click();

        const surface = page.locator('[data-scraper-surface="results"] [data-surface-state="unavailable"]');
        await expect(surface).toBeVisible({ timeout: 15_000 });
        await expect(surface.locator('[data-surface-reason]')).toContainText('results feed down');

        // The retry re-attempts the REAL results endpoint once it recovers.
        opts.failResults = false;
        await surface.locator('[data-surface-retry="results"]').click();
        await expect(page.locator('[data-scraper-surface="results"]')).toContainText('price', { timeout: 15_000 });
    });
});
