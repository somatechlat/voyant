/**
 * Message catalog — VOYANT-DESIGN-07 §8.2 (keys are stable ICU ids grouped by
 * surface; ES-EC is the source locale and EN is a required sibling).
 *
 * House rule: keys are English identifiers; ES-EC copy is canonical and the
 * EN catalog is compile-time checked for key parity (SR-01 — a missing EN
 * string is a build defect). Every value is an ICU message (SR-02): named
 * placeholders only, never concatenation.
 *
 * Kichwa honesty (§8.3): the `kichwa` column below is structure + glossary
 * only — there is NO shipped Kichwa translation and none is claimed. Terms
 * carry status `candidate · community-reviewed · rejected`; only
 * `community-reviewed` terms may render in a Kichwa UI pass, and no term has
 * community review evidence yet, so every entry ships `term: null` with its
 * status = `candidate` (a documented gap, SR-01). A Kichwa selection falls
 * back to ES-EC with `lang="es-EC"` — untranslated strings are never mixed
 * into the UI.
 */

export type Locale = 'es-EC' | 'en';

/** UI locales that render a full catalog. */
export const UI_LOCALES: readonly Locale[] = ['es-EC', 'en'] as const;

/** Selector entry for Kichwa: glossary-only, UI stays in ES-EC (§8.3). */
export const KICHWA_SELECTOR_VALUE = 'kichwa';

export const esEC = {
    // shell — frame-level chrome
    'shell.copy': 'Copiar',
    'shell.copied': 'Copiado',
    'shell.copy_failed': 'No se pudo copiar',

    // theme (PLAN-M0-01)
    'theme.toggle.title': 'Cambiar tema',
    'theme.dark': 'Tema oscuro',
    'theme.light': 'Tema claro',

    // language (PLAN-M0-01 · SR-01)
    'language.label': 'Idioma',
    'language.es': 'Español (Ecuador)',
    'language.en': 'Inglés',
    'language.kichwa': 'Kichwa',
    'language.kichwa_status': 'glosario — interfaz en es-EC',

    // tenant binding truth (F-13-13 · AC-00-002)
    'tenant.chip.title': 'Estado de la vinculación JWT ↔ X-Tenant-ID',
    'tenant.bound': 'JWT ↔ tenant vinculado',
    'tenant.mismatch': 'MISMATCH — las solicitudes devolverán 403',
    'tenant.jwt_tenant': 'Tenant del token: {tenant}',
    'tenant.jwt_label': 'Tenant del token (JWT)',
    'tenant.bound_tenant': 'Tenant vinculado: {tenant}',
    'tenant.bound_label': 'Tenant vinculado (X-Tenant-ID)',

    // denied (hard 403 card — error grammar VOYANT-DESIGN-07 §5 + state matrix §5)
    'denied.title': 'Solicitud denegada',
    'denied.what': 'Esta solicitud fue denegada.',
    'denied.why_label': 'Motivo (verbatim del servidor)',
    'denied.next_label': 'Qué hacer a continuación',
    'denied.next.tenant': 'Vuelve al tenant del token o vuelve a iniciar sesión.',
    'denied.next.permission': 'Pide la concesión a quien administra el tenant.',
    'denied.request_id': 'ID de solicitud',
    'denied.tenant_label': 'Tenant',
    'denied.no_substitution': 'Sin datos sustituidos: esta tarjeta reemplaza a la tabla.',
    'denied.action.retry': 'Reintentar solicitud',
    'denied.action.rebind': 'Volver al tenant del token',
    'denied.action.logout': 'Cerrar sesión',

    // degraded (policy-store outage — fixed banner copy, screens supply copy only)
    'failclosed.degraded.banner': 'Gobernanza no disponible — las acciones están DENEGADAS y auditadas.',
    'failclosed.degraded.detail': 'La tienda de políticas no responde — postura denegar por defecto (deny-overrides).',
    'failclosed.degraded.scope': 'Escrituras deshabilitadas · lecturas marcadas sin verificar',
    'failclosed.degraded.retry': 'Reintentar con la tienda de políticas',
    'failclosed.unverified.chip': 'sin verificar',
    'failclosed.unverified.title': 'Lectura sin verificar — la tienda de políticas no responde',

    // offline (AC-00-011 — last sync + queued writes "pending review")
    'offline.banner': 'Sin conexión — mostrando el último estado sincronizado a las {time}',
    'offline.banner_no_sync': 'Sin conexión — sin estado sincronizado todavía',
    'offline.last_sync': 'Última sincronización: {time}',
    'offline.queue.title': 'Escrituras en cola — revisión pendiente',
    'offline.queue.count': '=0 {sin escrituras en cola} one {{count} escritura en cola} other {{count} escrituras en cola}',
    'offline.queue.note': 'Nunca se reintentan en silencio.',
    'offline.queue.status': 'pendiente de revisión',
    'offline.queue.send_now': 'Enviar ahora',
    'offline.queue.discard': 'Descartar',
    'offline.queue.send_disabled': 'Disponible al recuperar la conexión',
    'offline.undo.disabled': 'Deshacer requiere el ledger',

    // ids (SR-05 · SR-10 — middle truncation + copy + full value in title)
    'id.copy_title': 'Copiar el valor completo',

    // list load failures (AC-13-002 / AC-13-005 — never a silent empty list)
    'error.unavailable.title': 'Servicio no disponible',
    'error.unavailable.what': 'No se pudo cargar esta lista.',
    'error.unavailable.why': 'La solicitud falló o no hay conexión.',
    'error.unavailable.next': 'Reintenta cuando el servicio responda — no se muestran datos sustituidos.',
    'error.unavailable.reload': 'Recargar',
} as const;

export type MessageKey = keyof typeof esEC;

/** EN sibling — key parity enforced by the type (SR-01). */
export const en: Record<MessageKey, string> = {
    'shell.copy': 'Copy',
    'shell.copied': 'Copied',
    'shell.copy_failed': 'Copy failed',

    'theme.toggle.title': 'Toggle theme',
    'theme.dark': 'Dark theme',
    'theme.light': 'Light theme',

    'language.label': 'Language',
    'language.es': 'Spanish (Ecuador)',
    'language.en': 'English',
    'language.kichwa': 'Kichwa',
    'language.kichwa_status': 'glossary — UI in es-EC',

    'tenant.chip.title': 'JWT ↔ X-Tenant-ID binding status',
    'tenant.bound': 'JWT ↔ tenant bound',
    'tenant.mismatch': 'MISMATCH — requests will 403',
    'tenant.jwt_tenant': 'Token tenant: {tenant}',
    'tenant.jwt_label': 'Token tenant (JWT)',
    'tenant.bound_tenant': 'Bound tenant: {tenant}',
    'tenant.bound_label': 'Bound tenant (X-Tenant-ID)',

    'denied.title': 'Request denied',
    'denied.what': 'This request was denied.',
    'denied.why_label': 'Reason (verbatim from the server)',
    'denied.next_label': 'What to do next',
    'denied.next.tenant': "Switch back to the token's tenant or sign in again.",
    'denied.next.permission': 'Ask a tenant admin for the grant.',
    'denied.request_id': 'Request ID',
    'denied.tenant_label': 'Tenant',
    'denied.no_substitution': 'No data is substituted: this card replaces the table.',
    'denied.action.retry': 'Retry request',
    'denied.action.rebind': "Switch back to token's tenant",
    'denied.action.logout': 'Sign out',

    'failclosed.degraded.banner': 'Governance unavailable — actions are DENIED and audited.',
    'failclosed.degraded.detail': 'The policy store is not responding — deny-by-default posture (deny-overrides).',
    'failclosed.degraded.scope': 'Writes disabled · reads marked unverified',
    'failclosed.degraded.retry': 'Retry the policy store',
    'failclosed.unverified.chip': 'unverified',
    'failclosed.unverified.title': 'Unverified read — the policy store is not responding',

    'offline.banner': 'Offline — showing last synced state at {time}',
    'offline.banner_no_sync': 'Offline — no synced state yet',
    'offline.last_sync': 'Last sync: {time}',
    'offline.queue.title': 'Queued writes — pending review',
    'offline.queue.count': '=0 {no queued writes} one {{count} queued write} other {{count} queued writes}',
    'offline.queue.note': 'Never retried silently.',
    'offline.queue.status': 'pending review',
    'offline.queue.send_now': 'Send now',
    'offline.queue.discard': 'Discard',
    'offline.queue.send_disabled': 'Available once back online',
    'offline.undo.disabled': 'Undo requires the ledger',

    'id.copy_title': 'Copy the full value',

    'error.unavailable.title': 'Service unavailable',
    'error.unavailable.what': 'This list could not be loaded.',
    'error.unavailable.why': 'The request failed or there is no connection.',
    'error.unavailable.next': 'Retry once the service responds — no substituted data is shown.',
    'error.unavailable.reload': 'Reload',
};

export const catalog: Record<Locale, Record<MessageKey, string>> = {
    'es-EC': esEC,
    en,
};

/**
 * Kichwa glossary column (§8.3) — structure + glossary only, NOT a
 * translation. Rows reference the §8.1 vocabulary lock; `term` stays null
 * until a candidate is proposed and `community-reviewed` is the only status
 * that may ever render in a Kichwa UI pass (none does today).
 */
export type KichwaTermStatus = 'candidate' | 'community-reviewed' | 'rejected';

export interface KichwaGlossaryEntry {
    /** Locked ES-EC term (vocabulary lock, VOYANT-DESIGN-07 §8.1). */
    readonly esEC: string;
    /** Locked EN term. */
    readonly en: string;
    /** Proposed Kichwa term — null while none exists (documented gap). */
    readonly kichwa: string | null;
    readonly status: KichwaTermStatus;
}

export const kichwaGlossary: readonly KichwaGlossaryEntry[] = [
    { esEC: 'agente', en: 'agent', kichwa: null, status: 'candidate' },
    { esEC: 'persona titular / operador', en: 'principal / operator', kichwa: null, status: 'candidate' },
    { esEC: 'grant', en: 'grant', kichwa: null, status: 'candidate' },
    { esEC: 'aprobación', en: 'approval', kichwa: null, status: 'candidate' },
    { esEC: 'decisión de política', en: 'policy decision', kichwa: null, status: 'candidate' },
    { esEC: 'recibo', en: 'receipt', kichwa: null, status: 'candidate' },
    { esEC: 'deshacer (recibo inverso)', en: 'undo (inverse receipt)', kichwa: null, status: 'candidate' },
    { esEC: 'dato protegido', en: 'protected data', kichwa: null, status: 'candidate' },
    { esEC: 'sin acceso — redactado', en: 'redacted — no access', kichwa: null, status: 'candidate' },
    { esEC: 'residencia de datos', en: 'data residency', kichwa: null, status: 'candidate' },
];
