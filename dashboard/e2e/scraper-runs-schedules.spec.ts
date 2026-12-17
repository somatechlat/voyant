// PLAN-M4-01 — Runs (06e) + Schedules (06e) e2e.
//
// Contract under test:
//   · Runs render real `GET /scraper/v2/runs` ScrapeRun rows with the state
//     matrix; `Inspeccionar` polls the live audit; `Receipt` deep-links screen
//     15; `Retry as new run` re-starts via `POST /scrape/start` — a NEW
//     receipt, never a silent retry; `Export evidence` stays honestly labeled
//     `spec-only · gap` (21 · O-31);
//   · Schedules render live `GET /scraper/v2/schedules` CRUD + the firing
//     ledger (`GET /schedules/{id}/firings`, newest slot first);
//   · scheduler honesty FLIP renders VERBATIM: `implementado · runner en repo
//     (SchedulerRunner.tick · exactamente-una vez vía ScheduleFiring)` +
//     `target: Kestra via PKG-W1 adapter (not shipped)` + `flows created
//     disabled: true · trigger-enable = approval item`;
//   · `next run` = the REAL `next_fire_utc` or `—` — never fabricated (SR-08);
//   · `enable_approval` renders its enum honestly (missing field ⇒
//     `no configurado`) and trigger-enable opens the ONE approval item (14) —
//     never an instant enable;
//   · every feed fails CLOSED with reason + retry (SR-08).
//
// All /v1 traffic is mocked field-for-field from real backend shapes.

import { test, expect } from '@playwright/test';
import {
    mockScraperApi,
    seedSession,
    captured,
    hitPaths,
    type MockOpts,
} from './scraper-fixtures';

const SPEC_ONLY = 'spec-only · gap';
const NOT_CONFIGURED = 'no configurado';
const FLIP_LINE = 'implementado · runner en repo (SchedulerRunner.tick · exactamente-una vez vía ScheduleFiring)';
const FLIP_CLAUSE = 'target: Kestra via PKG-W1 adapter (not shipped)';
const FLIP_ENABLE_CLAUSE = 'flows created disabled: true · trigger-enable = approval item';

test.describe('PLAN-M4-01 · 06e runs', () => {
    test('renders real ScrapeRun rows with wired Inspect / Retry / Receipt controls', async ({ page }) => {
        const seen = await mockScraperApi(page);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=runs', { waitUntil: 'domcontentloaded' });

        const runs = page.locator('[data-scraper-surface="runs"]');
        await expect(runs.locator('[data-run-row="run-1"]')).toBeVisible({ timeout: 15_000 });
        await expect(runs.locator('[data-run-row="run-2"]')).toBeVisible();
        await expect(runs.locator('[data-run-status="succeeded"]')).toContainText('completado');
        await expect(runs.locator('[data-run-status="failed"]')).toContainText('fallido');

        // `Inspeccionar` polls the live audit feed for the run's task.
        await runs.locator('[data-run-inspect="run-1"]').click();
        await expect(page.locator('[data-audit-state="ready"]').first()).toBeVisible({ timeout: 15_000 });
        expect(hitPaths(seen, 'GET', /^\/scraper\/jobs\/job-1\/audit\/live$/)).toBe(true);

        // `Receipt` deep-links screen 15 (receipts/lineage) with the trace id.
        await expect(runs.locator('[data-run-receipt="run-1"]')).toHaveAttribute('href', '/admin/audit?trace=trace-abc-001');

        // `Export evidence` is honestly unwired (21 · O-31) — never a fake export.
        await expect(runs).toContainText('Exportar evidencia');
        await expect(runs.locator(`[data-honesty="${SPEC_ONLY}"]`)).toContainText(SPEC_ONLY);
        await expect(runs).toContainText('nuevo recibo · nunca un reintento silencioso');
    });

    test('Retry as new run re-starts via POST /scrape/start — a NEW receipt, never a silent retry', async ({ page }) => {
        const seen = await mockScraperApi(page);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=runs', { waitUntil: 'domcontentloaded' });

        await page.locator('[data-run-retry="run-1"]').click();
        await expect
            .poll(() => hitPaths(seen, 'POST', '/scrape/start'), { timeout: 15_000 })
            .toBe(true);
        const call = captured(seen, 'POST', '/scrape/start');
        expect(call, 'Retry must POST /scrape/start with the job record URLs').toBeTruthy();
        // URLs come from the SERVER job record — never invented client-side.
        expect(call?.body?.urls).toEqual(['https://shop.example/prices']);
    });

    test('the runs feed fails CLOSED with reason + retry, and retry re-attempts the real endpoint', async ({ page }) => {
        const opts: MockOpts = { failRuns: true };
        await mockScraperApi(page, opts);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=runs', { waitUntil: 'domcontentloaded' });

        const surface = page.locator('[data-scraper-surface="runs"] [data-surface-state="unavailable"]');
        await expect(surface).toBeVisible({ timeout: 15_000 });
        await expect(surface.locator('[data-surface-reason]')).toContainText('runs feed down');

        opts.failRuns = false;
        await surface.locator('[data-surface-retry="runs"]').click();
        await expect(page.locator('[data-run-row="run-1"]')).toBeVisible({ timeout: 15_000 });
    });
});

test.describe('PLAN-M4-01 · 06e schedules', () => {
    test('renders the scheduler FLIP honesty verbatim and the real-or-— next run cells', async ({ page }) => {
        await mockScraperApi(page);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=schedules', { waitUntil: 'domcontentloaded' });

        const schedules = page.locator('[data-scraper-surface="schedules"]');
        await expect(schedules.locator('[data-schedule-row="sch-1"]')).toBeVisible({ timeout: 15_000 });

        // Scheduler honesty FLIP — verbatim, all three clauses (lead ruling).
        await expect(page.locator('[data-scheduler-flip-line]').first()).toHaveText(FLIP_LINE);
        await expect(page.locator('[data-scheduler-clause]').first()).toHaveText(FLIP_CLAUSE);
        await expect(page.locator('[data-scheduler-enable-clause]')).toHaveText(FLIP_ENABLE_CLAUSE);

        // `next run` = the REAL next_fire_utc or `—` — never a fabricated time.
        await expect(schedules.locator('[data-schedule-row="sch-1"] [data-next-run]')).toHaveText('2026-12-17T03:00:00Z');
        await expect(schedules.locator('[data-schedule-row="sch-2"] [data-next-run]')).toHaveText('—');
        await expect(schedules.locator('[data-schedule-row="sch-3"] [data-next-run]')).toHaveText('—');
    });

    test('enable_approval renders its enum honestly — missing field degrades to no configurado', async ({ page }) => {
        await mockScraperApi(page);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=schedules', { waitUntil: 'domcontentloaded' });

        const schedules = page.locator('[data-scraper-surface="schedules"]');
        await expect(schedules.locator('[data-schedule-row="sch-3"]')).toBeVisible({ timeout: 15_000 });
        await expect(schedules.locator('[data-schedule-row="sch-3"] [data-enable-approval]')).toHaveText('aprobación pendiente (14)');
        await expect(schedules.locator('[data-schedule-row="sch-2"] [data-enable-approval]')).toHaveText('rechazado · nunca habilitado');
        await expect(schedules.locator('[data-schedule-row="sch-4"] [data-enable-approval]')).toHaveText('sin solicitud de habilitación');
        // The payload without the field degrades to `no configurado`, never a claim.
        await expect(schedules.locator('[data-schedule-row="sch-5"] [data-enable-approval="missing"]')).toHaveText(NOT_CONFIGURED);
    });

    test('the schedule form creates live and trigger-enable opens the ONE approval item (14)', async ({ page }) => {
        const seen = await mockScraperApi(page);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=schedules', { waitUntil: 'domcontentloaded' });

        const schedules = page.locator('[data-scraper-surface="schedules"]');
        await expect(schedules.locator('[data-schedule-form]')).toBeVisible({ timeout: 15_000 });

        await schedules.locator('[data-schedule-target]').selectOption('job-1');
        await schedules.locator('[data-schedule-cron]').fill('0 4 * * *');
        await schedules.locator('[data-schedule-tz]').fill('UTC');
        await schedules.locator('[data-enable-request]').check();
        await schedules.locator('[data-schedule-submit]').click();

        // Create hits the live CRUD surface with exactly the form contract.
        const create = captured(seen, 'POST', '/scraper/v2/schedules');
        expect(create, 'form must POST /scraper/v2/schedules').toBeTruthy();
        expect(create?.body).toMatchObject({ task_id: 'job-1', cron_expr: '0 4 * * *', timezone: 'UTC' });

        // Trigger-enable = approval item (14) — the enable REQUEST is a PUT
        // `enabled: true` that opens the approval, never an instant enable.
        await expect
            .poll(() => hitPaths(seen, 'PUT', '/scraper/v2/schedules/sch-new'), { timeout: 15_000 })
            .toBe(true);
        const enable = captured(seen, 'PUT', '/scraper/v2/schedules/sch-new');
        expect(enable, 'enable request must go through the approval-gated PUT').toBeTruthy();
        expect(enable?.body).toMatchObject({ enabled: true });
        await expect(schedules.locator('[data-schedule-message]'))
            .toContainText('La habilitación requiere aprobación humana (14)');
    });

    test('the per-row enable control is an approval request — a rejection never enables', async ({ page }) => {
        const seen = await mockScraperApi(page);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=schedules', { waitUntil: 'domcontentloaded' });

        const row = page.locator('[data-schedule-row="sch-2"]');
        await expect(row.locator('[data-schedule-enable="sch-2"]')).toBeVisible({ timeout: 15_000 });
        await expect(row).toContainText('Solicitar habilitación (aprobación humana)');

        await row.locator('[data-schedule-enable="sch-2"]').click();
        await expect
            .poll(() => hitPaths(seen, 'PUT', '/scraper/v2/schedules/sch-2'), { timeout: 15_000 })
            .toBe(true);
        const enable = captured(seen, 'PUT', '/scraper/v2/schedules/sch-2');
        expect(enable?.body).toMatchObject({ enabled: true });
        await expect(page.locator('[data-schedule-message]'))
            .toContainText('La habilitación requiere aprobación humana (14)');
        // Server truth is retained after the reload: still `rechazado · nunca habilitado`.
        await expect(page.locator('[data-schedule-row="sch-2"] [data-enable-approval]'))
            .toHaveText('rechazado · nunca habilitado', { timeout: 15_000 });
    });

    test('the firing ledger renders newest-slot-first rows and the exactly-once honesty', async ({ page }) => {
        const seen = await mockScraperApi(page);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=schedules', { waitUntil: 'domcontentloaded' });

        await page.locator('[data-schedule-firings="sch-1"]').click();
        const panel = page.locator('[data-firings-panel="sch-1"]');
        await expect(panel).toBeVisible({ timeout: 15_000 });
        expect(hitPaths(seen, 'GET', /^\/scraper\/v2\/schedules\/sch-1\/firings$/)).toBe(true);

        await expect(panel.locator('[data-firing-row]')).toHaveCount(2);
        // Newest claimed slot first, with honest null cells (`—`).
        await expect(panel.locator('[data-firing-row]').first()).toHaveAttribute('data-firing-row', '2026-12-16T03:00:00Z');
        await expect(panel.locator('[data-firing-status="fired"]')).toBeVisible();
        await expect(panel.locator('[data-firing-status="missed"]')).toBeVisible();
        await expect(panel).toContainText(FLIP_LINE);
    });

    test('Pause all schedules disables every enabled row through the live PUT', async ({ page }) => {
        const seen = await mockScraperApi(page);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=schedules', { waitUntil: 'domcontentloaded' });

        await expect(page.locator('[data-schedule-row="sch-1"]')).toBeVisible({ timeout: 15_000 });
        await page.locator('[data-pause-all]').click();

        // Only the enabled row (sch-1) is PUT-disabled; enabled state is never
        // flipped client-side without the server write.
        await expect
            .poll(() => seen.filter((c) => c.method === 'PUT' && c.path === '/scraper/v2/schedules/sch-1').length)
            .toBeGreaterThanOrEqual(1);
        const disable = captured(seen, 'PUT', '/scraper/v2/schedules/sch-1');
        expect(disable?.body).toMatchObject({ enabled: false });
    });

    test('the schedules feed fails CLOSED with reason + retry', async ({ page }) => {
        const opts: MockOpts = { failSchedules: true };
        await mockScraperApi(page, opts);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=schedules', { waitUntil: 'domcontentloaded' });

        const surface = page.locator('[data-scraper-surface="schedules"] [data-surface-state="unavailable"]');
        await expect(surface).toBeVisible({ timeout: 15_000 });
        await expect(surface.locator('[data-surface-reason]')).toContainText('schedules feed down');

        opts.failSchedules = false;
        await surface.locator('[data-surface-retry="schedules"]').click();
        await expect(page.locator('[data-schedule-row="sch-1"]')).toBeVisible({ timeout: 15_000 });
    });
});
