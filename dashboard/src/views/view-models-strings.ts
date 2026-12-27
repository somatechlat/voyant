/**
 * `view-models` strings — Spanish-canonical UI copy keyed by English i18n keys.
 *
 * House law (annex SR-01): UI copy is Spanish-canonical and every string is
 * addressed by an English key so the i18n package can swap lookups later
 * without touching component templates. Adopted into the ONE locale engine
 * (`lib/i18n`) via `registerStringTable` — the `shell-strings.ts` /
 * `tool-map-strings.ts` / `approvals-strings.ts` pattern. The table is
 * es-EC-only: an `en` translation pass over these keys is a documented gap and
 * locale switching falls back to this canonical copy.
 *
 * Untranslated on purpose (technical identifiers): the percentile dataset
 * labels `p50`/`p95`/`p99`, the `ms` unit suffix, the `v` version prefix, the
 * `✕`/`—` glyphs, and the stage/status ENUM values rendered as data by
 * `stageBadge`/`statusBadge` (`none`/`staging`/`production`/`archived`,
 * `active`/`inactive`) and `v.status` — server-driven identifiers, not copy.
 * The `Input JSON` default payload is a JSON sample, not copy.
 */

import { registerStringTable, t as localeT } from '../lib/i18n';

export const viewModelsText: Record<string, string> = {
    // Chrome
    'models.landmark': 'Servicio de modelos',
    'models.title': 'Servicio de modelos',
    'models.subtitle': 'Gestiona el registro de modelos, endpoints y predicciones',
    'models.refresh': 'Actualizar',
    'models.deploy.button': '+ Desplegar modelo',
    'models.retry': 'Reintentar',
    'models.error.load': 'No se pudieron cargar los datos del modelo',
    'models.loading': 'Cargando modelos y endpoints…',

    // Predict section
    'models.predict.title': 'Predecir',
    'models.predict.selectEndpoint': 'Seleccionar endpoint…',
    'models.predict.running': 'Prediciendo…',
    'models.predict.run': 'Predecir',
    'models.predict.input': 'JSON de entrada',
    'models.predict.result': 'Resultado',
    'models.predict.empty': 'Aún sin predicción',
    'models.predict.failed': 'La predicción falló',

    // Models table
    'models.table.title': 'Modelos registrados',
    'models.table.count': '=1 {1 modelo} other {{count} modelos}',
    'models.table.aria': 'Modelos registrados',
    'models.col.name': 'Nombre',
    'models.col.versions': 'Versiones',
    'models.col.latestStage': 'Última etapa',
    'models.col.created': 'Creado',
    'models.col.actions': 'Acciones',
    'models.table.emptyTitle': 'No hay modelos registrados',
    'models.table.emptyNote': 'Registra un modelo para empezar a desplegar y servir predicciones.',
    'models.table.viewVersions': 'Ver versiones',

    // Endpoints table
    'models.endpoints.title': 'Endpoints de servicio',
    'models.endpoints.count': '=1 {1 endpoint} other {{count} endpoints}',
    'models.endpoints.aria': 'Endpoints de servicio',
    'models.col.endpointName': 'Nombre del endpoint',
    'models.col.status': 'Estado',
    'models.col.modelVersion': 'Versión del modelo',
    'models.col.invocations': 'Invocaciones',
    'models.col.avgLatency': 'Latencia media',
    'models.endpoints.emptyTitle': 'No hay endpoints configurados',
    'models.endpoints.emptyNote': 'Despliega un modelo para crear un endpoint de servicio.',
    'models.endpoints.metrics': 'Métricas',
    'models.endpoints.rollback': 'Revertir',

    // Metrics section
    'models.metrics.title': 'Métricas de latencia —',
    'models.metrics.invocations': 'Invocaciones:',
    'models.metrics.avgLatency': 'Latencia media:',
    'models.metrics.loading': 'Cargando métricas…',
    'models.metrics.empty': 'No hay datos de métricas disponibles.',

    // Detail panel
    'models.detail.loading': 'Cargando detalles del modelo…',
    'models.detail.aria': 'Modelo: {name}',
    'models.detail.versionCount': '=1 {1 versión} other {{count} versiones}',
    'models.detail.description': 'Descripción',
    'models.detail.versions': 'Versiones',
    'models.col.version': 'Versión',
    'models.col.stage': 'Etapa',
    'models.col.metrics': 'Métricas',
    'models.detail.noVersions': 'No hay versiones disponibles.',
    'models.detail.close': 'Cerrar',

    // CRUCIBLE evals (Phase 1.4)
    'evals.section.title': 'Evaluaciones CRUCIBLE',
    'evals.section.subtitle': 'Suites, ejecuciones y detalles por caso',
    'evals.suites.empty': 'No hay suites de evaluación registradas.',
    'evals.runs.empty': 'No hay ejecuciones para esta suite.',
    'evals.col.target': 'Objetivo',
    'evals.col.status': 'Estado',
    'evals.col.started': 'Iniciada',
    'evals.col.actions': 'Acciones',
    'evals.details': 'Ver detalles',
    'evals.error.load': 'No se pudieron cargar las evaluaciones',
};

// Adopt into the locale engine at module load (single strings mechanism).
registerStringTable(viewModelsText);

/** Resolve a string key through the locale engine (falls back to the key). */
export function t(key: string): string {
    return localeT(key);
}

/** Resolve with ICU `{token}` interpolation via the locale engine. */
export function tWith(key: string, tokens: Record<string, string | number>): string {
    return localeT(key, tokens);
}
