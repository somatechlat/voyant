// PLAN-M4-01 — 06c Web Agent workspace e2e (dual-drive, decision law).
//
// Contract under test:
//   · the composer drafts through ONE of the two REAL lanes (VOY-UIUX-D-01):
//     (a) the intent engine `POST /intent/intent/query` — plan-only: the body
//     NEVER carries `execute` (O-11 governs execution) — and (b) the
//     deterministic generator `voyant.scraper.ai.generate` via the live MCP
//     gateway (zero LLM). Each draft carries its provenance lane chip and the
//     model is labeled `LLM (configurable, System Settings)` — never branded
//     (D-02, asserted);
//   · the proposed workflow renders typed steps with honest execution-scope
//     badges (`ejecuta hoy` / `guardado (no se ejecuta hoy)`);
//   · CHECKS carry their `[inferred]` / `no history` honesty and the
//     scheduler FLIP line verbatim;
//   · the decision bar is a J4 gate: `Aprobar y ejecutar` opens the ONE
//     approval item (14) and NEVER sends `POST /scrape/start`; the workspace
//     never approves its own request (REJECT-SELF, AC-AG-003 — asserted
//     verbatim); `Rechazar` retains the draft as evidence;
//   · credential binding is human-only and masked (09 §6 · PLAN-M4-03);
//   · plan failure fails CLOSED with reason + retry (06c §6).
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
const HUMAN_ONLY = 'solo humano';
const FLIP_LINE = 'implementado · runner en repo (SchedulerRunner.tick · exactamente-una vez vía ScheduleFiring)';
const FLIP_CLAUSE = 'target: Kestra via PKG-W1 adapter (not shipped)';
const REJECT_SELF = 'REJECT-SELF: quien solicita nunca aprueba su propia solicitud (AC-AG-003)';

/** D-02: zero model-brand strings anywhere in the workspace. */
const MODEL_BRANDS = ['gpt', 'claude', 'gemini', 'llama', 'mistral', 'deepseek', 'anthropic', 'openai', 'qwen', 'kimi'];

test.describe('PLAN-M4-01 · 06c web agent — dual-drive lanes', () => {
    test('lane A: the intent engine plans through POST /intent/intent/query — plan-only, never execute', async ({ page }) => {
        const seen = await mockScraperApi(page);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=agent', { waitUntil: 'domcontentloaded' });

        await page.locator('[data-agent-statement]').fill('Extrae los precios de shop.example');
        await page.locator('[data-generate-plan]').click();

        await expect(page.locator('[data-plan-step="1"]')).toBeVisible({ timeout: 15_000 });
        await expect(page.locator('[data-plan-step="2"]')).toBeVisible();

        const call = captured(seen, 'POST', '/intent/intent/query');
        expect(call?.body?.intent).toBe('Extrae los precios de shop.example');
        expect(call?.body, 'plan-only lane never sends execute').not.toHaveProperty('execute');

        // Provenance chip: the lanes are never conflated in claims (D-02/D-01).
        await expect(page.locator('[data-provenance-lane]').first()).toContainText('intent engine (LLM-planned)');

        // The matched-template seam runs the deterministic matcher on the
        // plan's real URL (voyant.scraper.ai.match(url) — zero LLM).
        await expect
            .poll(() => hitPaths(seen, 'POST', '/mcp-gateway/tools/call'), { timeout: 15_000 })
            .toBe(true);
        const match = captured(seen, 'POST', '/mcp-gateway/tools/call');
        expect(match?.body?.name).toBe('voyant.scraper.ai.match');
        expect((match?.body?.arguments as Record<string, unknown>)?.url).toBe('https://shop.example/prices');
    });

    test('lane B: the deterministic generator drafts via the live MCP gateway with its real tool contract', async ({ page }) => {
        const seen = await mockScraperApi(page);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=agent', { waitUntil: 'domcontentloaded' });

        await page.locator('[data-agent-statement]').fill('Precios shop.example');
        await page.locator('[data-generate-plan-det]').click();

        // Real tool contract: argument `description`, steps in generated_config.workflow.
        const call = captured(seen, 'POST', '/mcp-gateway/tools/call');
        expect(call?.body?.name).toBe('voyant.scraper.ai.generate');
        expect((call?.body?.arguments as Record<string, unknown>)?.description).toBe('Precios shop.example');

        await expect(page.locator('[data-plan-step="3"]')).toBeVisible({ timeout: 15_000 });
        await expect(page.locator('[data-provenance-lane]').first()).toContainText('deterministic generator (zero LLM)');

        // Typed steps with honest execution-scope badges (06d §10 vocabulary).
        await expect(page.locator('[data-workflow-step="1"]')).toContainText('ejecuta hoy');
        await expect(page.locator('[data-workflow-step="2"]')).toContainText('guardado (no se ejecuta hoy)');

        // The model is labeled generic (System Settings) — never branded (D-02).
        await expect(page.locator('[data-scraper-surface="agent"]')).toContainText('LLM (configurable, System Settings)');
        const text = (await page.locator('[data-scraper-surface="agent"]').innerText()).toLowerCase();
        for (const brand of MODEL_BRANDS) {
            expect(text, `06c must not brand a model (${brand})`).not.toContain(brand);
        }
    });

    test('CHECKS carry their honesty vocabulary and the scheduler FLIP verbatim', async ({ page }) => {
        await mockScraperApi(page);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=agent', { waitUntil: 'domcontentloaded' });

        await page.locator('[data-agent-statement]').fill('Extrae los precios de shop.example');
        await page.locator('[data-generate-plan]').click();
        await expect(page.locator('[data-plan-step="1"]')).toBeVisible({ timeout: 15_000 });

        const checks = page.locator('[data-agent-checks]');
        await expect(checks.locator('[data-check="cost"]')).toContainText('no history');
        await expect(checks.locator('[data-check="robots"]')).toContainText('[inferred]');
        await expect(checks.locator('[data-check="unattended"]')).toContainText('agenda no asistida → aprobación requerida (J4)');
        await expect(checks.locator('[data-check="schedule"]')).toContainText(FLIP_LINE);
        await expect(checks.locator('[data-check="schedule-clause"]')).toHaveText(FLIP_CLAUSE);
        await expect(checks.locator('[data-check="validate"]')).toContainText('validate OK');
    });

    test('the decision bar is a J4 gate: REJECT-SELF verbatim and approve never runs', async ({ page }) => {
        const seen = await mockScraperApi(page);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=agent', { waitUntil: 'domcontentloaded' });

        await page.locator('[data-agent-statement]').fill('Extrae los precios de shop.example');
        await page.locator('[data-generate-plan]').click();
        await expect(page.locator('[data-plan-step="1"]')).toBeVisible({ timeout: 15_000 });

        // The law renders verbatim on the decision surface.
        await expect(page.locator('[data-reject-self]')).toHaveText(REJECT_SELF);

        // `Aprobar y ejecutar` opens the ONE approval item — never a direct run.
        await page.locator('[data-approve-run]').click();
        await expect(page.locator('[data-decision-message]')).toHaveText('pending-approval · cola 14', { timeout: 15_000 });
        const gate = captured(seen, 'POST', '/approvals');
        expect(gate, 'the approve control must open the approvals queue').toBeTruthy();
        expect(gate?.body?.request_type).toBe('action_execution');
        expect(gate?.body?.resource_type).toBe('scraper.workflow.run_draft');
        expect((gate?.body?.metadata as Record<string, unknown>)?.source).toBe('06c');
        expect(seen.some((c) => c.path === '/scrape/start'), 'J4 gate: never POST /scrape/start from 06c').toBe(false);

        // `Rechazar` retains the draft as evidence (never destroyed).
        await page.locator('[data-reject-draft]').click();
        await expect(page.locator('[data-decision-state="rejected"]')).toContainText('draft retained as evidence');
        await expect(page.locator('[data-plan-step="1"]')).toBeVisible();
    });

    test('Enmendar replaces the draft steps and keeps the typed-step surface', async ({ page }) => {
        await mockScraperApi(page);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=agent', { waitUntil: 'domcontentloaded' });

        await page.locator('[data-agent-statement]').fill('Extrae los precios de shop.example');
        await page.locator('[data-generate-plan]').click();
        await expect(page.locator('[data-plan-step="1"]')).toBeVisible({ timeout: 15_000 });

        await page.locator('[data-amend]').click();
        await page.locator('[data-agent-workflow] textarea').fill('Paso enmendado uno\nPaso enmendado dos');
        await page.locator('[data-amend-apply]').click();

        await expect(page.locator('[data-plan-step="1"]')).toHaveText('Paso enmendado uno', { timeout: 15_000 });
        await expect(page.locator('[data-plan-step="2"]')).toHaveText('Paso enmendado dos');
    });

    test('credential binding is human-only, masked and unwired (09 §6 · PLAN-M4-03)', async ({ page }) => {
        await mockScraperApi(page);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=agent', { waitUntil: 'domcontentloaded' });

        await page.locator('[data-bind-credentials]').click();
        const modal = page.locator('[data-credentials-modal]');
        await expect(modal).toBeVisible({ timeout: 15_000 });
        await expect(modal.locator(`[data-human-only="${HUMAN_ONLY}"]`)).toBeVisible();
        await expect(modal.locator(`[data-honesty="${SPEC_ONLY}"]`)).toContainText(SPEC_ONLY);
        await expect(modal).toContainText('los valores nunca se muestran ni se delegan al agente');
        // The secret field is masked AND inert — never delegated to the agent.
        await expect(modal.locator('input[type="password"]')).toBeDisabled();
    });

    test('plan failure fails CLOSED with reason + retry — never an empty draft presented as success', async ({ page }) => {
        const opts: MockOpts = { intentDown: true };
        const seen = await mockScraperApi(page, opts);
        await seedSession(page);
        await page.goto('/admin/scraper?tab=agent', { waitUntil: 'domcontentloaded' });

        await page.locator('[data-agent-statement]').fill('Extrae los precios de shop.example');
        await page.locator('[data-generate-plan]').click();

        const failed = page.locator('[data-plan-state="failed"]');
        await expect(failed).toBeVisible({ timeout: 15_000 });
        await expect(failed).toContainText('El motor de intención falló');
        await expect(failed).toContainText('intent engine unavailable');
        await expect(page.locator('[data-plan-steps]')).toHaveCount(0);

        // The retry re-attempts the REAL endpoint once the engine recovers.
        opts.intentDown = false;
        await page.locator('[data-plan-retry]').click();
        await expect(page.locator('[data-plan-step="1"]')).toBeVisible({ timeout: 15_000 });
        expect(seen.filter((c) => c.method === 'POST' && c.path === '/intent/intent/query').length)
            .toBeGreaterThanOrEqual(2);
    });
});
