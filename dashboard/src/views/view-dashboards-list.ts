// Structural split (650-line rule): members moved verbatim from view-dashboards.ts.

import { html, nothing } from 'lit';
import type { Dashboard, Widget } from './view-dashboards-types';
import { ViewDashboardsBase } from './view-dashboards-base';

export class ViewDashboardsList extends ViewDashboardsBase {

    // ── List View ────────────────────────────────────────────────────────

    protected renderList() {
        return html`
            <div class="flex items-center justify-between mb-6">
                <div class="flex items-center gap-3">
                    <h1 class="text-2xl font-black font-display tracking-tight">Dashboards</h1>
                    ${this.wsConnected
                        ? html`<span class="inline-flex items-center gap-1 text-xs text-success bg-success-bg px-2 py-0.5 rounded-full">
                            <span class="w-1.5 h-1.5 rounded-full bg-success animate-pulse"></span>Live${this.lastRefresh ? ` · ${this.lastRefresh}` : ''}</span>`
                        : html`<span class="inline-flex items-center gap-1 text-xs text-ink-2 bg-surface px-2 py-0.5 rounded-full">
                            <span class="w-1.5 h-1.5 rounded-full bg-line-hover"></span>Offline</span>`}
                </div>
                <div class="flex gap-2">
                    <button class="px-3 py-1.5 text-sm border border-line rounded-lg bg-card hover:bg-card-hover"
                        aria-label="Refresh dashboards" @click=${() => this.load()}>Refresh</button>
                    <button class="px-4 py-1.5 text-sm font-semibold bg-brand text-on-brand rounded-lg hover:bg-brand-hover transition-colors"
                        aria-expanded=${this.showCreate} aria-label="Create new dashboard"
                        @click=${() => { this.showCreate = !this.showCreate; }}>+ New Dashboard</button>
                </div>
            </div>

            <!-- Create Dashboard Modal -->
            ${this.showCreate ? html`
            <div class="bg-card rounded-xl border border-line p-6 mb-6">
                <h3 class="text-sm font-semibold text-ink-2 mb-4">Create New Dashboard</h3>
                <div class="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
                    <div>
                        <label class="block text-xs font-medium text-ink-2 mb-1">Name *</label>
                        <input type="text" class="w-full px-3 py-2 text-sm border border-line rounded-lg"
                            placeholder="My Dashboard" .value=${this.createName}
                            @input=${(e: Event) => { this.createName = (e.target as HTMLInputElement).value; }} />
                    </div>
                    <div>
                        <label class="block text-xs font-medium text-ink-2 mb-1">Description</label>
                        <input type="text" class="w-full px-3 py-2 text-sm border border-line rounded-lg"
                            placeholder="Dashboard description" .value=${this.createDescription}
                            @input=${(e: Event) => { this.createDescription = (e.target as HTMLInputElement).value; }} />
                    </div>
                </div>
                <div class="flex justify-end gap-2">
                    <button class="px-4 py-2 text-sm border border-line rounded-lg bg-card hover:bg-card-hover"
                        @click=${() => { this.showCreate = false; }}>Cancel</button>
                    <button class="px-4 py-2 text-sm font-bold bg-brand text-on-brand rounded-lg hover:bg-brand-hover transition-colors ${this.creating ? 'opacity-50' : ''}"
                        ?disabled=${this.creating}
                        @click=${() => this.createDashboard()}>
                        ${this.creating ? 'Creating...' : 'Create Dashboard'}
                    </button>
                </div>
            </div>` : nothing}

            <!-- Dashboard Grid -->
            ${this.loading ? html`<div class="text-center text-ink-2 py-16" role="status" aria-live="polite">Loading...</div>` : html`
            <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4" aria-live="polite">
                ${this.dashboards.length === 0
                    ? html`<div class="col-span-full text-center text-ink-2 py-16">No dashboards found. Create one to get started.</div>`
                    : this.dashboards.map(d => html`
                    <div class="bg-card rounded-xl border border-line p-5 hover:shadow-md transition-shadow cursor-pointer group"
                        role="button" tabindex="0" aria-label="Dashboard: ${d.name}"
                        @click=${() => this.viewDetail(d)} @keydown=${(e: KeyboardEvent) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); this.viewDetail(d); } }}>
                        <div class="flex items-start justify-between mb-3">
                            <div class="h-10 w-10 rounded-lg bg-surface flex items-center justify-center">
                                <svg class="h-5 w-5 text-ink-2" viewBox="0 0 24 24" fill="none"
                                    stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                                    <rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/>
                                    <rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/>
                                </svg>
                            </div>
                            <div class="opacity-0 group-hover:opacity-100 transition-opacity flex gap-1">
                                <button class="text-xs text-danger hover:text-danger px-2 py-1 rounded hover:bg-danger-bg"
                                    aria-label="Delete dashboard ${d.name}"
                                    @click=${(e: Event) => { e.stopPropagation(); this.deleteDashboard(d.id); }}>Delete</button>
                            </div>
                        </div>
                        <h3 class="font-bold text-sm mb-1">${d.name}</h3>
                        ${d.description ? html`<p class="text-xs text-ink-2 mb-3 line-clamp-2">${d.description}</p>` : nothing}
                        <div class="flex items-center gap-3 text-xs text-ink-2">
                            <span>${d.widget_count || 0} widget${(d.widget_count || 0) !== 1 ? 's' : ''}</span>
                            <span>&middot;</span>
                            <span>${new Date(d.updated_at).toLocaleDateString()}</span>
                        </div>
                    </div>`)}
            </div>`}

            <!-- Dashboard Detail Panel -->
            ${this.selectedDashboard && !this.editMode ? this.renderDetailPanel() : nothing}
        `;
    }

    // ── Detail Panel ─────────────────────────────────────────────────────

    private renderDetailPanel() {
        const d = this.selectedDashboard!;
        return html`
        <div class="fixed inset-0 flex justify-end" style="z-index:var(--vy-zindex-overlay)" role="dialog" aria-modal="true" aria-label="Dashboard detail: ${d.name}"
            @keydown=${(e: KeyboardEvent) => { if (e.key === 'Escape') { this.selectedDashboard = null; } }}>
            <div class="absolute inset-0 bg-ink-default/20" @click=${() => { this.selectedDashboard = null; }}></div>
            <div class="relative w-[600px] bg-card h-full overflow-y-auto shadow-2xl border-l border-line" tabindex="-1">
                <div class="sticky top-0 bg-card border-b border-line px-6 py-4 flex items-center justify-between" style="z-index:var(--vy-zindex-sticky)">
                    <h2 class="font-bold text-lg">${d.name}</h2>
                    <button class="text-ink-2 hover:text-ink" aria-label="Close"
                        @click=${() => { this.selectedDashboard = null; }}>&#10005;</button>
                </div>
                <div class="p-6 space-y-6">
                    ${d.description ? html`
                    <div>
                        <span class="text-xs text-ink-2">Description</span>
                        <p class="text-sm mt-1">${d.description}</p>
                    </div>` : nothing}

                    <div class="grid grid-cols-3 gap-4">
                        <div class="bg-surface rounded-lg p-3 text-center">
                            <div class="text-lg font-bold">${d.widget_count || 0}</div>
                            <div class="text-xs text-ink-2">Widgets</div>
                        </div>
                        <div class="bg-surface rounded-lg p-3 text-center">
                            <div class="text-xs font-semibold">${new Date(d.created_at).toLocaleDateString()}</div>
                            <div class="text-xs text-ink-2">Created</div>
                        </div>
                        <div class="bg-surface rounded-lg p-3 text-center">
                            <div class="text-xs font-semibold">${new Date(d.updated_at).toLocaleDateString()}</div>
                            <div class="text-xs text-ink-2">Updated</div>
                        </div>
                    </div>

                    <!-- Widget Grid Preview -->
                    <div>
                        <h4 class="text-xs font-semibold text-ink-2 mb-3">Widgets</h4>
                        ${this.detailLoading
                            ? html`<div class="text-center text-ink-2 py-8">Loading widgets...</div>`
                            : (d.widgets || []).length === 0
                                ? html`
                                <div class="text-center py-8 bg-surface rounded-lg">
                                    <div class="text-ink-2 text-sm mb-2">No widgets yet</div>
                                    <p class="text-xs text-ink-2">Open the editor to add widgets via drag & drop</p>
                                </div>`
                                : html`
                                <div class="grid grid-cols-2 gap-3">
                                    ${(d.widgets || []).map(w => html`
                                    <div class="bg-surface rounded-lg p-4 border border-line">
                                        <div class="flex items-center gap-2 mb-2">
                                            <svg class="h-4 w-4 text-ink-2" viewBox="0 0 24 24" fill="none"
                                                stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                                                <path d="${this.widgetIcon(w.type)}"/>
                                            </svg>
                                            <span class="text-sm font-semibold">${w.title}</span>
                                        </div>
                                        <span class="text-xs text-ink-2 px-1.5 py-0.5 bg-line rounded">${w.type}</span>
                                        <span class="text-xs text-ink-2 ml-2">${w.position.w}x${w.position.h}</span>
                                    </div>`)}
                                </div>`}
                    </div>

                    <!-- Actions -->
                    <div class="flex flex-wrap gap-2 pt-4 border-t border-line">
                        <button class="px-4 py-2 text-sm font-semibold bg-brand text-on-brand rounded-lg hover:bg-brand-hover transition-colors"
                            @click=${() => { this.editMode = true; }}>
                            Open Editor
                        </button>
                        <button class="px-4 py-2 text-sm font-semibold border border-line rounded-lg bg-card hover:bg-card-hover flex items-center gap-1.5 ${this.exporting ? 'opacity-50' : ''}"
                            ?disabled=${this.exporting}
                            @click=${() => this.exportDashboard('pdf')}>
                            <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/><path d="M14 2v6h6M16 13H8M16 17H8M10 9H8"/></svg>
                            PDF
                        </button>
                        <button class="px-4 py-2 text-sm font-semibold border border-line rounded-lg bg-card hover:bg-card-hover flex items-center gap-1.5 ${this.exporting ? 'opacity-50' : ''}"
                            ?disabled=${this.exporting}
                            @click=${() => this.exportDashboard('png')}>
                            <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="M21 15l-5-5L5 21"/></svg>
                            PNG
                        </button>
                        <button class="px-4 py-2 text-sm font-semibold text-danger border border-danger/30 rounded-lg hover:bg-danger-bg"
                            @click=${() => { this.deleteDashboard(d.id); }}>
                            Delete
                        </button>
                    </div>
                </div>
            </div>
        </div>`;
    }

}
