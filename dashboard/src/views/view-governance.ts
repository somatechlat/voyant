import { LitElement, html, nothing } from 'lit';
import { customElement, state } from 'lit/decorators.js';
import { api, ApiError, reportUnavailable } from '../lib/api';
import { t as vt, tWith as vtWith } from './view-governance-strings';
import '../components/saas-sidebar';
import '../components/voyant-graph-view';

/* ──────────────────────────────────────────────────────────────────────
   Interfaces
   ────────────────────────────────────────────────────────────────────── */

interface CatalogColumn {
    name: string;
    type: string;
}

interface CatalogTable {
    name: string;
    columns?: CatalogColumn[];
    loadingColumns?: boolean;
}

type GovernanceTab = 'policies' | 'contracts' | 'quotas' | 'catalog' | 'lineage';

// `label` holds an i18n key (string table: `view-governance-strings.ts`).
const TABS: Array<{ key: GovernanceTab; label: string }> = [
    { key: 'policies', label: 'governance.tab.policies' },
    { key: 'contracts', label: 'governance.tab.contracts' },
    { key: 'quotas', label: 'governance.tab.quotas' },
    { key: 'catalog', label: 'governance.tab.catalog' },
    { key: 'lineage', label: 'governance.tab.lineage' },
];

@customElement('view-governance')
export class ViewGovernance extends LitElement {
    /* ── state ──────────────────────────────────────────────────────── */

    @state() tab: GovernanceTab = 'policies';
    @state() data: Record<string, unknown[]> = { policies: [], contracts: [], quotas: [] };
    @state() loading = true;

    // Catalog state
    @state() catalogSchema = '';
    @state() catalogTables: CatalogTable[] = [];
    @state() catalogLoading = false;
    @state() expandedTable: string | null = null;

    // Lineage state
    @state() lineageUrn = '';
    @state() lineageDepth = 3;
    @state() lineageLoading = false;
    @state() lineageNodes: Array<{ id: string; label: string; type: string; size?: number; color?: string }> = [];
    @state() lineageEdges: Array<{ id: string; source: string; target: string; label?: string }> = [];
    @state() lineageError = '';

    createRenderRoot() { return this; }

    /* ── lifecycle ──────────────────────────────────────────────────── */

    async connectedCallback() {
        super.connectedCallback();
        try {
            const [policies, contracts, quotas] = await Promise.all([
                api.get<unknown[]>('/admin/governance/policies'),
                api.get<unknown[]>('/admin/governance/contracts'),
                api.get<unknown[]>('/admin/governance/quotas'),
            ]);
            this.data = { policies, contracts, quotas };
        } catch (err) {
            // AC-13-002/005: fetch failure → `unavailable`, never a silent empty
            // list (the tabs would otherwise render "No policies found.").
            if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /admin/governance/{policies,contracts,quotas}', err);
        }
        finally { this.loading = false; }
    }

    /* ── catalog helpers ────────────────────────────────────────────── */

    private async loadCatalog() {
        this.catalogLoading = true;
        try {
            const schema = this.catalogSchema || undefined;
            const qs = schema ? `?schema=${encodeURIComponent(schema)}` : '';
            const resp = await api.get<{ tables: string[]; schema: string }>(`/sql/tables${qs}`);
            this.catalogTables = (resp.tables || []).map(t => ({ name: t }));
            // The rendered schema label is the WIRE value (`resp.schema`) or
            // the user's typed input — never an invented `default`
            // (VOY-ARCH-LAW-00): an unset wire value renders `—`.
            if (resp.schema && !this.catalogSchema) {
                this.catalogSchema = resp.schema;
            }
        } catch (err) { this.catalogTables = []; if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /sql/tables', err); }
        finally { this.catalogLoading = false; }
    }

    private async toggleTableColumns(tableName: string) {
        if (this.expandedTable === tableName) {
            this.expandedTable = null;
            return;
        }
        this.expandedTable = tableName;
        const table = this.catalogTables.find(t => t.name === tableName);
        if (!table || table.columns) return;

        table.loadingColumns = true;
        this.requestUpdate();
        try {
            const schema = this.catalogSchema || undefined;
            const qs = schema ? `?schema=${encodeURIComponent(schema)}` : '';
            const resp = await api.get<{ columns: CatalogColumn[] }>(
                `/sql/tables/${encodeURIComponent(tableName)}/columns${qs}`,
            );
            table.columns = resp.columns || [];
        } catch (err) {
            table.columns = [];
            if (!(err instanceof ApiError && err.status === 403)) reportUnavailable(`GET /sql/tables/${encodeURIComponent(tableName)}/columns`, err);
        }
        finally {
            table.loadingColumns = false;
            this.requestUpdate();
        }
    }

    private onTabChange(t: GovernanceTab) {
        this.tab = t;
        if (t === 'catalog' && this.catalogTables.length === 0) {
            this.loadCatalog();
        }
    }

    /* ── render ─────────────────────────────────────────────────────── */

    render() {
        return html`
        <saas-sidebar currentPath="/admin/governance"></saas-sidebar>
        <main class="ml-60 min-h-screen bg-surface p-8" role="main" aria-label=${vt('governance.landmark')}>
            <h1 class="text-2xl font-black font-display tracking-tight mb-6">${vt('governance.title')}</h1>
            <div class="flex gap-1 mb-6 bg-card rounded-lg p-1 border border-line w-fit" role="tablist" aria-label=${vt('governance.sectionsAria')}>
                ${TABS.map(t => html`
                <button
                    class="px-4 py-2 text-sm font-semibold rounded-md transition-colors ${this.tab === t.key ? 'bg-brand text-on-brand' : 'text-ink-2 hover:text-ink'}"
                    role="tab" aria-selected=${this.tab === t.key}
                    @click=${() => this.onTabChange(t.key)}
                >${vt(t.label)}</button>`)}
            </div>
            ${this.loading
                ? html`<div class="text-center text-ink-2 py-16" role="status" aria-live="polite">${vt('governance.loading')}</div>`
                : html`
                <div class="bg-card rounded-xl border border-line overflow-hidden" aria-live="polite">
                    ${this.tab === 'policies' ? this.renderPoliciesTab() : nothing}
                    ${this.tab === 'contracts' ? this.renderContractsTab() : nothing}
                    ${this.tab === 'quotas' ? this.renderQuotasTab() : nothing}
                    ${this.tab === 'catalog' ? this.renderCatalogTab() : nothing}
                    ${this.tab === 'lineage' ? this.renderLineageTab() : nothing}
                </div>`}
        </main>`;
    }

    /* ══════════════════════════════════════════════════════════════════
       Policies Tab
       ══════════════════════════════════════════════════════════════════ */

    private renderPoliciesTab() {
        const rows = this.data.policies as Array<Record<string, string>>;
        return html`
        <table class="w-full text-sm" role="table" aria-label=${vt('governance.policies.aria')}>
            <thead><tr class="border-b border-line text-left text-xs text-ink-2 uppercase tracking-wider">
                <th class="px-5 py-3">${vt('governance.col.name')}</th>
                <th class="px-5 py-3">${vt('governance.col.type')}</th>
                <th class="px-5 py-3">${vt('governance.col.status')}</th>
                <th class="px-5 py-3">${vt('governance.policies.level')}</th>
                <th class="px-5 py-3">${vt('governance.col.tenant')}</th>
            </tr></thead>
            <tbody>
            ${rows.length === 0
                ? html`<tr><td colspan="5" class="px-5 py-8 text-center text-ink-2">${vt('governance.policies.empty')}</td></tr>`
                : rows.map(p => html`
                <tr class="border-b border-line hover:bg-card-hover">
                    <td class="px-5 py-3 font-semibold">${p.name}</td>
                    <td class="px-5 py-3 text-xs font-mono">${p.policy_type}</td>
                    <td class="px-5 py-3">
                        <span class="inline-block px-2 py-0.5 text-xs font-semibold rounded-full ${p.status === 'active' ? 'bg-success-bg text-success' : 'bg-surface text-ink-2'}">${p.status}</span>
                    </td>
                    <td class="px-5 py-3">${p.enforcement_level}</td>
                    <td class="px-5 py-3 text-ink-2 text-xs">${p.tenant_id}</td>
                </tr>`)}
            </tbody>
        </table>`;
    }

    /* ══════════════════════════════════════════════════════════════════
       Contracts Tab
       ══════════════════════════════════════════════════════════════════ */

    private renderContractsTab() {
        const rows = this.data.contracts as Array<Record<string, unknown>>;
        return html`
        <table class="w-full text-sm" role="table" aria-label=${vt('governance.contracts.aria')}>
            <thead><tr class="border-b border-line text-left text-xs text-ink-2 uppercase tracking-wider">
                <th class="px-5 py-3">${vt('governance.col.name')}</th>
                <th class="px-5 py-3">${vt('governance.contracts.urn')}</th>
                <th class="px-5 py-3">${vt('governance.col.status')}</th>
                <th class="px-5 py-3">${vt('governance.contracts.version')}</th>
            </tr></thead>
            <tbody>
            ${rows.length === 0
                ? html`<tr><td colspan="4" class="px-5 py-8 text-center text-ink-2">${vt('governance.contracts.empty')}</td></tr>`
                : rows.map(c => html`
                <tr class="border-b border-line hover:bg-card-hover">
                    <td class="px-5 py-3 font-semibold">${c.name}</td>
                    <td class="px-5 py-3 text-xs font-mono">${c.dataset_urn}</td>
                    <td class="px-5 py-3">
                        <span class="inline-block px-2 py-0.5 text-xs font-semibold rounded-full ${c.status === 'active' ? 'bg-success-bg text-success' : c.status === 'draft' ? 'bg-warning-bg text-warning' : 'bg-surface text-ink-2'}">${c.status}</span>
                    </td>
                    <td class="px-5 py-3 text-xs font-mono">v${c.version}</td>
                </tr>`)}
            </tbody>
        </table>`;
    }

    /* ══════════════════════════════════════════════════════════════════
       Quotas Tab
       ══════════════════════════════════════════════════════════════════ */

    private renderQuotasTab() {
        const rows = this.data.quotas as Array<Record<string, unknown>>;
        return html`
        <table class="w-full text-sm" role="table" aria-label=${vt('governance.quotas.aria')}>
            <thead><tr class="border-b border-line text-left text-xs text-ink-2 uppercase tracking-wider">
                <th class="px-5 py-3">${vt('governance.col.tenant')}</th>
                <th class="px-5 py-3">${vt('governance.quotas.tier')}</th>
                <th class="px-5 py-3">${vt('governance.quotas.jobs')}</th>
                <th class="px-5 py-3">${vt('governance.quotas.artifacts')}</th>
                <th class="px-5 py-3">${vt('governance.quotas.sources')}</th>
            </tr></thead>
            <tbody>
            ${rows.length === 0
                ? html`<tr><td colspan="5" class="px-5 py-8 text-center text-ink-2">${vt('governance.quotas.empty')}</td></tr>`
                : rows.map(q => html`
                <tr class="border-b border-line hover:bg-card-hover">
                    <td class="px-5 py-3 font-semibold">${q.tenant_id}</td>
                    <td class="px-5 py-3">
                        <span class="inline-block px-2 py-0.5 text-xs font-semibold rounded-full bg-info-bg text-info">${q.tier}</span>
                    </td>
                    <td class="px-5 py-3 text-xs">${q.jobs_today}/${q.jobs_limit}</td>
                    <td class="px-5 py-3 text-xs">${q.artifacts_gb}GB/${q.artifacts_limit_gb}GB</td>
                    <td class="px-5 py-3 text-xs">${q.sources_count}/${q.sources_limit}</td>
                </tr>`)}
            </tbody>
        </table>`;
    }

    /* ══════════════════════════════════════════════════════════════════
       Catalog Tab
       ══════════════════════════════════════════════════════════════════ */

    private renderCatalogTab() {
        return html`
        <div class="p-5">
            <div class="flex items-center gap-3 mb-4" role="search" aria-label=${vt('governance.catalog.searchAria')}>
                <label class="text-sm font-semibold text-ink-2" for="catalog-schema-input">${vt('governance.catalog.schema')}</label>
                <input
                    type="text"
                    id="catalog-schema-input"
                    class="border border-line rounded-md px-3 py-1.5 text-sm w-48 focus:outline-none focus:ring-2 focus:ring-brand/40"
                    placeholder="default"
                    aria-label=${vt('governance.catalog.schemaAria')}
                    .value=${this.catalogSchema}
                    @change=${(e: Event) => { this.catalogSchema = (e.target as HTMLInputElement).value; }}
                    @keydown=${(e: KeyboardEvent) => { if (e.key === 'Enter') this.loadCatalog(); }}
                />
                <button
                    class="px-3 py-1.5 text-sm font-semibold bg-brand text-on-brand rounded-md hover:bg-brand/90 transition-colors"
                    aria-label=${vt('governance.catalog.browseAria')}
                    @click=${() => this.loadCatalog()}
                >${vt('governance.catalog.browse')}</button>
            </div>
            ${this.catalogLoading
                ? html`<div class="text-center text-ink-2 py-12">${vt('governance.catalog.loading')}</div>`
                : this.catalogTables.length === 0
                    ? html`<div class="text-center text-ink-2 py-12">${vt('governance.catalog.empty')}</div>`
                    : html`
                    <div class="text-xs text-ink-2 uppercase tracking-wider mb-3">
                        ${vtWith('governance.catalog.tableCount', { count: this.catalogTables.length })}
                        ${vt('governance.catalog.in')} <span class="font-mono text-ink-2">${this.catalogSchema || '—'}</span>
                    </div>
                    <div class="border border-line rounded-lg overflow-hidden divide-y divide-line">
                        ${this.catalogTables.map(t => html`
                        <div>
                            <button
                                class="w-full flex items-center justify-between px-4 py-3 text-left hover:bg-card-hover transition-colors"
                                aria-expanded=${this.expandedTable === t.name}
                                aria-label="${vtWith('governance.catalog.rowAria', { name: t.name, action: this.expandedTable === t.name ? vt('governance.catalog.collapse') : vt('governance.catalog.expand') })}"
                                @click=${() => this.toggleTableColumns(t.name)}
                            >
                                <span class="flex items-center gap-2">
                                    <span class="text-ink-2 text-xs">
                                        ${this.expandedTable === t.name ? '\u25BC' : '\u25B6'}
                                    </span>
                                    <span class="font-semibold text-sm">${t.name}</span>
                                </span>
                                <span class="text-xs text-ink-2 font-mono">
                                    ${t.columns ? vtWith('governance.catalog.columns', { count: t.columns.length }) : ''}
                                </span>
                            </button>
                            ${this.expandedTable === t.name ? html`
                            <div class="bg-surface border-t border-line">
                                ${t.loadingColumns
                                    ? html`<div class="px-6 py-3 text-xs text-ink-2">${vt('governance.catalog.columnsLoading')}</div>`
                                    : t.columns && t.columns.length > 0
                                        ? html`
                                        <table class="w-full text-xs">
                                            <thead><tr class="text-left text-ink-2 uppercase tracking-wider border-b border-line">
                                                <th class="px-6 py-2">${vt('governance.catalog.column')}</th>
                                                <th class="px-6 py-2">${vt('governance.col.type')}</th>
                                            </tr></thead>
                                            <tbody>
                                            ${t.columns.map(col => html`
                                                <tr class="border-b border-line last:border-0 hover:bg-card transition-colors">
                                                    <td class="px-6 py-1.5 font-mono text-ink">${col.name}</td>
                                                    <td class="px-6 py-1.5 text-ink-2 font-mono">${col.type}</td>
                                                </tr>`)}
                                            </tbody>
                                        </table>`
                                        : html`<div class="px-6 py-3 text-xs text-ink-2">${vt('governance.catalog.columnsEmpty')}</div>`}
                            </div>` : nothing}
                        </div>`)}
                    </div>`}
        </div>`;
    }

    /* ══════════════════════════════════════════════════════════════════
       Lineage Tab
       ══════════════════════════════════════════════════════════════════ */

    private async loadLineage() {
        if (!this.lineageUrn.trim()) return;
        this.lineageLoading = true;
        this.lineageError = '';
        try {
            const result = await api.get<{
                nodes: Array<{ urn: string; name: string; node_type: string; platform?: string }>;
                edges: Array<{ source_urn: string; target_urn: string; relationship?: string }>;
            }>(`/governance/lineage/${encodeURIComponent(this.lineageUrn)}?depth=${this.lineageDepth}`);

            this.lineageNodes = (result.nodes || []).map(n => ({
                id: n.urn,
                label: n.name || n.urn.split('::').pop() || n.urn,
                type: n.node_type || n.platform || 'entity',
                size: 10,
                color: n.node_type === 'dataset' ? 'var(--vy-viz-1)' : n.node_type === 'transformation' ? 'var(--vy-viz-2)' : 'var(--vy-viz-3)',
            }));

            this.lineageEdges = (result.edges || []).map((e, i) => ({
                id: `le-${i}`,
                source: e.source_urn,
                target: e.target_urn,
                label: e.relationship || '',
            }));
        } catch (err) {
            this.lineageError = vt('governance.lineage.error');
            this.lineageNodes = [];
            this.lineageEdges = [];
        } finally {
            this.lineageLoading = false;
        }
    }

    private renderLineageTab() {
        return html`
        <div class="p-5">
            <!-- Search bar -->
            <div class="flex items-center gap-3 mb-4">
                <input
                    type="text"
                    placeholder=${vt('governance.lineage.urnPlaceholder')}
                    .value=${this.lineageUrn}
                    @input=${(e: Event) => { this.lineageUrn = (e.target as HTMLInputElement).value; }}
                    @keydown=${(e: KeyboardEvent) => { if (e.key === 'Enter') this.loadLineage(); }}
                    class="flex-1 px-4 py-2 border border-line rounded-lg text-sm focus:outline-none focus:border-brand"
                    aria-label=${vt('governance.lineage.urnAria')}
                />
                <select .value=${String(this.lineageDepth)}
                    @change=${(e: Event) => { this.lineageDepth = Number((e.target as HTMLSelectElement).value); }}
                    class="px-3 py-2 border border-line rounded-lg text-sm" aria-label=${vt('governance.lineage.depthAria')}>
                    <option value="1">${vtWith('governance.lineage.depthOption', { n: 1 })}</option>
                    <option value="2">${vtWith('governance.lineage.depthOption', { n: 2 })}</option>
                    <option value="3" selected>${vtWith('governance.lineage.depthOption', { n: 3 })}</option>
                    <option value="5">${vtWith('governance.lineage.depthOption', { n: 5 })}</option>
                </select>
                <button
                    class="px-4 py-2 text-sm font-semibold bg-brand text-on-brand rounded-lg hover:bg-brand-hover transition-colors"
                    @click=${() => this.loadLineage()}
                    ?disabled=${this.lineageLoading || !this.lineageUrn.trim()}
                    aria-label=${vt('governance.lineage.loadAria')}
                >${this.lineageLoading ? vt('governance.lineage.loading') : vt('governance.lineage.load')}</button>
            </div>

            ${this.lineageError ? html`<div class="text-danger text-sm mb-4" role="alert">${this.lineageError}</div>` : ''}

            ${this.lineageNodes.length > 0 ? html`
            <div class="mb-3 text-xs text-ink-2">
                ${vtWith('governance.lineage.counts', { nodes: this.lineageNodes.length, edges: this.lineageEdges.length })}
            </div>
            <voyant-graph-view
                .nodes=${this.lineageNodes}
                .edges=${this.lineageEdges}
                apiUrl="/v1"
            ></voyant-graph-view>
            ` : !this.lineageLoading && !this.lineageError ? html`
            <div class="text-center py-16">
                <div class="text-4xl opacity-20 mb-3">🔗</div>
                <div class="text-ink-2 text-sm">${vt('governance.lineage.emptyPrompt')}</div>
                <div class="text-ink-2 text-xs mt-2">${vt('governance.lineage.example')} urn:li:dataset:(urn:li:dataPlatform:postgres,my_table,PROD)</div>
            </div>` : ''}
        </div>`;
    }
}
