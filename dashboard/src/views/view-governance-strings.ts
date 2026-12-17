/**
 * `view-governance` strings — Spanish-canonical UI copy keyed by English i18n keys.
 *
 * House law (annex SR-01): UI copy is Spanish-canonical and every string is
 * addressed by an English key so the i18n package can swap lookups later
 * without touching component templates. Adopted into the ONE locale engine
 * (`lib/i18n`) via `registerStringTable` — the `shell-strings.ts` /
 * `tool-map-strings.ts` / `approvals-strings.ts` pattern. The table is
 * es-EC-only: an `en` translation pass over these keys is a documented gap and
 * locale switching falls back to this canonical copy.
 *
 * Untranslated on purpose (technical identifiers): `Tenant`, `Dataset URN` /
 * `URN` (protocol identifiers), the `default` schema placeholder and example
 * URNs, the `v` version prefix, the `▶`/`▼` glyphs and the `GB` unit suffix.
 * Counts use ICU plurals (SR-02) — never `count + 's'` concatenation.
 */

import { registerStringTable, t as localeT } from '../lib/i18n';

export const viewGovernanceText: Record<string, string> = {
    // Chrome + tabs
    'governance.landmark': 'Gestión de gobernanza',
    'governance.title': 'Gobernanza',
    'governance.sectionsAria': 'Secciones de gobernanza',
    'governance.tab.policies': 'Políticas',
    'governance.tab.contracts': 'Contratos',
    'governance.tab.quotas': 'Cuotas',
    'governance.tab.catalog': 'Catálogo',
    'governance.tab.lineage': 'Linaje',
    'governance.loading': 'Cargando…',

    // Shared column vocabulary
    'governance.col.name': 'Nombre',
    'governance.col.type': 'Tipo',
    'governance.col.status': 'Estado',
    'governance.col.tenant': 'Tenant',

    // Policies tab
    'governance.policies.aria': 'Políticas de gobernanza',
    'governance.policies.level': 'Nivel',
    'governance.policies.empty': 'No se encontraron políticas.',

    // Contracts tab
    'governance.contracts.aria': 'Contratos de gobernanza',
    'governance.contracts.urn': 'URN del dataset',
    'governance.contracts.version': 'Versión',
    'governance.contracts.empty': 'No se encontraron contratos.',

    // Quotas tab
    'governance.quotas.aria': 'Cuotas de tenant',
    'governance.quotas.tier': 'Nivel',
    'governance.quotas.jobs': 'Trabajos',
    'governance.quotas.artifacts': 'Artefactos',
    'governance.quotas.sources': 'Fuentes',
    'governance.quotas.empty': 'No se encontraron datos de cuota.',

    // Catalog tab
    'governance.catalog.searchAria': 'Explorar el catálogo de la base de datos',
    'governance.catalog.schema': 'Esquema:',
    'governance.catalog.schemaAria': 'Nombre del esquema',
    'governance.catalog.browseAria': 'Explorar tablas del esquema',
    'governance.catalog.browse': 'Explorar',
    'governance.catalog.loading': 'Cargando tablas…',
    'governance.catalog.empty': 'No se encontraron tablas. Ingresa un esquema y haz clic en Explorar.',
    'governance.catalog.tableCount': '=1 {1 tabla} other {{count} tablas}',
    'governance.catalog.in': 'en',
    'governance.catalog.rowAria': 'Tabla {name}: {action} columnas',
    'governance.catalog.collapse': 'contraer',
    'governance.catalog.expand': 'expandir',
    'governance.catalog.columns': '=1 {1 columna} other {{count} columnas}',
    'governance.catalog.columnsLoading': 'Cargando columnas…',
    'governance.catalog.column': 'Columna',
    'governance.catalog.columnsEmpty': 'No se encontraron columnas',

    // Lineage tab
    'governance.lineage.urnPlaceholder': 'Ingresa el URN del dataset (p. ej. urn:li:dataset:...)',
    'governance.lineage.urnAria': 'Entrada de URN de linaje',
    'governance.lineage.depthAria': 'Profundidad del linaje',
    'governance.lineage.depthOption': 'Profundidad: {n}',
    'governance.lineage.loadAria': 'Cargar grafo de linaje',
    'governance.lineage.loading': 'Cargando…',
    'governance.lineage.load': 'Cargar linaje',
    'governance.lineage.error': 'No se pudo cargar el linaje. Revisa el URN e inténtalo de nuevo.',
    'governance.lineage.counts': '{nodes} nodos · {edges} relaciones',
    'governance.lineage.emptyPrompt': 'Ingresa un URN de dataset para visualizar su grafo de linaje aguas arriba y aguas abajo.',
    'governance.lineage.example': 'Ejemplo:',
};

// Adopt into the locale engine at module load (single strings mechanism).
registerStringTable(viewGovernanceText);

/** Resolve a string key through the locale engine (falls back to the key). */
export function t(key: string): string {
    return localeT(key);
}

/** Resolve with ICU `{token}` interpolation via the locale engine. */
export function tWith(key: string, tokens: Record<string, string | number>): string {
    return localeT(key, tokens);
}
