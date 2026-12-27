import { LitElement, html, nothing } from 'lit';
import { customElement, property, state } from 'lit/decorators.js';
import { api } from '../../lib/api';
import { t } from './shell-strings';
import { navigateTo } from './shell-routes';
import { emitRailAction, emitShellDeniedFromError } from './shell-telemetry';

/** Live `request_type` enum (apps/approvals/models.py) — anything else renders
 *  `action_execution` + the `tipo pendiente` honesty chip (adjudication T-06). */
const REQUEST_TYPE_LABELS: Record<string, string> = {
    action_execution: 'ejecución de acción',
    model_deployment: 'despliegue de modelo',
    policy_change: 'cambio de política',
    data_export: 'exportación de datos',
};

interface ApprovalItem {
    id: string;
    request_type: string;
    resource_type: string;
    resource_id: string;
    requester_id: string;
    status: string;
    reason?: string;
    created_at: string;
    /** Server-computed decision verdict (`_serialize_request`, SR-08). */
    can_decide?: boolean;
    decide_block_reason?: string | null;
}

/** Server `decide_block_reason` values (frozen contract) → honest copy keys. */
const INBOX_BLOCK_REASON_KEYS: Record<string, string> = {
    self_request: 'shell.inbox.blocked.self_request',
    no_write_approvals: 'shell.inbox.blocked.no_write_approvals',
    not_pending: 'shell.inbox.blocked.not_pending',
    identity_unverified: 'shell.inbox.blocked.identity_unverified',
};

/** The inbox verdict is consumed from the server — never derived here (SR-08). */
type InboxGate = 'decide' | 'verdict-missing' | 'blocked-unspecified' | 'self_request'
    | 'no_write_approvals' | 'not_pending' | 'identity_unverified';

interface NotificationItem {
    id: string;
    type: string;
    title: string;
    message: string;
    is_read: boolean;
    created_at: string;
}

/**
 * Inbox pane — PLAN-M0-02 chrome region (bell → full window over the screen).
 *
 * DUAL-DRIVE: the agent reads the same inbox; every human decision is
 * receipted by the approvals service. O-11: items carry the SAME item id as
 * screen 14 (inbox of record) — this pane is a second viewport on one queue,
 * never a second decision state machine. Decision verbs here call the live
 * `PUT /v1/approvals/{id}/approve|reject` endpoints. Decision controls render
 * ONLY on the server verdict (`can_decide` + `decide_block_reason`, the frozen
 * contract emitted by `_serialize_request`) — fail-closed when the field is
 * absent, never re-derived from `requester_id` (SR-08). The service-side
 * REJECT-SELF refusal (T-05 · `apps/approvals/decision_gate.py`) backs it with
 * a denial receipt.
 */
@customElement('shell-inbox-pane')
export class ShellInboxPane extends LitElement {
    @property({ type: Boolean, reflect: true }) open = false;

    @state() private _approvals: ApprovalItem[] = [];
    @state() private _notifications: NotificationItem[] = [];
    @state() private _loading = false;
    @state() private _approvalsUnavailable = false;
    @state() private _notificationsUnavailable = false;
    @state() private _rejectingId: string | null = null;
    @state() private _rejectReason = '';

    createRenderRoot() { return this; }

    override updated(changed: Map<string, unknown>) {
        if (changed.has('open') && this.open) void this.refresh();
    }

    /** Real lists only — failures render `unavailable`, never fake rows. */
    async refresh() {
        this._loading = true;
        this._approvalsUnavailable = false;
        this._notificationsUnavailable = false;
        try {
            this._approvals = await api.get<ApprovalItem[]>('/approvals');
        } catch {
            this._approvals = [];
            this._approvalsUnavailable = true;
        }
        try {
            const list = await api.get<{ items: NotificationItem[] }>('/notifications');
            this._notifications = list.items || [];
        } catch {
            this._notifications = [];
            this._notificationsUnavailable = true;
        }
        this._loading = false;
        document.dispatchEvent(new CustomEvent('voyant-inbox-count', {
            detail: { count: this.unreadCount },
        }));
    }

    get unreadCount(): number {
        return this._approvals.length + this._notifications.filter(n => !n.is_read).length;
    }

    private _close() {
        this.dispatchEvent(new CustomEvent('voyant-shell-command', {
            detail: { command: 'close-inbox' },
            bubbles: true,
            composed: true,
        }));
    }

    private async _approve(item: ApprovalItem) {
        try {
            await api.put(`/approvals/${item.id}/approve`, { reason: '' });
            emitRailAction('approve');
            await this.refresh();
        } catch (err) { emitShellDeniedFromError(err); /* refusal is surfaced by the refresh state */ }
    }

    private async _reject(item: ApprovalItem) {
        try {
            await api.put(`/approvals/${item.id}/reject`, { reason: this._rejectReason });
            emitRailAction('reject');
            this._rejectingId = null;
            this._rejectReason = '';
            await this.refresh();
        } catch (err) { emitShellDeniedFromError(err); /* refusal is surfaced by the refresh state */ }
    }

    private _typeChip(item: ApprovalItem) {
        const label = REQUEST_TYPE_LABELS[item.request_type];
        return html`
            <span class="voyant-chip">${label ?? REQUEST_TYPE_LABELS.action_execution}</span>
            ${label ? nothing : html`<span class="voyant-chip gap">${t('shell.inbox.tipoPendiente')}</span>`}`;
    }

    /** Consume the server verdict; anything unusable fails closed (SR-08). */
    // AC-06A-005: data-provenance-lane receiptHref
    private _gate(item: ApprovalItem): InboxGate {
        // `spec-only · gap`: expected field `can_decide` absent — never re-derive.
        if (typeof item.can_decide !== 'boolean') return 'verdict-missing';
        if (item.can_decide) return 'decide';
        const reason = item.decide_block_reason;
        if (typeof reason === 'string' && Object.prototype.hasOwnProperty.call(INBOX_BLOCK_REASON_KEYS, reason)) {
            return reason as InboxGate;
        }
        return 'blocked-unspecified';
    }

    private _blockedKey(gate: Exclude<InboxGate, 'decide'>): string {
        if (gate === 'verdict-missing') return 'shell.inbox.blocked.verdict-missing';
        if (gate === 'blocked-unspecified') return 'shell.inbox.blocked.blocked-unspecified';
        return INBOX_BLOCK_REASON_KEYS[gate]!;
    }

    private _renderApproval(item: ApprovalItem) {
        const gate = this._gate(item);
        return html`
        <div class="voyant-inbox-item unread">
            <div class="body">
                <div class="t">${item.resource_type || 'recurso'} · ${item.resource_id}</div>
                <div class="s">${this._typeChip(item)} · ${item.requester_id} · ${item.created_at}</div>
            </div>
            <div class="acts">
                ${gate === 'decide' ? html`
                    <button class="voyant-btn primary xs" @click=${() => this._approve(item)}>${t('shell.inbox.approve')}</button>
                    ${this._rejectingId === item.id
                        ? html`<input type="text" .value=${this._rejectReason}
                                placeholder=${t('shell.inbox.rejectReason')}
                                @input=${(e: Event) => { this._rejectReason = (e.target as HTMLInputElement).value; }}>
                            <button class="voyant-btn danger xs" @click=${() => this._reject(item)}>${t('shell.inbox.confirmReject')}</button>
                            <button class="voyant-btn ghost xs" @click=${() => { this._rejectingId = null; this._rejectReason = ''; }}>${t('shell.inbox.cancel')}</button>`
                        : html`<button class="voyant-btn ghost xs" @click=${() => { this._rejectingId = item.id; this._rejectReason = ''; }}>${t('shell.inbox.reject')}</button>`}
                ` : html`<span class="voyant-chip gap" role="status">${t(this._blockedKey(gate))}</span>`}
                <button class="voyant-btn ghost xs" @click=${() => navigateTo('/admin/approvals')}>${t('shell.inbox.openApprovals')}</button>
            </div>
        </div>`;
    }

    private _renderNotification(item: NotificationItem) {
        return html`
        <div class="voyant-inbox-item ${item.is_read ? '' : 'unread'}">
            <div class="body">
                <div class="t">${item.title}</div>
                <div class="s">${item.message} · ${item.created_at}${item.is_read ? '' : ` · ${t('shell.inbox.unread')}`}</div>
            </div>
            <div class="acts">
                <button class="voyant-btn ghost xs" @click=${() => navigateTo('/admin/notifications')}>${t('shell.inbox.open')}</button>
            </div>
        </div>`;
    }

    render() {
        if (!this.open) return nothing;
        return html`
        <div class="voyant-window-scrim" @click=${this._close}></div>
        <div class="voyant-window" role="dialog" aria-modal="true" aria-label=${t('shell.inbox.title')}>
            <div class="voyant-window-handle">
                <div>
                    <div class="t">${t('shell.inbox.title')}</div>
                    <div class="s">${t('shell.inbox.subtitle')}</div>
                </div>
                <div class="voyant-win-controls">
                    <button class="voyant-btn ghost xs" ?disabled=${this._loading} @click=${() => void this.refresh()}>${t('shell.inbox.refresh')}</button>
                    <button class="voyant-icon-btn" aria-label=${t('shell.pane.hide')} title=${t('shell.pane.hide')} @click=${this._close}>×</button>
                </div>
            </div>
            <div class="voyant-window-body">
                <div class="voyant-inbox-group">${t('shell.inbox.needsYou')}</div>
                ${this._approvalsUnavailable
                    ? html`<div class="voyant-inbox-empty">${t('shell.detail.unavailable')}</div>`
                    : this._approvals.length === 0
                        ? html`<div class="voyant-inbox-empty">${t('shell.inbox.emptyNeedsYou')}</div>`
                        : this._approvals.map(a => this._renderApproval(a))}

                <div class="voyant-inbox-group">${t('shell.inbox.updates')}</div>
                ${this._notificationsUnavailable
                    ? html`<div class="voyant-inbox-empty">${t('shell.detail.unavailable')}</div>`
                    : this._notifications.length === 0
                        ? html`<div class="voyant-inbox-empty">${t('shell.inbox.emptyUpdates')}</div>`
                        : this._notifications.map(n => this._renderNotification(n))}

                <div class="voyant-honesty-note">${t('shell.inbox.rejectSelfNote')}</div>
            </div>
        </div>`;
    }
}

declare global {
    interface HTMLElementTagNameMap {
        'shell-inbox-pane': ShellInboxPane;
    }
}
