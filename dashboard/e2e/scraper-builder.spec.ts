// PLAN-M4-01 — 06d Workflow Builder e2e — THE Save authority (O-37).
//
// Contract under test:
//   · `Guardar workflow` is the ONE persistence control (O-37): a new draft
//     saves via `POST /scraper/v2/workflows`, a hydrated draft via
//     `PUT /scraper/v2/workflows/{id}` — exactly one write, never both;
//   · steps serialize with their honest execution scope (`executes` for
//     navigate/extract, `stored-only` for the stored actions) and each row
//     renders its `ejecuta hoy` / `guardado (no se ejecuta hoy)` badge;
//   · `Validar workflow` renders the real validate verdict (fail-closed);
//   · `Ejecutar borrador` crosses the J4 gate — it opens ONE approval item
//     (14) and NEVER sends `POST /scrape/start` (captured and asserted);
//   · clipboard-only Export JSON and the Schedule/Output/Anti-bot panels keep
//     their honesty labels (`spec-only · gap`, `solo humano`, 21 (O-31)).
//
// All /v1 traffic is mocked field-for-field from real backend shapes.

import { test, expect } from '@playwright/test';
import {
    mockScraperApi,
    seedSession,
    captured,
    hitPaths,
} from './scraper-fixtures';

const SPEC_ONLY = 'spec-only · gap';
const HUMAN_ONLY = 'solo humano';

test.describe('PLAN-M4-01 · 06d builder — Save authority (O-37)', () => {
    test('Guardar workflow creates via POST /scraper/v2/workflows with execution-scoped steps', async ({ page }) => {
        const seen = await mockScraperApi(page);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=templates', { waitUntil: 'domcontentloaded' });

        // 06b → 06d: load the template's typed steps into the builder.
        await page.locator('[data-template-load-builder="tpl-1"]').click();
        await expect(page.locator('[data-scraper-surface="builder"]')).toBeVisible({ timeout: 15_000 });

        await page.locator('[data-save-workflow]').click();
        const saved = page.locator('[data-saved-workflow-id="wf-new"]');
        await expect(saved).toBeVisible({ timeout: 15_000 });
        await expect(page.locator('[data-builder-state]')).toContainText('Workflow guardado');

        const call = captured(seen, 'POST', '/scraper/v2/workflows');
        expect(call, 'Save must POST /scraper/v2/workflows').toBeTruthy();
        expect(call?.body?.name).toBe('Precios E-commerce (copy)');
        const steps = call?.body?.steps as Array<Record<string, unknown>>;
        expect(steps).toHaveLength(2);
        expect(steps[0]).toMatchObject({ action: 'navigate', execution_scope: 'executes' });
        expect(steps[1]).toMatchObject({ action: 'extract', execution_scope: 'executes' });
    });

    test('a hydrated draft saves via PUT — exactly one write to the ONE Save authority', async ({ page }) => {
        const seen = await mockScraperApi(page);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=builder&edit=wf-1', { waitUntil: 'domcontentloaded' });

        await expect(page.locator('[data-saved-workflow-id="wf-1"]')).toBeVisible({ timeout: 15_000 });

        // Execution-scope honesty on every step row (06d §10).
        await expect(page.locator('[data-step-scope="executes"]')).toHaveCount(2);
        await expect(page.locator('[data-step-scope="stored"]')).toHaveCount(1);
        await expect(page.locator('[data-scraper-surface="builder"]')).toContainText('ejecuta hoy');
        await expect(page.locator('[data-scraper-surface="builder"]')).toContainText('guardado (no se ejecuta hoy)');

        await page.locator('[data-save-workflow]').click();
        await expect(page.locator('[data-builder-state]')).toContainText('Workflow guardado', { timeout: 15_000 });

        const put = captured(seen, 'PUT', '/scraper/v2/workflows/wf-1');
        expect(put, 'hydrated draft must save via PUT').toBeTruthy();
        const steps = put?.body?.steps as Array<Record<string, unknown>>;
        expect(steps[0]).toMatchObject({ action: 'navigate', execution_scope: 'executes' });
        expect(steps[1]).toMatchObject({ action: 'click', execution_scope: 'stored-only' });
        expect(steps[2]).toMatchObject({ action: 'extract', execution_scope: 'executes' });

        // ONE authority: the PUT is the only workflow write.
        const writes = seen.filter((c) => c.method !== 'GET' && c.path.startsWith('/scraper/v2/workflows'));
        expect(writes.map((c) => `${c.method} ${c.path}`)).toEqual(['PUT /scraper/v2/workflows/wf-1']);
    });

    test('Validar workflow renders the real verdict (fail-closed)', async ({ page }) => {
        const seen = await mockScraperApi(page);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=builder&edit=wf-1', { waitUntil: 'domcontentloaded' });

        await page.locator('[data-validate-workflow]').click();
        await expect(page.locator('[data-validate-verdict="ok"]')).toHaveText('validate OK', { timeout: 15_000 });
        expect(hitPaths(seen, 'GET', '/scraper/templates/validate')).toBe(true);
    });

    test('Ejecutar borrador crosses the J4 gate — one approval item, never POST /scrape/start', async ({ page }) => {
        const seen = await mockScraperApi(page);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=builder&edit=wf-1', { waitUntil: 'domcontentloaded' });

        await expect(page.locator('[data-scraper-surface="builder"]')).toContainText('Run draft exige aprobación humana (J4)');
        await page.locator('[data-run-draft]').click();

        await expect(page.locator('[data-run-draft-message]')).toHaveText('pending-approval · cola 14', { timeout: 15_000 });
        const gate = captured(seen, 'POST', '/approvals');
        expect(gate, 'Run draft must open the approvals queue').toBeTruthy();
        expect(gate?.body?.request_type).toBe('action_execution');
        expect(gate?.body?.resource_type).toBe('scraper.workflow.run_draft');
        expect((gate?.body?.metadata as Record<string, unknown>)?.gate).toContain('J4');

        // The gate is real: nothing ever touched the run surface.
        expect(seen.some((c) => c.path === '/scrape/start')).toBe(false);
    });

    test('clipboard Export JSON and the panels keep their honesty labels', async ({ page }) => {
        await mockScraperApi(page);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=builder&edit=wf-1', { waitUntil: 'domcontentloaded' });

        const builder = page.locator('[data-scraper-surface="builder"]');
        await expect(builder).toBeVisible({ timeout: 15_000 });

        // Export JSON is clipboard-only today — labeled, never claimed as export.
        await expect(builder).toContainText('Export JSON es clipboard-only hoy');

        // Output panel: config rows only — execution is 21's export contract (O-31).
        const gaps = builder.locator(`[data-honesty="${SPEC_ONLY}"]`);
        await expect(gaps.first()).toBeVisible();
        await expect(builder).toContainText('21 (O-31)');

        // Anti-bot: stealth/proxy/fingerprint are human-only and unwired (PLAN-M4-03).
        await expect(builder.locator(`[data-human-only="${HUMAN_ONLY}"]`)).toBeVisible();
    });
});
