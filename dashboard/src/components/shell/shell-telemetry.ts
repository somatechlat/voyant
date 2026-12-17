/**
 * Shell telemetry — AC-00-007 (annex 00 §13): every shell action emits its
 * §13 event and reaches `/admin/audit` within 1 request carrying
 * actor + tenant + route.
 *
 * The eight `voyant.shell.*` events and their payload keys are the annex §13
 * list verbatim — the shapes here are the contract of record, never invented:
 *
 *   voyant.shell.nav            {route, from}
 *   voyant.shell.palette_open   {trigger:'kbd'|'click'}
 *   voyant.shell.palette_command {command_id}
 *   voyant.shell.tenant_switch  {from_tenant, to_tenant, outcome}
 *   voyant.shell.rail_message   {chars, has_context}
 *   voyant.shell.rail_action    {action:'approve'|'reject'|'amend'|'freeze'}
 *   voyant.shell.denied         {code:403|401, reason}
 *   voyant.shell.degraded       {service:'policy-store', banner_shown:true}
 *
 * Delivery (the AC's "appears in /admin/audit within 1 request"): each event
 * is ONE request to the audit path of the §9 self-logging binding
 * (`GET /admin/audit` — `apps/admin_panel/api_ontology.py`), sent `keepalive`
 * so hard navigations do not drop it. The backend today exposes only the READ
 * verb — there is no ingest endpoint and `AuditLog` (`apps/core/models.py`)
 * has no `route` column — so arrival is NOT claimable: every failure marks the
 * honest `spec-only · gap` delivery state (rendered by the shell) and never a
 * silent success. Events are never faked and never retried (one action = one
 * request, per the AC).
 */

import { getSessionIdentity } from './shell-session';

/** §13 payload shapes, verbatim. */
export interface ShellEventPayloads {
    'voyant.shell.nav': { route: string; from: string };
    'voyant.shell.palette_open': { trigger: 'kbd' | 'click' };
    'voyant.shell.palette_command': { command_id: string };
    'voyant.shell.tenant_switch': { from_tenant: string; to_tenant: string; outcome: string };
    'voyant.shell.rail_message': { chars: number; has_context: boolean };
    'voyant.shell.rail_action': { action: 'approve' | 'reject' | 'amend' | 'freeze' };
    'voyant.shell.denied': { code: 401 | 403; reason: string };
    'voyant.shell.degraded': { service: 'policy-store'; banner_shown: true };
}

export type ShellEventName = keyof ShellEventPayloads;

/**
 * The one request body per shell action: the §13 payload plus the AC-00-007
 * arrival trio (actor + tenant + route) and the emission instant.
 */
export interface ShellAuditEnvelope<E extends ShellEventName = ShellEventName> {
    event: E;
    payload: ShellEventPayloads[E];
    actor: string | null;
    tenant: string | null;
    route: string;
    at: number;
}

/**
 * Audit path of the §9 self-logging binding (read verb documented; the ingest
 * verb is the `spec-only · gap` — see the module doc).
 */
export const AUDIT_PATH = '/v1/admin/audit';

let deliveryGap: string | null = null;

/** Honest delivery state: null = no failure observed, string = gap reason. */
export function getTelemetryDeliveryGap(): string | null {
    return deliveryGap;
}

function markDeliveryGap(reason: string): void {
    if (deliveryGap !== null) return;
    deliveryGap = reason;
    document.dispatchEvent(new CustomEvent('voyant:telemetry-delivery', {
        detail: { gap: reason },
    }));
}

function deliver(envelope: ShellAuditEnvelope): void {
    try {
        fetch(AUDIT_PATH, {
            method: 'POST',
            keepalive: true,
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(envelope),
        })
            .then((res) => {
                if (!res.ok) markDeliveryGap(`HTTP ${res.status}`);
            })
            .catch(() => markDeliveryGap('network'));
    } catch {
        markDeliveryGap('network');
    }
}

/** Emit one §13 shell event: in-page contract + one audit request. */
export function emitShellEvent<E extends ShellEventName>(
    event: E,
    payload: ShellEventPayloads[E],
): void {
    const session = getSessionIdentity();
    const envelope: ShellAuditEnvelope<E> = {
        event,
        payload,
        actor: session.username ?? session.userId,
        tenant: session.tenantId,
        route: window.location.pathname,
        at: Date.now(),
    };
    document.dispatchEvent(new CustomEvent('voyant:telemetry', { detail: envelope }));
    deliver(envelope);
}

// ── Action-site helpers (one call per shell action) ────────────────────────

/** voyant.shell.nav — a shell navigation happened (from → route). */
export function emitShellNav(route: string, from: string): void {
    emitShellEvent('voyant.shell.nav', { route, from });
}

/** voyant.shell.palette_open — the palette opened via keyboard or click. */
export function emitPaletteOpen(trigger: 'kbd' | 'click'): void {
    emitShellEvent('voyant.shell.palette_open', { trigger });
}

/**
 * voyant.shell.palette_command — a registered command ran by id (the palette
 * `Commands` group and the ⌘⇧F launcher both run the ONE freeze command id).
 */
export function emitPaletteCommand(commandId: string): void {
    emitShellEvent('voyant.shell.palette_command', { command_id: commandId });
}

/** voyant.shell.rail_message — a transcript message was sent from the rail. */
export function emitRailMessage(chars: number, hasContext: boolean): void {
    emitShellEvent('voyant.shell.rail_message', { chars, has_context: hasContext });
}

/** voyant.shell.rail_action — a rail/HITL decision verb ran. */
export function emitRailAction(action: 'approve' | 'reject' | 'amend' | 'freeze'): void {
    emitShellEvent('voyant.shell.rail_action', { action });
}

/** voyant.shell.denied — an observed 401/403 refusal (real response, verbatim). */
export function emitShellDenied(code: 401 | 403, reason: string): void {
    emitShellEvent('voyant.shell.denied', { code, reason });
}

/** Map an observed request error to `voyant.shell.denied` (no event otherwise). */
export function emitShellDeniedFromError(error: unknown): void {
    const status = (error as { status?: number } | null)?.status;
    if (status === 401 || status === 403) {
        const reason = String((error as { message?: string } | null)?.message ?? '');
        emitShellDenied(status, reason);
    }
}

/** voyant.shell.degraded — the fail-closed plane activated (O-44 banner up). */
export function emitShellDegraded(): void {
    emitShellEvent('voyant.shell.degraded', { service: 'policy-store', banner_shown: true });
}

/**
 * voyant.shell.tenant_switch — invoked by the tenant-binding plane's switcher
 * (Region F, `GET /admin/tenants` list + acknowledge). That surface is
 * `spec-only · gap` until the plane ships; the shape here is the §13 contract
 * and is never emitted by fabricated switches.
 */
export function reportTenantSwitch(
    fromTenant: string,
    toTenant: string,
    outcome: string,
): void {
    emitShellEvent('voyant.shell.tenant_switch', {
        from_tenant: fromTenant,
        to_tenant: toTenant,
        outcome,
    });
}
