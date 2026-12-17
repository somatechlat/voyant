/**
 * `view-webhooks` strings — Spanish-canonical UI copy keyed by English i18n keys.
 *
 * House law (annex SR-01): UI copy is Spanish-canonical and every string is
 * addressed by an English key so the i18n package can swap lookups later
 * without touching component templates. Adopted into the ONE locale engine
 * (`lib/i18n`) via `registerStringTable` — the `shell-strings.ts` /
 * `tool-map-strings.ts` / `approvals-strings.ts` pattern. The table is
 * es-EC-only: an `en` translation pass over these keys is a documented gap and
 * locale switching falls back to this canonical copy.
 *
 * Untranslated on purpose (technical identifiers): the webhook EVENT ids
 * (`job.completed`, `pipeline.failed`, …) — they are API event names rendered
 * `font-mono` and sent verbatim to the server; the status/delivery-status enum
 * values (`active`/`inactive`, `success`/`pending`/`failed`/`retrying`) which
 * are dynamic server data rendered by the badge helpers; the `URL` column
 * header and `https://example.com/webhook` example; the `✕` and `—` glyphs;
 * the `attempts / max_retries` numeric display and the HMAC/`s` unit hints.
 */

import { registerStringTable, t as localeT } from '../lib/i18n';

export const viewWebhooksText: Record<string, string> = {
    // Chrome
    'webhooks.landmark': 'Webhooks',
    'webhooks.title': 'Webhooks',
    'webhooks.subtitle': 'Gestiona las suscripciones de webhooks y monitorea el historial de entregas',
    'webhooks.refresh': 'Actualizar',
    'webhooks.create.button': '+ Crear webhook',
    'webhooks.retry': 'Reintentar',
    'webhooks.error.load': 'No se pudieron cargar los webhooks',
    'webhooks.loading': 'Cargando webhooks…',

    // Webhooks table
    'webhooks.table.title': 'Suscripciones de webhook',
    'webhooks.table.count': '{count} webhooks',
    'webhooks.table.aria': 'Webhooks',
    'webhooks.col.url': 'URL',
    'webhooks.col.events': 'Eventos',
    'webhooks.col.status': 'Estado',
    'webhooks.col.lastDelivery': 'Última entrega',
    'webhooks.col.failures': 'Fallos',
    'webhooks.col.actions': 'Acciones',
    'webhooks.table.emptyTitle': 'No hay webhooks configurados',
    'webhooks.table.emptyNote': 'Crea un webhook para recibir notificaciones de eventos por HTTP POST.',
    'webhooks.table.deliveries': 'Entregas',
    'webhooks.table.disable': 'Desactivar',
    'webhooks.table.enable': 'Activar',
    'webhooks.table.delete': 'Eliminar',

    // Delivery history
    'webhooks.delivery.title': 'Historial de entregas —',
    'webhooks.delivery.count': '{count} entregas',
    'webhooks.delivery.loading': 'Cargando entregas…',
    'webhooks.delivery.empty': 'No hay entregas registradas para este webhook.',
    'webhooks.col.eventType': 'Tipo de evento',
    'webhooks.col.attempts': 'Intentos',
    'webhooks.col.response': 'Respuesta',
    'webhooks.col.error': 'Error',
    'webhooks.col.timestamp': 'Marca de tiempo',

    // Create modal
    'webhooks.modal.aria': 'Crear webhook',
    'webhooks.modal.title': 'Crear webhook',
    'webhooks.modal.urlLabel': 'URL *',
    'webhooks.modal.description': 'Descripción',
    'webhooks.modal.descriptionPlaceholder': 'Para qué sirve este webhook',
    'webhooks.modal.events': 'Eventos *',
    'webhooks.modal.secret': 'Secret (se genera automáticamente si está vacío)',
    'webhooks.modal.secretPlaceholder': 'Secret HMAC generado automáticamente',
    'webhooks.modal.maxRetries': 'Reintentos máximos',
    'webhooks.modal.initialBackoff': 'Espera inicial (s)',
    'webhooks.modal.backoffMultiplier': 'Multiplicador de espera',
    'webhooks.modal.cancel': 'Cancelar',
    'webhooks.modal.creating': 'Creando…',
};

// Adopt into the locale engine at module load (single strings mechanism).
registerStringTable(viewWebhooksText);

/** Resolve a string key through the locale engine (falls back to the key). */
export function t(key: string): string {
    return localeT(key);
}

/** Resolve with ICU `{token}` interpolation via the locale engine. */
export function tWith(key: string, tokens: Record<string, string | number>): string {
    return localeT(key, tokens);
}
