import { LitElement, html } from 'lit';
import { customElement, state } from 'lit/decorators.js';
import { api } from '../lib/api';
import '../components/saas-sidebar';
import '../components/voyant-graph-view';
import '../components/voyant-data-table';
import '../components/voyant-detail-panel';
import '../components/voyant-metric-card';
import '../components/voyant-monaco-editor';

import { ViewOntologyModals } from './view-ontology-modals';
/* ── Component ──────────────────────────────────────────────────────────── */

@customElement('view-ontology')
export class ViewOntology extends ViewOntologyModals {
    /* ── Render: Builders Tab ──────────────────────────────────────────── */

    private _renderBuildersView() {
        return html`
        <div style="padding:0 32px 32px">
            <!-- Builder Cards -->
            <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:16px;margin-bottom:24px">

                <!-- Filter Builder Card -->
                <div class="voyant-card" style="padding:24px;cursor:pointer;transition:all 0.2s"
                    @click=${() => { this._addFilterCondition(); this._loadObjectInstances(); }}>
                    <div style="display:flex;align-items:center;gap:12px;margin-bottom:12px">
                        <div style="width:44px;height:44px;border-radius:10px;background:var(--vy-info-bg);display:flex;align-items:center;justify-content:center;font-size:20px;border:1px solid color-mix(in srgb, var(--vy-info) 19%, transparent)">🔍</div>
                        <div>
                            <div style="font-size:15px;font-weight:700">Filter Builder</div>
                            <div style="font-size:12px;color:var(--saas-text-muted)">Visual query condition editor</div>
                        </div>
                    </div>
                    <p style="font-size:12px;color:var(--saas-text-secondary);line-height:1.5">Build complex filters with AND/OR logic across ontology properties. Apply to any object type.</p>
                </div>

                <!-- Type Builder Card -->
                <div class="voyant-card" style="padding:24px;cursor:pointer;transition:all 0.2s"
                    @click=${() => this._openTypeBuilder()}>
                    <div style="display:flex;align-items:center;gap:12px;margin-bottom:12px">
                        <div style="width:44px;height:44px;border-radius:10px;background:var(--vy-brand-wash);display:flex;align-items:center;justify-content:center;font-size:20px;border:1px solid color-mix(in srgb, var(--vy-brand) 19%, transparent)">📐</div>
                        <div>
                            <div style="font-size:15px;font-weight:700">Type Builder</div>
                            <div style="font-size:12px;color:var(--saas-text-muted)">Create object types with schema</div>
                        </div>
                    </div>
                    <p style="font-size:12px;color:var(--saas-text-secondary);line-height:1.5">Define types with properties, validation rules, required fields, and preview JSON schema before creating.</p>
                </div>

                <!-- Action Builder Card -->
                <div class="voyant-card" style="padding:24px;cursor:pointer;transition:all 0.2s"
                    @click=${() => this._openActionBuilder()}>
                    <div style="display:flex;align-items:center;gap:12px;margin-bottom:12px">
                        <div style="width:44px;height:44px;border-radius:10px;background:var(--vy-success-bg);display:flex;align-items:center;justify-content:center;font-size:20px;border:1px solid color-mix(in srgb, var(--vy-success) 19%, transparent)">⚡</div>
                        <div>
                            <div style="font-size:15px;font-weight:700">Action Builder</div>
                            <div style="font-size:12px;color:var(--saas-text-muted)">Define actions with rules & effects</div>
                        </div>
                    </div>
                    <p style="font-size:12px;color:var(--saas-text-secondary);line-height:1.5">Configure actions with parameters, pre-condition rules, side effects (webhooks, notifications), and undo support.</p>
                </div>

                <!-- Function Editor Card -->
                <div class="voyant-card" style="padding:24px;cursor:pointer;transition:all 0.2s"
                    @click=${() => this._openFunctionEditor()}>
                    <div style="display:flex;align-items:center;gap:12px;margin-bottom:12px">
                        <div style="width:44px;height:44px;border-radius:10px;background:color-mix(in srgb, var(--vy-viz-4) 8%, transparent);display:flex;align-items:center;justify-content:center;font-size:20px;border:1px solid color-mix(in srgb, var(--vy-viz-4) 19%, transparent)">💻</div>
                        <div>
                            <div style="font-size:15px;font-weight:700">Function Editor</div>
                            <div style="font-size:12px;color:var(--saas-text-muted)">Python / TypeScript with Monaco</div>
                        </div>
                    </div>
                    <p style="font-size:12px;color:var(--saas-text-secondary);line-height:1.5">Write and test sandboxed functions with Monaco editor. Supports Python and TypeScript with syntax highlighting.</p>
                </div>
            </div>

            ${this._renderFilterBuilder()}
        </div>`;
    }

    render() {
        const totalInstances = this.types.reduce((s, t) => s + (t.instance_count || 0), 0);

        return html`
        <saas-sidebar currentPath="/admin/ontology"></saas-sidebar>
        <main class="ml-60 min-h-screen" style="background:var(--saas-bg-page)" role="main" aria-label="Ontology explorer">
            <!-- Header -->
            <div style="padding:32px 32px 0;display:flex;align-items:center;justify-content:space-between">
                <div>
                    <h1 style="font-size:28px;font-weight:900;font-family:Geist,Inter,system-ui,sans-serif;letter-spacing:-0.02em;color:var(--saas-text-primary)">Ontology Explorer</h1>
                    <p style="font-size:13px;color:var(--saas-text-secondary);margin-top:4px">${this.types.length} object types · ${this.links.length} link types · ${totalInstances.toLocaleString()} instances</p>
                </div>
                <div style="display:flex;gap:8px;align-items:center">
                    <button class="voyant-btn-primary voyant-btn" style="font-size:13px;padding:8px 16px" aria-label="Create new object type" @click=${this._openTypeBuilder}>
                        ➕ Create Type
                    </button>
                    <div class="voyant-tabs" role="tablist" aria-label="Ontology view mode">
                        <button class="voyant-tab ${this.view === 'table' ? 'active' : ''}" role="tab" aria-selected=${this.view === 'table'} @click=${() => { this.view = 'table'; }}>📋 Table</button>
                        <button class="voyant-tab ${this.view === 'grid' ? 'active' : ''}" role="tab" aria-selected=${this.view === 'grid'} @click=${() => { this.view = 'grid'; }}>⊞ Grid</button>
                        <button class="voyant-tab ${this.view === 'graph' ? 'active' : ''}" role="tab" aria-selected=${this.view === 'graph'} @click=${() => { this.view = 'graph'; }}>🕸️ Graph</button>
                        <button class="voyant-tab ${this.view === 'builders' ? 'active' : ''}" role="tab" aria-selected=${this.view === 'builders'} @click=${() => { this.view = 'builders'; }}>🔧 Builders</button>
                    </div>
                </div>
            </div>

            <!-- Metrics Bar -->
            ${this._renderMetrics()}

            <!-- Search Bar -->
            ${this._renderSearchBar()}

            <!-- Filter Builder Toggle (table/grid/graph views) -->
            ${this.view !== 'builders' ? html`
            <div style="padding:0 32px 12px">
                <button class="voyant-btn ${this.filterBuilderOpen ? 'active' : ''}" style="font-size:11px;padding:5px 12px"
                    aria-expanded=${this.filterBuilderOpen}
                    aria-controls="filter-builder-panel"
                    @click=${() => { this.filterBuilderOpen = !this.filterBuilderOpen; }}>
                    🔍 ${this.filterBuilderOpen ? 'Hide' : 'Show'} Filter Builder
                    ${this.filterConditions.length > 0 ? html`<span style="margin-left:4px;padding:1px 6px;border-radius:10px;background:var(--saas-brand);color:white;font-size:10px">${this.filterConditions.length}</span>` : ''}
                </button>
            </div>
            ${this.filterBuilderOpen ? this._renderFilterBuilder() : ''}
            ` : ''}

            ${this.loading ? html`<div style="text-align:center;padding:80px;color:var(--saas-text-muted)" role="status" aria-live="polite">Loading ontology...</div>` : html`

            <!-- Table View -->
            ${this.view === 'table' ? this._renderTableView() : ''}

            <!-- Grid View -->
            ${this.view === 'grid' ? this._renderGridView() : ''}

            <!-- Graph View -->
            ${this.view === 'graph' ? html`
            <div style="padding:0 32px 32px">
                <div class="voyant-card" style="overflow:hidden">
                    <div style="width:100%;height:520px">
                        <voyant-graph-view
                            .nodes=${this._graphNodes()}
                            .edges=${this._graphEdges()}
                            @node-click=${this._onNodeClick}
                        ></voyant-graph-view>
                    </div>
                </div>
            </div>` : ''}

            <!-- Builders View -->
            ${this.view === 'builders' ? this._renderBuildersView() : ''}

            `}

            <!-- Detail Panel -->
            <voyant-detail-panel
                .open=${this.detailOpen}
                .title=${this.detailTarget?.kind === 'type' ? this.detailTarget.data.name : this.detailTarget?.kind === 'instance' ? `Object Instance` : ''}
                .subtitle=${this.detailTarget?.kind === 'type' ? `Object Type · v${this.detailTarget.data.version}` : this.detailTarget?.kind === 'instance' ? `${this.detailTarget.data.object_type_name || this.detailTarget.data.object_type} · v${this.detailTarget.data.version}` : ''}
                @close=${() => this._closeDetail()}
            >
                ${this._renderDetailContent()}
            </voyant-detail-panel>

            <!-- Builder Modals -->
            ${this._renderTypeBuilderModal()}
            ${this._renderActionBuilderModal()}
            ${this._renderFunctionEditorModal()}
            ${this._renderEditInstanceModal()}
        </main>`;
    }
}
