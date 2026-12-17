/**
 * `view-agents-tabs` strings — Spanish-canonical UI copy keyed by English i18n keys.
 *
 * House law (annex SR-01): UI copy is Spanish-canonical and every string is
 * addressed by an English key so the i18n package can swap lookups later
 * without touching component templates. Adopted into the ONE locale engine
 * (`lib/i18n`) via `registerStringTable` — the `shell-strings.ts` /
 * `tool-map-strings.ts` / `approvals-strings.ts` pattern. The table is
 * es-EC-only: an `en` translation pass over these keys is a documented gap and
 * locale switching falls back to this canonical copy.
 *
 * Untranslated on purpose: the quoted `"+ New Agent"` button label in the
 * definitions empty state (it names the literal affordance shipped in
 * `view-agents.ts`, and `e2e/interactions.spec.ts` + `e2e/tool-sheet-mapping.spec.ts`
 * bind that button by the `/new agent/i` text), the `ms`/`rps`/`%`/`K`/`M` unit
 * suffixes and the `—` empty-value glyph.
 */

import { registerStringTable, t as localeT } from '../lib/i18n';

export const viewAgentsTabsText: Record<string, string> = {
    // Shared column vocabulary (identical copy across the four tables)
    'agentsTabs.status': 'Estado',
    'agentsTabs.agent': 'Agente',
    'agentsTabs.actions': 'Acciones',
    'agentsTabs.refresh': 'Actualizar',

    // Definitions table
    'agentsTabs.definitions.aria': 'Definiciones de agentes',
    'agentsTabs.definitions.name': 'Nombre',
    'agentsTabs.definitions.model': 'Modelo',
    'agentsTabs.definitions.tools': 'Herramientas',
    'agentsTabs.definitions.created': 'Creado',
    'agentsTabs.definitions.empty': 'No hay agentes definidos. Haz clic en "+ New Agent" para crear uno.',
    'agentsTabs.definitions.rowAria': 'Agente: {name}',
    'agentsTabs.definitions.noDescription': 'Sin descripción',
    'agentsTabs.definitions.toolsUnit': 'herramientas',
    'agentsTabs.definitions.edit': 'Editar',
    'agentsTabs.definitions.editAria': 'Editar agente {name}',
    'agentsTabs.definitions.delete': 'Eliminar',
    'agentsTabs.definitions.deleteAria': 'Eliminar agente {name}',

    // Sessions table
    'agentsTabs.sessions.aria': 'Sesiones de agente en vivo',
    'agentsTabs.sessions.sessionId': 'ID de sesión',
    'agentsTabs.sessions.user': 'Usuario',
    'agentsTabs.sessions.messages': 'Mensajes',
    'agentsTabs.sessions.started': 'Inicio',
    'agentsTabs.sessions.emptyTitle': 'No hay sesiones activas',
    'agentsTabs.sessions.emptyNote': 'Las sesiones del agente aparecerán aquí en tiempo real cuando la integración WebSocket esté completa. Vuelve pronto para el seguimiento de sesiones en vivo.',

    // Evaluations table
    'agentsTabs.evals.refreshAria': 'Actualizar evaluaciones',
    'agentsTabs.evals.newAria': 'Crear una nueva evaluación',
    'agentsTabs.evals.new': '+ Nueva evaluación',
    'agentsTabs.evals.aria': 'Evaluaciones de agentes',
    'agentsTabs.evals.evaluation': 'Evaluación',
    'agentsTabs.evals.score': 'Puntuación',
    'agentsTabs.evals.runs': 'Ejecuciones',
    'agentsTabs.evals.passed': 'Aprobadas',
    'agentsTabs.evals.empty': 'Aún no hay evaluaciones. Crea una para probar tus agentes.',
    'agentsTabs.evals.run': 'Ejecutar',
    'agentsTabs.evals.runAria': 'Ejecutar evaluación {name}',

    // Deployments
    'agentsTabs.deploys.refreshAria': 'Actualizar despliegues',
    'agentsTabs.deploys.loading': 'Cargando despliegues…',
    'agentsTabs.deploys.empty': 'Aún no hay despliegues de modelos. Despliega un modelo desde el Registro de modelos para crear un endpoint.',
    'agentsTabs.deploys.rowAria': 'Despliegue: {name}',
    'agentsTabs.deploys.invocations': 'Invocaciones',
    'agentsTabs.deploys.avgLatency': 'Latencia media',
    'agentsTabs.deploys.model': 'Modelo:',
    'agentsTabs.deploys.recentMetrics': '{name} — Métricas recientes',
    'agentsTabs.deploys.dataPoints': '{count} puntos de datos',
    'agentsTabs.deploys.p50': 'Latencia P50',
    'agentsTabs.deploys.p95': 'Latencia P95',
    'agentsTabs.deploys.p99': 'Latencia P99',
    'agentsTabs.deploys.throughput': 'Rendimiento',
    'agentsTabs.deploys.errorRate': 'Tasa de error',
};

// Adopt into the locale engine at module load (single strings mechanism).
registerStringTable(viewAgentsTabsText);

/** Resolve a string key through the locale engine (falls back to the key). */
export function t(key: string): string {
    return localeT(key);
}

/** Resolve with ICU `{token}` interpolation via the locale engine. */
export function tWith(key: string, tokens: Record<string, string | number>): string {
    return localeT(key, tokens);
}
