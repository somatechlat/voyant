import { test, expect, type Page } from '@playwright/test';

/**
 * AC-14-003 / RFP-S14-017 — REJECT-SELF affordance rule (UI half) on
 * /admin/approvals (screen 14, the sole approvals queue of record — O-11).
 *
 * The decision bar consumes the SERVER verdict emitted by `_serialize_request`
 * (`apps/approvals/api.py`) on every item — `can_decide: bool` +
 * `decide_block_reason: 'self_request' | 'no_write_approvals' | 'not_pending'
 * | 'identity_unverified' | null`, `can_decide = (decide_block_reason is
 * None)` — and never re-derives it (SR-08). Server precedence (frozen,
 * `decision_block_reason`): identity_unverified → not_pending → self_request
 * → no_write_approvals; one reason per item, mapped by the UI as-is.
 *
 * Fixture classes (every fixture is field-for-field the serializer shape):
 *  - Describe 1 mirrors the REAL queue under the landed scoping
 *    (`list_pending_approvals`: admins see all pending; own items serialize
 *    `self_request`, foreign pending items serialize `can_decide: true`).
 *  - Describe 2 pins the UI's mapping of the frozen enum's remaining values
 *    and the fail-closed absent-field case — contract surface, not
 *    queue-realistic: under the landed scoping `no_write_approvals` is
 *    shadowed (own → self_request precedes it; foreign visibility requires
 *    write:approvals), `not_pending` is emitted for /approvals/history rows
 *    (whose rows do not open the detail panel as shipped), and
 *    `identity_unverified` is the serializer's documented no-principal
 *    fail-closed branch. The UI must map all of them; none is derived here.
 *
 * All /v1 traffic is mocked — these assertions are about affordance
 * rendering, never about a live backend. Zero model-brand strings (D-02);
 * Spanish UI copy is asserted via its canonical values.
 */

const SESSION_USER = 'user-approver-1';

/** Field-for-field the `_serialize_request` shape; verdict stated per fixture. */
function pendingRequest(overrides: Record<string, unknown>) {
    const now = new Date().toISOString();
    return {
        id: 'req-0000',
        request_type: 'action_execution',
        resource_type: 'ActionType',
        resource_id: 'orders-1000-1099',
        requester_id: 'agent-svc-ingest',
        approver_id: '',
        status: 'pending',
        reason: '',
        approved_at: null,
        expires_at: null,
        metadata: {},
        created_at: now,
        updated_at: now,
        // No can_decide here: each fixture states the verdict explicitly and
        // VERDICT_MISSING omits the field entirely (older server, test 7).
        ...overrides,
    };
}

// ── Describe 1 fixtures — the real admin queue (landed scoping) ─────────────

// Own item → self_request (T-05 REJECT-SELF: only another approver decides).
const OWN_REQUEST = pendingRequest({
    id: 'req-self-0001',
    requester_id: SESSION_USER,
    reason: 'Solicitud propia — debe ocultar los controles de decisión',
    can_decide: false,
    decide_block_reason: 'self_request',
});

// Foreign pending item → may decide (admin holds * ⇒ write:approvals).
const OTHER_REQUEST = pendingRequest({
    id: 'req-other-0002',
    reason: 'Propuesta de otro agente — decisión humana',
    can_decide: true,
    decide_block_reason: null,
});

// ── Describe 2 fixtures — frozen-enum + fail-closed contract surface ────────

// Frozen enum `no_write_approvals` (shadowed by precedence in the landed
// scoping — pinned so the UI's mapping of the value is proven).
const READ_ONLY_REQUEST = pendingRequest({
    id: 'req-readonly-0003',
    requester_id: 'agent-policy-drafts',
    reason: 'Requiere permiso write:approvals para decidir',
    can_decide: false,
    decide_block_reason: 'no_write_approvals',
});

// Serializer-consistent `not_pending` item (resolved — exactly what
// /approvals/history rows carry; pinned for the decision surface to consume
// if/when such an item is rendered, since history rows don't open the panel).
const RESOLVED_REQUEST = pendingRequest({
    id: 'req-resolved-0004',
    requester_id: 'agent-batch-runner',
    approver_id: 'user-approver-2',
    status: 'approved',
    reason: 'Resuelta por otro aprobador',
    approved_at: new Date().toISOString(),
    can_decide: false,
    decide_block_reason: 'not_pending',
});

// Frozen enum `identity_unverified` — the serializer's documented fail-closed
// branch when no verified principal is bound to the serialization call.
const UNVERIFIED_REQUEST = pendingRequest({
    id: 'req-unverified-0005',
    requester_id: 'agent-unverified-src',
    reason: 'Identidad de sesión no verificable',
    can_decide: false,
    decide_block_reason: 'identity_unverified',
});

// OLDER SERVER: verdict fields entirely absent → fail-closed, never derived.
const VERDICT_MISSING = pendingRequest({
    id: 'req-noverdict-0006',
    requester_id: 'agent-old-server',
    reason: 'Servidor anterior sin campos de veredicto',
});

function mockApprovalsApi(page: Page, items: Record<string, unknown>[]) {
    return page.route('**/v1/**', (route) => {
        const req = route.request();
        const url = new URL(req.url());
        const isApprovalsList = req.method() === 'GET' && /\/v1\/approvals\/?$/.test(url.pathname);
        if (isApprovalsList) {
            return route.fulfill({
                status: 200,
                contentType: 'application/json',
                body: JSON.stringify(items),
            });
        }
        if (req.method() === 'GET') {
            return route.fulfill({ status: 200, contentType: 'application/json', body: '[]' });
        }
        return route.fulfill({ status: 200, contentType: 'application/json', body: '{}' });
    });
}

function seedSession(page: Page, user: Record<string, unknown>) {
    return page.addInitScript((u) => {
        window.localStorage.setItem('voyant_token', 'e2e-approvals-token');
        window.localStorage.setItem('voyant_user', JSON.stringify(u));
    }, user);
}

/**
 * Open the detail panel (region D–J) for the row requested by
 * `requesterFragment`, optionally via a non-default status filter.
 */
async function openDetail(
    page: Page,
    requesterFragment: string,
    statusFilter?: 'all' | 'pending' | 'approved' | 'rejected',
) {
    await page.goto('/admin/approvals', { waitUntil: 'domcontentloaded' });
    if (statusFilter) await page.getByLabel('Filter by status').selectOption(statusFilter);
    const row = page.locator(`tr[aria-label*="${requesterFragment}"]`);
    await expect(row).toBeVisible({ timeout: 15_000 });
    // Rows are keyboard-activatable (role=button + Enter/Space handler). The
    // shell chrome (voyant-shell-chrome floating chips) can intercept pointer
    // events over the lower table rows, so activate through the keyboard path
    // — a genuine user interaction either way, and pointer-overlay-proof.
    await row.focus();
    await page.keyboard.press('Enter');
    const panel = page.locator('[role="dialog"][aria-label="Approval request detail"]');
    await expect(panel).toBeVisible();
    return panel;
}

test.describe('Aprobaciones — REJECT-SELF (AC-14-003) · cola real del admin', () => {
    test.beforeEach(async ({ page }) => {
        // Real queue under landed scoping (admins see all pending): own item
        // (self_request) + foreign item (can_decide: true).
        await seedSession(page, {
            user_id: SESSION_USER,
            email: 'approver@example.com',
            username: 'approver-1',
            tenant_id: 'default',
            realm: 'default',
            roles: ['voyant-admin'],
            permissions: ['*'],
        });
        await mockApprovalsApi(page, [OWN_REQUEST, OTHER_REQUEST]);
    });

    test('(a) el solicitante nunca ve los controles de decisión en su propia solicitud (veredicto self_request)', async ({ page }) => {
        const panel = await openDetail(page, SESSION_USER);
        await expect(panel.getByRole('button', { name: 'Aprobar' })).toHaveCount(0);
        await expect(panel.getByRole('button', { name: 'Rechazar' })).toHaveCount(0);
    });

    test('(c) el estado oculto explica por qué — visible-honesto, nunca ausente', async ({ page }) => {
        const panel = await openDetail(page, SESSION_USER);
        await expect(panel.getByText('Solicitud propia — decisión solo por otro aprobador')).toBeVisible();
    });

    test('(b) un aprobador distinto sí ve los controles de decisión (veredicto can_decide: true)', async ({ page }) => {
        const panel = await openDetail(page, 'agent-svc-ingest');
        await expect(panel.getByRole('button', { name: 'Aprobar' })).toBeVisible();
        await expect(panel.getByRole('button', { name: 'Rechazar' })).toBeVisible();
        await expect(panel.getByText('requester_id ≠ subject ✓')).toBeVisible();
    });

    test('G-04 — sin display de co-aprobación en la superficie de decisión', async ({ page }) => {
        const panel = await openDetail(page, 'agent-svc-ingest');
        // Single-decider truth: exactly one decision path, zero co-approval UI.
        await expect(panel.getByRole('button', { name: 'Aprobar' })).toHaveCount(1);
        await expect(panel.getByRole('button', { name: 'Rechazar' })).toHaveCount(1);
        await expect(panel.getByText(/co-aprob|segundo aprobador|awaiting co/i)).toHaveCount(0);
    });

    test('el solicitante tampoco ve la barra con estado honesto tras recargar', async ({ page }) => {
        // Visible-honesty survives a fresh render (no stale affordance state).
        const panel = await openDetail(page, SESSION_USER);
        await expect(panel.getByRole('status')).toBeVisible();
        await expect(panel.getByText('REJECT-SELF · AC-14-003 — quien solicita nunca decide su propia solicitud: esta vista oculta los controles de decisión')).toBeVisible();
    });
});

test.describe('Aprobaciones — enum congelado del veredicto y fail-closed (superficie de contrato)', () => {
    test.beforeEach(async ({ page }) => {
        // Non-writer principal (permission context for the no_write_approvals
        // case); the verdict itself always comes from the item fixture.
        await seedSession(page, {
            user_id: 'user-auditor-9',
            email: 'auditor@example.com',
            username: 'auditor-9',
            tenant_id: 'default',
            realm: 'default',
            roles: ['voyant-viewer'],
            permissions: ['read:dashboards', 'read:reports'],
        });
        await mockApprovalsApi(page, [READ_ONLY_REQUEST, RESOLVED_REQUEST, UNVERIFIED_REQUEST, VERDICT_MISSING]);
    });

    test('(7) sin can_decide en el ítem → fail-closed: oculta y explica el campo ausente', async ({ page }) => {
        const panel = await openDetail(page, 'agent-old-server');
        await expect(panel.getByRole('button', { name: 'Aprobar' })).toHaveCount(0);
        await expect(panel.getByRole('button', { name: 'Rechazar' })).toHaveCount(0);
        await expect(panel.getByText('Veredicto del servidor ausente — decisión oculta (fail-closed)')).toBeVisible();
        await expect(panel.getByText(/spec-only · gap: falta el campo esperado `can_decide`/)).toBeVisible();
    });

    test('enum not_pending → estado honesto: solicitud ya resuelta', async ({ page }) => {
        // Resolved items carry this verdict (e.g. /approvals/history); the
        // surface consumes it as-is and never falls back to a status check.
        const panel = await openDetail(page, 'agent-batch-runner', 'approved');
        await expect(panel.getByRole('button', { name: 'Aprobar' })).toHaveCount(0);
        await expect(panel.getByRole('button', { name: 'Rechazar' })).toHaveCount(0);
        await expect(panel.getByText('Solicitud ya resuelta — sin decisión pendiente')).toBeVisible();
    });

    test('enum no_write_approvals → estado honesto de solo lectura', async ({ page }) => {
        const panel = await openDetail(page, 'agent-policy-drafts');
        await expect(panel.getByRole('button', { name: 'Aprobar' })).toHaveCount(0);
        await expect(panel.getByRole('button', { name: 'Rechazar' })).toHaveCount(0);
        await expect(panel.getByText('Solo lectura — sin permiso write:approvals')).toBeVisible();
    });

    test('enum identity_unverified → estado honesto fail-closed de identidad', async ({ page }) => {
        const panel = await openDetail(page, 'agent-unverified-src');
        await expect(panel.getByRole('button', { name: 'Aprobar' })).toHaveCount(0);
        await expect(panel.getByRole('button', { name: 'Rechazar' })).toHaveCount(0);
        await expect(panel.getByText('Identidad no verificable — decisión oculta (fail-closed)')).toBeVisible();
    });
});
