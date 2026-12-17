/**
 * Shell route registry — the 26 live routes of `dashboard/src/main.ts`.
 *
 * AC-00-001: every route must be reachable from the shell nav or the command
 * palette, and each must render under its deep-link URL on cold load (the
 * router in `lib/router.ts` owns cold-load rendering; this registry owns
 * reachability + labels for the palette `Navigate` group and the topbar title).
 *
 * Labels are Spanish-canonical (SR-01); the path is the unambiguous real
 * identifier and is always displayed with the label. Keep in sync with the
 * route table in `dashboard/src/main.ts` (a parity test belongs to the
 * verification harness).
 */

import { emitShellNav } from './shell-telemetry';

export interface ShellRoute {
    path: string;
    label: string;
}

export const SHELL_ROUTES: ShellRoute[] = [
    { path: '/admin', label: 'Panel' },
    { path: '/admin/jobs', label: 'Trabajos' },
    { path: '/admin/sources', label: 'Fuentes' },
    { path: '/admin/governance', label: 'Gobernanza' },
    { path: '/admin/capsules', label: 'Cápsulas' },
    { path: '/admin/ontology', label: 'Ontología' },
    { path: '/admin/audit', label: 'Registro de auditoría' },
    { path: '/admin/sql', label: 'Consola SQL' },
    { path: '/admin/search', label: 'Búsqueda' },
    { path: '/admin/scraper', label: 'Scraper' },
    { path: '/admin/settings', label: 'Ajustes' },
    { path: '/admin/tenants', label: 'Tenants' },
    { path: '/admin/agents', label: 'Agentes' },
    { path: '/admin/pipelines', label: 'Pipelines' },
    { path: '/admin/dashboards', label: 'Dashboards' },
    { path: '/admin/mcp', label: 'MCP Playground' },
    { path: '/admin/notifications', label: 'Notificaciones' },
    { path: '/admin/workspaces', label: 'Workspaces' },
    { path: '/admin/approvals', label: 'Aprobaciones' },
    { path: '/admin/features', label: 'Feature Store' },
    { path: '/admin/models', label: 'Model Serving' },
    { path: '/admin/connectors', label: 'Conectores de datos' },
    { path: '/admin/webhooks', label: 'Webhooks' },
    { path: '/admin/streaming', label: 'Streaming' },
    { path: '/admin/alerting', label: 'Reglas de alerta' },
    { path: '/admin/login', label: 'Acceso' },
];

/** Match a pathname to its registry entry (exact match, then prefix match). */
export function matchRoute(pathname: string): ShellRoute | undefined {
    const exact = SHELL_ROUTES.find(r => r.path === pathname);
    if (exact) return exact;
    return SHELL_ROUTES
        .filter(r => r.path !== '/admin' && pathname.startsWith(`${r.path}/`))
        .sort((a, b) => b.path.length - a.path.length)[0];
}

/**
 * Client-side navigation — same mechanism `saas-sidebar` uses (pushState +
 * popstate, consumed by `lib/router.ts`).
 */
export function navigateTo(path: string) {
    // §13 `voyant.shell.nav` — every shell-driven navigation is one telemetry
    // action (from → to); cold loads and browser back/forward are not shell
    // actions and emit nothing.
    emitShellNav(path, window.location.pathname);
    window.history.pushState({}, '', path);
    window.dispatchEvent(new PopStateEvent('popstate'));
}
