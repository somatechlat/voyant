// VOY-ARCH-LAW-00 (PLAN-GOV-09 · P0-C) — e2e fixtures for the NO-FALLBACK law's
// frontend evidence.
//
// Every payload here is field-for-field from the real backend shapes:
//   Dashboard/Widget — `view-dashboards-types.ts` (fed by `/v1/dashboards`)
//   sql catalog      — `apps/sql/api.py` `list_tables` (`{tables, schema}`)
//   governance       — `/admin/governance/{policies,contracts,quotas}` lists
//
// All `/v1` traffic is mocked — these are UI-wiring + honesty assertions
// (what renders when the merge fails or a tenant claim is absent), never
// live-backend ones.

import type { Page, Route } from '@playwright/test';

export const ISO = '2026-12-17T03:00:00Z';

/** One captured request, incl. the tenant header the client actually sent. */
export interface Captured {
    method: string;
    path: string;
    query: string;
    body: Record<string, unknown> | null;
    tenantHeader: string | null;
}

export interface MockOpts {
    /** `schema` value served by `GET /sql/tables` (empty/absent = unset wire value). */
    sqlSchema?: string;
    /** Serve the catalog with zero tables (header line would not render). */
    noTables?: boolean;
    /** Principal served back from `GET /auth/me`. */
    principal?: Record<string, unknown> | null;
}

// ── Fixtures (real backend shapes) ─────────────────────────────────────────

/** `Dashboard[]` shape (`view-dashboards-types.ts`) with one chart widget. */
export const FIXTURE_DASHBOARDS = [
    {
        id: 'dash-1',
        name: 'Ops Overview',
        description: 'Panel operativo',
        widget_count: 1,
        created_at: ISO,
        updated_at: ISO,
        widgets: [
            {
                id: 'w-1',
                type: 'chart',
                title: 'Revenue',
                config: { dataSource: 'SELECT 1', chartType: 'bar' },
                position: { x: 0, y: 0, w: 6, h: 3 },
            },
        ],
    },
];

function json(route: Route, body: unknown, status = 200) {
    return route.fulfill({ status, contentType: 'application/json', body: JSON.stringify(body) });
}

/**
 * Install the `/v1` mock router. Every request is captured (with its
 * `X-Tenant-ID` header) so specs can assert the tenant honesty law: a session
 * with no tenant claim sends NO tenant header — and never a fabricated
 * `default` one (VOY-ARCH-LAW-00).
 */
export async function mockLaw00Api(page: Page, opts: MockOpts = {}): Promise<Captured[]> {
    const seen: Captured[] = [];
    await page.route('**/v1/**', (route) => {
        const req = route.request();
        const url = new URL(req.url());
        const path = url.pathname.replace(/^\/v1/, '');
        let body: Record<string, unknown> | null = null;
        if (req.method() !== 'GET') {
            try { body = req.postDataJSON() as Record<string, unknown>; } catch { body = null; }
        }
        seen.push({
            method: req.method(),
            path,
            query: url.search,
            body,
            tenantHeader: req.headers()['x-tenant-id'] ?? null,
        });

        if (path === '/auth/me') {
            return json(route, opts.principal ?? {});
        }
        if (path === '/dashboards' && req.method() === 'GET') {
            return json(route, FIXTURE_DASHBOARDS);
        }
        if (/^\/dashboards\/[^/]+$/.test(path) && req.method() === 'GET') {
            return json(route, FIXTURE_DASHBOARDS[0]);
        }
        if (path === '/sql/tables') {
            // `apps/sql/api.py` `list_tables` — `{tables, schema}`; an unset
            // wire schema is served as empty/absent, never invented.
            return json(route, {
                tables: opts.noTables ? [] : ['orders', 'shipments'],
                ...(opts.sqlSchema !== undefined ? { schema: opts.sqlSchema } : {}),
            });
        }
        if (path.startsWith('/admin/governance/')) {
            return json(route, []);
        }

        // ── Default: empty reads, empty writes (route exists, no fixture) ─
        return json(route, req.method() === 'GET' ? [] : {});
    });
    return seen;
}

/** Session principal (`Principal` in `lib/auth.ts`) — no tenant claim variant. */
export function principal(opts: { tenantId?: string } = {}): Record<string, unknown> {
    return {
        user_id: 'user-law00-1',
        email: 'law00@example.com',
        username: 'law00-e2e-1',
        realm: 'default',
        roles: ['voyant-admin'],
        permissions: ['*'],
        ...(opts.tenantId !== undefined ? { tenant_id: opts.tenantId } : {}),
    };
}

/**
 * Seed an authenticated session (the established e2e pattern).
 *
 * `jwtTenant`: build a JWT-shaped token carrying a `tenant_id` claim — or omit
 * it for a token with NO tenant claim (the honest-refusal case: the token is
 * still authenticated, its tenant is just unknown).
 */
export async function seedSession(
    page: Page,
    opts: { token?: string; jwtTenant?: string; principal?: Record<string, unknown> | null } = {},
) {
    const token =
        opts.token ??
        (opts.jwtTenant !== undefined
            ? `e30.${Buffer.from(JSON.stringify({ tenant_id: opts.jwtTenant })).toString('base64url')}.sig`
            : 'e2e-law00-token'); // not JWT-shaped → NO tenant claim
    const user = opts.principal === undefined ? principal() : opts.principal;
    await page.addInitScript(
        ({ tokenValue, userValue }) => {
            window.localStorage.setItem('voyant_token', tokenValue);
            if (userValue) {
                window.localStorage.setItem('voyant_user', JSON.stringify(userValue));
            }
        },
        { tokenValue: token, userValue: user },
    );
}
