// VOY-ARCH-LAW-00 (PLAN-GOV-09 · P0-C) — no tenant is ever invented.
//
// Before the law (honest pre-fix record):
//   · `lib/auth.ts` `resolveTokenTenant()` answered `getJwtTenant() ?? 'default'`
//     — a token with no `tenant_id` claim was silently RESOLVED to a fabricated
//     `default` tenant (rendered in the binding chip and stamped on denial
//     records as if the server had said so);
//   · `views/view-governance.ts` rendered `${this.catalogSchema || 'default'}` —
//     an unset wire schema displayed as an invented `default`.
// The law: a missing tenant resolves to the named refusal `unavailable` (never
// a value), a session with no tenant claim stays UNBOUND (requests carry no
// `X-Tenant-ID`, the server refuses with a named reason), and `default`
// renders ONLY when a wire value says so.
//
// All `/v1` traffic is mocked (`law00-fixtures.ts`) — honesty + wiring
// assertions.

import { test, expect } from '@playwright/test';
import { mockLaw00Api, seedSession, principal } from './law00-fixtures';

test.describe('VOY-ARCH-LAW-00 — tenant honesty (FE)', () => {
    test('a tenant-less session renders the named refusal `unavailable`, never `default`', async ({ page }) => {
        // Authenticated session, token NOT JWT-shaped (no tenant claim) and a
        // principal with NO tenant_id — nothing anywhere states a tenant.
        await seedSession(page, { principal: principal() });
        const seen = await mockLaw00Api(page);
        await page.goto('/admin/dashboards', { waitUntil: 'domcontentloaded' });

        const chip = page.locator('voyant-tenant-chip');
        await expect(chip).toBeVisible();
        await chip.locator('button.voyant-tenant-chip-toggle').click();

        // The JWT tenant row renders the NAMED REFUSAL `unavailable` — the
        // fabricated `default` is gone from the wire truth.
        await expect(chip.locator('.voyant-id-chip[title="unavailable"]')).toBeVisible();
        await expect(chip.locator('.voyant-id-chip[title="default"]')).toHaveCount(0);
        await expect(chip).not.toContainText('default');

        // No binding was fabricated: the bound row is the honest empty marker.
        await expect(chip.locator('span.voyant-mono:text-is("—")')).toBeVisible();

        // And no request carries an invented tenant header (fail-closed seam:
        // unbound requests go WITHOUT X-Tenant-ID; the server adjudicates).
        await expect.poll(() => seen.some((c) => c.path === '/dashboards')).toBe(true);
        expect(seen.filter((c) => c.tenantHeader !== null)).toEqual([]);
    });

    test('a genuine tenant claim renders and binds verbatim (a label travels only from its source)', async ({ page }) => {
        // JWT-shaped token WITH a tenant claim, principal agreeing.
        await seedSession(page, { jwtTenant: 'acme-42', principal: principal({ tenantId: 'acme-42' }) });
        const seen = await mockLaw00Api(page);
        await page.goto('/admin/dashboards', { waitUntil: 'domcontentloaded' });

        const chip = page.locator('voyant-tenant-chip');
        await expect(chip).toBeVisible();
        await chip.locator('button.voyant-tenant-chip-toggle').click();

        // The claim value renders verbatim; `default` appears nowhere — the
        // only tenant values on screen are ones a source actually stated.
        await expect(chip.locator('.voyant-id-chip[title="acme-42"]').first()).toBeVisible();
        await expect(chip).not.toContainText('default');

        // The bound header is the same genuine tenant (wiring sanity: the
        // X-Tenant-ID seam carries the real claim, never a substitute).
        await expect.poll(() => seen.some((c) => c.path === '/dashboards')).toBe(true);
        const dashCalls = seen.filter((c) => c.path === '/dashboards');
        expect(dashCalls.length).toBeGreaterThan(0);
        expect(dashCalls.every((c) => c.tenantHeader === 'acme-42')).toBe(true);
    });

    test('the governance catalog renders `—` when the wire schema is unset', async ({ page }) => {
        // `GET /sql/tables` serves NO schema value (apps/sql/api.py shape).
        await seedSession(page, { principal: principal({ tenantId: 'acme-42' }) });
        const seen = await mockLaw00Api(page, { sqlSchema: '' });
        await page.goto('/admin/governance', { waitUntil: 'domcontentloaded' });

        await page.getByRole('tab', { name: 'Catálogo' }).click();

        // The schema label is the wire value or the honest empty marker —
        // never an invented `default`.
        await expect(page.locator('main span.font-mono:text-is("—")')).toBeVisible();
        await expect(page.locator('main span.font-mono:text-is("default")')).toHaveCount(0);
        await expect(page.locator('#catalog-schema-input')).toHaveValue('');

        // And the query sent no invented schema either.
        expect(seen.find((c) => c.path === '/sql/tables')?.query ?? '').not.toContain('schema=');
    });

    test('the governance catalog renders `default` ONLY when the wire value says so', async ({ page }) => {
        // Same surface, but the WIRE answers `schema: "default"` — now (and
        // only now) the label is `default`, source-attributed.
        await seedSession(page, { principal: principal({ tenantId: 'acme-42' }) });
        await mockLaw00Api(page, { sqlSchema: 'default' });
        await page.goto('/admin/governance', { waitUntil: 'domcontentloaded' });

        await page.getByRole('tab', { name: 'Catálogo' }).click();

        await expect(page.locator('main span.font-mono:text-is("default")')).toBeVisible();
    });
});
