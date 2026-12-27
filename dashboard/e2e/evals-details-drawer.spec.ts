import { test, expect, type Page } from '@playwright/test';

/**
 * Screen 08 · CRUCIBLE eval-run details drawer (Phase 1.4 · AC-08-002).
 *
 * The drawer renders the REAL result JSON from `GET /evals/runs/{id}/metrics`
 * — per-case input, expected, actual output, score, verdict and the evaluator
 * details JSON (judge reasoning + verdict) — and a missing verdict renders
 * `not-evaluated`, never `PASS`. All `/v1` traffic is mocked with the real
 * backend shapes (the API serializer contract asserted by the live node).
 */

const SUITE = {
    id: 'suite-1',
    name: 'agent-guardrails-v3',
    description: 'Fixture suite',
    tags: [],
    metadata: {},
    tenant_id: 'tenant-e2e',
    test_case_count: 2,
    evaluator_count: 1,
    created_at: '2026-12-20T09:00:00Z',
    updated_at: '2026-12-20T09:00:00Z',
};

const RUN = {
    id: 'run-1',
    suite_id: 'suite-1',
    status: 'completed',
    target_label: 'llm_completion',
    triggered_by: 'm.ponce',
    config: {},
    summary: { case_count: 2, evaluator_count: 1, metric_count: 2 },
    error: '',
    started_at: '2026-12-20T09:12:00Z',
    finished_at: '2026-12-20T09:12:05Z',
};

const METRICS = [
    {
        id: 'metric-1',
        run_id: 'run-1',
        test_case_id: 'case-1',
        case_name: 'loyalty_case_04',
        case_input: { question: '¿Cuántos puntos tengo?' },
        case_expected: '100 puntos',
        evaluator_key: 'llm_judge',
        evaluator_label: 'judge',
        scope: 'case',
        score: 0.9,
        passed: true,
        output: '100 puntos',
        details: {
            pass_threshold: 0.5,
            judge_passed: true,
            reasoning: 'La salida coincide con la respuesta esperada.',
        },
    },
    {
        id: 'metric-2',
        run_id: 'run-1',
        test_case_id: 'case-2',
        case_name: 'pricing_case_01',
        case_input: { question: '¿Cuál es el precio?' },
        case_expected: 'USD 10',
        evaluator_key: 'llm_judge',
        evaluator_label: 'judge-outage',
        scope: 'case',
        score: null,
        passed: null,
        output: 'USD 999',
        details: { error: 'judge unreachable', state: 'not-evaluated' },
    },
];

async function mockApi(page: Page) {
    await page.route('**/v1/**', (route) => {
        const req = route.request();
        const url = new URL(req.url());
        const path = url.pathname.replace(/^\/v1/, '');
        const json = (body: unknown) =>
            route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(body) });
        if (path === '/ml/models' || path === '/ml/endpoints') return json([]);
        if (path === '/evals/suites') return json([SUITE]);
        if (path === '/evals/runs') return json([RUN]);
        if (path === '/evals/runs/run-1/metrics') return json(METRICS);
        if (path === '/evals/runs/run-1') return json(RUN);
        return json({});
    });
}

test.describe('08 CRUCIBLE eval run details drawer', () => {
    test('drawer renders the real per-case result JSON and judge verdict', async ({ page }) => {
        await mockApi(page);
        await page.addInitScript(() => {
            window.localStorage.setItem('voyant_token', 'e2e-evals-token');
        });
        await page.goto('/admin/models', { waitUntil: 'networkidle' });

        const suiteTab = page.locator('[data-testid="eval-suite-tab"]').first();
        await expect(suiteTab).toBeVisible();
        await suiteTab.click();
        const detailsButton = page.locator('[data-testid="eval-run-details"]').first();
        await expect(detailsButton).toBeVisible();
        await detailsButton.click();

        const drawer = page.locator('[data-testid="eval-run-drawer"]');
        await expect(drawer).toBeVisible();
        const rows = drawer.locator('[data-testid="eval-case-row"]');
        await expect(rows).toHaveCount(2);

        const passing = rows.nth(0);
        await expect(passing).toContainText('loyalty_case_04');
        await expect(passing).toContainText('judge');
        await expect(passing.locator('[data-testid="eval-case-verdict"]')).toHaveText('PASS');
        await expect(passing.locator('[data-testid="eval-case-input"]')).toContainText('¿Cuántos puntos tengo?');
        await expect(passing.locator('[data-testid="eval-case-expected"]')).toContainText('100 puntos');
        await expect(passing.locator('[data-testid="eval-case-output"]')).toContainText('100 puntos');
        const details = await passing.locator('[data-testid="eval-case-details"]').textContent();
        expect(details).toContain('La salida coincide con la respuesta esperada.');
        expect(details).toContain('"judge_passed": true');
        expect(details).toContain('"pass_threshold": 0.5');

        const outage = rows.nth(1);
        await expect(outage).toContainText('pricing_case_01');
        await expect(outage.locator('[data-testid="eval-case-verdict"]')).toHaveText('not-evaluated');
        await expect(outage).toContainText('Puntaje —');
        await expect(outage.locator('[data-testid="eval-case-details"]')).toContainText('judge unreachable');
        await expect(drawer.locator('[data-testid="eval-case-verdict"]', { hasText: 'PASS' })).toHaveCount(1);

        // Esc closes the drawer.
        await page.keyboard.press('Escape');
        await expect(drawer).toHaveCount(0);
    });
});
