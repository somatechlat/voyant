import { LitElement, html } from 'lit';
import { customElement, state } from 'lit/decorators.js';
import { api, ApiError, reportUnavailable } from '../lib/api';
import '../components/saas-sidebar';

/* ── Types ─────────────────────────────────────────────────────────────────── */

interface FeatureGroup {
    id: string;
    name: string;
    description: string;
    entity_key: string;
    online_enabled: boolean;
    batch_enabled: boolean;
    schedule: string;
    tags: Record<string, unknown>;
    feature_count: number;
    created_by: string;
    created_at: string;
    updated_at: string;
}

interface Feature {
    id: string;
    name: string;
    data_type: string;
    description: string;
    source_expression: string;
    statistics: Record<string, number>;
    ordinal_position: number;
}

interface FeatureGroupDetail extends FeatureGroup {
    features: Feature[];
}

interface FeatureValue {
    id: string;
    feature_name: string;
    feature_group: string;
    entity_key_value: string;
    value: unknown;
    computed_at: string;
}

interface GroupStatistics {
    group_id: string;
    group_name: string;
    features: Array<{
        name: string;
        data_type: string;
        statistics: Record<string, number>;
    }>;
}

/* ── Component ─────────────────────────────────────────────────────────────── */

@customElement('view-features')
export class ViewFeatures extends LitElement {
    @state() groups: FeatureGroup[] = [];
    @state() loading = true;
    @state() error: string | null = null;

    // Detail panel
    @state() selectedGroup: FeatureGroupDetail | null = null;
    @state() detailLoading = false;

    // Statistics
    @state() groupStats: GroupStatistics | null = null;
    @state() statsLoading = false;

    // Query panel
    @state() queryEntityKeyValue = '';
    @state() queryResults: FeatureValue[] = [];
    @state() queryLoading = false;

    // Create modal
    @state() showCreateModal = false;
    @state() createForm = { name: '', description: '', entity_key: 'entity_id', online_enabled: false, batch_enabled: true, schedule: '' };
    @state() creating = false;

    createRenderRoot() { return this; }

    async connectedCallback() {
        super.connectedCallback();
        await this.loadGroups();
    }

    /* ── Data Loading ─────────────────────────────────────────────────────── */

    async loadGroups() {
        this.loading = true;
        this.error = null;
        try {
            this.groups = await api.get<FeatureGroup[]>('/features/groups');
        } catch (e) {
            this.error = e instanceof Error ? e.message : 'Failed to load feature groups';
            this.groups = [];
        } finally {
            this.loading = false;
        }
    }

    async loadGroupDetail(groupId: string) {
        this.detailLoading = true;
        this.groupStats = null;
        try {
            const detail = await api.get<FeatureGroupDetail>(`/features/groups/${groupId}`);
            this.selectedGroup = detail;
        } catch (err) {
            // AC-13-002/005: fetch failure → `unavailable`, never a silent empty state.
            this.selectedGroup = null;
            if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /features/groups/:id', err);
        } finally {
            this.detailLoading = false;
        }
    }

    async loadGroupStatistics(groupId: string) {
        this.statsLoading = true;
        try {
            this.groupStats = await api.get<GroupStatistics>(`/features/groups/${groupId}/statistics`);
        } catch (err) {
            // AC-13-002/005: fetch failure → `unavailable`, never a silent empty state.
            this.groupStats = null;
            if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /features/groups/:id/statistics', err);
        } finally {
            this.statsLoading = false;
        }
    }

    async queryFeatures() {
        if (!this.queryEntityKeyValue.trim()) return;
        this.queryLoading = true;
        try {
            this.queryResults = await api.get<FeatureValue[]>(`/features/query?entity_key_value=${encodeURIComponent(this.queryEntityKeyValue.trim())}`);
        } catch (err) {
            this.queryResults = [];
            if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /features/query', err);
        } finally {
            this.queryLoading = false;
        }
    }

    async createGroup() {
        this.creating = true;
        try {
            await api.post('/features/groups', this.createForm);
            this.showCreateModal = false;
            this.createForm = { name: '', description: '', entity_key: 'entity_id', online_enabled: false, batch_enabled: true, schedule: '' };
            await this.loadGroups();
        } catch { /* empty */ } finally {
            this.creating = false;
        }
    }

    async computeFeatures(groupId: string) {
        try {
            await api.post('/features/compute', { feature_group_id: groupId });
            if (this.selectedGroup?.id === groupId) {
                await this.loadGroupDetail(groupId);
                await this.loadGroupStatistics(groupId);
            }
        } catch { /* empty */ }
    }

    /* ── Helpers ──────────────────────────────────────────────────────────── */

    private dataTypeBadge(dt: string) {
        const colors: Record<string, string> = {
            string: 'bg-viz-7/10 text-viz-7 border-viz-7/30',
            integer: 'bg-viz-8/10 text-viz-8 border-viz-8/30',
            float: 'bg-viz-2/10 text-viz-2 border-viz-2/30',
            boolean: 'bg-viz-3/10 text-viz-3 border-viz-3/30',
            timestamp: 'bg-viz-11/10 text-viz-11 border-viz-11/30',
        };
        return html`<span class="px-2 py-0.5 text-xs font-medium rounded border ${colors[dt] || 'bg-surface text-ink border-line'}">${dt}</span>`;
    }

    private servingBadge(enabled: boolean, label: string) {
        return enabled
            ? html`<span class="px-2 py-0.5 text-xs font-medium rounded bg-success-bg text-success border border-success/30">${label}</span>`
            : html`<span class="px-2 py-0.5 text-xs font-medium rounded bg-surface text-ink-2 border border-line">${label}</span>`;
    }

    /* ── Render ───────────────────────────────────────────────────────────── */

    render() {
        return html`
        <saas-sidebar currentPath="/admin/features"></saas-sidebar>
        <main class="ml-60 min-h-screen bg-surface p-8" role="main" aria-label="Feature Store">
            <!-- Header -->
            <div class="flex items-center justify-between mb-6">
                <div>
                    <h1 class="text-2xl font-black font-display tracking-tight">Feature Store</h1>
                    <p class="text-sm text-ink-2 mt-1">Manage feature groups, compute statistics, and serve features online</p>
                </div>
                <div class="flex gap-2">
                    <button class="px-4 py-1.5 text-sm font-semibold border border-line rounded-lg bg-card hover:bg-card-hover transition-colors flex items-center gap-2"
                        @click=${() => this.loadGroups()}>
                        <svg class="w-4 h-4 ${this.loading ? 'animate-spin' : ''}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="23 4 23 10 17 10"/><polyline points="1 20 1 14 7 14"/><path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"/></svg>
                        Refresh
                    </button>
                    <button class="px-4 py-1.5 text-sm font-semibold bg-obsidiana-800 text-on-brand rounded-lg hover:bg-obsidiana-900 transition-colors"
                        @click=${() => { this.showCreateModal = true; }}>
                        + Create Feature Group
                    </button>
                </div>
            </div>

            ${this.error ? html`
            <div class="bg-danger-bg border border-danger/30 rounded-xl p-4 mb-6 flex items-center justify-between">
                <div class="flex items-center gap-3">
                    <svg class="w-5 h-5 text-danger" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>
                    <span class="text-sm text-danger">${this.error}</span>
                </div>
                <button class="text-sm text-danger hover:underline" @click=${() => this.loadGroups()}>Retry</button>
            </div>` : ''}

            ${this.loading ? html`
            <div class="text-center py-16" role="status" aria-live="polite">
                <div class="inline-block w-8 h-8 border-2 border-line border-t-ink-2 rounded-full animate-spin mb-3"></div>
                <div class="text-sm text-ink-2">Loading feature groups...</div>
            </div>` : html`
            <!-- Query Panel -->
            ${this.renderQueryPanel()}

            <!-- Feature Groups Table -->
            ${this.renderGroupsTable()}
            `}

            <!-- Detail Panel -->
            ${this.selectedGroup || this.detailLoading ? this.renderDetailPanel() : ''}

            <!-- Create Modal -->
            ${this.showCreateModal ? this.renderCreateModal() : ''}
        </main>`;
    }

    /* ── Query Panel ──────────────────────────────────────────────────────── */

    private renderQueryPanel() {
        return html`
        <div class="bg-card rounded-xl border border-line p-5 mb-6">
            <h2 class="text-sm font-semibold text-ink mb-3">Query Features by Entity</h2>
            <div class="flex gap-3">
                <input type="text" class="flex-1 px-3 py-2 text-sm border border-line rounded-lg focus:outline-none focus:ring-2 focus:ring-focus/10"
                    placeholder="Enter entity_key_value (e.g. cust_12345)"
                    .value=${this.queryEntityKeyValue}
                    @input=${(e: Event) => { this.queryEntityKeyValue = (e.target as HTMLInputElement).value; }}
                    @keydown=${(e: KeyboardEvent) => { if (e.key === 'Enter') this.queryFeatures(); }}>
                <button class="px-4 py-2 text-sm font-semibold bg-obsidiana-800 text-on-brand rounded-lg hover:bg-obsidiana-900 transition-colors ${this.queryLoading ? 'opacity-50' : ''}"
                    ?disabled=${this.queryLoading}
                    @click=${() => this.queryFeatures()}>
                    ${this.queryLoading ? 'Querying...' : 'Query'}
                </button>
            </div>
            ${this.queryResults.length > 0 ? html`
            <div class="mt-4 overflow-x-auto">
                <table class="w-full text-sm" role="table" aria-label="Query results">
                    <thead><tr class="border-b border-line text-left text-xs text-ink-2 uppercase">
                        <th class="px-3 py-2">Feature</th>
                        <th class="px-3 py-2">Group</th>
                        <th class="px-3 py-2">Value</th>
                        <th class="px-3 py-2">Computed At</th>
                    </tr></thead>
                    <tbody>
                    ${this.queryResults.map(v => html`
                    <tr class="border-b border-line">
                        <td class="px-3 py-2 font-medium">${v.feature_name}</td>
                        <td class="px-3 py-2 text-ink-2">${v.feature_group}</td>
                        <td class="px-3 py-2 font-mono text-xs">${JSON.stringify(v.value)}</td>
                        <td class="px-3 py-2 text-xs text-ink-2">${new Date(v.computed_at).toLocaleString()}</td>
                    </tr>`)}
                    </tbody>
                </table>
            </div>` : this.queryEntityKeyValue && !this.queryLoading ? html`
            <div class="mt-3 text-sm text-ink-2 text-center py-4">No features found for this entity.</div>` : ''}
        </div>`;
    }

    /* ── Groups Table ─────────────────────────────────────────────────────── */

    private renderGroupsTable() {
        return html`
        <div class="bg-card rounded-xl border border-line overflow-hidden" aria-live="polite">
            <div class="px-5 py-3 border-b border-line flex items-center justify-between">
                <h2 class="text-sm font-semibold text-ink">Feature Groups</h2>
                <span class="text-xs text-ink-2">${this.groups.length} groups</span>
            </div>
            <table class="w-full text-sm" role="table" aria-label="Feature groups">
                <thead><tr class="border-b border-line text-left text-xs text-ink-2 uppercase">
                    <th class="px-5 py-3">Name</th>
                    <th class="px-5 py-3">Entity Key</th>
                    <th class="px-5 py-3">Features</th>
                    <th class="px-5 py-3">Serving</th>
                    <th class="px-5 py-3">Schedule</th>
                    <th class="px-5 py-3">Actions</th>
                </tr></thead>
                <tbody>
                ${this.groups.length === 0 ? html`
                <tr><td colspan="6" class="px-5 py-16 text-center text-ink-2">
                    <div class="inline-flex items-center justify-center w-14 h-14 rounded-full bg-surface mb-4">
                        <svg class="w-7 h-7 text-ink-2" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/></svg>
                    </div>
                    <div class="text-sm font-semibold text-ink-2">No feature groups yet</div>
                    <div class="text-xs mt-2 text-ink-2">Create a feature group to start organizing and serving features.</div>
                </td></tr>` : ''}
                ${this.groups.map(g => html`
                <tr class="border-b border-line hover:bg-card-hover cursor-pointer"
                    role="button" tabindex="0"
                    aria-label="Feature group: ${g.name}"
                    @click=${() => this.loadGroupDetail(g.id)}
                    @keydown=${(e: KeyboardEvent) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); this.loadGroupDetail(g.id); } }}>
                    <td class="px-5 py-3">
                        <div class="font-semibold">${g.name}</div>
                        ${g.description ? html`<div class="text-xs text-ink-2 mt-0.5 truncate max-w-[300px]">${g.description}</div>` : ''}
                    </td>
                    <td class="px-5 py-3"><span class="px-2 py-0.5 text-xs bg-surface rounded font-mono">${g.entity_key}</span></td>
                    <td class="px-5 py-3"><span class="text-sm font-semibold">${g.feature_count}</span></td>
                    <td class="px-5 py-3">
                        <div class="flex gap-1">${this.servingBadge(g.online_enabled, 'Online')}${this.servingBadge(g.batch_enabled, 'Batch')}</div>
                    </td>
                    <td class="px-5 py-3 text-xs text-ink-2 font-mono">${g.schedule || '—'}</td>
                    <td class="px-5 py-3" @click=${(e: Event) => e.stopPropagation()}>
                        <div class="flex gap-2">
                            <button class="text-xs text-info hover:underline" @click=${() => this.loadGroupDetail(g.id)}>Details</button>
                            <button class="text-xs text-success hover:underline" @click=${() => this.computeFeatures(g.id)}>Compute</button>
                        </div>
                    </td>
                </tr>`)}
                </tbody>
            </table>
        </div>`;
    }

    /* ── Detail Panel ─────────────────────────────────────────────────────── */

    private renderDetailPanel() {
        if (this.detailLoading) {
            return html`
            <div class="fixed inset-0 flex justify-end" style="z-index:var(--vy-zindex-overlay)" role="dialog" aria-modal="true" aria-label="Loading feature group details">
                <div class="absolute inset-0 bg-ink-default/20" @click=${() => { this.selectedGroup = null; }}></div>
                <div class="relative w-[720px] bg-card h-full flex items-center justify-center shadow-2xl border-l border-line">
                    <div class="text-ink-2" role="status" aria-live="polite">Loading feature group details...</div>
                </div>
            </div>`;
        }

        const group = this.selectedGroup!;

        return html`
        <div class="fixed inset-0 flex justify-end" style="z-index:var(--vy-zindex-overlay)" role="dialog" aria-modal="true" aria-label="Feature group: ${group.name}"
            @keydown=${(e: KeyboardEvent) => { if (e.key === 'Escape') { this.selectedGroup = null; } }}>
            <div class="absolute inset-0 bg-ink-default/20" @click=${() => { this.selectedGroup = null; }}></div>
            <div class="relative w-[720px] bg-card h-full overflow-y-auto shadow-2xl border-l border-line" tabindex="-1">
                <!-- Header -->
                <div class="sticky top-0 bg-card border-b border-line px-6 py-4 flex items-center justify-between" style="z-index:var(--vy-zindex-sticky)">
                    <div>
                        <h2 class="font-bold text-lg">${group.name}</h2>
                        <div class="flex items-center gap-2 mt-1">
                            <span class="px-2 py-0.5 text-xs bg-surface rounded font-mono">${group.entity_key}</span>
                            ${this.servingBadge(group.online_enabled, 'Online')}
                            ${this.servingBadge(group.batch_enabled, 'Batch')}
                        </div>
                    </div>
                    <button class="text-ink-2 hover:text-ink" aria-label="Close" @click=${() => { this.selectedGroup = null; }}>✕</button>
                </div>

                <div class="p-6 space-y-8">
                    <!-- Group Info -->
                    <div class="grid grid-cols-3 gap-4">
                        <div class="p-3 bg-surface rounded-lg">
                            <div class="text-xs text-ink-2">Features</div>
                            <div class="text-sm font-semibold mt-1">${group.features?.length ?? group.feature_count}</div>
                        </div>
                        <div class="p-3 bg-surface rounded-lg">
                            <div class="text-xs text-ink-2">Schedule</div>
                            <div class="text-sm font-mono mt-1">${group.schedule || 'Manual'}</div>
                        </div>
                        <div class="p-3 bg-surface rounded-lg">
                            <div class="text-xs text-ink-2">Created</div>
                            <div class="text-sm mt-1">${new Date(group.created_at).toLocaleDateString()}</div>
                        </div>
                    </div>

                    ${group.description ? html`
                    <div>
                        <h3 class="text-xs font-semibold text-ink-2 uppercase mb-2">Description</h3>
                        <p class="text-sm text-ink-2">${group.description}</p>
                    </div>` : ''}

                    <!-- Features List -->
                    ${group.features && group.features.length > 0 ? html`
                    <div>
                        <div class="flex items-center justify-between mb-3">
                            <h3 class="text-xs font-semibold text-ink-2 uppercase">Features</h3>
                            <button class="text-xs text-info hover:underline"
                                @click=${() => this.loadGroupStatistics(group.id)}>
                                ${this.statsLoading ? 'Loading stats...' : 'Load Statistics'}
                            </button>
                        </div>
                        <div class="bg-card rounded-lg border border-line overflow-hidden">
                            <table class="w-full text-sm" role="table" aria-label="Features in group">
                                <thead><tr class="border-b border-line text-left text-xs text-ink-2 uppercase">
                                    <th class="px-4 py-2.5">Name</th>
                                    <th class="px-4 py-2.5">Type</th>
                                    <th class="px-4 py-2.5">Source Expression</th>
                                </tr></thead>
                                <tbody>
                                ${group.features.map(f => html`
                                <tr class="border-b border-line">
                                    <td class="px-4 py-2.5 font-medium">${f.name}</td>
                                    <td class="px-4 py-2.5">${this.dataTypeBadge(f.data_type)}</td>
                                    <td class="px-4 py-2.5 text-xs font-mono text-ink-2 truncate max-w-[300px]">${f.source_expression || '—'}</td>
                                </tr>`)}
                                </tbody>
                            </table>
                        </div>
                    </div>` : html`
                    <div>
                        <h3 class="text-xs font-semibold text-ink-2 uppercase mb-3">Features</h3>
                        <div class="text-sm text-ink-2 py-8 text-center">No features defined in this group.</div>
                    </div>`}

                    <!-- Statistics Section -->
                    ${this.groupStats ? this.renderStatistics() : ''}

                    <!-- Actions -->
                    <div class="flex gap-2 pt-4 border-t border-line">
                        <button class="px-4 py-2 text-sm font-semibold bg-obsidiana-800 text-on-brand rounded-lg hover:bg-obsidiana-900 transition-colors"
                            @click=${() => this.computeFeatures(group.id)}>
                            Compute Features
                        </button>
                        <button class="px-4 py-2 text-sm border border-line rounded-lg bg-card hover:bg-card-hover"
                            @click=${() => { this.selectedGroup = null; }}>
                            Close
                        </button>
                    </div>
                </div>
            </div>
        </div>`;
    }

    /* ── Statistics ───────────────────────────────────────────────────────── */

    private renderStatistics() {
        const stats = this.groupStats!;
        if (!stats.features || stats.features.length === 0) {
            return html`
            <div>
                <h3 class="text-xs font-semibold text-ink-2 uppercase mb-3">Statistics</h3>
                <div class="text-sm text-ink-2 py-8 text-center">No statistics available.</div>
            </div>`;
        }

        return html`
        <div>
            <h3 class="text-xs font-semibold text-ink-2 uppercase mb-3">Feature Statistics</h3>
            <div class="bg-card rounded-lg border border-line overflow-x-auto">
                <table class="w-full text-sm" role="table" aria-label="Feature statistics">
                    <thead><tr class="border-b border-line text-left text-xs text-ink-2 uppercase">
                        <th class="px-4 py-2.5">Feature</th>
                        <th class="px-4 py-2.5">Mean</th>
                        <th class="px-4 py-2.5">Std</th>
                        <th class="px-4 py-2.5">Min</th>
                        <th class="px-4 py-2.5">Max</th>
                        <th class="px-4 py-2.5">Nulls %</th>
                    </tr></thead>
                    <tbody>
                    ${stats.features.map(f => html`
                    <tr class="border-b border-line">
                        <td class="px-4 py-2.5 font-medium">${f.name}</td>
                        <td class="px-4 py-2.5 font-mono text-xs">${f.statistics?.mean != null ? f.statistics.mean.toFixed(4) : '—'}</td>
                        <td class="px-4 py-2.5 font-mono text-xs">${f.statistics?.std != null ? f.statistics.std.toFixed(4) : '—'}</td>
                        <td class="px-4 py-2.5 font-mono text-xs">${f.statistics?.min != null ? f.statistics.min.toFixed(4) : '—'}</td>
                        <td class="px-4 py-2.5 font-mono text-xs">${f.statistics?.max != null ? f.statistics.max.toFixed(4) : '—'}</td>
                        <td class="px-4 py-2.5 font-mono text-xs">${f.statistics?.nulls_pct != null ? f.statistics.nulls_pct.toFixed(2) + '%' : '—'}</td>
                    </tr>`)}
                    </tbody>
                </table>
            </div>
        </div>`;
    }

    /* ── Create Modal ─────────────────────────────────────────────────────── */

    private renderCreateModal() {
        return html`
        <div class="fixed inset-0 flex items-center justify-center" style="z-index:var(--vy-zindex-modal)" role="dialog" aria-modal="true" aria-label="Create feature group"
            @keydown=${(e: KeyboardEvent) => { if (e.key === 'Escape') { this.showCreateModal = false; } }}>
            <div class="absolute inset-0 bg-ink-default/30" @click=${() => { this.showCreateModal = false; }}></div>
            <div class="relative bg-card rounded-2xl shadow-2xl w-[520px] max-h-[80vh] overflow-y-auto" tabindex="-1">
                <div class="px-6 py-4 border-b border-line flex items-center justify-between">
                    <h2 class="font-bold text-lg">Create Feature Group</h2>
                    <button class="text-ink-2 hover:text-ink" @click=${() => { this.showCreateModal = false; }}>✕</button>
                </div>
                <div class="p-6 space-y-4">
                    <div>
                        <label class="block text-xs font-semibold text-ink-2 mb-1">Name *</label>
                        <input type="text" class="w-full px-3 py-2 text-sm border border-line rounded-lg focus:outline-none focus:ring-2 focus:ring-focus/10"
                            placeholder="e.g. customer_risk"
                            .value=${this.createForm.name}
                            @input=${(e: Event) => { this.createForm = { ...this.createForm, name: (e.target as HTMLInputElement).value }; }}>
                    </div>
                    <div>
                        <label class="block text-xs font-semibold text-ink-2 mb-1">Description</label>
                        <textarea class="w-full px-3 py-2 text-sm border border-line rounded-lg focus:outline-none focus:ring-2 focus:ring-focus/10" rows="2"
                            placeholder="Human-readable description"
                            .value=${this.createForm.description}
                            @input=${(e: Event) => { this.createForm = { ...this.createForm, description: (e.target as HTMLTextAreaElement).value }; }}></textarea>
                    </div>
                    <div>
                        <label class="block text-xs font-semibold text-ink-2 mb-1">Entity Key *</label>
                        <input type="text" class="w-full px-3 py-2 text-sm border border-line rounded-lg focus:outline-none focus:ring-2 focus:ring-focus/10"
                            placeholder="e.g. customer_id"
                            .value=${this.createForm.entity_key}
                            @input=${(e: Event) => { this.createForm = { ...this.createForm, entity_key: (e.target as HTMLInputElement).value }; }}>
                    </div>
                    <div class="flex gap-6">
                        <label class="flex items-center gap-2 text-sm cursor-pointer">
                            <input type="checkbox" .checked=${this.createForm.online_enabled}
                                @change=${(e: Event) => { this.createForm = { ...this.createForm, online_enabled: (e.target as HTMLInputElement).checked }; }}>
                            Online Enabled
                        </label>
                        <label class="flex items-center gap-2 text-sm cursor-pointer">
                            <input type="checkbox" .checked=${this.createForm.batch_enabled}
                                @change=${(e: Event) => { this.createForm = { ...this.createForm, batch_enabled: (e.target as HTMLInputElement).checked }; }}>
                            Batch Enabled
                        </label>
                    </div>
                    <div>
                        <label class="block text-xs font-semibold text-ink-2 mb-1">Schedule (cron)</label>
                        <input type="text" class="w-full px-3 py-2 text-sm border border-line rounded-lg focus:outline-none focus:ring-2 focus:ring-focus/10"
                            placeholder="e.g. 0 */6 * * * (every 6 hours)"
                            .value=${this.createForm.schedule}
                            @input=${(e: Event) => { this.createForm = { ...this.createForm, schedule: (e.target as HTMLInputElement).value }; }}>
                    </div>
                </div>
                <div class="px-6 py-4 border-t border-line flex items-center justify-end gap-2">
                    <button class="px-4 py-2 text-sm border border-line rounded-lg bg-card hover:bg-card-hover"
                        @click=${() => { this.showCreateModal = false; }}>Cancel</button>
                    <button class="px-4 py-2 text-sm font-semibold bg-obsidiana-800 text-on-brand rounded-lg hover:bg-obsidiana-900 transition-colors ${this.creating ? 'opacity-50' : ''}"
                        ?disabled=${this.creating || !this.createForm.name.trim()}
                        @click=${() => this.createGroup()}>
                        ${this.creating ? 'Creating...' : 'Create Group'}
                    </button>
                </div>
            </div>
        </div>`;
    }
}
