/**
 * `view-notifications` strings — Spanish-canonical UI copy keyed by English i18n keys.
 *
 * House law (annex SR-01): UI copy is Spanish-canonical and every string is
 * addressed by an English key so the i18n package can swap lookups later
 * without touching component templates. Adopted into the ONE locale engine
 * (`lib/i18n`) via `registerStringTable` — the `shell-strings.ts` /
 * `tool-map-strings.ts` / `approvals-strings.ts` pattern. The table is
 * es-EC-only: an `en` translation pass over these keys is a documented gap and
 * locale switching falls back to this canonical copy.
 *
 * Untranslated on purpose (technical identifiers): the notification type and
 * channel ENUM values rendered as data (`information`/`warning`/`error`/
 * `success` badges from `n.type`, `in-app`/`email`/`slack` channel heads via
 * `ch.replace('_','-')`) — those are server-driven identifiers, not copy; the
 * `resource_type` chip; the `—` glyph. The type-filter OPTION labels are
 * static copy and ARE translated (`notifications.typeFilter.*`).
 */

import { registerStringTable, t as localeT } from '../lib/i18n';

export const viewNotificationsText: Record<string, string> = {
    // Chrome
    'notifications.landmark': 'Centro de notificaciones',
    'notifications.title': 'Notificaciones',
    'notifications.subtitle': 'Mantente informado sobre eventos y actualizaciones del sistema',
    'notifications.markAllRead': 'Marcar todas como leídas',
    'notifications.markAllReadAria': 'Marcar todas las notificaciones como leídas',
    'notifications.tab.notifications': 'Notificaciones',
    'notifications.tab.preferences': 'Preferencias',

    // Summary cards
    'notifications.summary.total': 'Total',
    'notifications.summary.unread': 'Sin leer',
    'notifications.summary.read': 'Leídas',

    // Filters
    'notifications.filter.readAria': 'Filtrar por estado de lectura',
    'notifications.filter.all': 'Todas',
    'notifications.filter.unread': 'Sin leer',
    'notifications.filter.read': 'Leídas',
    'notifications.filter.typeAria': 'Filtrar por tipo de notificación',
    'notifications.filter.allTypes': 'Todos los tipos',
    'notifications.typeFilter.information': 'Información',
    'notifications.typeFilter.warning': 'Advertencia',
    'notifications.typeFilter.error': 'Error',
    'notifications.typeFilter.success': 'Éxito',
    'notifications.filter.refreshAria': 'Actualizar notificaciones',
    'notifications.refresh': 'Actualizar',
    'notifications.loading': 'Cargando…',
    'notifications.empty': 'No se encontraron notificaciones',
    'notifications.unreadSuffix': ' (sin leer)',
    'notifications.markRead': 'Marcar leída',
    'notifications.readState': 'Leída',

    // Preferences tab
    'notifications.prefs.loading': 'Cargando preferencias…',
    'notifications.prefs.title': 'Preferencias de notificación',
    'notifications.prefs.lead': 'Controla qué canales reciben notificaciones para cada tipo de evento',
    'notifications.prefs.empty': 'No hay preferencias configuradas',
    'notifications.prefs.tableAria': 'Preferencias de notificación',
    'notifications.prefs.eventType': 'Tipo de evento',
    'notifications.prefs.toggleAria': 'Alternar {eventType} {channel}',

    // Toasts
    'notifications.toast.markedAll': 'Todas las notificaciones marcadas como leídas',
    'notifications.toast.markAllFailed': 'No se pudieron marcar todas como leídas',

    // Relative time
    'notifications.rel.now': 'ahora mismo',
    'notifications.rel.minutes': 'hace {n} min',
    'notifications.rel.hours': 'hace {n} h',
    'notifications.rel.days': 'hace {n} d',
};

// Adopt into the locale engine at module load (single strings mechanism).
registerStringTable(viewNotificationsText);

/** Resolve a string key through the locale engine (falls back to the key). */
export function t(key: string): string {
    return localeT(key);
}

/** Resolve with ICU `{token}` interpolation via the locale engine. */
export function tWith(key: string, tokens: Record<string, string | number>): string {
    return localeT(key, tokens);
}
