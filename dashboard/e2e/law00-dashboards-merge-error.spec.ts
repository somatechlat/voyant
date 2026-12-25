// VOY-ARCH-LAW-00 (PLAN-GOV-09 · P0-C) — the widget-config merge failure is
// SURFACED, never swallowed.
//
// Before the law (honest pre-fix record): the five structured field editors in
// `view-dashboards.ts` merged into the Config JSON inside `catch {}` — when the
// Config JSON was not valid JSON the field edit silently did NOTHING (no
// error state, no banner; the user typed into a void). The law: the failure
// fails visibly — a per-surface error banner names the failure and what to do
// next (error grammar §5), the edit is honestly NOT applied, and a later
// successful merge clears the error state.
//
// All `/v1` traffic is mocked (`law00-fixtures.ts`) — UI-wiring + honesty
// assertions.

import { test, expect } from '@playwright/test';
import { mockLaw00Api, seedSession, principal } from './law00-fixtures';

test.describe('VOY-ARCH-LAW-00 — widget config merge failures render, never swallow', () => {
    test('an unmergeable Config JSON edit renders the named error banner and applies nothing', async ({ page }) => {
        await seedSession(page, { principal: principal({ tenantId: 'acme-42' }) });
        await mockLaw00Api(page);
        await page.goto('/admin/dashboards', { waitUntil: 'domcontentloaded' });

        // List → detail → editor → the chart widget's config panel.
        await page.getByRole('button', { name: 'Dashboard: Ops Overview' }).click();
        await page.getByRole('button', { name: 'Open Editor' }).click();
        await page.locator('button[title="Configure"]').click();

        const dialog = page.getByRole('dialog', { name: 'Configure widget' });
        await expect(dialog).toBeVisible();

        // Break the Config JSON, then edit a structured field against it.
        const configJson = dialog.locator('textarea');
        await configJson.fill('this is not JSON {');
        await dialog.locator('input[placeholder="SQL query or endpoint URL"]').fill('SELECT 2');

        // The swallowed failure is now VISIBLE: a per-surface error state with
        // the named failure + what to do next (never a silent no-op).
        const banner = dialog.getByRole('alert');
        await expect(banner).toBeVisible();
        await expect(banner).toContainText('Config JSON is invalid');
        await expect(banner).toContainText('was not applied');
        await expect(banner).toContainText('Fix the Config JSON');

        // Fail-closed honesty: the edit was NOT applied and no merged config
        // was fabricated over the invalid JSON.
        await expect(configJson).toHaveValue('this is not JSON {');
    });

    test('a successful merge clears the error state (recovery is honest too)', async ({ page }) => {
        await seedSession(page, { principal: principal({ tenantId: 'acme-42' }) });
        await mockLaw00Api(page);
        await page.goto('/admin/dashboards', { waitUntil: 'domcontentloaded' });

        await page.getByRole('button', { name: 'Dashboard: Ops Overview' }).click();
        await page.getByRole('button', { name: 'Open Editor' }).click();
        await page.locator('button[title="Configure"]').click();

        const dialog = page.getByRole('dialog', { name: 'Configure widget' });
        const configJson = dialog.locator('textarea');
        const dataSource = dialog.locator('input[placeholder="SQL query or endpoint URL"]');

        // Surface the failure first.
        await configJson.fill('not json');
        await dataSource.fill('SELECT 2');
        await expect(dialog.getByRole('alert')).toBeVisible();

        // Fix the Config JSON and edit again — the merge succeeds and the
        // error state clears (no stale banner; the merged value is real).
        await configJson.fill('{"dataSource":"SELECT 1","chartType":"bar"}');
        await dataSource.fill('SELECT 2');
        await expect(dialog.getByRole('alert')).toHaveCount(0);
        await expect(configJson).toHaveValue('{"dataSource":"SELECT 2","chartType":"bar"}');
    });

    test('the error banner is an unavailable/error state, not substituted data', async ({ page }) => {
        await seedSession(page, { principal: principal({ tenantId: 'acme-42' }) });
        await mockLaw00Api(page);
        await page.goto('/admin/dashboards', { waitUntil: 'domcontentloaded' });

        await page.getByRole('button', { name: 'Dashboard: Ops Overview' }).click();
        await page.getByRole('button', { name: 'Open Editor' }).click();
        await page.locator('button[title="Configure"]').click();

        const dialog = page.getByRole('dialog', { name: 'Configure widget' });
        await dialog.locator('textarea').fill('broken');
        await dialog.locator('input[placeholder="SQL query or endpoint URL"]').fill('SELECT 2');

        // Exactly ONE banner (the per-surface state), reachable by
        // assistive tech (`role="alert"`), and it never claims the edit landed.
        const banners = dialog.locator('[role="alert"]');
        await expect(banners).toHaveCount(1);
        await expect(banners).not.toContainText('saved');
    });
});
