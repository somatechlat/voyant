import { LitElement, html } from 'lit';
import { customElement, state } from 'lit/decorators.js';
import { api, ApiError, reportUnavailable } from '../lib/api';
import { t as vt, tWith as vtWith } from './view-models-strings';
import '../components/saas-sidebar';
import '../components/voyant-chart';
import '../components/voyant-eval-drawer';

/* ── Types ─────────────────────────────────────────────────────────────────── */

interface RegisteredModel {
    id: string;
    name: string;
    description: string;
    version_count: number;
    latest_stage: string;
    created_at: string;
}

interface ModelEndpoint {
    id: string;
    name: string;
    status: string;
    model_version: string | null;
    endpoint_path: string;
    invocation_count: number;
    avg_latency_ms: number;
}

interface ModelVersion {
    id: string;
    version: number;
    stage: string;
    status: string;
    metrics: Record<string, unknown>;
    description: string;
    created_at: string;
}

interface ModelDetail {
    id: string;
    name: string;
    description: string;
    versions: ModelVersion[];
}

interface EvalSuiteRow {
    id: string;
    name: string;
    test_case_count: number;
}

interface EvalRunRow {
    id: string;
    suite_id: string;
    status: string;
    target_label: string;
    triggered_by: string;
    started_at: string;
}

interface EndpointMetrics {
    deployment_id: string;
    deployment_name: string;
    total_invocations: number;
    avg_latency_ms: number;
    metrics: Array<{
        timestamp: string;
        latency_p50: number;
        latency_p95: number;
        latency_p99: number;
        throughput_rps: number;
        error_rate: number;
        request_count: number;
    }>;
}

/* ── Component ─────────────────────────────────────────────────────────────── */

@customElement('view-models')
export class ViewModels extends LitElement {
    @state() models: RegisteredModel[] = [];
    @state() endpoints: ModelEndpoint[] = [];
    @state() loading = true;
    @state() error: string | null = null;

    // Detail panel
    @state() selectedModel: ModelDetail | null = null;
    @state() detailLoading = false;

    // Predict section
    @state() predictEndpoint = '';
    @state() predictInput = '{\n  "input_data": [1, 2, 3, 4]\n}';
    @state() predictResult: Record<string, unknown> | null = null;
    @state() predictLoading = false;

    // Metrics section
    @state() selectedEndpointMetrics: EndpointMetrics | null = null;
    @state() metricsLoading = false;

    // Deploy modal
    @state() showDeployModal = false;

    // CRUCIBLE evals (Phase 1.4): suites + runs + the details drawer
    @state() evalSuites: EvalSuiteRow[] = [];
    @state() evalRuns: EvalRunRow[] = [];
    @state() selectedEvalSuiteId = '';
    @state() evalRunId = '';
    @state() showEvalDrawer = false;
    @state() evalError: string | null = null;

    createRenderRoot() { return this; }

    async connectedCallback() {
        super.connectedCallback();
        await this.loadData();
        void this.loadEvals();
    }

    /* ── Data Loading ─────────────────────────────────────────────────────── */

    async loadData() {
        this.loading = true;
        this.error = null;
        try {
            const [models, endpoints] = await Promise.all([
                api.get<RegisteredModel[]>('/ml/models'),
                api.get<ModelEndpoint[]>('/ml/endpoints'),
            ]);
            this.models = models;
            this.endpoints = endpoints;
        } catch (e) {
            this.error = e instanceof Error ? e.message : vt('models.error.load');
        } finally {
            this.loading = false;
        }
    }

    async loadEvals(suiteId?: string) {
        this.evalError = null;
        try {
            this.evalSuites = await api.get<EvalSuiteRow[]>('/evals/suites');
            const chosen = suiteId || this.selectedEvalSuiteId || this.evalSuites[0]?.id || '';
            if (chosen) await this.selectEvalSuite(chosen);
            else this.evalRuns = [];
        } catch (err) {
            this.evalSuites = [];
            this.evalRuns = [];
            this.evalError = err instanceof Error ? err.message : vt('evals.error.load');
            if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /evals/suites', err);
        }
    }

    async selectEvalSuite(suiteId: string) {
        this.selectedEvalSuiteId = suiteId;
        try {
            this.evalRuns = await api.get<EvalRunRow[]>(`/evals/runs?suite_id=${encodeURIComponent(suiteId)}`);
        } catch (err) {
            this.evalRuns = [];
            this.evalError = err instanceof Error ? err.message : vt('evals.error.load');
            if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /evals/runs', err);
        }
    }

    openEvalRun(runId: string) {
        this.evalRunId = runId;
        this.showEvalDrawer = true;
    }

    async loadModelDetail(modelId: string) {
        this.detailLoading = true;
        try {
            this.selectedModel = await api.get<ModelDetail>(`/ml/models/${modelId}`);
        } catch (err) {
            // AC-13-002/005: fetch failure → `unavailable`, never a silent empty state.
            this.selectedModel = null;
            if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /ml/models/:id', err);
        } finally {
            this.detailLoading = false;
        }
    }

    async loadEndpointMetrics(endpointId: string) {
        this.metricsLoading = true;
        try {
            this.selectedEndpointMetrics = await api.get<EndpointMetrics>(`/ml/deployments/${endpointId}/metrics`);
        } catch (err) {
            // AC-13-002/005: fetch failure → `unavailable`, never a silent empty chart.
            this.selectedEndpointMetrics = null;
            if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /ml/deployments/:id/metrics', err);
        } finally {
            this.metricsLoading = false;
        }
    }

    async runPredict() {
        if (!this.predictEndpoint) return;
        this.predictLoading = true;
        this.predictResult = null;
        try {
            const body = JSON.parse(this.predictInput);
            this.predictResult = await api.post<Record<string, unknown>>(`/ml/predict/${this.predictEndpoint}`, body);
        } catch (e) {
            this.predictResult = { error: e instanceof Error ? e.message : vt('models.predict.failed') };
        } finally {
            this.predictLoading = false;
        }
    }

    async rollbackDeployment(endpointId: string) {
        try {
            await api.post(`/ml/deployments/${endpointId}/rollback`, {});
            await this.loadData();
        } catch { /* empty */ }
    }

    /* ── Helpers ──────────────────────────────────────────────────────────── */

    private stageBadge(stage: string) {
        const colors: Record<string, string> = {
            none: 'bg-surface text-ink-2 border-line',
            staging: 'bg-info-bg text-info border-info/30',
            production: 'bg-success-bg text-success border-success/30',
            archived: 'bg-warning-bg text-warning border-warning/30',
        };
        return html`<span class="px-2 py-0.5 text-xs font-medium rounded border ${colors[stage] || colors.none}">${stage}</span>`;
    }

    private statusBadge(s: string) {
        const colors: Record<string, string> = {
            active: 'bg-success-bg text-success border-success/30',
            inactive: 'bg-surface text-ink-2 border-line',
        };
        const dot: Record<string, string> = { active: 'bg-success', inactive: 'bg-ink-muted' };
        return html`<span class="inline-flex items-center gap-1.5 px-2.5 py-0.5 text-xs font-medium rounded-full border ${colors[s] || colors.inactive}">
            <span class="inline-block w-1.5 h-1.5 rounded-full ${dot[s] || dot.inactive}"></span>${s}</span>`;
    }

    /* ── Render ───────────────────────────────────────────────────────────── */

    render() {
        return html`
        <saas-sidebar currentPath="/admin/models"></saas-sidebar>
        <main class="ml-60 min-h-screen bg-surface p-8" role="main" aria-label=${vt('models.landmark')}>
            <!-- Header -->
            <div class="flex items-center justify-between mb-6">
                <div>
                    <h1 class="text-2xl font-black font-display tracking-tight">${vt('models.title')}</h1>
                    <p class="text-sm text-ink-2 mt-1">${vt('models.subtitle')}</p>
                </div>
                <div class="flex gap-2">
                    <button class="px-4 py-1.5 text-sm font-semibold border border-line rounded-lg bg-card hover:bg-card-hover transition-colors flex items-center gap-2"
                        @click=${() => this.loadData()}>
                        <svg class="w-4 h-4 ${this.loading ? 'animate-spin' : ''}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="23 4 23 10 17 10"/><polyline points="1 20 1 14 7 14"/><path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"/></svg>
                        ${vt('models.refresh')}
                    </button>
                    <button class="px-4 py-1.5 text-sm font-semibold bg-obsidiana-800 text-on-brand rounded-lg hover:bg-obsidiana-900 transition-colors"
                        @click=${() => { this.showDeployModal = true; }}>
                        ${vt('models.deploy.button')}
                    </button>
                </div>
            </div>

            ${this.error ? html`
            <div class="bg-danger-bg border border-danger/30 rounded-xl p-4 mb-6 flex items-center justify-between">
                <div class="flex items-center gap-3">
                    <svg class="w-5 h-5 text-danger" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>
                    <span class="text-sm text-danger">${this.error}</span>
                </div>
                <button class="text-sm text-danger hover:underline" @click=${() => this.loadData()}>${vt('models.retry')}</button>
            </div>` : ''}

            ${this.loading ? html`
            <div class="text-center py-16" role="status" aria-live="polite">
                <div class="inline-block w-8 h-8 border-2 border-line border-t-ink-2 rounded-full animate-spin mb-3"></div>
                <div class="text-sm text-ink-2">${vt('models.loading')}</div>
            </div>` : html`
            <!-- Predict Section -->
            ${this.renderPredictSection()}

            <!-- Models Table -->
            ${this.renderModelsTable()}

            <!-- Endpoints Table -->
            ${this.renderEndpointsTable()}

            <!-- CRUCIBLE evals (screen 08): suites, runs, details drawer -->
            ${this.renderEvalsSection()}
            `}

            <!-- Detail Panel -->
            ${this.selectedModel || this.detailLoading ? this.renderDetailPanel() : ''}
            <voyant-eval-drawer
                .open=${this.showEvalDrawer}
                .runId=${this.evalRunId}
                @close=${() => { this.showEvalDrawer = false; }}></voyant-eval-drawer>
        </main>`;
    }

    /* ── CRUCIBLE evals ──────────────────────────────────────────────────── */

    private renderEvalsSection() {
        return html`
        <div class="bg-card rounded-xl border border-line overflow-hidden mb-6" aria-live="polite">
            <div class="px-5 py-3 border-b border-line flex items-center justify-between">
                <div>
                    <h2 class="text-sm font-semibold text-ink">${vt('evals.section.title')}</h2>
                    <p class="text-xs text-ink-2 mt-0.5">${vt('evals.section.subtitle')}</p>
                </div>
            </div>
            ${this.evalError ? html`<div class="px-5 py-3 text-sm text-danger" role="alert">${this.evalError}</div>` : ''}
            <div class="px-5 py-3 flex flex-wrap gap-2 border-b border-line">
                ${this.evalSuites.map(s => html`
                <button class="px-3 py-1.5 text-xs rounded-lg border transition-colors ${this.selectedEvalSuiteId === s.id ? 'bg-brand text-on-brand border-brand' : 'bg-surface text-ink-2 border-line hover:bg-card-hover'}"
                    data-testid="eval-suite-tab" data-suite-id=${s.id}
                    @click=${() => this.selectEvalSuite(s.id)}>${s.name}</button>`)}
            </div>
            ${this.evalSuites.length === 0 ? html`
            <div class="px-5 py-8 text-center text-sm text-ink-2">${vt('evals.suites.empty')}</div>` : html`
            <table class="w-full text-sm" role="table" aria-label=${vt('evals.section.title')}>
                <thead><tr class="border-b border-line text-left text-xs text-ink-2 uppercase">
                    <th class="px-5 py-3">${vt('evals.col.target')}</th>
                    <th class="px-5 py-3">${vt('evals.col.status')}</th>
                    <th class="px-5 py-3">${vt('evals.col.started')}</th>
                    <th class="px-5 py-3">${vt('evals.col.actions')}</th>
                </tr></thead>
                <tbody>
                ${this.evalRuns.length === 0 ? html`
                <tr><td colspan="4" class="px-5 py-8 text-center text-ink-2">${vt('evals.runs.empty')}</td></tr>` : ''}
                ${this.evalRuns.map(r => html`
                <tr class="border-b border-line hover:bg-card-hover">
                    <td class="px-5 py-3 font-mono text-xs">${r.target_label}</td>
                    <td class="px-5 py-3">${this.statusBadge(r.status)}</td>
                    <td class="px-5 py-3 text-xs text-ink-2">${new Date(r.started_at).toLocaleString()}</td>
                    <td class="px-5 py-3">
                        <button class="text-xs text-info hover:underline" data-testid="eval-run-details"
                            aria-label="${vt('evals.details')}" @click=${() => this.openEvalRun(r.id)}>${vt('evals.details')}</button>
                    </td>
                </tr>`)}
                </tbody>
            </table>`}
        </div>`;
    }

    /* ── Predict Section ──────────────────────────────────────────────────── */

    private renderPredictSection() {
        return html`
        <div class="bg-card rounded-xl border border-line p-5 mb-6">
            <h2 class="text-sm font-semibold text-ink mb-3">${vt('models.predict.title')}</h2>
            <div class="flex gap-3 mb-3">
                <select class="px-3 py-2 text-sm border border-line rounded-lg focus:outline-none focus:ring-2 focus:ring-focus/10"
                    .value=${this.predictEndpoint}
                    @change=${(e: Event) => { this.predictEndpoint = (e.target as HTMLSelectElement).value; }}>
                    <option value="">${vt('models.predict.selectEndpoint')}</option>
                    ${this.endpoints.filter(e => e.status === 'active').map(e => html`
                    <option value="${e.name}">${e.name}</option>`)}
                </select>
                <button class="px-4 py-2 text-sm font-semibold bg-obsidiana-800 text-on-brand rounded-lg hover:bg-obsidiana-900 transition-colors ${this.predictLoading || !this.predictEndpoint ? 'opacity-50' : ''}"
                    ?disabled=${this.predictLoading || !this.predictEndpoint}
                    @click=${() => this.runPredict()}>
                    ${this.predictLoading ? vt('models.predict.running') : vt('models.predict.run')}
                </button>
            </div>
            <div class="grid grid-cols-2 gap-4">
                <div>
                    <label class="block text-xs text-ink-2 mb-1">${vt('models.predict.input')}</label>
                    <textarea class="w-full px-3 py-2 text-xs font-mono border border-line rounded-lg focus:outline-none focus:ring-2 focus:ring-focus/10" rows="4"
                        .value=${this.predictInput}
                        @input=${(e: Event) => { this.predictInput = (e.target as HTMLTextAreaElement).value; }}></textarea>
                </div>
                <div>
                    <label class="block text-xs text-ink-2 mb-1">${vt('models.predict.result')}</label>
                    <pre class="w-full px-3 py-2 text-xs font-mono bg-surface border border-line rounded-lg overflow-auto h-[104px]">${this.predictResult ? JSON.stringify(this.predictResult, null, 2) : vt('models.predict.empty')}</pre>
                </div>
            </div>
        </div>`;
    }

    /* ── Models Table ─────────────────────────────────────────────────────── */

    private renderModelsTable() {
        return html`
        <div class="bg-card rounded-xl border border-line overflow-hidden mb-6" aria-live="polite">
            <div class="px-5 py-3 border-b border-line flex items-center justify-between">
                <h2 class="text-sm font-semibold text-ink">${vt('models.table.title')}</h2>
                <span class="text-xs text-ink-2">${vtWith('models.table.count', { count: this.models.length })}</span>
            </div>
            <table class="w-full text-sm" role="table" aria-label=${vt('models.table.aria')}>
                <thead><tr class="border-b border-line text-left text-xs text-ink-2 uppercase">
                    <th class="px-5 py-3">${vt('models.col.name')}</th>
                    <th class="px-5 py-3">${vt('models.col.versions')}</th>
                    <th class="px-5 py-3">${vt('models.col.latestStage')}</th>
                    <th class="px-5 py-3">${vt('models.col.created')}</th>
                    <th class="px-5 py-3">${vt('models.col.actions')}</th>
                </tr></thead>
                <tbody>
                ${this.models.length === 0 ? html`
                <tr><td colspan="5" class="px-5 py-16 text-center text-ink-2">
                    <div class="inline-flex items-center justify-center w-14 h-14 rounded-full bg-surface mb-4">
                        <svg class="w-7 h-7 text-ink-2" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/></svg>
                    </div>
                    <div class="text-sm font-semibold text-ink-2">${vt('models.table.emptyTitle')}</div>
                    <div class="text-xs mt-2 text-ink-2">${vt('models.table.emptyNote')}</div>
                </td></tr>` : ''}
                ${this.models.map(m => html`
                <tr class="border-b border-line hover:bg-card-hover cursor-pointer"
                    role="button" tabindex="0"
                    @click=${() => this.loadModelDetail(m.id)}
                    @keydown=${(e: KeyboardEvent) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); this.loadModelDetail(m.id); } }}>
                    <td class="px-5 py-3">
                        <div class="font-semibold">${m.name}</div>
                        ${m.description ? html`<div class="text-xs text-ink-2 mt-0.5 truncate max-w-[300px]">${m.description}</div>` : ''}
                    </td>
                    <td class="px-5 py-3"><span class="text-sm font-semibold">${m.version_count}</span></td>
                    <td class="px-5 py-3">${this.stageBadge(m.latest_stage)}</td>
                    <td class="px-5 py-3 text-xs text-ink-2">${new Date(m.created_at).toLocaleDateString()}</td>
                    <td class="px-5 py-3" @click=${(e: Event) => e.stopPropagation()}>
                        <button class="text-xs text-info hover:underline" @click=${() => this.loadModelDetail(m.id)}>${vt('models.table.viewVersions')}</button>
                    </td>
                </tr>`)}
                </tbody>
            </table>
        </div>`;
    }

    /* ── Endpoints Table ──────────────────────────────────────────────────── */

    private renderEndpointsTable() {
        return html`
        <div class="bg-card rounded-xl border border-line overflow-hidden" aria-live="polite">
            <div class="px-5 py-3 border-b border-line flex items-center justify-between">
                <h2 class="text-sm font-semibold text-ink">${vt('models.endpoints.title')}</h2>
                <span class="text-xs text-ink-2">${vtWith('models.endpoints.count', { count: this.endpoints.length })}</span>
            </div>
            <table class="w-full text-sm" role="table" aria-label=${vt('models.endpoints.aria')}>
                <thead><tr class="border-b border-line text-left text-xs text-ink-2 uppercase">
                    <th class="px-5 py-3">${vt('models.col.endpointName')}</th>
                    <th class="px-5 py-3">${vt('models.col.status')}</th>
                    <th class="px-5 py-3">${vt('models.col.modelVersion')}</th>
                    <th class="px-5 py-3">${vt('models.col.invocations')}</th>
                    <th class="px-5 py-3">${vt('models.col.avgLatency')}</th>
                    <th class="px-5 py-3">${vt('models.col.actions')}</th>
                </tr></thead>
                <tbody>
                ${this.endpoints.length === 0 ? html`
                <tr><td colspan="6" class="px-5 py-12 text-center text-ink-2">
                    <div class="text-sm font-semibold text-ink-2">${vt('models.endpoints.emptyTitle')}</div>
                    <div class="text-xs mt-1 text-ink-2">${vt('models.endpoints.emptyNote')}</div>
                </td></tr>` : ''}
                ${this.endpoints.map(ep => html`
                <tr class="border-b border-line hover:bg-card-hover">
                    <td class="px-5 py-3">
                        <div class="font-semibold">${ep.name}</div>
                        <div class="text-xs font-mono text-ink-2 mt-0.5">${ep.endpoint_path}</div>
                    </td>
                    <td class="px-5 py-3">${this.statusBadge(ep.status)}</td>
                    <td class="px-5 py-3 text-xs font-mono">${ep.model_version ? `v${ep.model_version}` : '—'}</td>
                    <td class="px-5 py-3 text-sm">${ep.invocation_count.toLocaleString()}</td>
                    <td class="px-5 py-3 text-sm font-mono">${ep.avg_latency_ms.toFixed(1)}ms</td>
                    <td class="px-5 py-3">
                        <div class="flex gap-2">
                            <button class="text-xs text-info hover:underline"
                                @click=${() => { this.loadEndpointMetrics(ep.id); }}>${vt('models.endpoints.metrics')}</button>
                            <button class="text-xs text-warning hover:underline"
                                @click=${() => this.rollbackDeployment(ep.id)}>${vt('models.endpoints.rollback')}</button>
                        </div>
                    </td>
                </tr>`)}
                </tbody>
            </table>
        </div>

        ${this.selectedEndpointMetrics ? this.renderMetricsSection() : ''}`;
    }

    /* ── Metrics Section ──────────────────────────────────────────────────── */

    private renderMetricsSection() {
        const m = this.selectedEndpointMetrics!;
        return html`
        <div class="bg-card rounded-xl border border-line overflow-hidden mt-6">
            <div class="px-5 py-3 border-b border-line flex items-center justify-between">
                <h2 class="text-sm font-semibold text-ink">${vt('models.metrics.title')} ${m.deployment_name}</h2>
                <div class="flex gap-4 text-xs text-ink-2">
                    <span>${vt('models.metrics.invocations')} <strong>${m.total_invocations.toLocaleString()}</strong></span>
                    <span>${vt('models.metrics.avgLatency')} <strong>${m.avg_latency_ms.toFixed(1)}ms</strong></span>
                </div>
            </div>
            ${this.metricsLoading ? html`<div class="p-8 text-center text-ink-2">${vt('models.metrics.loading')}</div>` : html`
            ${m.metrics.length === 0 ? html`<div class="p-8 text-center text-ink-2">${vt('models.metrics.empty')}</div>` : html`
            <div class="p-4">
                <voyant-chart
                    type="line"
                    .data=${{
                        labels: m.metrics.map(pt => new Date(pt.timestamp).toLocaleTimeString()),
                        datasets: [
                            { name: 'p50', values: m.metrics.map(pt => pt.latency_p50) },
                            { name: 'p95', values: m.metrics.map(pt => pt.latency_p95) },
                            { name: 'p99', values: m.metrics.map(pt => pt.latency_p99) },
                        ],
                    }}
                    .options=${{ legend: { show: true }, yAxis: { type: 'value', name: 'ms' } }}
                    height="260px">
                </voyant-chart>
            </div>`}`}
        </div>`;
    }

    /* ── Detail Panel ─────────────────────────────────────────────────────── */

    private renderDetailPanel() {
        if (this.detailLoading) {
            return html`
            <div class="fixed inset-0 flex justify-end" style="z-index:var(--vy-zindex-overlay)" role="dialog" aria-modal="true">
                <div class="absolute inset-0 bg-ink-default/20" @click=${() => { this.selectedModel = null; }}></div>
                <div class="relative w-[640px] bg-card h-full flex items-center justify-center shadow-2xl border-l border-line">
                    <div class="text-ink-2" role="status">${vt('models.detail.loading')}</div>
                </div>
            </div>`;
        }

        const model = this.selectedModel!;

        return html`
        <div class="fixed inset-0 flex justify-end" style="z-index:var(--vy-zindex-overlay)" role="dialog" aria-modal="true" aria-label="${vtWith('models.detail.aria', { name: model.name })}"
            @keydown=${(e: KeyboardEvent) => { if (e.key === 'Escape') this.selectedModel = null; }}>
            <div class="absolute inset-0 bg-ink-default/20" @click=${() => { this.selectedModel = null; }}></div>
            <div class="relative w-[640px] bg-card h-full overflow-y-auto shadow-2xl border-l border-line" tabindex="-1">
                <div class="sticky top-0 bg-card border-b border-line px-6 py-4 flex items-center justify-between" style="z-index:var(--vy-zindex-sticky)">
                    <div>
                        <h2 class="font-bold text-lg">${model.name}</h2>
                        <div class="text-xs text-ink-2 mt-1">${vtWith('models.detail.versionCount', { count: model.versions.length })}</div>
                    </div>
                    <button class="text-ink-2 hover:text-ink" @click=${() => { this.selectedModel = null; }}>✕</button>
                </div>

                <div class="p-6 space-y-6">
                    ${model.description ? html`
                    <div>
                        <h3 class="text-xs font-semibold text-ink-2 uppercase mb-2">${vt('models.detail.description')}</h3>
                        <p class="text-sm text-ink-2">${model.description}</p>
                    </div>` : ''}

                    <!-- Versions Table -->
                    ${model.versions.length > 0 ? html`
                    <div>
                        <h3 class="text-xs font-semibold text-ink-2 uppercase mb-3">${vt('models.detail.versions')}</h3>
                        <div class="bg-card rounded-lg border border-line overflow-hidden">
                            <table class="w-full text-sm">
                                <thead><tr class="border-b border-line text-left text-xs text-ink-2 uppercase">
                                    <th class="px-4 py-2.5">${vt('models.col.version')}</th>
                                    <th class="px-4 py-2.5">${vt('models.col.stage')}</th>
                                    <th class="px-4 py-2.5">${vt('models.col.status')}</th>
                                    <th class="px-4 py-2.5">${vt('models.col.metrics')}</th>
                                </tr></thead>
                                <tbody>
                                ${model.versions.map(v => html`
                                <tr class="border-b border-line">
                                    <td class="px-4 py-2.5 font-mono font-semibold">v${v.version}</td>
                                    <td class="px-4 py-2.5">${this.stageBadge(v.stage)}</td>
                                    <td class="px-4 py-2.5 text-xs">${v.status}</td>
                                    <td class="px-4 py-2.5 text-xs font-mono max-w-[200px] truncate">${Object.keys(v.metrics || {}).length > 0 ? JSON.stringify(v.metrics) : '—'}</td>
                                </tr>`)}
                                </tbody>
                            </table>
                        </div>
                    </div>` : html`
                    <div class="text-sm text-ink-2 py-8 text-center">${vt('models.detail.noVersions')}</div>`}

                    <div class="flex gap-2 pt-4 border-t border-line">
                        <button class="px-4 py-2 text-sm border border-line rounded-lg bg-card hover:bg-card-hover"
                            @click=${() => { this.selectedModel = null; }}>${vt('models.detail.close')}</button>
                    </div>
                </div>
            </div>
        </div>`;
    }
}
