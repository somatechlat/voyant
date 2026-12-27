/**
 * `voyant-eval-drawer` strings — Spanish-canonical UI copy keyed by English
 * i18n keys (SR-01), adopted into the ONE locale engine (`lib/i18n`).
 */

import { registerStringTable, t as localeT } from '../lib/i18n';

export const evalDrawerText: Record<string, string> = {
    'evals.drawer.title': 'Detalles de la ejecución',
    'evals.drawer.close': 'Cerrar',
    'evals.drawer.loading': 'Cargando resultados…',
    'evals.drawer.error': 'No se pudieron cargar los resultados de la ejecución',
    'evals.drawer.empty': 'Esta ejecución no tiene métricas registradas.',
    'evals.drawer.input': 'Entrada',
    'evals.drawer.expected': 'Esperado',
    'evals.drawer.actual': 'Salida real',
    'evals.drawer.details': 'Detalles del evaluador',
    'evals.drawer.score': 'Puntaje',
    'evals.drawer.verdict': 'Veredicto',
    'evals.drawer.target': 'Objetivo',
    'evals.drawer.triggeredBy': 'Iniciada por',
    'evals.drawer.missing': '—',
};

registerStringTable(evalDrawerText);

export function t(key: string): string {
    return localeT(key);
}
