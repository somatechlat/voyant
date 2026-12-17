/**
 * Tool-map registry of record — PLAN-M3-01 (frontend half).
 *
 * Every tool affordance of screens 07 · 08 · 24 maps 1:1 to a registered MCP
 * tool name from the gateway catalog (`GET /v1/mcp-gateway/tools/list`, the
 * permission-filtered payload of the 80 `@mcp_app.tool` registrations in
 * `apps/mcp/tools_*.py`). An unregistered or renamed tool renders
 * `spec-only · gap` — never a fake name, never a fake permission state.
 *
 * Binding truth per row: the mockup tool-sheet chips (visual contract,
 * `docs/design/mockups/{07,08,24}-*.html`), the mockup panel tool rows and
 * agent tool cards, and the annex gap markers / agent contracts
 * (`docs/rfp/screens/RFP-S0{7,8}*.md` · `RFP-S24*.md` §4, `docs/design/screens/
 * {07,08,24}-*.md` §9) quoted in the `source` field of each row.
 *
 * Honesty markers are PERMANENT (`permanentGap` rows never soften):
 *
 * - 07's tool enablement state gaps render `unavailable` and unregistered
 *   names render `spec-only · gap` (RFP-S07 §4 markers 1/4 · AC-07-001); the
 *   Playground itself binds the REAL gateway since the AC-07-001 re-point
 *   (`/mcp-gateway/tools/list` + `/tools/call`).
 * - `skill.execute` is `simulated` (`echo` of config) and `ai.generate|match`
 *   are deterministic keyword scoring · zero LLM — never live AI (marker 2).
 * - 08 tune / synthetic-data / compare / scorecard stay `spec-only · gap`
 *   (RFP-S08 §4 markers 1–3), and suite firing carries the canonical
 *   scheduler string (19/22 — firing is the scheduler seam's).
 * - 24's spend/rate/guardrail/anomaly plane has no backend (24 §9): the
 *   per-tool cost line renders `spec-only · gap: gasto por tool aún no
 *   facturable` verbatim and the 80-vs-82 catalog discrepancy stays visible
 *   (RFP-S24 §4).
 *
 * This module is pure (no DOM, no fetch, no lit, no runtime imports) so the
 * Playwright spec can import the very same rows and the very same chip
 * vocabulary the UI renders. The registry rows live in `tool-map-rows.ts` and
 * the vocabulary/types in `tool-map-vocab.ts` (≤650-line rule); both are
 * re-exported here — this IS the public surface. Long-form copy lives in
 * `components/gateway/tool-map-strings.ts` (Spanish-canonical, EN keys, ONE
 * locale engine via `registerStringTable`).
 */

export * from './tool-map-vocab';
export * from './tool-map-rows';

import type { ToolAffordance, ToolChipKind, ToolScreenId } from './tool-map-vocab';
import { CHIP_TEXT, SIMULATED_TOOL_BEHAVIOUR } from './tool-map-vocab';
import { SCREEN_TOOL_AFFORDANCES } from './tool-map-rows';

/* ── Routes and lookups ──────────────────────────────────────────────────── */

/**
 * Route → screen for the per-screen tool-sheet (the shipped routes that carry
 * each screen's module). Screen 24 has NO shipped view module — the annex
 * states there is no backend API for it (`24 §9`) — so its rows render through
 * the `shell-tool-sheet` `screen` property and stay `spec-only · gap` until
 * the module mounts (route/nav mount REPORTED to lead, never faked).
 */
export const SCREEN_ROUTES: Record<ToolScreenId, readonly string[]> = {
    '07': ['/admin/agents', '/admin/capsules', '/admin/mcp'],
    '08': ['/admin/models', '/admin/features'],
    '24': [],
};

/** Route → screen lookup (longest-prefix match, like `shell-routes`). */
export function screenForPath(pathname: string): ToolScreenId | null {
    for (const [screen, routes] of Object.entries(SCREEN_ROUTES) as Array<[ToolScreenId, readonly string[]]>) {
        for (const route of routes) {
            if (pathname === route || pathname.startsWith(`${route}/`)) return screen;
        }
    }
    return null;
}

/** The screen's rows in contract order. */
export function affordancesForScreen(screen: ToolScreenId): ToolAffordance[] {
    return SCREEN_TOOL_AFFORDANCES.filter((row) => row.screen === screen);
}

/* ── Resolution against the live gateway catalog ─────────────────────────── */

/** What `resolveTool` concludes for a single tool name. */
export type ToolRegistration = 'registered' | 'simulated' | 'deterministic' | 'spec-only · gap';

/**
 * Resolve one mapped tool name against the live gateway catalog.
 *
 * `registeredNames === null` means the catalog could not be fetched — the
 * caller must fail CLOSED (`unavailable` / gap), never assume registration.
 */
export function resolveTool(
    tool: string | null,
    registeredNames: ReadonlySet<string> | null,
): ToolRegistration {
    if (!tool) return 'spec-only · gap';
    if (registeredNames === null) return 'spec-only · gap';
    if (!registeredNames.has(tool)) return 'spec-only · gap';
    return SIMULATED_TOOL_BEHAVIOUR[tool] ?? 'registered';
}

/**
 * The honest chip kind for one row given the live catalog.
 *
 * Order of truth (never a guessed permission state — AC-07-001):
 *  1. `permanentGap` → `spec-only · gap` (the annex says there is no tool /
 *     no backend / no endpoint for it, registration would not close the gap);
 *  2. `human-only` lane → `solo humano` (no agent ever executes it);
 *  3. catalog unreachable → `unavailable` (RFP-S07 §4 marker 4);
 *  4. otherwise the name's registration state (registered / simulated /
 *     deterministic / `spec-only · gap` when absent from the payload).
 */
export function chipKindFor(
    row: ToolAffordance,
    registeredNames: ReadonlySet<string> | null,
): ToolChipKind {
    if (row.permanentGap) return 'spec-only · gap';
    if (row.lane === 'human-only') return 'solo humano';
    if (registeredNames === null) return 'unavailable';
    const registration = resolveTool(row.tool, registeredNames);
    if (registration === 'registered') return 'registered';
    if (registration === 'simulated') return 'simulated';
    if (registration === 'deterministic') return 'deterministic';
    return 'spec-only · gap';
}

/** The verbatim chip text for one row given the live catalog. */
export function chipTextFor(
    row: ToolAffordance,
    registeredNames: ReadonlySet<string> | null,
): string {
    return CHIP_TEXT[chipKindFor(row, registeredNames)];
}

/**
 * The `{tools: [{name}]}` payload of `GET /v1/mcp-gateway/tools/list` → the
 * visible (permission-filtered) name set. Anything not shaped like the live
 * contract resolves to `null` (unverifiable → fail-closed).
 */
export function parseGatewayCatalog(payload: unknown): Set<string> | null {
    const tools = (payload as { tools?: unknown } | null)?.tools;
    if (!Array.isArray(tools)) return null;
    const names = new Set<string>();
    for (const entry of tools) {
        const name = (entry as { name?: unknown } | null)?.name;
        if (typeof name === 'string' && name.length > 0) names.add(name);
    }
    return names;
}
