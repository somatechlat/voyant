// PLAN-M4-01 — 06b Template gallery e2e.
//
// Contract under test:
//   · the gallery renders the LIVE `GET /scraper/templates` catalog and the
//     card controls are wired: `Preview` → `GET /templates/{id}/preview`
//     (read-only), `Validar ahora` → `GET /templates/validate`, `Publicar` →
//     the ONE approvals queue (14 · O-11), `Editar workflow → 06d` deep-link;
//   · an empty catalog renders the honest seed-gap state — the gallery NEVER
//     fabricates templates (AC-06B-006);
//   · template CRUD has NO REST surface: `crear / editar / eliminar` render
//     `spec-only · gap` and the documented path is the MCP tool — asserted by
//     capturing that NO create/update/delete request is ever sent;
//   · preview failure fails CLOSED with reason + retry (SR-08).
//
// All /v1 traffic is mocked field-for-field from real backend shapes.

import { test, expect } from '@playwright/test';
import {
    mockScraperApi,
    seedSession,
    quietShellChrome,
    captured,
    hitPaths,
    type MockOpts,
} from './scraper-fixtures';

const SPEC_ONLY = 'spec-only · gap';

test.describe('PLAN-M4-01 · 06b template gallery', () => {
    test('renders the live catalog with wired Preview / Validar / Publicar / Editar controls', async ({ page }) => {
        const seen = await mockScraperApi(page);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=templates', { waitUntil: 'domcontentloaded' });

        const gallery = page.locator('[data-scraper-surface="templates"]');
        await expect(gallery).toBeVisible({ timeout: 15_000 });
        await expect(gallery.locator('[data-template-preview="tpl-1"]')).toBeVisible();
        await expect(gallery.locator('[data-template-preview="tpl-2"]')).toBeVisible();
        expect(hitPaths(seen, 'GET', '/scraper/templates')).toBe(true);

        // `Validar ahora` → real verdict from GET /scraper/templates/validate.
        await gallery.locator('[data-validate-now]').click();
        await expect(gallery.locator('[data-validate-result]')).toContainText('total_definitions', { timeout: 15_000 });
        expect(hitPaths(seen, 'GET', '/scraper/templates/validate')).toBe(true);

        // `Preview` → GET /scraper/templates/{id}/preview (read-only, live).
        await gallery.locator('[data-template-preview="tpl-1"]').click();
        const preview = page.locator('[data-preview-state="ready"]');
        await expect(preview).toBeVisible({ timeout: 15_000 });
        const previewCall = captured(seen, 'GET', /^\/scraper\/templates\/tpl-1\/preview$/);
        expect(previewCall, 'Preview must hit GET /scraper/templates/tpl-1/preview').toBeTruthy();
    });

    test('Publicar opens the ONE approvals queue item — never an instant catalog write', async ({ page }) => {
        const seen = await mockScraperApi(page);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=templates', { waitUntil: 'domcontentloaded' });

        await page.locator('[data-template-publish="tpl-1"]').click();
        await expect(page.locator('[data-publish-state]')).toHaveText('pending-approval · cola 14', { timeout: 15_000 });

        const call = captured(seen, 'POST', '/approvals');
        expect(call, 'Publicar must POST /approvals').toBeTruthy();
        expect(call?.body?.request_type).toBe('action_execution');
        expect(call?.body?.resource_type).toBe('scraper.template.publish');
        expect(call?.body?.resource_id).toBe('tpl-1');

        // And it is NOT a template write (CRUD has no REST surface).
        expect(seen.some((c) => c.method === 'POST' && c.path.startsWith('/scraper/templates/'))).toBe(false);
    });

    test('Editar workflow → 06d deep-links the builder and loads the template steps (O-37)', async ({ page }) => {
        await mockScraperApi(page);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=templates', { waitUntil: 'domcontentloaded' });

        await page.locator('[data-edit-workflow="tpl-1"]').click();
        await expect(page).toHaveURL(/\?tab=builder/);
        await expect(page.locator('[data-scraper-surface="builder"]')).toBeVisible({ timeout: 15_000 });

        // The load-into-builder seam carries the template's typed steps, each
        // with its honest execution scope badge.
        await page.goto('/admin/scraper?tab=templates', { waitUntil: 'domcontentloaded' });
        await page.locator('[data-template-load-builder="tpl-1"]').click();
        await expect(page.locator('[data-scraper-surface="builder"]')).toBeVisible({ timeout: 15_000 });
        await expect(page.locator('[data-step-scope="executes"]')).toHaveCount(2);
    });

    test('an empty catalog renders the honest seed-gap state — the gallery never fabricates templates', async ({ page }) => {
        await mockScraperApi(page, { emptyTemplates: true });
        await seedSession(page);
        await page.goto('/admin/scraper?tab=templates', { waitUntil: 'domcontentloaded' });

        const empty = page.locator('[data-templates-empty="catalog"]');
        await expect(empty).toBeVisible({ timeout: 15_000 });
        await expect(empty).toContainText('El catálogo está vacío en esta instalación');
        await expect(empty).toContainText('La galería nunca fabrica plantillas');
        await expect(page.locator('[data-templates-grid] [data-template-preview]')).toHaveCount(0);
    });

    test('template CRUD renders spec-only · gap and no create/update/delete request is ever sent', async ({ page }) => {
        const seen = await mockScraperApi(page);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=templates', { waitUntil: 'domcontentloaded' });

        const gap = page.locator('[data-scraper-surface="templates"] [data-honesty="spec-only · gap"]').first();
        await expect(gap).toBeVisible({ timeout: 15_000 });
        await expect(gap).toContainText('crear / editar / eliminar plantilla no tienen superficie REST');
        await expect(page.locator('[data-scraper-surface="templates"]')).toContainText(SPEC_ONLY);

        // Exercise every wired control, then prove none of them wrote a template.
        await page.locator('[data-validate-now]').click();
        await page.locator('[data-template-publish="tpl-1"]').click();
        const writes = seen.filter((c) =>
            (c.method === 'POST' || c.method === 'PUT' || c.method === 'DELETE') && c.path.startsWith('/scraper/templates'));
        expect(writes, `template CRUD must never hit REST: ${JSON.stringify(writes)}`).toEqual([]);
    });

    test('preview failure fails CLOSED with reason + retry, and the retry re-attempts the real endpoint', async ({ page }) => {
        const opts: MockOpts = { failPreview: true };
        const seen = await mockScraperApi(page, opts);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=templates', { waitUntil: 'domcontentloaded' });
        // The global agent FAB floats over the right-docked panel (not under test).
        await quietShellChrome(page);

        await page.locator('[data-template-preview="tpl-1"]').click();
        const unavailable = page.locator('[data-preview-state="unavailable"]');
        await expect(unavailable).toBeVisible({ timeout: 15_000 });
        await expect(unavailable).toContainText('Vista previa no disponible');

        // The retry re-attempts the REAL endpoint once the feed recovers.
        opts.failPreview = false;
        await page.locator('[data-preview-retry]').click();
        await expect(page.locator('[data-preview-state="ready"]')).toBeVisible({ timeout: 15_000 });
        expect(seen.filter((c) => c.method === 'GET' && /^\/scraper\/templates\/tpl-1\/preview$/.test(c.path)).length)
            .toBeGreaterThanOrEqual(2);
    });

    test('gallery feed failure fails CLOSED with reason + retry — never a silent empty catalog', async ({ page }) => {
        const opts: MockOpts = { failTemplates: true };
        const seen = await mockScraperApi(page, opts);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=templates', { waitUntil: 'domcontentloaded' });

        const surface = page.locator('[data-scraper-surface="templates"] [data-surface-state="unavailable"]');
        await expect(surface).toBeVisible({ timeout: 15_000 });
        await expect(surface.locator('[data-surface-reason]')).toContainText('templates feed down');
        // A dead feed is `unavailable`, never the honest-empty catalog state.
        await expect(page.locator('[data-templates-empty="catalog"]')).toHaveCount(0);

        // The retry re-attempts the REAL endpoint once the feed recovers.
        opts.failTemplates = false;
        await surface.locator('[data-surface-retry="templates"]').click();
        await expect(page.locator('[data-templates-grid] [data-template-preview="tpl-1"]').first())
            .toBeVisible({ timeout: 15_000 });
        expect(seen.filter((c) => c.method === 'GET' && c.path === '/scraper/templates').length)
            .toBeGreaterThanOrEqual(2);
    });

    test('search with no match renders the honest no-match state', async ({ page }) => {
        await mockScraperApi(page);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=templates', { waitUntil: 'domcontentloaded' });

        await expect(page.locator('[data-templates-grid] [data-template-preview]').first()).toBeVisible({ timeout: 15_000 });
        await page.locator('[role="search"] input.voyant-input').fill('zzzz-no-match');
        await expect(page.locator('[data-templates-empty="search"]')).toBeVisible({ timeout: 15_000 });
    });
});
