import { LitElement, html } from 'lit';
import { customElement, state } from 'lit/decorators.js';
import { api, ApiError, reportUnavailable } from '../lib/api';
import { t as vt, tWith as vtWith } from './view-connectors-strings';
import '../components/saas-sidebar';

/* ── Types ─────────────────────────────────────────────────────────────────── */

interface Connection {
    id: string;
    name: string;
    source_type: string;
    status: string;
    last_sync: string | null;
    datasets_count: number;
    config: Record<string, unknown>;
}

interface DatasetSchema {
    name: string;
    namespace: string;
    description: string;
    row_count: number | null;
}

interface ConnectionTestResult {
    healthy: boolean;
    message: string;
    latency_ms: number;
    details: Record<string, unknown>;
}

interface ConnectorType {
    id: string;
    label: string;
    icon: string;
    fields: Array<{ key: string; label: string; type: string; placeholder: string; required: boolean }>;
}

/* ── Connector type definitions ────────────────────────────────────────────── */

// `label` values are i18n keys (string table: `view-connectors-strings.ts`);
// type ids and example placeholders stay technical.
const CONNECTOR_TYPES: ConnectorType[] = [
    {
        id: 'postgresql', label: 'connectors.type.postgresql', icon: 'database',
        fields: [
            { key: 'host', label: 'connectors.field.host', type: 'text', placeholder: 'localhost', required: true },
            { key: 'port', label: 'connectors.field.port', type: 'number', placeholder: '5432', required: true },
            { key: 'database', label: 'connectors.field.database', type: 'text', placeholder: 'mydb', required: true },
            { key: 'user', label: 'connectors.field.user', type: 'text', placeholder: 'postgres', required: true },
            { key: 'password', label: 'connectors.field.password', type: 'password', placeholder: '••••••••', required: true },
            { key: 'schema', label: 'connectors.field.schema', type: 'text', placeholder: 'public', required: false },
        ],
    },
    {
        id: 'mysql', label: 'connectors.type.mysql', icon: 'database',
        fields: [
            { key: 'host', label: 'connectors.field.host', type: 'text', placeholder: 'localhost', required: true },
            { key: 'port', label: 'connectors.field.port', type: 'number', placeholder: '3306', required: true },
            { key: 'database', label: 'connectors.field.database', type: 'text', placeholder: 'mydb', required: true },
            { key: 'user', label: 'connectors.field.user', type: 'text', placeholder: 'root', required: true },
            { key: 'password', label: 'connectors.field.password', type: 'password', placeholder: '••••••••', required: true },
        ],
    },
    {
        id: 's3', label: 'connectors.type.s3', icon: 'cloud',
        fields: [
            { key: 'bucket', label: 'connectors.field.bucket', type: 'text', placeholder: 'my-data-bucket', required: true },
            { key: 'prefix', label: 'connectors.field.prefix', type: 'text', placeholder: 'data/', required: false },
            { key: 'region', label: 'connectors.field.region', type: 'text', placeholder: 'us-east-1', required: true },
            { key: 'access_key', label: 'connectors.field.accessKey', type: 'text', placeholder: 'AKIA...', required: true },
            { key: 'secret_key', label: 'connectors.field.secretKey', type: 'password', placeholder: '••••••••', required: true },
            { key: 'endpoint_url', label: 'connectors.field.endpointUrl', type: 'text', placeholder: 'https://minio.local', required: false },
        ],
    },
    {
        id: 'rest_api', label: 'connectors.type.restApi', icon: 'globe',
        fields: [
            { key: 'base_url', label: 'connectors.field.baseUrl', type: 'text', placeholder: 'https://api.example.com', required: true },
            { key: 'auth_type', label: 'connectors.field.authType', type: 'text', placeholder: 'bearer / api_key / none', required: false },
            { key: 'auth_token', label: 'connectors.field.authToken', type: 'password', placeholder: '••••••••', required: false },
        ],
    },
];

/* ── Component ─────────────────────────────────────────────────────────────── */

@customElement('view-connectors')
export class ViewConnectors extends LitElement {
    @state() connections: Connection[] = [];
    @state() loading = true;
    @state() error: string | null = null;

    // Detail panel
    @state() selectedConnection: Connection | null = null;
    @state() detailDatasets: DatasetSchema[] = [];
    @state() detailLoading = false;

    // Add connection wizard
    @state() wizardStep = 0; // 0=select type, 1=config, 2=test, 3=datasets
    @state() wizardType: ConnectorType | null = null;
    @state() wizardConfig: Record<string, string> = {};
    @state() wizardTestResult: ConnectionTestResult | null = null;
    @state() wizardTesting = false;
    @state() wizardName = '';
    @state() wizardSaving = false;

    createRenderRoot() { return this; }

    async connectedCallback() {
        super.connectedCallback();
        await this.loadConnections();
    }

    /* ── Data Loading ─────────────────────────────────────────────────────── */

    async loadConnections() {
        this.loading = true;
        this.error = null;
        try {
            // Use the ingestion connect API and source listing
            this.connections = await api.get<Connection[]>('/ingestion/connections');
        } catch (e) {
            // Graceful fallback — the endpoint may not exist yet
            this.error = e instanceof Error ? e.message : vt('connectors.error.load');
            this.connections = [];
        } finally {
            this.loading = false;
        }
    }

    async testConnection() {
        if (!this.wizardType) return;
        this.wizardTesting = true;
        this.wizardTestResult = null;
        try {
            this.wizardTestResult = await api.post<ConnectionTestResult>('/ingestion/connections/test', {
                source_type: this.wizardType.id,
                config: this.wizardConfig,
            });
        } catch (e) {
            this.wizardTestResult = {
                healthy: false,
                message: e instanceof Error ? e.message : vt('connectors.error.test'),
                latency_ms: 0,
                details: {},
            };
        } finally {
            this.wizardTesting = false;
        }
    }

    async loadConnectionDetail(connId: string) {
        this.detailLoading = true;
        this.selectedConnection = this.connections.find(c => c.id === connId) || null;
        try {
            this.detailDatasets = await api.get<DatasetSchema[]>(`/ingestion/connections/${connId}/datasets`);
        } catch (err) {
            this.detailDatasets = [];
            if (!(err instanceof ApiError && err.status === 403)) reportUnavailable(`GET /ingestion/connections/${connId}/datasets`, err);
        } finally {
            this.detailLoading = false;
        }
    }

    async saveConnection() {
        if (!this.wizardType || !this.wizardName.trim()) return;
        this.wizardSaving = true;
        try {
            await api.post('/ingestion/connections', {
                name: this.wizardName,
                source_type: this.wizardType.id,
                config: this.wizardConfig,
            });
            this.resetWizard();
            await this.loadConnections();
        } catch { /* empty */ } finally {
            this.wizardSaving = false;
        }
    }

    private resetWizard() {
        this.wizardStep = 0;
        this.wizardType = null;
        this.wizardConfig = {};
        this.wizardTestResult = null;
        this.wizardName = '';
    }

    /* ── Helpers ──────────────────────────────────────────────────────────── */

    private sourceTypeBadge(t: string) {
        const colors: Record<string, string> = {
            postgresql: 'bg-viz-8/10 text-viz-8 border-viz-8/30',
            postgres: 'bg-viz-8/10 text-viz-8 border-viz-8/30',
            mysql: 'bg-viz-1/10 text-viz-1 border-viz-1/30',
            s3: 'bg-viz-3/10 text-viz-3 border-viz-3/30',
            rest_api: 'bg-viz-7/10 text-viz-7 border-viz-7/30',
        };
        return html`<span class="px-2 py-0.5 text-xs font-medium rounded border ${colors[t] || 'bg-surface text-ink border-line'}">${t}</span>`;
    }

    private statusDot(s: string) {
        const colors: Record<string, string> = {
            connected: 'bg-success', active: 'bg-success', running: 'bg-success',
            connecting: 'bg-warning', starting: 'bg-warning',
            error: 'bg-danger', failed: 'bg-danger',
            disconnected: 'bg-ink-muted', inactive: 'bg-ink-muted', stopped: 'bg-ink-muted',
        };
        return html`<span class="inline-block w-2 h-2 rounded-full ${colors[s] || 'bg-ink-muted'}"></span>`;
    }

    /* ── Render ───────────────────────────────────────────────────────────── */

    render() {
        return html`
        <saas-sidebar currentPath="/admin/connectors"></saas-sidebar>
        <main class="ml-60 min-h-screen bg-surface p-8" role="main" aria-label=${vt('connectors.landmark')}>
            <div class="flex items-center justify-between mb-6">
                <div>
                    <h1 class="text-2xl font-black font-display tracking-tight">${vt('connectors.title')}</h1>
                    <p class="text-sm text-ink-2 mt-1">${vt('connectors.subtitle')}</p>
                </div>
                <div class="flex gap-2">
                    <button class="px-4 py-1.5 text-sm font-semibold border border-line rounded-lg bg-card hover:bg-card-hover transition-colors flex items-center gap-2"
                        @click=${() => this.loadConnections()}>
                        <svg class="w-4 h-4 ${this.loading ? 'animate-spin' : ''}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="23 4 23 10 17 10"/><polyline points="1 20 1 14 7 14"/><path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"/></svg>
                        ${vt('connectors.refresh')}
                    </button>
                    <button class="px-4 py-1.5 text-sm font-semibold bg-obsidiana-800 text-on-brand rounded-lg hover:bg-obsidiana-900 transition-colors"
                        @click=${() => { this.resetWizard(); }}>
                        ${vt('connectors.add')}
                    </button>
                </div>
            </div>

            ${this.error ? html`
            <div class="bg-danger-bg border border-danger/30 rounded-xl p-4 mb-6 flex items-center justify-between">
                <div class="flex items-center gap-3">
                    <svg class="w-5 h-5 text-danger" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>
                    <span class="text-sm text-danger">${this.error}</span>
                </div>
                <button class="text-sm text-danger hover:underline" @click=${() => this.loadConnections()}>${vt('connectors.retry')}</button>
            </div>` : ''}

            ${this.loading ? html`
            <div class="text-center py-16" role="status" aria-live="polite">
                <div class="inline-block w-8 h-8 border-2 border-line border-t-ink-2 rounded-full animate-spin mb-3"></div>
                <div class="text-sm text-ink-2">${vt('connectors.loading')}</div>
            </div>` : html`
            <!-- Connections Table -->
            ${this.renderConnectionsTable()}
            `}

            <!-- Detail Panel -->
            ${this.selectedConnection ? this.renderDetailPanel() : ''}

            <!-- Wizard -->
            ${this.wizardStep > 0 || this.wizardType ? this.renderWizard() : ''}
        </main>`;
    }

    /* ── Connections Table ────────────────────────────────────────────────── */

    private renderConnectionsTable() {
        return html`
        <div class="bg-card rounded-xl border border-line overflow-hidden" aria-live="polite">
            <div class="px-5 py-3 border-b border-line flex items-center justify-between">
                <h2 class="text-sm font-semibold text-ink">${vt('connectors.table.title')}</h2>
                <span class="text-xs text-ink-2">${vtWith('connectors.table.count', { count: this.connections.length })}</span>
            </div>
            <table class="w-full text-sm" role="table" aria-label=${vt('connectors.table.aria')}>
                <thead><tr class="border-b border-line text-left text-xs text-ink-2 uppercase">
                    <th class="px-5 py-3">${vt('connectors.col.name')}</th>
                    <th class="px-5 py-3">${vt('connectors.col.type')}</th>
                    <th class="px-5 py-3">${vt('connectors.col.status')}</th>
                    <th class="px-5 py-3">${vt('connectors.col.lastSync')}</th>
                    <th class="px-5 py-3">${vt('connectors.col.datasets')}</th>
                    <th class="px-5 py-3">${vt('connectors.col.actions')}</th>
                </tr></thead>
                <tbody>
                ${this.connections.length === 0 ? html`
                <tr><td colspan="6" class="px-5 py-16 text-center text-ink-2">
                    <div class="inline-flex items-center justify-center w-14 h-14 rounded-full bg-surface mb-4">
                        <svg class="w-7 h-7 text-ink-2" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/></svg>
                    </div>
                    <div class="text-sm font-semibold text-ink-2">${vt('connectors.table.emptyTitle')}</div>
                    <div class="text-xs mt-2 text-ink-2">${vt('connectors.table.emptyNote')}</div>
                </td></tr>` : ''}
                ${this.connections.map(c => html`
                <tr class="border-b border-line hover:bg-card-hover cursor-pointer"
                    role="button" tabindex="0"
                    @click=${() => this.loadConnectionDetail(c.id)}
                    @keydown=${(e: KeyboardEvent) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); this.loadConnectionDetail(c.id); } }}>
                    <td class="px-5 py-3 font-semibold">${c.name}</td>
                    <td class="px-5 py-3">${this.sourceTypeBadge(c.source_type)}</td>
                    <td class="px-5 py-3">
                        <span class="inline-flex items-center gap-1.5 text-xs">${this.statusDot(c.status)} ${c.status}</span>
                    </td>
                    <td class="px-5 py-3 text-xs text-ink-2">${c.last_sync ? new Date(c.last_sync).toLocaleString() : '—'}</td>
                    <td class="px-5 py-3 text-sm font-semibold">${c.datasets_count}</td>
                    <td class="px-5 py-3" @click=${(e: Event) => e.stopPropagation()}>
                        <div class="flex gap-2">
                            <button class="text-xs text-info hover:underline" @click=${() => this.loadConnectionDetail(c.id)}>${vt('connectors.details')}</button>
                        </div>
                    </td>
                </tr>`)}
                </tbody>
            </table>
        </div>`;
    }

    /* ── Detail Panel ─────────────────────────────────────────────────────── */

    private renderDetailPanel() {
        const conn = this.selectedConnection!;

        return html`
        <div class="fixed inset-0 flex justify-end" style="z-index:var(--vy-zindex-overlay)" role="dialog" aria-modal="true" aria-label="${vtWith('connectors.detail.aria', { name: conn.name })}"
            @keydown=${(e: KeyboardEvent) => { if (e.key === 'Escape') this.selectedConnection = null; }}>
            <div class="absolute inset-0 bg-ink-default/20" @click=${() => { this.selectedConnection = null; }}></div>
            <div class="relative w-[640px] bg-card h-full overflow-y-auto shadow-2xl border-l border-line" tabindex="-1">
                <div class="sticky top-0 bg-card border-b border-line px-6 py-4 flex items-center justify-between" style="z-index:var(--vy-zindex-sticky)">
                    <div>
                        <h2 class="font-bold text-lg">${conn.name}</h2>
                        <div class="flex items-center gap-2 mt-1">
                            ${this.sourceTypeBadge(conn.source_type)}
                            <span class="inline-flex items-center gap-1.5 text-xs">${this.statusDot(conn.status)} ${conn.status}</span>
                        </div>
                    </div>
                    <button class="text-ink-2 hover:text-ink" @click=${() => { this.selectedConnection = null; }}>✕</button>
                </div>

                <div class="p-6 space-y-6">
                    <!-- Config -->
                    <div>
                        <h3 class="text-xs font-semibold text-ink-2 uppercase mb-3">${vt('connectors.detail.config')}</h3>
                        <div class="grid grid-cols-2 gap-3">
                            ${Object.entries(conn.config || {}).filter(([k]) => k !== 'password' && k !== 'secret_key').map(([k, v]) => html`
                            <div class="p-3 bg-surface rounded-lg">
                                <div class="text-xs text-ink-2">${k}</div>
                                <div class="text-sm font-mono mt-1 truncate">${String(v)}</div>
                            </div>`)}
                        </div>
                    </div>

                    <!-- Datasets -->
                    <div>
                        <h3 class="text-xs font-semibold text-ink-2 uppercase mb-3">${vt('connectors.detail.datasets')}</h3>
                        ${this.detailLoading ? html`<div class="text-sm text-ink-2 py-4 text-center">${vt('connectors.detail.datasetsLoading')}</div>` : html`
                        ${this.detailDatasets.length === 0 ? html`
                        <div class="text-sm text-ink-2 py-8 text-center">${vt('connectors.detail.datasetsEmpty')}</div>` : html`
                        <div class="bg-card rounded-lg border border-line overflow-hidden">
                            <table class="w-full text-sm">
                                <thead><tr class="border-b border-line text-left text-xs text-ink-2 uppercase">
                                    <th class="px-4 py-2.5">${vt('connectors.detail.dsName')}</th>
                                    <th class="px-4 py-2.5">${vt('connectors.detail.dsNamespace')}</th>
                                    <th class="px-4 py-2.5">${vt('connectors.detail.dsDescription')}</th>
                                    <th class="px-4 py-2.5">${vt('connectors.detail.dsRows')}</th>
                                </tr></thead>
                                <tbody>
                                ${this.detailDatasets.map(ds => html`
                                <tr class="border-b border-line">
                                    <td class="px-4 py-2.5 font-medium">${ds.name}</td>
                                    <td class="px-4 py-2.5 text-xs font-mono text-ink-2">${ds.namespace}</td>
                                    <td class="px-4 py-2.5 text-xs text-ink-2 truncate max-w-[200px]">${ds.description || '—'}</td>
                                    <td class="px-4 py-2.5 text-xs">${ds.row_count != null ? ds.row_count.toLocaleString() : '—'}</td>
                                </tr>`)}
                                </tbody>
                            </table>
                        </div>`}`}
                    </div>

                    <div class="flex gap-2 pt-4 border-t border-line">
                        <button class="px-4 py-2 text-sm border border-line rounded-lg bg-card hover:bg-card-hover"
                            @click=${() => { this.selectedConnection = null; }}>${vt('connectors.close')}</button>
                    </div>
                </div>
            </div>
        </div>`;
    }

    /* ── Add Connection Wizard ────────────────────────────────────────────── */

    private renderWizard() {
        return html`
        <div class="fixed inset-0 flex items-center justify-center" style="z-index:var(--vy-zindex-modal)" role="dialog" aria-modal="true" aria-label=${vt('connectors.wizard.aria')}
            @keydown=${(e: KeyboardEvent) => { if (e.key === 'Escape') this.resetWizard(); }}>
            <div class="absolute inset-0 bg-ink-default/30" @click=${() => this.resetWizard()}></div>
            <div class="relative bg-card rounded-2xl shadow-2xl w-[580px] max-h-[85vh] overflow-y-auto" tabindex="-1">
                <div class="px-6 py-4 border-b border-line flex items-center justify-between">
                    <h2 class="font-bold text-lg">${vtWith('connectors.wizard.title', { step: this.wizardStep + 1 })}</h2>
                    <button class="text-ink-2 hover:text-ink" @click=${() => this.resetWizard()}>✕</button>
                </div>

                <div class="p-6">
                    ${this.wizardStep === 0 ? this.renderWizardStep1() : ''}
                    ${this.wizardStep === 1 ? this.renderWizardStep2() : ''}
                    ${this.wizardStep === 2 ? this.renderWizardStep3() : ''}
                    ${this.wizardStep === 3 ? this.renderWizardStep4() : ''}
                </div>
            </div>
        </div>`;
    }

    private renderWizardStep1() {
        return html`
        <div>
            <h3 class="text-sm font-semibold text-ink mb-4">${vt('connectors.wizard.selectType')}</h3>
            <div class="grid grid-cols-2 gap-3">
                ${CONNECTOR_TYPES.map(ct => html`
                <button class="p-4 border-2 rounded-xl text-left transition-colors ${this.wizardType?.id === ct.id ? 'border-ink bg-surface' : 'border-line hover:border-line-hover'}"
                    @click=${() => { this.wizardType = ct; this.wizardConfig = {}; }}>
                    <div class="font-semibold text-sm">${vt(ct.label)}</div>
                    <div class="text-xs text-ink-2 mt-1">${vtWith('connectors.wizard.fieldsCount', { count: ct.fields.length })}</div>
                </button>`)}
            </div>
            <div class="flex justify-end mt-6">
                <button class="px-4 py-2 text-sm font-semibold bg-obsidiana-800 text-on-brand rounded-lg hover:bg-obsidiana-900 transition-colors ${!this.wizardType ? 'opacity-50' : ''}"
                    ?disabled=${!this.wizardType}
                    @click=${() => { this.wizardStep = 1; }}>${vt('connectors.wizard.next')}</button>
            </div>
        </div>`;
    }

    private renderWizardStep2() {
        const ct = this.wizardType!;
        return html`
        <div>
            <h3 class="text-sm font-semibold text-ink mb-1">${vtWith('connectors.wizard.configTitle', { label: vt(ct.label) })}</h3>
            <div class="space-y-3 mt-4">
                <div>
                    <label class="block text-xs font-semibold text-ink-2 mb-1">${vt('connectors.wizard.name')}</label>
                    <input type="text" class="w-full px-3 py-2 text-sm border border-line rounded-lg focus:outline-none focus:ring-2 focus:ring-focus/10"
                        placeholder=${vt('connectors.wizard.namePlaceholder')}
                        .value=${this.wizardName}
                        @input=${(e: Event) => { this.wizardName = (e.target as HTMLInputElement).value; }}>
                </div>
                ${ct.fields.map(f => html`
                <div>
                    <label class="block text-xs font-semibold text-ink-2 mb-1">${vt(f.label)} ${f.required ? '*' : ''}</label>
                    <input type="${f.type}" class="w-full px-3 py-2 text-sm border border-line rounded-lg focus:outline-none focus:ring-2 focus:ring-focus/10"
                        placeholder="${f.placeholder}"
                        .value=${this.wizardConfig[f.key] || ''}
                        @input=${(e: Event) => { this.wizardConfig = { ...this.wizardConfig, [f.key]: (e.target as HTMLInputElement).value }; }}>
                </div>`)}
            </div>
            <div class="flex justify-between mt-6">
                <button class="px-4 py-2 text-sm border border-line rounded-lg bg-card hover:bg-card-hover"
                    @click=${() => { this.wizardStep = 0; }}>${vt('connectors.wizard.back')}</button>
                <button class="px-4 py-2 text-sm font-semibold bg-obsidiana-800 text-on-brand rounded-lg hover:bg-obsidiana-900 transition-colors"
                    @click=${() => { this.wizardStep = 2; }}>${vt('connectors.wizard.next')}</button>
            </div>
        </div>`;
    }

    private renderWizardStep3() {
        return html`
        <div>
            <h3 class="text-sm font-semibold text-ink mb-4">${vt('connectors.wizard.test')}</h3>
            <div class="text-center py-6">
                ${this.wizardTesting ? html`
                <div class="inline-block w-8 h-8 border-2 border-line border-t-ink-2 rounded-full animate-spin mb-3"></div>
                <div class="text-sm text-ink-2">${vt('connectors.wizard.testing')}</div>` : html`
                ${this.wizardTestResult ? html`
                <div class="p-4 rounded-lg ${this.wizardTestResult.healthy ? 'bg-success-bg border border-success/30' : 'bg-danger-bg border border-danger/30'}">
                    <div class="font-semibold text-sm ${this.wizardTestResult.healthy ? 'text-success' : 'text-danger'}">
                        ${this.wizardTestResult.healthy ? vt('connectors.wizard.testOk') : vt('connectors.wizard.testFail')}
                    </div>
                    <div class="text-xs mt-1 ${this.wizardTestResult.healthy ? 'text-success' : 'text-danger'}">
                        ${this.wizardTestResult.message}
                    </div>
                    ${this.wizardTestResult.latency_ms > 0 ? html`
                    <div class="text-xs text-ink-2 mt-1">${vtWith('connectors.wizard.latency', { ms: this.wizardTestResult.latency_ms.toFixed(1) })}</div>` : ''}
                </div>` : html`
                <button class="px-6 py-3 text-sm font-semibold bg-obsidiana-800 text-on-brand rounded-lg hover:bg-obsidiana-900 transition-colors"
                    @click=${() => this.testConnection()}>${vt('connectors.wizard.test')}</button>`}`}
            </div>
            <div class="flex justify-between mt-6">
                <button class="px-4 py-2 text-sm border border-line rounded-lg bg-card hover:bg-card-hover"
                    @click=${() => { this.wizardStep = 1; this.wizardTestResult = null; }}>${vt('connectors.wizard.back')}</button>
                <button class="px-4 py-2 text-sm font-semibold bg-obsidiana-800 text-on-brand rounded-lg hover:bg-obsidiana-900 transition-colors ${!this.wizardTestResult?.healthy ? 'opacity-50' : ''}"
                    ?disabled=${!this.wizardTestResult?.healthy}
                    @click=${() => { this.wizardStep = 3; }}>${vt('connectors.wizard.next')}</button>
            </div>
        </div>`;
    }

    private renderWizardStep4() {
        return html`
        <div>
            <h3 class="text-sm font-semibold text-ink mb-4">${vt('connectors.wizard.save')}</h3>
            <div class="bg-surface rounded-lg p-4 mb-4">
                <div class="text-xs text-ink-2">${vt('connectors.wizard.saveName')}</div>
                <div class="text-sm font-semibold">${this.wizardName}</div>
                <div class="text-xs text-ink-2 mt-2">${vt('connectors.wizard.saveType')}</div>
                <div class="text-sm">${this.wizardType ? vt(this.wizardType.label) : ''}</div>
            </div>
            <p class="text-sm text-ink-2">${vt('connectors.wizard.saveNote')}</p>
            <div class="flex justify-between mt-6">
                <button class="px-4 py-2 text-sm border border-line rounded-lg bg-card hover:bg-card-hover"
                    @click=${() => { this.wizardStep = 2; }}>${vt('connectors.wizard.back')}</button>
                <button class="px-4 py-2 text-sm font-semibold bg-obsidiana-800 text-on-brand rounded-lg hover:bg-obsidiana-900 transition-colors ${this.wizardSaving ? 'opacity-50' : ''}"
                    ?disabled=${this.wizardSaving}
                    @click=${() => this.saveConnection()}>
                    ${this.wizardSaving ? vt('connectors.wizard.saving') : vt('connectors.wizard.save')}
                </button>
            </div>
        </div>`;
    }
}
