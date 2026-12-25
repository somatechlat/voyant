import { LitElement, html } from 'lit';
import { customElement, state } from 'lit/decorators.js';
import { api, ApiError, reportUnavailable } from '../lib/api';
import { t as vt, tWith as vtWith } from './view-approvals-strings';
import type { DecisionSubmitDetail } from '../components/approvals/approval-decision-bar';
import '../components/saas-sidebar';
import '../components/approvals/approval-decision-bar';

/* ── Types ─────────────────────────────────────────────────────────────────── */

interface ApprovalRequest {
    id: string;
    request_type: string;
    resource_type: string;
    resource_id: string;
    requester_id: string;
    approver_id: string;
    // Server verdict (computed from the T-05 gate predicates) — consumed
    // verbatim, never re-derived in the console (SR-08). Optional-typed only
    // because an older server may omit it → fail-closed (spec-only · gap).
    can_decide?: boolean;
    decide_block_reason?: 'self_request' | 'no_write_approvals' | 'not_pending' | 'identity_unverified' | null;
    status: string;
    reason: string;
    approved_at: string | null;
    expires_at: string | null;
    metadata: Record<string, unknown>;
    created_at: string;
    updated_at: string;
}

interface ApprovalRule {
    id: string;
    name: string;
    request_type: string;
    auto_approve_conditions: Record<string, unknown>;
    required_approvers_count: number;
    escalation_timeout_hours: number;
    enabled: boolean;
    created_at: string;
    updated_at: string;
}

/* ── Constants ─────────────────────────────────────────────────────────────── */

const STATUS_COLORS: Record<string, string> = {
    pending: 'bg-warning-bg text-warning border-warning/30',
    approved: 'bg-success-bg text-success border-success/30',
    rejected: 'bg-danger-bg text-danger border-danger/30',
    expired: 'bg-surface text-ink-2 border-line',
};

// Display labels are i18n keys (string table: `view-approvals-strings.ts`); the
// enum VALUES themselves are technical identifiers and are never translated.
const REQUEST_TYPE_LABEL_KEYS: Record<string, string> = {
    action_execution: 'approvalsView.type.actionExecution',
    model_deployment: 'approvalsView.type.modelDeployment',
    policy_change: 'approvalsView.type.policyChange',
    data_export: 'approvalsView.type.dataExport',
};

const REQUEST_TYPE_ICONS: Record<string, string> = {
    action_execution: '<polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>',
    model_deployment: '<path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5"/>',
    policy_change: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
    data_export: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/>',
};

/* ── Component ─────────────────────────────────────────────────────────────── */

@customElement('view-approvals')
export class ViewApprovals extends LitElement {
    @state() tab: 'requests' | 'rules' | 'history' = 'requests';
    @state() requests: ApprovalRequest[] = [];
    @state() history: ApprovalRequest[] = [];
    @state() rules: ApprovalRule[] = [];
    @state() loading = true;

    // Filters
    @state() statusFilter: 'all' | 'pending' | 'approved' | 'rejected' = 'pending';

    // Detail panel (the decision reason lives in <approval-decision-bar>)
    @state() selectedRequest: ApprovalRequest | null = null;
    @state() acting = false;

    // Create rule form
    @state() showCreateRule = false;
    @state() ruleName = '';
    @state() ruleRequestType = 'action_execution';
    @state() ruleApproverCount = 1;
    @state() ruleTimeoutHours = 24;
    @state() ruleEnabled = true;
    @state() creatingRule = false;

    // Toast
    @state() toast = '';

    createRenderRoot() { return this; }

    async connectedCallback() {
        super.connectedCallback();
        await this.loadRequests();
    }

    /* ── Data loading ──────────────────────────────────────────────────────── */

    async loadRequests() {
        this.loading = true;
        try {
            const all = await api.get<ApprovalRequest[]>('/approvals');
            if (this.statusFilter === 'all') {
                this.requests = all;
            } else {
                this.requests = all.filter(r => r.status === this.statusFilter);
            }
        } catch (err) { this.requests = []; if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /approvals', err); }
        finally { this.loading = false; }
    }

    async loadHistory() {
        this.loading = true;
        try {
            this.history = await api.get<ApprovalRequest[]>('/approvals/history');
        } catch (err) { this.history = []; if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /approvals/history', err); }
        finally { this.loading = false; }
    }

    async loadRules() {
        this.loading = true;
        try {
            this.rules = await api.get<ApprovalRule[]>('/approvals/rules');
        } catch (err) { this.rules = []; if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /approvals/rules', err); }
        finally { this.loading = false; }
    }

    /* ── Actions ───────────────────────────────────────────────────────────── */

    async approveRequest(reason: string) {
        if (!this.selectedRequest) return;
        this.acting = true;
        try {
            await api.put(`/approvals/${this.selectedRequest.id}/approve`, { reason });
            this.showToast(vt('approvalsView.toast.approved'));
            this.selectedRequest = null;
            await this.loadRequests();
        } catch { this.showToast(vt('approvalsView.toast.approveFailed')); }
        finally { this.acting = false; }
    }

    async rejectRequest(reason: string) {
        if (!this.selectedRequest) return;
        this.acting = true;
        try {
            await api.put(`/approvals/${this.selectedRequest.id}/reject`, { reason });
            this.showToast(vt('approvalsView.toast.rejected'));
            this.selectedRequest = null;
            await this.loadRequests();
        } catch { this.showToast(vt('approvalsView.toast.rejectFailed')); }
        finally { this.acting = false; }
    }

    /** Route a decision from <approval-decision-bar> (affordance-gated, AC-14-003). */
    private submitDecision(detail: DecisionSubmitDetail) {
        if (detail.verb === 'approve') void this.approveRequest(detail.reason);
        else void this.rejectRequest(detail.reason);
    }

    async createRule() {
        if (!this.ruleName.trim()) return;
        this.creatingRule = true;
        try {
            await api.post('/approvals/rules', {
                name: this.ruleName,
                request_type: this.ruleRequestType,
                required_approvers_count: this.ruleApproverCount,
                escalation_timeout_hours: this.ruleTimeoutHours,
                enabled: this.ruleEnabled,
            });
            this.showCreateRule = false;
            this.ruleName = '';
            this.showToast(vt('approvalsView.toast.ruleCreated'));
            await this.loadRules();
        } catch { this.showToast(vt('approvalsView.toast.ruleFailed')); }
        finally { this.creatingRule = false; }
    }

    /* ── Helpers ───────────────────────────────────────────────────────────── */

    private showToast(msg: string) {
        this.toast = msg;
        setTimeout(() => { this.toast = ''; }, 3000);
    }

    private relativeTime(iso: string): string {
        const diff = Date.now() - new Date(iso).getTime();
        const mins = Math.floor(diff / 60000);
        if (mins < 1) return vt('approvalsView.rel.now');
        if (mins < 60) return vtWith('approvalsView.rel.minutes', { n: mins });
        const hrs = Math.floor(mins / 60);
        if (hrs < 24) return vtWith('approvalsView.rel.hours', { n: hrs });
        const days = Math.floor(hrs / 24);
        return vtWith('approvalsView.rel.days', { n: days });
    }

    private get pendingCount() {
        return this.requests.filter(r => r.status === 'pending').length;
    }

    private get approvedTodayCount() {
        const today = new Date().toISOString().slice(0, 10);
        return this.history.filter(r => r.status === 'approved' && r.approved_at?.startsWith(today)).length;
    }

    private get rejectedTodayCount() {
        const today = new Date().toISOString().slice(0, 10);
        return this.history.filter(r => r.status === 'rejected' && r.approved_at?.startsWith(today)).length;
    }

    /* ── Render ────────────────────────────────────────────────────────────── */

    render() {
        return html`
        <saas-sidebar currentPath="/admin/approvals"></saas-sidebar>
        <main class="ml-60 min-h-screen bg-surface p-8" role="main" aria-label=${vt('approvalsView.landmark')}>
            <!-- Header -->
            <div class="flex items-center justify-between mb-6">
                <div>
                    <h1 class="text-2xl font-black font-display tracking-tight">${vt('approvalsView.title')}</h1>
                    <p class="text-sm text-ink-2 mt-1">${vt('approvalsView.subtitle')}</p>
                </div>
            </div>

            <!-- Tabs -->
            <div class="flex gap-1 mb-6 bg-card rounded-lg p-1 border border-line w-fit" role="tablist">
                ${(['requests', 'rules', 'history'] as const).map(t => html`
                <button class="px-4 py-2 text-sm font-semibold rounded-md transition-colors ${this.tab === t ? 'bg-brand text-on-brand' : 'text-ink-2 hover:text-ink'}"
                    role="tab" aria-selected=${this.tab === t}
                    @click=${() => {
                        this.tab = t;
                        if (t === 'requests') this.loadRequests();
                        if (t === 'rules') this.loadRules();
                        if (t === 'history') this.loadHistory();
                    }}>
                    ${t === 'requests' ? vt('approvalsView.tab.requests') : t === 'rules' ? vt('approvalsView.tab.rules') : vt('approvalsView.tab.history')}
                </button>`)}
            </div>

            ${this.tab === 'requests' ? this.renderRequestsTab() : ''}
            ${this.tab === 'rules' ? this.renderRulesTab() : ''}
            ${this.tab === 'history' ? this.renderHistoryTab() : ''}

            <!-- Detail Panel -->
            ${this.selectedRequest ? this.renderDetailPanel() : ''}

            <!-- Create Rule Modal -->
            ${this.showCreateRule ? this.renderCreateRuleModal() : ''}

            <!-- Toast -->
            ${this.toast ? html`
            <div class="fixed bottom-6 right-6 px-4 py-3 rounded-xl shadow-lg text-sm font-semibold bg-success text-on-brand" style="z-index:var(--vy-zindex-toast)">
                ${this.toast}
            </div>` : ''}
        </main>`;
    }

    /* ── Requests Tab ──────────────────────────────────────────────────────── */

    private renderRequestsTab() {
        return html`
            <!-- Summary Cards -->
            <div class="grid grid-cols-4 gap-4 mb-6">
                <div class="bg-card rounded-xl border border-line p-5">
                    <div class="text-xs text-ink-2 uppercase tracking-wider mb-1">${vt('approvalsView.summary.pending')}</div>
                    <div class="text-2xl font-bold text-warning">${this.pendingCount}</div>
                </div>
                <div class="bg-card rounded-xl border border-line p-5">
                    <div class="text-xs text-ink-2 uppercase tracking-wider mb-1">${vt('approvalsView.summary.approvedToday')}</div>
                    <div class="text-2xl font-bold text-success">${this.approvedTodayCount}</div>
                </div>
                <div class="bg-card rounded-xl border border-line p-5">
                    <div class="text-xs text-ink-2 uppercase tracking-wider mb-1">${vt('approvalsView.summary.rejectedToday')}</div>
                    <div class="text-2xl font-bold text-danger">${this.rejectedTodayCount}</div>
                </div>
                <div class="bg-card rounded-xl border border-line p-5">
                    <div class="text-xs text-ink-2 uppercase tracking-wider mb-1">${vt('approvalsView.summary.total')}</div>
                    <div class="text-2xl font-bold">${this.requests.length}</div>
                </div>
            </div>

            <!-- Filter -->
            <div class="flex gap-2 mb-4">
                <select class="px-3 py-1.5 text-sm border border-line rounded-lg bg-card"
                    aria-label=${vt('approvalsView.filterByStatus')}
                    @change=${(e: Event) => { this.statusFilter = (e.target as HTMLSelectElement).value as 'all' | 'pending' | 'approved' | 'rejected'; this.loadRequests(); }}>
                    <option value="pending" ?selected=${this.statusFilter === 'pending'}>${vt('approvalsView.filter.pending')}</option>
                    <option value="approved" ?selected=${this.statusFilter === 'approved'}>${vt('approvalsView.filter.approved')}</option>
                    <option value="rejected" ?selected=${this.statusFilter === 'rejected'}>${vt('approvalsView.filter.rejected')}</option>
                    <option value="all" ?selected=${this.statusFilter === 'all'}>${vt('approvalsView.filter.all')}</option>
                </select>
                <button class="px-3 py-1.5 text-sm border border-line rounded-lg bg-card hover:bg-card-hover"
                    aria-label=${vt('approvalsView.refreshApprovals')} @click=${() => this.loadRequests()}>${vt('approvalsView.refresh')}</button>
            </div>

            ${this.loading ? html`<div class="text-center text-ink-2 py-16" role="status" aria-live="polite">${vt('approvalsView.loading')}</div>` : html`
            <div class="bg-card rounded-xl border border-line overflow-hidden" aria-live="polite">
                <table class="w-full text-sm" role="table" aria-label=${vt('approvalsView.requests.aria')}>
                    <thead><tr class="border-b border-line text-left text-xs text-ink-2 uppercase">
                        <th class="px-5 py-3">${vt('approvalsView.type')}</th>
                        <th class="px-5 py-3">${vt('approvalsView.resource')}</th>
                        <th class="px-5 py-3">${vt('approvalsView.requester')}</th>
                        <th class="px-5 py-3">${vt('approvalsView.status')}</th>
                        <th class="px-5 py-3">${vt('approvalsView.created')}</th>
                        <th class="px-5 py-3">${vt('approvalsView.actions')}</th>
                    </tr></thead>
                    <tbody>
                    ${this.requests.length === 0 ? html`
                    <tr><td colspan="6" class="px-5 py-12 text-center text-ink-2">
                        ${vt('approvalsView.requests.empty')}
                    </td></tr>` : ''}
                    ${this.requests.map(r => html`
                    <tr class="border-b border-line hover:bg-card-hover cursor-pointer" role="button" tabindex="0"
                        aria-label="${vtWith('approvalsView.requests.rowAria', { type: vt(REQUEST_TYPE_LABEL_KEYS[r.request_type] || r.request_type), requester: r.requester_id })}"
                        @click=${() => { this.selectedRequest = r; }}
                        @keydown=${(e: KeyboardEvent) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); this.selectedRequest = r; } }}>
                        <td class="px-5 py-3">
                            <div class="flex items-center gap-2">
                                <svg class="w-4 h-4 text-ink-2" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                                    <g innerHTML="${REQUEST_TYPE_ICONS[r.request_type] || REQUEST_TYPE_ICONS.action_execution}"></g>
                                </svg>
                                <span class="text-xs font-mono">${vt(REQUEST_TYPE_LABEL_KEYS[r.request_type] || r.request_type)}</span>
                            </div>
                        </td>
                        <td class="px-5 py-3 text-xs">${r.resource_type}:${r.resource_id.slice(0, 8)}</td>
                        <td class="px-5 py-3 font-mono text-xs">${r.requester_id}</td>
                        <td class="px-5 py-3"><span class="px-2 py-0.5 text-xs font-medium rounded border ${STATUS_COLORS[r.status] || STATUS_COLORS.pending}">${r.status}</span></td>
                        <td class="px-5 py-3 text-xs text-ink-2">${this.relativeTime(r.created_at)}</td>
                        <td class="px-5 py-3" @click=${(e: Event) => e.stopPropagation()}>
                            ${r.status === 'pending' ? html`
                            <div class="flex gap-2">
                                <button class="text-xs text-success hover:underline"
                                    @click=${() => { this.selectedRequest = r; }}>${vt('approvalsView.requests.review')}</button>
                            </div>` : html`
                            <span class="text-xs text-ink-2">—</span>`}
                        </td>
                    </tr>`)}
                    </tbody>
                </table>
            </div>`}
        `;
    }

    /* ── Rules Tab ─────────────────────────────────────────────────────────── */

    private renderRulesTab() {
        return html`
            <div class="flex gap-2 mb-4">
                <button class="px-4 py-1.5 text-sm font-semibold bg-brand text-on-brand rounded-lg hover:bg-brand-hover transition-colors"
                    @click=${() => { this.showCreateRule = true; }}>${vt('approvalsView.rules.new')}</button>
                <button class="px-3 py-1.5 text-sm border border-line rounded-lg bg-card hover:bg-card-hover"
                    @click=${() => this.loadRules()}>${vt('approvalsView.refresh')}</button>
            </div>

            ${this.loading ? html`<div class="text-center text-ink-2 py-16" role="status">${vt('approvalsView.loading')}</div>` : html`
            <div class="bg-card rounded-xl border border-line overflow-hidden">
                <table class="w-full text-sm" role="table" aria-label=${vt('approvalsView.rules.aria')}>
                    <thead><tr class="border-b border-line text-left text-xs text-ink-2 uppercase">
                        <th class="px-5 py-3">${vt('approvalsView.rules.name')}</th>
                        <th class="px-5 py-3">${vt('approvalsView.rules.requestType')}</th>
                        <th class="px-5 py-3">${vt('approvalsView.rules.approvers')}</th>
                        <th class="px-5 py-3">${vt('approvalsView.rules.timeout')}</th>
                        <th class="px-5 py-3">${vt('approvalsView.status')}</th>
                        <th class="px-5 py-3">${vt('approvalsView.created')}</th>
                    </tr></thead>
                    <tbody>
                    ${this.rules.length === 0 ? html`
                    <tr><td colspan="6" class="px-5 py-12 text-center text-ink-2">
                        ${vt('approvalsView.rules.empty')}
                    </td></tr>` : ''}
                    ${this.rules.map(r => html`
                    <tr class="border-b border-line hover:bg-card-hover">
                        <td class="px-5 py-3 font-semibold">${r.name}</td>
                        <td class="px-5 py-3 text-xs font-mono">${vt(REQUEST_TYPE_LABEL_KEYS[r.request_type] || r.request_type)}</td>
                        <td class="px-5 py-3">${r.required_approvers_count}</td>
                        <td class="px-5 py-3">${r.escalation_timeout_hours}</td>
                        <td class="px-5 py-3">
                            <span class="px-2 py-0.5 text-xs rounded border ${r.enabled ? 'bg-success-bg text-success border-success/30' : 'bg-surface text-ink-2 border-line'}">
                                ${r.enabled ? vt('approvalsView.rules.enabled') : vt('approvalsView.rules.disabled')}
                            </span>
                        </td>
                        <td class="px-5 py-3 text-xs text-ink-2">${new Date(r.created_at).toLocaleDateString()}</td>
                    </tr>`)}
                    </tbody>
                </table>
            </div>`}
        `;
    }

    /* ── History Tab ───────────────────────────────────────────────────────── */

    private renderHistoryTab() {
        return html`
            <div class="flex gap-2 mb-4">
                <button class="px-3 py-1.5 text-sm border border-line rounded-lg bg-card hover:bg-card-hover"
                    @click=${() => this.loadHistory()}>${vt('approvalsView.refresh')}</button>
            </div>

            ${this.loading ? html`<div class="text-center text-ink-2 py-16" role="status">${vt('approvalsView.loading')}</div>` : html`
            <div class="bg-card rounded-xl border border-line overflow-hidden">
                <table class="w-full text-sm" role="table" aria-label=${vt('approvalsView.history.aria')}>
                    <thead><tr class="border-b border-line text-left text-xs text-ink-2 uppercase">
                        <th class="px-5 py-3">${vt('approvalsView.type')}</th>
                        <th class="px-5 py-3">${vt('approvalsView.resource')}</th>
                        <th class="px-5 py-3">${vt('approvalsView.requester')}</th>
                        <th class="px-5 py-3">${vt('approvalsView.approver')}</th>
                        <th class="px-5 py-3">${vt('approvalsView.status')}</th>
                        <th class="px-5 py-3">${vt('approvalsView.reason')}</th>
                        <th class="px-5 py-3">${vt('approvalsView.resolved')}</th>
                    </tr></thead>
                    <tbody>
                    ${this.history.length === 0 ? html`
                    <tr><td colspan="7" class="px-5 py-12 text-center text-ink-2">
                        ${vt('approvalsView.history.empty')}
                    </td></tr>` : ''}
                    ${this.history.map(r => html`
                    <tr class="border-b border-line hover:bg-card-hover">
                        <td class="px-5 py-3 text-xs font-mono">${vt(REQUEST_TYPE_LABEL_KEYS[r.request_type] || r.request_type)}</td>
                        <td class="px-5 py-3 text-xs">${r.resource_type}:${r.resource_id.slice(0, 8)}</td>
                        <td class="px-5 py-3 font-mono text-xs">${r.requester_id}</td>
                        <td class="px-5 py-3 font-mono text-xs">${r.approver_id || '—'}</td>
                        <td class="px-5 py-3"><span class="px-2 py-0.5 text-xs font-medium rounded border ${STATUS_COLORS[r.status] || STATUS_COLORS.pending}">${r.status}</span></td>
                        <td class="px-5 py-3 text-xs text-ink-2 max-w-xs truncate">${r.reason || '—'}</td>
                        <td class="px-5 py-3 text-xs text-ink-2">${r.approved_at ? this.relativeTime(r.approved_at) : '—'}</td>
                    </tr>`)}
                    </tbody>
                </table>
            </div>`}
        `;
    }

    /* ── Detail Panel ──────────────────────────────────────────────────────── */

    private renderDetailPanel() {
        const r = this.selectedRequest!;

        return html`
        <div class="fixed inset-0 flex justify-end" style="z-index:var(--vy-zindex-overlay)" role="dialog" aria-modal="true" data-testid="approval-detail-dialog" aria-label=${vt('approvalsView.detail.aria')}>
            <div class="absolute inset-0 bg-ink-default/20" @click=${() => { this.selectedRequest = null; }}></div>
            <div class="relative w-full max-w-lg bg-card shadow-2xl flex flex-col overflow-hidden">
                <!-- Panel Header -->
                <div class="flex items-center justify-between px-6 py-4 border-b border-line">
                    <div>
                        <h2 class="text-lg font-bold">${vt('approvalsView.detail.title')}</h2>
                        <p class="text-xs text-ink-2 font-mono">${r.id}</p>
                    </div>
                    <div class="flex items-center gap-2">
                        <span class="px-2 py-0.5 text-xs font-medium rounded border ${STATUS_COLORS[r.status] || STATUS_COLORS.pending}">${r.status}</span>
                        <button class="text-ink-2 hover:text-ink text-xl" aria-label=${vt('approvalsView.detail.closePanel')} @click=${() => { this.selectedRequest = null; }}>✕</button>
                    </div>
                </div>

                <!-- Panel Body -->
                <div class="flex-1 overflow-y-auto p-6 space-y-5">
                    <div class="grid grid-cols-2 gap-4">
                        <div>
                            <div class="text-xs text-ink-2 uppercase tracking-wider mb-1">${vt('approvalsView.detail.requestType')}</div>
                            <div class="flex items-center gap-2">
                                <svg class="w-4 h-4 text-ink-2" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                                    <g innerHTML="${REQUEST_TYPE_ICONS[r.request_type] || REQUEST_TYPE_ICONS.action_execution}"></g>
                                </svg>
                                <span class="text-sm font-semibold">${vt(REQUEST_TYPE_LABEL_KEYS[r.request_type] || r.request_type)}</span>
                            </div>
                        </div>
                        <div>
                            <div class="text-xs text-ink-2 uppercase tracking-wider mb-1">${vt('approvalsView.status')}</div>
                            <span class="px-2 py-0.5 text-xs font-medium rounded border ${STATUS_COLORS[r.status] || STATUS_COLORS.pending}">${r.status}</span>
                        </div>
                        <div>
                            <div class="text-xs text-ink-2 uppercase tracking-wider mb-1">${vt('approvalsView.resource')}</div>
                            <div class="text-sm font-mono">${r.resource_type}:${r.resource_id.slice(0, 12)}</div>
                        </div>
                        <div>
                            <div class="text-xs text-ink-2 uppercase tracking-wider mb-1">${vt('approvalsView.requester')}</div>
                            <div class="text-sm font-mono">${r.requester_id}</div>
                        </div>
                        ${r.approver_id ? html`
                        <div>
                            <div class="text-xs text-ink-2 uppercase tracking-wider mb-1">${vt('approvalsView.approver')}</div>
                            <div class="text-sm font-mono">${r.approver_id}</div>
                        </div>` : ''}
                        <div>
                            <div class="text-xs text-ink-2 uppercase tracking-wider mb-1">${vt('approvalsView.created')}</div>
                            <div class="text-sm">${new Date(r.created_at).toLocaleString()}</div>
                        </div>
                        ${r.approved_at ? html`
                        <div>
                            <div class="text-xs text-ink-2 uppercase tracking-wider mb-1">${vt('approvalsView.resolved')}</div>
                            <div class="text-sm">${new Date(r.approved_at).toLocaleString()}</div>
                        </div>` : ''}
                        ${r.expires_at ? html`
                        <div>
                            <div class="text-xs text-ink-2 uppercase tracking-wider mb-1">${vt('approvalsView.detail.expires')}</div>
                            <div class="text-sm">${new Date(r.expires_at).toLocaleString()}</div>
                        </div>` : ''}
                    </div>

                    ${r.reason ? html`
                    <div>
                        <div class="text-xs text-ink-2 uppercase tracking-wider mb-1">${vt('approvalsView.reason')}</div>
                        <div class="text-sm text-ink bg-surface rounded-lg p-3">${r.reason}</div>
                    </div>` : ''}

                    ${Object.keys(r.metadata).length > 0 ? html`
                    <div>
                        <div class="text-xs text-ink-2 uppercase tracking-wider mb-1">${vt('approvalsView.detail.metadata')}</div>
                        <pre class="text-xs font-mono text-ink-2 bg-surface rounded-lg p-3 overflow-x-auto">${JSON.stringify(r.metadata, null, 2)}</pre>
                    </div>` : ''}

                    <!-- Decision surface — AC-14-003 / RFP-S14-017: gates PURELY on
                         the SERVER verdict (can_decide · decide_block_reason, emitted
                         by _serialize_request from the T-05 gate predicates). The
                         console never re-derives the verdict and never inspects
                         status to decide what renders: the server's not_pending
                         verdict is the sole authority for resolved items, and the
                         honest why-state renders whenever the verdict blocks — or
                         is absent (fail-closed, older server). -->
                    <div class="border-t border-line pt-5">
                        <approval-decision-bar
                            .canDecide=${r.can_decide}
                            .blockReason=${r.decide_block_reason ?? null}
                            .acting=${this.acting}
                            @approval-decision=${(e: CustomEvent<DecisionSubmitDetail>) => this.submitDecision(e.detail)}></approval-decision-bar>
                    </div>
                </div>
            </div>
        </div>`;
    }

    /* ── Create Rule Modal ─────────────────────────────────────────────────── */

    private renderCreateRuleModal() {
        return html`
        <div class="fixed inset-0 flex items-center justify-center" style="z-index:var(--vy-zindex-modal)" role="dialog" aria-modal="true" aria-label=${vt('approvalsView.modal.aria')}
            @keydown=${(e: KeyboardEvent) => { if (e.key === 'Escape') this.showCreateRule = false; }}>
            <div class="absolute inset-0 bg-ink-default/30" @click=${() => { this.showCreateRule = false; }}></div>
            <div class="relative w-full max-w-lg bg-card rounded-2xl shadow-2xl overflow-hidden" tabindex="-1">
                <div class="flex items-center justify-between px-6 py-4 border-b border-line">
                    <h2 class="text-lg font-bold">${vt('approvalsView.modal.title')}</h2>
                    <button class="text-ink-2 hover:text-ink text-xl" aria-label=${vt('approvalsView.modal.close')} @click=${() => { this.showCreateRule = false; }}>✕</button>
                </div>
                <div class="p-6 space-y-4">
                    <div>
                        <label class="block text-xs font-medium text-ink-2 mb-1">${vt('approvalsView.modal.name')}</label>
                        <input type="text" class="w-full px-3 py-2 text-sm border border-line rounded-lg"
                            placeholder=${vt('approvalsView.modal.namePlaceholder')}
                            .value=${this.ruleName}
                            @input=${(e: Event) => { this.ruleName = (e.target as HTMLInputElement).value; }} />
                    </div>
                    <div>
                        <label class="block text-xs font-medium text-ink-2 mb-1">${vt('approvalsView.modal.requestType')}</label>
                        <select class="w-full px-3 py-2 text-sm border border-line rounded-lg bg-card"
                            .value=${this.ruleRequestType}
                            @change=${(e: Event) => { this.ruleRequestType = (e.target as HTMLSelectElement).value; }}>
                            <option value="action_execution">${vt('approvalsView.type.actionExecution')}</option>
                            <option value="model_deployment">${vt('approvalsView.type.modelDeployment')}</option>
                            <option value="policy_change">${vt('approvalsView.type.policyChange')}</option>
                            <option value="data_export">${vt('approvalsView.type.dataExport')}</option>
                        </select>
                    </div>
                    <div class="grid grid-cols-2 gap-4">
                        <div>
                            <label class="block text-xs font-medium text-ink-2 mb-1">${vt('approvalsView.modal.requiredApprovers')}</label>
                            <input type="number" min="1" class="w-full px-3 py-2 text-sm border border-line rounded-lg"
                                .value=${String(this.ruleApproverCount)}
                                @input=${(e: Event) => { this.ruleApproverCount = parseInt((e.target as HTMLInputElement).value) || 1; }} />
                        </div>
                        <div>
                            <label class="block text-xs font-medium text-ink-2 mb-1">${vt('approvalsView.modal.timeout')}</label>
                            <input type="number" min="1" class="w-full px-3 py-2 text-sm border border-line rounded-lg"
                                .value=${String(this.ruleTimeoutHours)}
                                @input=${(e: Event) => { this.ruleTimeoutHours = parseInt((e.target as HTMLInputElement).value) || 24; }} />
                        </div>
                    </div>
                    <div class="flex items-center gap-3">
                        <label class="text-xs font-medium text-ink-2">${vt('approvalsView.modal.enabled')}</label>
                        <button class="relative inline-flex h-5 w-9 items-center rounded-full transition-colors ${this.ruleEnabled ? 'bg-brand' : 'bg-line'}"
                            role="switch" aria-checked=${this.ruleEnabled} aria-label=${vt('approvalsView.modal.toggleEnabled')}
                            @click=${() => { this.ruleEnabled = !this.ruleEnabled; }}>
                            <span class="inline-block h-3.5 w-3.5 transform rounded-full bg-card transition-transform ${this.ruleEnabled ? 'translate-x-4.5' : 'translate-x-0.5'}"></span>
                        </button>
                        <span class="text-xs text-ink-2">${this.ruleEnabled ? vt('approvalsView.modal.active') : vt('approvalsView.modal.disabled')}</span>
                    </div>
                </div>
                <div class="flex justify-end gap-2 px-6 py-4 border-t border-line bg-surface">
                    <button class="px-4 py-2 text-sm border border-line rounded-lg bg-card hover:bg-card-hover"
                        @click=${() => { this.showCreateRule = false; }}>${vt('approvalsView.modal.cancel')}</button>
                    <button class="px-4 py-2 text-sm font-semibold bg-brand text-on-brand rounded-lg hover:bg-brand-hover transition-colors ${this.creatingRule || !this.ruleName.trim() ? 'opacity-50 pointer-events-none' : ''}"
                        @click=${() => this.createRule()}>
                        ${this.creatingRule ? vt('approvalsView.modal.creating') : vt('approvalsView.modal.create')}
                    </button>
                </div>
            </div>
        </div>`;
    }
}
