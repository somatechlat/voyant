/**
 * `view-mcp` strings — Spanish-canonical UI copy keyed by English i18n keys.
 *
 * House law (annex SR-01): UI copy is Spanish-canonical and every string is
 * addressed by an English key so the i18n package can swap lookups later
 * without touching component templates. Adopted into the ONE locale engine
 * (`lib/i18n`) via `registerStringTable` — the `shell-strings.ts` /
 * `tool-map-strings.ts` / `approvals-strings.ts` pattern. The table is
 * es-EC-only: an `en` translation pass over these keys is a documented gap and
 * locale switching falls back to this canonical copy.
 *
 * Honesty law: the empty-state / fail-closed copy is PERMANENT — it quotes the
 * surface's own truth wording verbatim (AC-07-001 · AC-13-002). Nothing here
 * ever claims a tool exists, ran, or is billed when the gateway catalog or the
 * backend says otherwise. The chip vocabulary itself (`registered` ·
 * `simulated` · `deterministic · zero-LLM` · `unavailable`) stays in
 * `lib/tool-map.ts` CHIP_TEXT — one source, never restated.
 *
 * Untranslated on purpose (canonical value = the identifier itself):
 * `MCP Playground` (the screen's proper name — 07 spec of record), `JSON
 * Schema` (standard format name), the display-grouping category labels (`Data
 * Ops` · `Catalog` · … — product vocabulary that also serves as the grouping
 * identity in `categoryFor`), the `ms` unit suffix and the `✓`/`✗` glyphs.
 * Server-shaped error tokens (`payload sin forma tools/list`, `gateway
 * unreachable`) keep their token wording — they mirror `error_type` values.
 */

import { registerStringTable, t as localeT } from '../lib/i18n';

export const viewMcpText: Record<string, string> = {
    // Surface chrome
    'mcp.title': 'MCP Playground',
    'mcp.landmark': 'MCP Playground',
    'mcp.subtitle.counts': 'Explora y prueba {tools} herramientas MCP en {categories} categorías',
    'mcp.catalogLoading': 'Cargando el catálogo del gateway…',
    'mcp.playgroundBindingAria': 'vinculación del playground al gateway',

    // Search + category tree
    'mcp.searchAria': 'Buscar herramientas MCP',
    'mcp.searchInputAria': 'Buscar herramientas',
    'mcp.searchPlaceholder': 'Buscar herramientas…',
    'mcp.allTools': 'Todas las herramientas',
    'mcp.toolsUnit': 'herramientas',
    'mcp.rowAria': 'Herramienta MCP: {name} - {description}',

    // Empty states — the surface must always say WHY a list is empty
    // (AC-13-002). Canonical wording VERBATIM, never softened.
    'mcp.emptyGateway': 'El gateway devolvió 0 herramientas para este caller — la lista vacía es la respuesta del gateway, nunca un permiso adivinado.',
    'mcp.emptyFilter': 'Ningún resultado para el filtro actual — ajusta la búsqueda.',

    // Tool detail
    'mcp.backToList': '← Volver a la lista',
    'mcp.parameters': 'Parámetros',
    'mcp.paramCounts': '{params} parámetros · {required} obligatorios',
    'mcp.noParameters': 'Esta herramienta no tiene parámetros',
    'mcp.rawJson': 'JSON crudo',
    'mcp.jsonSchema': 'JSON Schema',
    'mcp.response': 'Respuesta',
    'mcp.history': 'Historial',

    // Run affordance + verdict line
    'mcp.runAria': 'Ejecutar herramienta',
    'mcp.runningAria': 'Ejecutando la herramienta, espera',
    'mcp.run': '▶ Ejecutar herramienta',
    'mcp.running': 'Ejecutando…',
    'mcp.success': '✓ Éxito',
    'mcp.error': '✗ Error',
    'mcp.emptyPrompt': 'Ejecuta una herramienta para ver resultados aquí',

    // Server-shaped error tokens (mirror error_type values — untranslated)
    'mcp.badPayloadShape': 'payload sin forma tools/list',
    'mcp.gatewayUnreachable': 'gateway unreachable',

    // Display-grouping category labels (product vocabulary, untranslated —
    // the bare category string remains the grouping identity).
    'mcp.category.DataOps': 'Data Ops',
    'mcp.category.Catalog': 'Catalog',
    'mcp.category.Scraper': 'Scraper',
    'mcp.category.Ontology': 'Ontology',
    'mcp.category.Governance': 'Governance',
    'mcp.category.ML': 'ML',
    'mcp.category.Streaming': 'Streaming',
    'mcp.category.Other': 'Other',
};

/** Grouping label → i18n key (display only — the category string is the key). */
export const viewMcpCategoryKeys: Record<string, string> = {
    'Data Ops': 'mcp.category.DataOps',
    Catalog: 'mcp.category.Catalog',
    Scraper: 'mcp.category.Scraper',
    Ontology: 'mcp.category.Ontology',
    Governance: 'mcp.category.Governance',
    ML: 'mcp.category.ML',
    Streaming: 'mcp.category.Streaming',
    Other: 'mcp.category.Other',
};

// Adopt into the locale engine at module load (single strings mechanism).
registerStringTable(viewMcpText);

/** Resolve a string key through the locale engine (falls back to the key). */
export function t(key: string): string {
    return localeT(key);
}

/** Resolve with ICU `{token}` interpolation via the locale engine. */
export function tWith(key: string, tokens: Record<string, string | number>): string {
    return localeT(key, tokens);
}
