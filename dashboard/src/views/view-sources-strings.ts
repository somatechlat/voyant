/**
 * `view-sources` strings — Spanish-canonical UI copy keyed by English i18n keys.
 *
 * House law (annex SR-01): UI copy is Spanish-canonical and every string is
 * addressed by an English key so the i18n package can swap lookups later
 * without touching component templates. Adopted into the ONE locale engine
 * (`lib/i18n`) via `registerStringTable` — the `shell-strings.ts` /
 * `tool-map-strings.ts` / `approvals-strings.ts` pattern. The table is
 * es-EC-only: an `en` translation pass over these keys is a documented gap and
 * locale switching falls back to this canonical copy.
 *
 * Honesty law (the whole `sources.honesty.*` block): the data-ops honesty panel
 * and the Compare / Time Travel gap panels are honesty copy — their wording is
 * extracted through `t()` but kept VERBATIM (English canonical wording
 * included): never softened, never reworded, never shortened. The gap markers
 * themselves (`GAP_MARKER` · `SCHEDULER_GAP` · `SCHEDULER_CLAUSE` ·
 * `UNKNOWN_VALUE` · `FRESHNESS_*` · `CREDENTIAL_BIND`) are NOT restated here —
 * they resolve from the ONE source `lib/dataops-api.ts`, and the
 * `gapBadge(...)` descriptor args stay literal because they feed that one
 * badge renderer.
 *
 * Untranslated on purpose (technical identifiers): `Host *`, `Info`, the
 * `PostgreSQL`/`MySQL`/`MongoDB`/`S3` technology names, the SQL example
 * (`SELECT * FROM table_name LIMIT 10`), the type-default placeholder examples
 * (`localhost`, `s3://bucket`, …), the `ms` unit suffix and the `—` glyph.
 * `Time Travel` is a named feature (08 §8 must-clone #5) and keeps its name.
 * The index-status values are i18n KEYS stored in `indexStatus` and rendered
 * through `t()` — the color predicate `.includes('success')` is untouched and
 * still selects on the `sources.index.success` key (behavior identical).
 */

import { registerStringTable, t as localeT } from '../lib/i18n';

export const viewSourcesText: Record<string, string> = {
    // Page chrome
    'sources.landmark': 'Gestión de fuentes de datos',
    'sources.title': 'Fuentes',
    'sources.subtitle.count': '{count} fuentes de datos · Haz clic en una fuente para consultar, buscar o indexar',
    'sources.create.aria': 'Crear nueva fuente',
    'sources.create.button': '+ Nueva fuente',
    'sources.create.title': 'Crear nueva fuente',
    'sources.create.name': 'Nombre *',
    'sources.create.namePlaceholder': 'Mi base de datos',
    'sources.create.type': 'Tipo',
    'sources.create.type.postgresql': 'PostgreSQL',
    'sources.create.type.mysql': 'MySQL',
    'sources.create.type.mongodb': 'MongoDB',
    'sources.create.type.csv': 'Archivo CSV',
    'sources.create.type.s3': 'S3',
    'sources.create.type.rest': 'API REST',
    'sources.create.host': 'Host *',
    'sources.create.submit': 'Crear',
    'sources.create.cancel': 'Cancelar',
    'sources.loading': 'Cargando…',
    'sources.card.rowAria': 'Fuente: {name}, tipo {type}, estado {status}',
    'sources.badge.queryable': 'Consultable',
    'sources.badge.searchable': 'Buscable',
    'sources.badge.indexable': 'Indexable',

    // Detail panel
    'sources.tabs.aria': 'Acciones de la fuente (pestañas)',
    'sources.tabs.info': 'Info',
    'sources.tabs.query': 'Consulta SQL',
    'sources.tabs.search': 'Buscar',
    'sources.tabs.index': 'Indexar',
    'sources.tabs.compare': 'Comparar',
    'sources.tabs.timetravel': 'Time Travel',
    'sources.info.type': 'Tipo',
    'sources.info.status': 'Estado',
    'sources.info.tenant': 'Tenant',
    'sources.info.created': 'Creado',
    'sources.info.config': 'Configuración de conexión',
    'sources.info.delete': 'Eliminar fuente',

    // SQL tab
    'sources.sql.running': 'Ejecutando…',
    'sources.sql.run': '▶ Ejecutar consulta',
    'sources.sql.rowsMeta': '{rows} filas · {ms}ms',
    'sources.sql.resultsAria': 'Resultados de la consulta SQL',

    // Search tab
    'sources.search.aria': 'Búsqueda semántica',
    'sources.search.placeholder': 'Consulta de búsqueda semántica…',
    'sources.search.queryAria': 'Consulta de búsqueda',
    'sources.search.runAria': 'Ejecutar búsqueda',
    'sources.search.run': 'Buscar',
    'sources.search.empty': 'Sin resultados',

    // Index tab
    'sources.index.lead': 'Indexa texto en el motor de búsqueda vectorial. Después, agentes y humanos pueden buscarlo semánticamente.',
    'sources.index.placeholder': 'Pega el texto a indexar…',
    'sources.index.submit': 'Indexar documento',
    // State values are keys (rendered via t()) — the `.includes('success')`
    // color predicate selects on the `sources.index.success` key unchanged.
    'sources.index.success': 'Indexado correctamente',
    'sources.index.failure': 'Error al indexar',

    // ── Honesty surfaces — VERBATIM wording, never softened or reworded ──────
    'sources.honesty.sectionAria': 'Connector catalog and pipe health (forward)',
    'sources.honesty.title': 'Connector catalog & pipe health',
    'sources.honesty.lead1': 'The managed connector / CDC engine and the pipe engine are not mounted (wave-2',
    'sources.honesty.lead2': '). Rows render as gap — never a fabricated connector, sync status or success rate.',
    'sources.honesty.catalog': 'Managed connector catalog',
    'sources.honesty.catalogAria': 'Connector catalog (forward)',
    'sources.honesty.catalogRow': 'source class → target class · sync mode · watermark status',
    'sources.honesty.pipe': 'Pipe health',
    'sources.honesty.pipeAria': 'Pipe health (forward)',
    'sources.honesty.pipeRow': 'copy history · success rates · missed-file reload · stage → pipe → table lineage',
    'sources.honesty.pipeRates': 'failed feeds render honest rates',
    'sources.honesty.watermark': 'Watermark status',
    'sources.honesty.schedule': 'Sync schedule',
    'sources.honesty.nextFire': 'next fire',
    'sources.honesty.credential': 'Credential binding',
    'sources.honesty.credentialTitle': 'Human-only (agents never see or set credentials)',
    'sources.honesty.credentialNote': 'human-only · agent affordance hidden · secret values never rendered',
    'sources.honesty.compareAria': 'Compare (forward)',
    'sources.honesty.compareTitle': 'Compare (PK row diffs across versions)',
    'sources.honesty.compareLead': 'Dataset-history parity widget. Ships forward over the live',
    'sources.honesty.compareTail': 'APIs when built — parity is never claimed before the UI exists. No fabricated diffs are rendered here.',
    'sources.honesty.ttAria': 'Time Travel (forward)',
    'sources.honesty.ttTitle': 'Time Travel (query refine over pinned snapshot)',
    'sources.honesty.ttLead': 'Dataset-history parity widget (',
    'sources.honesty.ttMid': 'must-clone #5). Built over live',
    'sources.honesty.ttTail': '+ pinned snapshots when it ships. Never a fabricated point-in-time result.',
};

// Adopt into the locale engine at module load (single strings mechanism).
registerStringTable(viewSourcesText);

/** Resolve a string key through the locale engine (falls back to the key). */
export function t(key: string): string {
    return localeT(key);
}

/** Resolve with ICU `{token}` interpolation via the locale engine. */
export function tWith(key: string, tokens: Record<string, string | number>): string {
    return localeT(key, tokens);
}
