/**
 * Approvals decision strings — Spanish-canonical UI copy keyed by English i18n keys.
 *
 * House law (annex SR-01): UI copy is Spanish-canonical and every string is
 * addressed by an English key so the i18n package can swap lookups later
 * without touching component templates. Adopted into the ONE locale engine
 * (`lib/i18n`) via `registerStringTable` — the `shell-strings.ts` pattern.
 *
 * Honesty law: no copy here ever claims server enforcement — the decision bar
 * consumes the server verdict (`can_decide` · `decide_block_reason`, see
 * `approval-decision-bar.ts`); the `spec-only · gap` note marks the expected
 * verdict field being absent (fail-closed), never a derived substitute. The
 * table is es-EC-only: an `en` translation pass over these keys is a
 * documented gap and locale switching falls back to this canonical copy.
 */

import { registerStringTable, t as localeT } from '../../lib/i18n';

export const approvalsText: Record<string, string> = {
    // Decision bar (renders only when the server verdict is can_decide: true)
    'approvals.decision.title': 'Tomar decisión',
    'approvals.decision.neqChip': 'requester_id ≠ subject ✓',
    'approvals.decision.reasonPlaceholder': 'Motivo de la aprobación o el rechazo (opcional para aprobar, recomendado para rechazar)',
    'approvals.decision.approve': 'Aprobar',
    'approvals.decision.reject': 'Rechazar',
    'approvals.decision.processing': 'Procesando…',

    // Honest hidden states — one per server block reason (visible, never silently absent)
    'approvals.decision.ownRequestTitle': 'Solicitud propia — decisión solo por otro aprobador',
    'approvals.decision.ownRequestNote': 'REJECT-SELF · AC-14-003 — quien solicita nunca decide su propia solicitud: esta vista oculta los controles de decisión',
    'approvals.decision.readOnlyTitle': 'Solo lectura — sin permiso write:approvals',
    'approvals.decision.readOnlyNote': 'Los controles de decisión solo se renderizan con write:approvals (permiso emitido por el servidor)',
    'approvals.decision.notPendingTitle': 'Solicitud ya resuelta — sin decisión pendiente',
    'approvals.decision.notPendingNote': 'Este ítem ya fue resuelto (not_pending) — no hay verbos de decisión que renderizar',
    'approvals.decision.identityTitle': 'Identidad no verificable — decisión oculta (fail-closed)',
    'approvals.decision.identityNote': 'El servidor no pudo verificar la identidad de la sesión para este ítem — los controles se ocultan (fail-closed)',

    // Fail-closed tolerance — verdict field absent (older server) or unusable
    'approvals.decision.verdictMissingTitle': 'Veredicto del servidor ausente — decisión oculta (fail-closed)',
    'approvals.decision.verdictMissingNote': 'spec-only · gap: falta el campo esperado `can_decide` en el ítem del servidor — la consola nunca re-deriva; sin veredicto no hay controles de decisión',
    'approvals.decision.blockedTitle': 'Decisión bloqueada — motivo no reconocible (fail-closed)',
    'approvals.decision.blockedNote': 'El servidor indica que este sujeto no puede decidir sin un motivo reconocible (decide_block_reason ausente o desconocido) — los controles se ocultan sin derivar nada en la consola',
};

// Adopt into the locale engine at module load (single strings mechanism).
registerStringTable(approvalsText);

/** Resolve a string key through the locale engine (falls back to the key). */
export function t(key: string): string {
    return localeT(key);
}

/** Resolve with ICU `{token}` interpolation via the locale engine. */
export function tWith(key: string, tokens: Record<string, string>): string {
    return localeT(key, tokens);
}
