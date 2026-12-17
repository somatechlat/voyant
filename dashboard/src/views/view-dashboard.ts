import { LitElement, html } from 'lit';
import { customElement, state } from 'lit/decorators.js';
import { api, ApiError, reportUnavailable } from '../lib/api';
import { t as vt, tWith as vtWith } from './view-dashboard-strings';
import { eventBus, type FilterEvent } from '../lib/event-bus';
import '../components/saas-sidebar';
import '../components/voyant-metric-card';
import '../components/voyant-chart';
import '../components/voyant-pivot-table';

@customElement('view-dashboard')
export class ViewDashboard extends LitElement {
    @state() overview: Record<string, unknown> = {};
    @state() jobs: Array<Record<string, unknown>> = [];
    @state() sources: Array<Record<string, unknown>> = [];
    @state() templates: Array<Record<string, unknown>> = [];
    @state() loading = true;
    @state() activeFilter: FilterEvent | null = null;

    private _unsub: Array<() => void> = [];

    createRenderRoot() { return this; }

    async connectedCallback() {
        super.connectedCallback();

        // Subscribe to cross-filter events (FR-5.4.2.3)
        this._unsub.push(
            eventBus.on('filter:apply', (data) => {
                this.activeFilter = data;
            }),
            eventBus.on('filter:clear', () => {
                this.activeFilter = null;
            }),
        );

        try {
            // AC-13-002/005: fetch failure → `unavailable`, never silent empty lists.
            const [overview, jobs, sources, templates] = await Promise.all([
                api.get('/admin/dashboard').catch((err: unknown) => {
                    if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /admin/dashboard', err);
                    return {} as Record<string, unknown>;
                }),
                api.get('/admin/jobs').catch((err: unknown) => {
                    if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /admin/jobs', err);
                    return [] as Array<Record<string, unknown>>;
                }),
                api.get('/admin/sources').catch((err: unknown) => {
                    if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /admin/sources', err);
                    return [] as Array<Record<string, unknown>>;
                }),
                api.get('/admin/templates').catch((err: unknown) => {
                    if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /admin/templates', err);
                    return [] as Array<Record<string, unknown>>;
                }),
            ]);
            this.overview = (overview as Record<string, unknown>) || {};
            this.jobs = (jobs as Array<Record<string, unknown>>) || [];
            this.sources = (sources as Array<Record<string, unknown>>) || [];
            this.templates = (templates as Array<Record<string, unknown>>) || [];
        } catch { /* empty */ }
        finally { this.loading = false; }
    }

    disconnectedCallback() {
        this._unsub.forEach(fn => fn());
        this._unsub = [];
        super.disconnectedCallback();
    }

    /**
     * Handle chart click → emit filter:apply to the event bus.
     */
    private _onChartClick(e: CustomEvent) {
        const detail = e.detail;
        if (!detail) return;
        eventBus.emit('filter:apply', {
            field: detail.field,
            value: detail.name,
            source: `chart:${detail.chartType}`,
        });
    }

    /**
     * Return filtered jobs when a cross-filter is active.
     */
    private _filteredJobs(): Array<Record<string, unknown>> {
        if (!this.activeFilter) return this.jobs;
        const { field, value } = this.activeFilter;
        return this.jobs.filter(j => String(j[field] ?? j.job_type ?? '') === String(value));
    }

    private _serviceEntries(): Array<{ name: string; healthy: boolean; details: string }> {
        const raw = this.overview.services;
        const list = Array.isArray(raw)
            ? raw
            : (raw && typeof raw === 'object' ? Object.values(raw as Record<string, unknown>) : []);
        if (!list.length) return [];
        return list.map((s) => {
            const svc = s as Record<string, unknown>;
            return {
                name: String(svc.name || 'unknown'),
                healthy: svc.status === 'healthy',
                details: String(svc.details || svc.circuit_breaker_state || ''),
            };
        });
    }

    private _sourceTypeDistribution(): Array<{ name: string; value: number }> {
        const counts: Record<string, number> = {};
        for (const s of this.sources) {
            const t = String(s.source_type || 'unknown');
            counts[t] = (counts[t] || 0) + 1;
        }
        return Object.entries(counts).map(([name, value]) => ({ name, value }));
    }

    private _jobTypeDistribution(): { labels: string[]; datasets: Array<{ name: string; values: number[] }> } {
        const counts: Record<string, number> = {};
        for (const j of this.jobs) {
            const t = String(j.job_type || 'other');
            counts[t] = (counts[t] || 0) + 1;
        }
        const labels = Object.keys(counts);
        const values = Object.values(counts);
        return { labels, datasets: [{ name: 'Jobs', values }] };
    }

    render() {
        const services = this._serviceEntries();
        const healthyCount = services.filter(s => s.healthy).length;
        const totalServices = services.length;
        const version = this.overview.version ? String(this.overview.version) : '';
        const env = this.overview.env ? String(this.overview.env) : '';
        const filteredJobs = this._filteredJobs();
        const filterActive = this.activeFilter !== null;

        return html`
        <saas-sidebar currentPath="/admin"></saas-sidebar>
        <main class="ml-60 min-h-screen" style="background:var(--saas-bg-page)" role="main" aria-label=${vt('dashboard.landmark')}>
            <div style="padding:32px">
                <h1 style="font-size:28px;font-weight:900;font-family:Inter,system-ui,sans-serif;letter-spacing:-0.02em">${vt('dashboard.title')}</h1>
                <p style="font-size:13px;color:var(--saas-text-secondary);margin-top:4px">VOYANT${version ? ` ${version}` : ''}${env ? ` ${vtWith('dashboard.env', { env })}` : ''}</p>

                <!-- Cross-filter banner -->
                ${filterActive ? html`
                <div style="display:flex;align-items:center;gap:12px;margin-top:12px;padding:8px 16px;border-radius:8px;background:var(--vy-brand-wash);border:1px solid color-mix(in srgb, var(--vy-brand) 30%, transparent);font-size:12px;color:var(--vy-brand)">
                    <span>🔍 ${vt('dashboard.filter.by')} <strong>${this.activeFilter!.field}</strong> = <strong>${String(this.activeFilter!.value)}</strong> ${vtWith('dashboard.filter.from', { source: String(this.activeFilter!.source) })}</span>
                    <button @click=${() => eventBus.emit('filter:clear', {})}
                        style="margin-left:auto;padding:4px 12px;border-radius:6px;border:1px solid color-mix(in srgb, var(--vy-brand) 30%, transparent);background:transparent;color:var(--vy-brand);font-size:11px;cursor:pointer">
                        ✕ ${vt('dashboard.filter.clear')}
                    </button>
                </div>` : ''}

                <!-- Metric Cards — from real API data -->
                <div style="display:grid;grid-template-columns:repeat(5,1fr);gap:16px;margin-top:24px" role="group" aria-label=${vt('dashboard.metricsAria')}>
                    <voyant-metric-card label=${vt('dashboard.metric.services')} value="${totalServices > 0 ? `${healthyCount}/${totalServices}` : '—'}" icon="🟢" color="var(--vy-success)" trend="${totalServices > 0 ? (healthyCount === totalServices ? vt('dashboard.trend.allHealthy') : vt('dashboard.trend.degraded')) : ''}" trendDirection="${healthyCount === totalServices ? 'up' : 'down'}"></voyant-metric-card>
                    <voyant-metric-card label=${vt('dashboard.metric.sources')} value="${this.sources.length}" icon="🗄️" color="var(--vy-info)"></voyant-metric-card>
                    <voyant-metric-card label=${vt('dashboard.metric.jobs')} value="${filterActive ? filteredJobs.length : this.jobs.length}" icon="⚡" color="var(--vy-brand)"></voyant-metric-card>
                    <voyant-metric-card label=${vt('dashboard.metric.agents')} value="${String(this.jobs.filter(j => j.status === 'running').length)}" icon="🤖" color="var(--vy-viz-4)" trend=${vt('dashboard.trend.runningNow')} trendDirection="up"></voyant-metric-card>
                    <voyant-metric-card label=${vt('dashboard.metric.templates')} value="${String(this.templates?.length ?? 0)}" icon="📋" color="var(--vy-viz-8)"></voyant-metric-card>
                </div>

                <!-- Charts — click events wired to cross-filter bus (FR-5.4.2.3) -->
                <div style="display:grid;grid-template-columns:2fr 1fr;gap:16px;margin-top:24px">
                    <div style="background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:20px" role="figure" aria-label=${vt('dashboard.chart.jobsAria')}>
                        <h3 style="font-size:14px;font-weight:600;margin-bottom:16px">${vt('dashboard.chart.jobDistribution')} ${filterActive ? vt('dashboard.chart.filtered') : ''}</h3>
                        ${this.jobs.length > 0 ? html`
                        <voyant-chart type="bar" height="260px"
                            .data=${this._jobTypeDistribution()}
                            @chart:click=${this._onChartClick}>
                        </voyant-chart>
                        ` : html`
                        <div style="text-align:center;padding:60px;color:var(--saas-text-muted);font-size:12px">${vt('dashboard.chart.noJobs')}</div>
                        `}
                    </div>
                    <div style="background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:20px" role="figure" aria-label=${vt('dashboard.chart.sourcesAria')}>
                        <h3 style="font-size:14px;font-weight:600;margin-bottom:16px">${vt('dashboard.chart.sourceTypes')}</h3>
                        ${this.sources.length > 0 ? html`
                        <voyant-chart type="pie" height="260px"
                            .data=${{ items: this._sourceTypeDistribution() }}
                            @chart:click=${this._onChartClick}>
                        </voyant-chart>
                        ` : html`
                        <div style="text-align:center;padding:60px;color:var(--saas-text-muted);font-size:12px">${vt('dashboard.chart.noSources')}</div>
                        `}
                    </div>
                </div>

                <!-- Pivot Table (FR-5.4.1.4) — Jobs by type × status -->
                <div style="margin-top:24px;background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:20px">
                    <h3 style="font-size:14px;font-weight:600;margin-bottom:16px">${vt('dashboard.pivot.title')}</h3>
                    ${filteredJobs.length > 0 ? html`
                    <voyant-pivot-table
                        .data=${filteredJobs}
                        .rowFields=${['job_type']}
                        .columnFields=${['status']}
                        .valueFields=${[{ field: 'job_id', agg: 'count' }]}>
                    </voyant-pivot-table>
                    ` : html`
                    <div style="text-align:center;padding:40px;color:var(--saas-text-muted);font-size:12px">${vt('dashboard.pivot.empty')}</div>
                    `}
                </div>

                <!-- Service Health + Recent Jobs — real data, with cross-filter -->
                <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:24px">
                    <div style="background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:20px" role="region" aria-label=${vt('dashboard.svc.regionAria')} aria-live="polite">
                        <h3 style="font-size:14px;font-weight:600;margin-bottom:16px">${vt('dashboard.svc.title')}</h3>
                        <div style="display:flex;flex-direction:column;gap:6px;max-height:320px;overflow-y:auto" role="list" aria-label=${vt('dashboard.svc.listAria')}>
                            ${services.length > 0 ? services.map(s => html`
                            <div style="display:flex;align-items:center;gap:8px;padding:6px 0;font-size:12px" role="listitem" aria-label="${vtWith('dashboard.svc.rowAria', { name: s.name, health: s.healthy ? vt('dashboard.svc.healthy') : vt('dashboard.svc.unhealthy') })}">
                                <span class="voyant-status-dot ${s.healthy ? 'success' : 'danger'}"></span>
                                <span style="font-weight:500;flex:1">${s.name}</span>
                                <span style="color:var(--saas-text-muted);font-size:11px">${s.details}</span>
                            </div>`) : html`
                            <div style="text-align:center;padding:20px;color:var(--saas-text-muted);font-size:12px">${vt('dashboard.svc.loading')}</div>
                            `}
                        </div>
                    </div>
                    <div style="background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:20px" role="region" aria-label=${vt('dashboard.jobs.regionAria')} aria-live="polite">
                        <h3 style="font-size:14px;font-weight:600;margin-bottom:16px">${vt('dashboard.jobs.title')} ${filterActive ? vt('dashboard.chart.filtered') : ''}</h3>
                        ${filteredJobs.length > 0 ? html`
                        <div style="display:flex;flex-direction:column;gap:6px;max-height:320px;overflow-y:auto" role="list" aria-label=${vt('dashboard.jobs.listAria')}>
                            ${filteredJobs.slice(0, 10).map((j: Record<string, unknown>) => html`
                            <div style="display:flex;align-items:center;gap:8px;padding:8px;border-radius:8px;border:1px solid var(--saas-border)" role="listitem" aria-label="${vtWith('dashboard.jobs.rowAria', { type: String(j.job_type || 'Job'), status: String(j.status || 'unknown') })}">
                                <span class="voyant-status-dot ${j.status === 'succeeded' ? 'success' : j.status === 'running' ? 'warning' : 'danger'}"></span>
                                <div style="flex:1">
                                    <div style="font-size:12px;font-weight:500">${j.job_type || 'Job'}</div>
                                    <div style="font-size:11px;color:var(--saas-text-muted)">${String(j.job_id || '').slice(0, 8)}</div>
                                </div>
                                <span class="voyant-badge ${j.status === 'succeeded' ? 'voyant-badge-success' : j.status === 'running' ? 'voyant-badge-info' : 'voyant-badge-danger'}">${String(j.status || 'unknown')}</span>
                            </div>`)}
                        </div>` : html`
                        <div style="text-align:center;padding:40px;color:var(--saas-text-muted);font-size:12px">${vt('dashboard.jobs.empty')}</div>
                        `}
                    </div>
                </div>
            </div>
        </main>`;
    }
}
