/**
 * `view-approvals` strings — Spanish-canonical UI copy keyed by English i18n keys.
 *
 * House law (annex SR-01): UI copy is Spanish-canonical and every string is
 * addressed by an English key so the i18n package can swap lookups later
 * without touching component templates. Adopted into the ONE locale engine
 * (`lib/i18n`) via `registerStringTable` — the `shell-strings.ts` /
 * `tool-map-strings.ts` / `approvals-strings.ts` pattern. The table is
 * es-EC-only: an `en` translation pass over these keys is a documented gap and
 * locale switching falls back to this canonical copy.
 *
 * Honesty law: nothing here claims server enforcement — the decision surface
 * itself lives in `components/approvals/approvals-strings.ts` and consumes the
 * server verdict. The request-type labels below are display labels only; the
 * enum VALUES (`action_execution` · `model_deployment` · `policy_change` ·
 * `data_export`) are technical identifiers and are never translated — the raw
 * enum is what renders as the fail-safe fallback.
 *
 * Untranslated on purpose: `Filter by status` (its rendered wording is bound
 * by `e2e/approvals-affordance.spec.ts` `getByLabel('Filter by status')` and
 * `e2e/**` is outside this claim — translation needs a paired e2e edit), the
 * `✕` close glyph and the `—` empty-value glyph.
 */

import { registerStringTable, t as localeT } from '../lib/i18n';

export const viewApprovalsText: Record<string, string> = {
    // Shared column / chrome vocabulary (identical copy across the tables)
    'approvalsView.type': 'Tipo',
    'approvalsView.resource': 'Recurso',
    'approvalsView.requester': 'Solicitante',
    'approvalsView.approver': 'Aprobador',
    'approvalsView.status': 'Estado',
    'approvalsView.created': 'Creado',
    'approvalsView.actions': 'Acciones',
    'approvalsView.reason': 'Motivo',
    'approvalsView.resolved': 'Resuelta',
    'approvalsView.loading': 'Cargando…',
    'approvalsView.refresh': 'Actualizar',

    // Header + tabs
    'approvalsView.landmark': 'Centro de aprobaciones',
    'approvalsView.title': 'Aprobaciones',
    'approvalsView.subtitle': 'Revisa y gestiona las solicitudes de aprobación',
    'approvalsView.tab.requests': 'Solicitudes',
    'approvalsView.tab.rules': 'Reglas',
    'approvalsView.tab.history': 'Historial',

    // Request-type display labels (the enum values stay technical)
    'approvalsView.type.actionExecution': 'Ejecución de acción',
    'approvalsView.type.modelDeployment': 'Despliegue de modelo',
    'approvalsView.type.policyChange': 'Cambio de política',
    'approvalsView.type.dataExport': 'Exportación de datos',

    // Requests tab
    'approvalsView.summary.pending': 'Pendientes',
    'approvalsView.summary.approvedToday': 'Aprobadas hoy',
    'approvalsView.summary.rejectedToday': 'Rechazadas hoy',
    'approvalsView.summary.total': 'Total',
    'approvalsView.filterByStatus': 'Filter by status',
    'approvalsView.filter.pending': 'Pendiente',
    'approvalsView.filter.approved': 'Aprobada',
    'approvalsView.filter.rejected': 'Rechazada',
    'approvalsView.filter.all': 'Todas',
    'approvalsView.refreshApprovals': 'Actualizar aprobaciones',
    'approvalsView.requests.aria': 'Solicitudes de aprobación',
    'approvalsView.requests.empty': 'No se encontraron solicitudes de aprobación',
    'approvalsView.requests.rowAria': '{type} por {requester}',
    'approvalsView.requests.review': 'Revisar',

    // Rules tab
    'approvalsView.rules.new': '+ Nueva regla',
    'approvalsView.rules.aria': 'Reglas de aprobación',
    'approvalsView.rules.name': 'Nombre',
    'approvalsView.rules.requestType': 'Tipo de solicitud',
    'approvalsView.rules.approvers': 'Aprobadores',
    'approvalsView.rules.timeout': 'Tiempo límite (h)',
    'approvalsView.rules.empty': 'No hay reglas de aprobación configuradas. Crea una para empezar.',
    'approvalsView.rules.enabled': 'Habilitada',
    'approvalsView.rules.disabled': 'Deshabilitada',

    // History tab
    'approvalsView.history.aria': 'Historial de aprobaciones',
    'approvalsView.history.empty': 'No hay aprobaciones resueltas',

    // Detail panel
    'approvalsView.detail.aria': 'Detalle de la solicitud de aprobación',
    'approvalsView.detail.title': 'Solicitud de aprobación',
    'approvalsView.detail.closePanel': 'Cerrar panel',
    'approvalsView.detail.requestType': 'Tipo de solicitud',
    'approvalsView.detail.expires': 'Expira',
    'approvalsView.detail.metadata': 'Metadatos',

    // Create-rule modal
    'approvalsView.modal.aria': 'Crear regla de aprobación',
    'approvalsView.modal.title': 'Crear regla de aprobación',
    'approvalsView.modal.close': 'Cerrar',
    'approvalsView.modal.name': 'Nombre *',
    'approvalsView.modal.namePlaceholder': 'p. ej. Aprobación de despliegue a producción',
    'approvalsView.modal.requestType': 'Tipo de solicitud *',
    'approvalsView.modal.requiredApprovers': 'Aprobadores requeridos',
    'approvalsView.modal.timeout': 'Tiempo límite (horas)',
    'approvalsView.modal.enabled': 'Habilitada:',
    'approvalsView.modal.toggleEnabled': 'Alternar regla habilitada',
    'approvalsView.modal.active': 'Activa',
    'approvalsView.modal.disabled': 'Deshabilitada',
    'approvalsView.modal.cancel': 'Cancelar',
    'approvalsView.modal.creating': 'Creando…',
    'approvalsView.modal.create': 'Crear regla',

    // Toasts
    'approvalsView.toast.approved': 'Solicitud aprobada',
    'approvalsView.toast.approveFailed': 'No se pudo aprobar',
    'approvalsView.toast.rejected': 'Solicitud rechazada',
    'approvalsView.toast.rejectFailed': 'No se pudo rechazar',
    'approvalsView.toast.ruleCreated': 'Regla creada',
    'approvalsView.toast.ruleFailed': 'No se pudo crear la regla',

    // Relative time
    'approvalsView.rel.now': 'hace un momento',
    'approvalsView.rel.minutes': 'hace {n} min',
    'approvalsView.rel.hours': 'hace {n} h',
    'approvalsView.rel.days': 'hace {n} d',
};

// Adopt into the locale engine at module load (single strings mechanism).
registerStringTable(viewApprovalsText);

/** Resolve a string key through the locale engine (falls back to the key). */
export function t(key: string): string {
    return localeT(key);
}

/** Resolve with ICU `{token}` interpolation via the locale engine. */
export function tWith(key: string, tokens: Record<string, string | number>): string {
    return localeT(key, tokens);
}
