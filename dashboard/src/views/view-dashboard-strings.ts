/**
 * `view-dashboard` strings — Spanish-canonical UI copy keyed by English i18n keys.
 *
 * House law (annex SR-01): UI copy is Spanish-canonical and every string is
 * addressed by an English key so the i18n package can swap lookups later
 * without touching component templates. Adopted into the ONE locale engine
 * (`lib/i18n`) via `registerStringTable` — the `shell-strings.ts` /
 * `tool-map-strings.ts` / `approvals-strings.ts` pattern. The table is
 * es-EC-only: an `en` translation pass over these keys is a documented gap and
 * locale switching falls back to this canonical copy.
 *
 * Untranslated on purpose (technical identifiers): the `VOYANT` product word,
 * the `—`/`🔍`/`✕`/`🟢`/`🗄️`/`⚡`/`🤖`/`📋` glyphs, the chart-legend dataset
 * name `Jobs`, and the data-fallback literals `unknown` / `other` / `Job`
 * rendered only when a server field is missing. Service/job STATE tokens
 * (`healthy`/`unhealthy`, `succeeded`/`running`) stay as CSS predicates and
 * data; only their aria labels and trend copy are translated.
 */

import { registerStringTable, t as localeT } from '../lib/i18n';

export const viewDashboardText: Record<string, string> = {
    // Chrome
    'dashboard.landmark': 'Descripción general del panel',
    'dashboard.title': 'Panel',
    'dashboard.env': '— entorno {env}',

    // Cross-filter banner
    'dashboard.filter.by': 'Filtrado por:',
    'dashboard.filter.from': '(desde {source})',
    'dashboard.filter.clear': 'Limpiar filtro',

    // Metric cards
    'dashboard.metric.services': 'Servicios',
    'dashboard.metric.sources': 'Fuentes de datos',
    'dashboard.metric.jobs': 'Trabajos totales',
    'dashboard.metric.agents': 'Agentes activos',
    'dashboard.metric.templates': 'Plantillas',
    'dashboard.trend.allHealthy': 'Todo saludable',
    'dashboard.trend.degraded': 'Degradado',
    'dashboard.trend.runningNow': 'Ejecutándose ahora',
    'dashboard.metricsAria': 'Métricas clave',

    // Charts
    'dashboard.chart.jobsAria': 'Gráfico de distribución de trabajos',
    'dashboard.chart.jobDistribution': 'Distribución de trabajos',
    'dashboard.chart.filtered': '(filtrado)',
    'dashboard.chart.noJobs': 'Aún no hay trabajos',
    'dashboard.chart.sourcesAria': 'Gráfico de distribución de tipos de fuente',
    'dashboard.chart.sourceTypes': 'Tipos de fuente',
    'dashboard.chart.noSources': 'No hay fuentes configuradas',
    'dashboard.pivot.title': 'Pivote: trabajos por tipo × estado',
    'dashboard.pivot.empty': 'Sin datos para pivotar',

    // Service health
    'dashboard.svc.regionAria': 'Estado de salud de los servicios',
    'dashboard.svc.title': 'Salud de los servicios',
    'dashboard.svc.listAria': 'Lista de salud de los servicios',
    'dashboard.svc.rowAria': '{name}: {health}',
    'dashboard.svc.healthy': 'saludable',
    'dashboard.svc.unhealthy': 'no saludable',
    'dashboard.svc.loading': 'Cargando servicios…',

    // Recent jobs
    'dashboard.jobs.regionAria': 'Trabajos recientes',
    'dashboard.jobs.title': 'Trabajos recientes',
    'dashboard.jobs.listAria': 'Lista de trabajos recientes',
    'dashboard.jobs.rowAria': 'Trabajo {type}: {status}',
    'dashboard.jobs.empty': 'Sin trabajos recientes',
};

// Adopt into the locale engine at module load (single strings mechanism).
registerStringTable(viewDashboardText);

/** Resolve a string key through the locale engine (falls back to the key). */
export function t(key: string): string {
    return localeT(key);
}

/** Resolve with ICU `{token}` interpolation via the locale engine. */
export function tWith(key: string, tokens: Record<string, string | number>): string {
    return localeT(key, tokens);
}
