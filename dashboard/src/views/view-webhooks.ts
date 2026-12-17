import { LitElement, html } from 'lit';
import { customElement, state } from 'lit/decorators.js';
import { api, ApiError, reportUnavailable } from '../lib/api';
import { t as vt, tWith as vtWith } from './view-webhooks-strings';
import '../components/saas-sidebar';

/* ── Types ─────────────────────────────────────────────────────────────────── */

interface Webhook {
    id: string;
    url: string;
    events: string[];
    status: string;
    description: string;
    retry_policy: Record<string, unknown>;
    headers: Record<string, unknown>;
    failure_count: number;
    last_triggered_at: string | null;
}

interface WebhookDelivery {
    id: string;
    webhook_id: string;
    event_type: string;
    payload: Record<string, unknown>;
    status: string;
    attempts: number;
    max_retries: number;
    last_response_code: number | null;
    last_error: string;
    delivered_at: string | null;
}

/* ── Available event types ─────────────────────────────────────────────────── */

const AVAILABLE_EVENTS = [
    'job.completed', 'job.failed', 'job.started',
    'pipeline.completed', 'pipeline.failed',
    'source.connected', 'source.disconnected',
    'drift.detected', 'drift.resolved',
    'alert.fired', 'alert.resolved',
    'model.deployed', 'model.rolled_back',
    'webhook.test',
];

/* ── Component ─────────────────────────────────────────────────────────────── */

@customElement('view-webhooks')
export class ViewWebhooks extends LitElement {
    @state() webhooks: Webhook[] = [];
    @state() loading = true;
    @state() error: string | null = null;

    // Detail panel
    @state() selectedWebhook: Webhook | null = null;
    @state() deliveries: WebhookDelivery[] = [];
    @state() deliveriesLoading = false;

    // Create modal
    @state() showCreateModal = false;
    @state() createForm = { url: '', events: [] as string[], secret: '', description: '', max_retries: 3, initial_backoff_seconds: 1, backoff_multiplier: 2 };
    @state() creating = false;

    createRenderRoot() { return this; }

    async connectedCallback() {
        super.connectedCallback();
        await this.loadWebhooks();
    }

    /* ── Data Loading ─────────────────────────────────────────────────────── */

    async loadWebhooks() {
        this.loading = true;
        this.error = null;
        try {
            this.webhooks = await api.get<Webhook[]>('/webhooks/');
        } catch (e) {
            this.error = e instanceof Error ? e.message : vt('webhooks.error.load');
            this.webhooks = [];
        } finally {
            this.loading = false;
        }
    }

    async loadDeliveries(webhookId: string) {
        this.deliveriesLoading = true;
        this.selectedWebhook = this.webhooks.find(w => w.id === webhookId) || null;
        try {
            this.deliveries = await api.get<WebhookDelivery[]>(`/webhooks/${webhookId}/deliveries`);
        } catch (err) {
            this.deliveries = [];
            if (!(err instanceof ApiError && err.status === 403)) reportUnavailable(`GET /webhooks/${webhookId}/deliveries`, err);
        } finally {
            this.deliveriesLoading = false;
        }
    }

    async createWebhook() {
        this.creating = true;
        try {
            await api.post('/webhooks/', {
                url: this.createForm.url,
                events: this.createForm.events,
                secret: this.createForm.secret || undefined,
                description: this.createForm.description,
                retry_policy: {
                    max_retries: this.createForm.max_retries,
                    initial_backoff_seconds: this.createForm.initial_backoff_seconds,
                    backoff_multiplier: this.createForm.backoff_multiplier,
                },
            });
            this.showCreateModal = false;
            this.createForm = { url: '', events: [], secret: '', description: '', max_retries: 3, initial_backoff_seconds: 1, backoff_multiplier: 2 };
            await this.loadWebhooks();
        } catch { /* empty */ } finally {
            this.creating = false;
        }
    }

    async toggleWebhook(wh: Webhook) {
        const newStatus = wh.status === 'active' ? 'inactive' : 'active';
        try {
            await api.put(`/webhooks/${wh.id}`, { status: newStatus });
            await this.loadWebhooks();
        } catch { /* empty */ }
    }

    async deleteWebhook(id: string) {
        try {
            await api.del(`/webhooks/${id}`);
            if (this.selectedWebhook?.id === id) this.selectedWebhook = null;
            await this.loadWebhooks();
        } catch { /* empty */ }
    }

    /* ── Helpers ──────────────────────────────────────────────────────────── */

    private statusBadge(s: string) {
        const colors: Record<string, string> = {
            active: 'bg-success-bg text-success border-success/30',
            inactive: 'bg-surface text-ink-2 border-line',
        };
        const dot: Record<string, string> = { active: 'bg-success', inactive: 'bg-ink-muted' };
        return html`<span class="inline-flex items-center gap-1.5 px-2.5 py-0.5 text-xs font-medium rounded-full border ${colors[s] || colors.inactive}">
            <span class="inline-block w-1.5 h-1.5 rounded-full ${dot[s] || dot.inactive}"></span>${s}</span>`;
    }

    private deliveryStatusBadge(s: string) {
        const colors: Record<string, string> = {
            success: 'bg-success-bg text-success border-success/30',
            pending: 'bg-info-bg text-info border-info/30',
            failed: 'bg-danger-bg text-danger border-danger/30',
            retrying: 'bg-warning-bg text-warning border-warning/30',
        };
        return html`<span class="px-2 py-0.5 text-xs font-medium rounded border ${colors[s] || 'bg-surface text-ink border-line'}">${s}</span>`;
    }

    private toggleEvent(evt: string) {
        const events = [...this.createForm.events];
        const idx = events.indexOf(evt);
        if (idx >= 0) events.splice(idx, 1);
        else events.push(evt);
        this.createForm = { ...this.createForm, events };
    }

    /* ── Render ───────────────────────────────────────────────────────────── */

    render() {
        return html`
        <saas-sidebar currentPath="/admin/webhooks"></saas-sidebar>
        <main class="ml-60 min-h-screen bg-surface p-8" role="main" aria-label=${vt('webhooks.landmark')}>
            <div class="flex items-center justify-between mb-6">
                <div>
                    <h1 class="text-2xl font-black font-display tracking-tight">${vt('webhooks.title')}</h1>
                    <p class="text-sm text-ink-2 mt-1">${vt('webhooks.subtitle')}</p>
                </div>
                <div class="flex gap-2">
                    <button class="px-4 py-1.5 text-sm font-semibold border border-line rounded-lg bg-card hover:bg-card-hover transition-colors flex items-center gap-2"
                        @click=${() => this.loadWebhooks()}>
                        <svg class="w-4 h-4 ${this.loading ? 'animate-spin' : ''}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="23 4 23 10 17 10"/><polyline points="1 20 1 14 7 14"/><path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"/></svg>
                        ${vt('webhooks.refresh')}
                    </button>
                    <button class="px-4 py-1.5 text-sm font-semibold bg-obsidiana-800 text-on-brand rounded-lg hover:bg-obsidiana-900 transition-colors"
                        @click=${() => { this.showCreateModal = true; }}>
                        ${vt('webhooks.create.button')}
                    </button>
                </div>
            </div>

            ${this.error ? html`
            <div class="bg-danger-bg border border-danger/30 rounded-xl p-4 mb-6 flex items-center justify-between">
                <div class="flex items-center gap-3">
                    <svg class="w-5 h-5 text-danger" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>
                    <span class="text-sm text-danger">${this.error}</span>
                </div>
                <button class="text-sm text-danger hover:underline" @click=${() => this.loadWebhooks()}>${vt('webhooks.retry')}</button>
            </div>` : ''}

            ${this.loading ? html`
            <div class="text-center py-16" role="status" aria-live="polite">
                <div class="inline-block w-8 h-8 border-2 border-line border-t-ink-2 rounded-full animate-spin mb-3"></div>
                <div class="text-sm text-ink-2">${vt('webhooks.loading')}</div>
            </div>` : html`
            <!-- Webhooks Table -->
            ${this.renderWebhooksTable()}

            <!-- Delivery History (inline below selected webhook) -->
            ${this.selectedWebhook ? this.renderDeliveryHistory() : ''}
            `}

            <!-- Create Modal -->
            ${this.showCreateModal ? this.renderCreateModal() : ''}
        </main>`;
    }

    /* ── Webhooks Table ───────────────────────────────────────────────────── */

    private renderWebhooksTable() {
        return html`
        <div class="bg-card rounded-xl border border-line overflow-hidden" aria-live="polite">
            <div class="px-5 py-3 border-b border-line flex items-center justify-between">
                <h2 class="text-sm font-semibold text-ink">${vt('webhooks.table.title')}</h2>
                <span class="text-xs text-ink-2">${vtWith('webhooks.table.count', { count: this.webhooks.length })}</span>
            </div>
            <table class="w-full text-sm" role="table" aria-label=${vt('webhooks.table.aria')}>
                <thead><tr class="border-b border-line text-left text-xs text-ink-2 uppercase">
                    <th class="px-5 py-3">${vt('webhooks.col.url')}</th>
                    <th class="px-5 py-3">${vt('webhooks.col.events')}</th>
                    <th class="px-5 py-3">${vt('webhooks.col.status')}</th>
                    <th class="px-5 py-3">${vt('webhooks.col.lastDelivery')}</th>
                    <th class="px-5 py-3">${vt('webhooks.col.failures')}</th>
                    <th class="px-5 py-3">${vt('webhooks.col.actions')}</th>
                </tr></thead>
                <tbody>
                ${this.webhooks.length === 0 ? html`
                <tr><td colspan="6" class="px-5 py-16 text-center text-ink-2">
                    <div class="inline-flex items-center justify-center w-14 h-14 rounded-full bg-surface mb-4">
                        <svg class="w-7 h-7 text-ink-2" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></svg>
                    </div>
                    <div class="text-sm font-semibold text-ink-2">${vt('webhooks.table.emptyTitle')}</div>
                    <div class="text-xs mt-2 text-ink-2">${vt('webhooks.table.emptyNote')}</div>
                </td></tr>` : ''}
                ${this.webhooks.map(wh => html`
                <tr class="border-b border-line hover:bg-card-hover">
                    <td class="px-5 py-3">
                        <div class="font-mono text-xs truncate max-w-[280px]">${wh.url}</div>
                        ${wh.description ? html`<div class="text-xs text-ink-2 mt-0.5 truncate max-w-[280px]">${wh.description}</div>` : ''}
                    </td>
                    <td class="px-5 py-3">
                        <div class="flex flex-wrap gap-1">
                            ${(wh.events || []).slice(0, 3).map(evt => html`
                            <span class="px-1.5 py-0.5 text-xs bg-surface rounded font-mono">${evt}</span>`)}
                            ${(wh.events || []).length > 3 ? html`<span class="px-1.5 py-0.5 text-xs text-ink-2">+${wh.events.length - 3}</span>` : ''}
                        </div>
                    </td>
                    <td class="px-5 py-3">${this.statusBadge(wh.status)}</td>
                    <td class="px-5 py-3 text-xs text-ink-2">${wh.last_triggered_at ? new Date(wh.last_triggered_at).toLocaleString() : '—'}</td>
                    <td class="px-5 py-3">
                        <span class="text-sm font-semibold ${wh.failure_count > 0 ? 'text-danger' : 'text-ink-2'}">${wh.failure_count}</span>
                    </td>
                    <td class="px-5 py-3">
                        <div class="flex gap-2">
                            <button class="text-xs text-info hover:underline"
                                @click=${() => this.loadDeliveries(wh.id)}>${vt('webhooks.table.deliveries')}</button>
                            <button class="text-xs ${wh.status === 'active' ? 'text-warning' : 'text-success'} hover:underline"
                                @click=${() => this.toggleWebhook(wh)}>
                                ${wh.status === 'active' ? vt('webhooks.table.disable') : vt('webhooks.table.enable')}
                            </button>
                            <button class="text-xs text-danger hover:underline"
                                @click=${() => this.deleteWebhook(wh.id)}>${vt('webhooks.table.delete')}</button>
                        </div>
                    </td>
                </tr>`)}
                </tbody>
            </table>
        </div>`;
    }

    /* ── Delivery History ─────────────────────────────────────────────────── */

    private renderDeliveryHistory() {
        const wh = this.selectedWebhook!;
        return html`
        <div class="bg-card rounded-xl border border-line overflow-hidden mt-6">
            <div class="px-5 py-3 border-b border-line flex items-center justify-between">
                <h2 class="text-sm font-semibold text-ink">${vt('webhooks.delivery.title')} <span class="font-mono text-xs">${wh.url}</span></h2>
                <span class="text-xs text-ink-2">${vtWith('webhooks.delivery.count', { count: this.deliveries.length })}</span>
            </div>
            ${this.deliveriesLoading ? html`
            <div class="p-8 text-center text-ink-2">${vt('webhooks.delivery.loading')}</div>` : html`
            ${this.deliveries.length === 0 ? html`
            <div class="p-8 text-center text-ink-2">${vt('webhooks.delivery.empty')}</div>` : html`
            <table class="w-full text-sm">
                <thead><tr class="border-b border-line text-left text-xs text-ink-2 uppercase">
                    <th class="px-5 py-2.5">${vt('webhooks.col.eventType')}</th>
                    <th class="px-5 py-2.5">${vt('webhooks.col.status')}</th>
                    <th class="px-5 py-2.5">${vt('webhooks.col.attempts')}</th>
                    <th class="px-5 py-2.5">${vt('webhooks.col.response')}</th>
                    <th class="px-5 py-2.5">${vt('webhooks.col.error')}</th>
                    <th class="px-5 py-2.5">${vt('webhooks.col.timestamp')}</th>
                </tr></thead>
                <tbody>
                ${this.deliveries.map(d => html`
                <tr class="border-b border-line">
                    <td class="px-5 py-2.5"><span class="px-1.5 py-0.5 text-xs bg-surface rounded font-mono">${d.event_type}</span></td>
                    <td class="px-5 py-2.5">${this.deliveryStatusBadge(d.status)}</td>
                    <td class="px-5 py-2.5 text-xs">${d.attempts} / ${d.max_retries}</td>
                    <td class="px-5 py-2.5 text-xs font-mono">${d.last_response_code ?? '—'}</td>
                    <td class="px-5 py-2.5 text-xs text-danger truncate max-w-[200px]">${d.last_error || '—'}</td>
                    <td class="px-5 py-2.5 text-xs text-ink-2">${d.delivered_at ? new Date(d.delivered_at).toLocaleString() : '—'}</td>
                </tr>`)}
                </tbody>
            </table>`}`}
        </div>`;
    }

    /* ── Create Modal ─────────────────────────────────────────────────────── */

    private renderCreateModal() {
        return html`
        <div class="fixed inset-0 flex items-center justify-center" style="z-index:var(--vy-zindex-modal)" role="dialog" aria-modal="true" aria-label=${vt('webhooks.modal.aria')}
            @keydown=${(e: KeyboardEvent) => { if (e.key === 'Escape') this.showCreateModal = false; }}>
            <div class="absolute inset-0 bg-ink-default/30" @click=${() => { this.showCreateModal = false; }}></div>
            <div class="relative bg-card rounded-2xl shadow-2xl w-[560px] max-h-[85vh] overflow-y-auto" tabindex="-1">
                <div class="px-6 py-4 border-b border-line flex items-center justify-between">
                    <h2 class="font-bold text-lg">${vt('webhooks.modal.title')}</h2>
                    <button class="text-ink-2 hover:text-ink" @click=${() => { this.showCreateModal = false; }}>✕</button>
                </div>
                <div class="p-6 space-y-4">
                    <div>
                        <label class="block text-xs font-semibold text-ink-2 mb-1">${vt('webhooks.modal.urlLabel')}</label>
                        <input type="url" class="w-full px-3 py-2 text-sm border border-line rounded-lg focus:outline-none focus:ring-2 focus:ring-focus/10"
                            placeholder="https://example.com/webhook"
                            .value=${this.createForm.url}
                            @input=${(e: Event) => { this.createForm = { ...this.createForm, url: (e.target as HTMLInputElement).value }; }}>
                    </div>
                    <div>
                        <label class="block text-xs font-semibold text-ink-2 mb-1">${vt('webhooks.modal.description')}</label>
                        <input type="text" class="w-full px-3 py-2 text-sm border border-line rounded-lg focus:outline-none focus:ring-2 focus:ring-focus/10"
                            placeholder=${vt('webhooks.modal.descriptionPlaceholder')}
                            .value=${this.createForm.description}
                            @input=${(e: Event) => { this.createForm = { ...this.createForm, description: (e.target as HTMLInputElement).value }; }}>
                    </div>
                    <div>
                        <label class="block text-xs font-semibold text-ink-2 mb-2">${vt('webhooks.modal.events')}</label>
                        <div class="grid grid-cols-2 gap-1.5">
                            ${AVAILABLE_EVENTS.map(evt => html`
                            <label class="flex items-center gap-2 text-xs cursor-pointer py-1 px-2 rounded hover:bg-card-hover">
                                <input type="checkbox" .checked=${this.createForm.events.includes(evt)}
                                    @change=${() => this.toggleEvent(evt)}>
                                <span class="font-mono">${evt}</span>
                            </label>`)}
                        </div>
                    </div>
                    <div>
                        <label class="block text-xs font-semibold text-ink-2 mb-1">${vt('webhooks.modal.secret')}</label>
                        <input type="text" class="w-full px-3 py-2 text-sm border border-line rounded-lg focus:outline-none focus:ring-2 focus:ring-focus/10 font-mono"
                            placeholder=${vt('webhooks.modal.secretPlaceholder')}
                            .value=${this.createForm.secret}
                            @input=${(e: Event) => { this.createForm = { ...this.createForm, secret: (e.target as HTMLInputElement).value }; }}>
                    </div>
                    <div class="grid grid-cols-3 gap-3">
                        <div>
                            <label class="block text-xs font-semibold text-ink-2 mb-1">${vt('webhooks.modal.maxRetries')}</label>
                            <input type="number" class="w-full px-3 py-2 text-sm border border-line rounded-lg"
                                .value=${String(this.createForm.max_retries)}
                                @input=${(e: Event) => { this.createForm = { ...this.createForm, max_retries: parseInt((e.target as HTMLInputElement).value) || 3 }; }}>
                        </div>
                        <div>
                            <label class="block text-xs font-semibold text-ink-2 mb-1">${vt('webhooks.modal.initialBackoff')}</label>
                            <input type="number" class="w-full px-3 py-2 text-sm border border-line rounded-lg"
                                .value=${String(this.createForm.initial_backoff_seconds)}
                                @input=${(e: Event) => { this.createForm = { ...this.createForm, initial_backoff_seconds: parseInt((e.target as HTMLInputElement).value) || 1 }; }}>
                        </div>
                        <div>
                            <label class="block text-xs font-semibold text-ink-2 mb-1">${vt('webhooks.modal.backoffMultiplier')}</label>
                            <input type="number" class="w-full px-3 py-2 text-sm border border-line rounded-lg"
                                .value=${String(this.createForm.backoff_multiplier)}
                                @input=${(e: Event) => { this.createForm = { ...this.createForm, backoff_multiplier: parseInt((e.target as HTMLInputElement).value) || 2 }; }}>
                        </div>
                    </div>
                </div>
                <div class="px-6 py-4 border-t border-line flex items-center justify-end gap-2">
                    <button class="px-4 py-2 text-sm border border-line rounded-lg bg-card hover:bg-card-hover"
                        @click=${() => { this.showCreateModal = false; }}>${vt('webhooks.modal.cancel')}</button>
                    <button class="px-4 py-2 text-sm font-semibold bg-obsidiana-800 text-on-brand rounded-lg hover:bg-obsidiana-900 transition-colors ${this.creating ? 'opacity-50' : ''}"
                        ?disabled=${this.creating || !this.createForm.url.trim() || this.createForm.events.length === 0}
                        @click=${() => this.createWebhook()}>
                        ${this.creating ? vt('webhooks.modal.creating') : vt('webhooks.modal.title')}
                    </button>
                </div>
            </div>
        </div>`;
    }
}
