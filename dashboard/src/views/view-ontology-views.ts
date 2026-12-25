// Structural split (650-line rule): members moved verbatim from view-ontology.ts.

import { html } from 'lit';
import { api } from '../lib/api';
import { GAP_MARKER } from '../lib/dataops-api';
import type { ObjectType, TableSubTab } from './view-ontology-types';
import { PYTHON_TEMPLATE } from './view-ontology-types';
import { ViewOntologyBase } from './view-ontology-base';

export class ViewOntologyViews extends ViewOntologyBase {
    /* ── Function Editor Methods ──────────────────────────────────────── */

    protected _openFunctionEditor() {
        this.functionName = '';
        this.functionDescription = '';
        this.functionLanguage = 'python';
        this.functionSourceCode = PYTHON_TEMPLATE;
        this.functionInputSchema = '{}';
        this.functionOutputSchema = '{}';
        this.functionOutput = '';
        this.functionError = '';
        this.functionEditorOpen = true;
    }

    protected _closeFunctionEditor() { this.functionEditorOpen = false; }

    protected _onFunctionCodeChange(e: CustomEvent) {
        this.functionSourceCode = e.detail.value;
    }

    protected _onFunctionRun(e?: CustomEvent) {
        if (e) this.functionSourceCode = e.detail.value;
        this._runFunction();
    }

    protected async _runFunction() {
        this.functionRunning = true;
        this.functionOutput = '';
        this.functionError = '';
        try {
            let inputSchema: Record<string, unknown> = {};
            try { inputSchema = JSON.parse(this.functionInputSchema); } catch { /* ignore */ }
            const result = await api.post<{ success?: boolean; output?: unknown; error?: string; duration_ms?: number }>(
                '/ontology/functions/run',
                {
                    source_code: this.functionSourceCode,
                    language: this.functionLanguage,
                    entry_point: 'handler',
                    input_data: inputSchema,
                }
            );
            this.functionOutput = typeof result?.output === 'string' ? result.output : JSON.stringify(result?.output, null, 2);
            if (result?.error) this.functionError = result.error;
            if (result?.duration_ms != null) this.functionOutput += `\n\n// Duration: ${result.duration_ms}ms`;
        } catch (err) {
            this.functionError = err instanceof Error ? err.message : 'Execution failed';
        } finally { this.functionRunning = false; }
    }

    protected async _submitFunction() {
        if (!this.functionName.trim()) { alert('Function name is required'); return; }
        this.functionSubmitting = true;
        try {
            let inputSchema: Record<string, unknown> = {};
            let outputSchema: Record<string, unknown> = {};
            try { inputSchema = JSON.parse(this.functionInputSchema); } catch { /* ignore */ }
            try { outputSchema = JSON.parse(this.functionOutputSchema); } catch { /* ignore */ }
            await api.post('/ontology/functions', {
                name: this.functionName,
                description: this.functionDescription,
                language: this.functionLanguage,
                source_code: this.functionSourceCode,
                entry_point: 'handler',
                input_schema: inputSchema,
                output_schema: outputSchema,
            });
            this._closeFunctionEditor();
            alert('Function saved successfully');
        } catch (err) {
            alert(`Failed to save function: ${err instanceof Error ? err.message : 'Unknown error'}`);
        } finally { this.functionSubmitting = false; }
    }

    /* ── Graph helpers ─────────────────────────────────────────────────── */

    protected _graphNodes() {
        const filtered = this._filterSearch(this.types);
        return filtered.map(t => ({
            id: t.id,
            label: t.name,
            type: 'object_type',
            size: Math.max(8, Math.min(24, (t.instance_count || 0) / 100 + 8)),
            data: t as unknown as Record<string, unknown>,
        }));
    }

    protected _graphEdges() {
        const filteredIds = new Set(this._filterSearch(this.types).map(t => t.id));
        return this.links.map((l, i) => ({
            id: l.id || `link-${i}`,
            source: this.types.find(t => t.name === l.source_type)?.id || '',
            target: this.types.find(t => t.name === l.target_type)?.id || '',
            label: l.name,
        })).filter(e => e.source && e.target && (!this.searchQuery || filteredIds.has(e.source) || filteredIds.has(e.target)));
    }

    protected _onNodeClick(e: CustomEvent) {
        const node = e.detail;
        this._openTypeDetail(node.data as ObjectType);
    }

    /* ── Table column definitions ──────────────────────────────────────── */

    private _objectTypeColumns() {
        return [
            { key: 'name', label: 'Name', sortable: true },
            { key: 'description', label: 'Description', sortable: true },
            { key: 'property_count', label: 'Properties', sortable: true, format: 'number' as const },
            { key: 'instance_count', label: 'Instances', sortable: true, format: 'number' as const },
            { key: 'version', label: 'Version', sortable: true },
            { key: 'created_at', label: 'Created', sortable: true, format: 'date' as const },
            { key: '_actions', label: 'Actions', sortable: false },
        ];
    }

    private _objectInstanceColumns(): Array<{ key: string; label: string; sortable?: boolean; format?: 'text' | 'number' | 'date' }> {
        const propKeys = new Set<string>();
        this.objectInstances.forEach(inst => {
            Object.keys(inst.properties || {}).forEach(k => propKeys.add(k));
        });
        const base: Array<{ key: string; label: string; sortable?: boolean; format?: 'text' | 'number' | 'date' }> = [
            { key: 'id', label: 'ID', sortable: false },
            { key: 'object_type_name', label: 'Type', sortable: true },
        ];
        const propCols = [...propKeys].slice(0, 10).map(k => ({
            key: `prop_${k}`,
            label: k,
            sortable: true,
        }));
        return [
            ...base,
            ...propCols,
            { key: 'version', label: 'Version', sortable: true },
            { key: 'created_at', label: 'Created', sortable: true, format: 'date' as const },
            { key: '_actions', label: 'Actions', sortable: false },
        ];
    }

    private _linkTypeColumns() {
        return [
            { key: 'name', label: 'Name', sortable: true },
            { key: 'source_type', label: 'Source Type', sortable: true },
            { key: 'target_type', label: 'Target Type', sortable: true },
            { key: 'cardinality', label: 'Cardinality', sortable: true },
            { key: 'instance_count', label: 'Instances', sortable: true, format: 'number' as const },
            { key: '_actions', label: 'Actions', sortable: false },
        ];
    }

    private _linkInstanceColumns() {
        return [
            { key: 'link_type_name', label: 'Link Type', sortable: true },
            { key: 'source_object', label: 'Source Object', sortable: false },
            { key: 'target_object', label: 'Target Object', sortable: false },
            { key: 'properties_summary', label: 'Properties', sortable: false },
            { key: '_actions', label: 'Actions', sortable: false },
        ];
    }

    /* ── Table row builders ────────────────────────────────────────────── */

    private _objectTypeRows() {
        return this._filterSearch(this.types).map(t => ({
            _id: t.id,
            name: t.name,
            description: t.description || '—',
            property_count: t.property_count,
            instance_count: t.instance_count,
            version: `v${t.version}`,
            created_at: t.created_at,
            _actions: '',
            _raw: t,
        }));
    }

    private _objectInstanceRows() {
        return this._filterSearch(this.objectInstances).map(inst => {
            const row: Record<string, unknown> = {
                _id: inst.id,
                id: inst.id.slice(0, 8) + '…',
                object_type_name: inst.object_type_name || inst.object_type,
                version: `v${inst.version}`,
                created_at: inst.created_at,
                _actions: '',
                _raw: inst,
            };
            Object.entries(inst.properties || {}).forEach(([k, v]) => {
                row[`prop_${k}`] = typeof v === 'object' ? JSON.stringify(v) : v;
            });
            return row;
        });
    }

    private _linkTypeRows() {
        return this._filterSearch(this.links).map(l => ({
            _id: l.id,
            name: l.name,
            source_type: l.source_type,
            target_type: l.target_type,
            cardinality: l.cardinality,
            instance_count: l.instance_count ?? 0,
            _actions: '',
        }));
    }

    private _linkInstanceRows() {
        return this._filterSearch(this.linkInstances).map(lk => ({
            _id: lk.id,
            link_type_name: lk.link_type_name,
            source_object: lk.source_object.slice(0, 8) + '…',
            target_object: lk.target_object.slice(0, 8) + '…',
            properties_summary: Object.keys(lk.properties || {}).length > 0
                ? Object.entries(lk.properties).map(([k, v]) => `${k}=${v}`).join(', ').slice(0, 60)
                : '—',
            _actions: '',
        }));
    }

    /* ── Render: Metrics Bar ───────────────────────────────────────────── */

    protected _renderMetrics() {
        const totalInstances = this.types.reduce((s, t) => s + (t.instance_count || 0), 0);
        const totalProperties = this.types.reduce((s, t) => s + (t.property_count || 0), 0);

        return html`
        <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:16px;padding:24px 32px">
            <voyant-metric-card label="Total Types" value="${this.types.length}" icon="📐" color="var(--vy-brand)"></voyant-metric-card>
            <voyant-metric-card label="Total Links" value="${this.links.length}" icon="🔗" color="var(--vy-info)"></voyant-metric-card>
            <voyant-metric-card label="Total Properties" value="${totalProperties}" icon="🏷️" color="var(--vy-viz-4)"></voyant-metric-card>
            <voyant-metric-card label="Total Instances" value="${totalInstances.toLocaleString()}" icon="📦" color="var(--vy-success)"></voyant-metric-card>
        </div>`;
    }

    /* ── Render: Search Bar ─────────────────────────────────────────────── */

    protected _renderSearchBar() {
        return html`
        <div style="padding:0 32px 16px;display:flex;gap:12px;align-items:center" role="search" aria-label="Search ontology">
            <input
                type="text"
                class="voyant-input"
                placeholder="Search ${this.view === 'table' ? this.tableSubTab.replace(/-/g, ' ') : this.view === 'graph' ? 'graph nodes' : 'types'}..."
                aria-label="Search ${this.view === 'table' ? this.tableSubTab.replace(/-/g, ' ') : this.view === 'graph' ? 'graph nodes' : 'types'}"
                .value=${this.searchQuery}
                @input=${(e: Event) => { this.searchQuery = (e.target as HTMLInputElement).value; }}
                style="max-width:360px"
            />
            <span style="font-size:12px;color:var(--saas-text-muted)">${this.searchQuery ? 'Filtered' : 'Showing all'}</span>
        </div>`;
    }

    /* ── Render: Table Sub-Tabs ─────────────────────────────────────────── */

    private _renderTableSubTabs() {
        const tabs: Array<{ key: TableSubTab; label: string; icon: string; count: number }> = [
            { key: 'object-types', label: 'Object Types', icon: '📐', count: this.types.length },
            { key: 'object-instances', label: 'Object Instances', icon: '📦', count: this.objectInstances.length },
            { key: 'link-types', label: 'Link Types', icon: '🔗', count: this.links.length },
            { key: 'link-instances', label: 'Link Instances', icon: '⛓️', count: this.linkInstances.length },
        ];

        return html`
        <div style="display:flex;gap:2px;background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:var(--radius-lg);padding:3px;width:fit-content;margin:0 32px 16px" role="tablist" aria-label="Ontology data categories">
            ${tabs.map(t => html`
            <button
                class="voyant-tab ${this.tableSubTab === t.key ? 'active' : ''}"
                role="tab"
                aria-selected=${this.tableSubTab === t.key}
                @click=${() => this._switchTableTab(t.key)}
                style="font-size:12px"
            >${t.icon} ${t.label} <span style="font-size:10px;opacity:0.7;margin-left:4px">(${t.count})</span></button>
            `)}
        </div>`;
    }

    /* ── Render: Action Buttons Cell ───────────────────────────────────── */

    private _renderActionsCell(kind: 'type' | 'instance', data: any) {
        if (kind === 'type') {
            return html`
            <div style="display:flex;gap:4px">
                <button class="voyant-btn" style="font-size:11px;padding:3px 8px" @click=${(e: Event) => { e.stopPropagation(); this._openTypeDetail(data._raw || data); }}>✏️ Edit</button>
                <button class="voyant-btn" style="font-size:11px;padding:3px 8px;color:var(--saas-danger)" @click=${(e: Event) => { e.stopPropagation(); this._deleteType(data._id || data.id, data.name); }}>🗑️</button>
            </div>`;
        }
        return html`
        <div style="display:flex;gap:4px">
            <button class="voyant-btn" style="font-size:11px;padding:3px 8px" @click=${(e: Event) => { e.stopPropagation(); this._openInstanceDetail(data._raw || data); }}>👁️ View</button>
            <button class="voyant-btn" style="font-size:11px;padding:3px 8px;color:var(--saas-danger)" @click=${(e: Event) => { e.stopPropagation(); this._deleteInstance(data._id || data.id); }}>🗑️</button>
        </div>`;
    }

    /* ── Render: Table View ────────────────────────────────────────────── */

    protected _renderTableView() {
        let columns: any[];
        let rows: any[];
        let title: string;
        let exportName: string;
        let actionKind: 'type' | 'instance';

        switch (this.tableSubTab) {
            case 'object-types':
                columns = this._objectTypeColumns();
                rows = this._objectTypeRows();
                title = 'Object Types';
                exportName = 'object-types';
                actionKind = 'type';
                break;
            case 'object-instances':
                columns = this._objectInstanceColumns();
                rows = this._objectInstanceRows();
                title = 'Object Instances';
                exportName = 'object-instances';
                actionKind = 'instance';
                break;
            case 'link-types':
                columns = this._linkTypeColumns();
                rows = this._linkTypeRows();
                title = 'Link Types';
                exportName = 'link-types';
                actionKind = 'type';
                break;
            case 'link-instances':
                columns = this._linkInstanceColumns();
                rows = this._linkInstanceRows();
                title = 'Link Instances';
                exportName = 'link-instances';
                actionKind = 'instance';
                break;
        }

        const isLoading = (this.tableSubTab === 'object-instances' && this.loadingInstances) ||
                           (this.tableSubTab === 'link-instances' && this.loadingLinkInstances);

        return html`
        <div style="padding:0 32px 32px">
            ${this._renderTableSubTabs()}

            <div class="voyant-card" style="padding:20px">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px">
                    <h3 style="font-size:14px;font-weight:600">${title}</h3>
                    <div style="display:flex;gap:8px">
                        <button class="voyant-btn" style="font-size:11px" @click=${() => {
                            const a = document.createElement('a');
                            a.href = URL.createObjectURL(new Blob([JSON.stringify(rows, null, 2)], { type: 'application/json' }));
                            a.download = `${exportName}.json`;
                            a.click();
                        }}>📥 JSON</button>
                        <button class="voyant-btn" style="font-size:11px" @click=${() => {
                            const headers = columns.filter(c => c.key !== '_actions').map(c => c.label).join(',');
                            const csvRows = rows.map(r => columns.filter(c => c.key !== '_actions').map(c => {
                                const v = r[c.key] ?? '';
                                return typeof v === 'string' && v.includes(',') ? `"${v}"` : String(v);
                            }).join(',')).join('\n');
                            const blob = new Blob([`${headers}\n${csvRows}`], { type: 'text/csv' });
                            const a = document.createElement('a');
                            a.href = URL.createObjectURL(blob);
                            a.download = `${exportName}.csv`;
                            a.click();
                        }}>📥 CSV</button>
                    </div>
                </div>

                ${isLoading ? html`<div style="text-align:center;padding:40px;color:var(--saas-text-muted)">Loading...</div>` : html`
                <voyant-data-table
                    .columns=${columns}
                    .rows=${rows}
                    .exportable=${false}
                    .filterable=${false}
                ></voyant-data-table>
                `}
            </div>
        </div>`;
    }

    /* ── Render: Grid View ─────────────────────────────────────────────── */

    protected _renderGridView() {
        const filteredTypes = this._filterSearch(this.types);
        const getColor = (i: number) => {
            const colors = ['var(--vy-viz-1)', 'var(--vy-viz-2)', 'var(--vy-viz-3)', 'var(--vy-viz-4)', 'var(--vy-viz-5)', 'var(--vy-viz-6)', 'var(--vy-viz-7)', 'var(--vy-viz-8)'];
            return colors[i % colors.length] ?? 'var(--vy-viz-1)';
        };

        return html`
        <div style="padding:0 32px 32px">
            <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:16px">
                ${filteredTypes.map((t, i) => {
                    const typeLinks = this.links.filter(l => l.source_type === t.name || l.target_type === t.name);
                    const color = getColor(i);
                    return html`
                    <div
                        class="voyant-card"
                        role="button"
                        tabindex="0"
                        aria-label="Object type: ${t.name}. Drag to create link."
                        draggable="true"
                        style="padding:20px;cursor:pointer;transition:all 0.2s cubic-bezier(0.4,0,0.2,1);${this._gridDragTargetId === t.id ? `outline:2px dashed var(--vy-info);outline-offset:2px;background:color-mix(in srgb, var(--vy-info) 5%, transparent);` : ''}"
                        @click=${() => this._openTypeDetail(t)}
                        @keydown=${(e: KeyboardEvent) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); this._openTypeDetail(t); } }}
                        @mouseenter=${(e: Event) => {
                            const el = e.currentTarget as HTMLElement;
                            el.style.borderColor = color;
                            el.style.boxShadow = `0 4px 14px ${color}33`;
                        }}
                        @mouseleave=${(e: Event) => {
                            const el = e.currentTarget as HTMLElement;
                            el.style.borderColor = '';
                            el.style.boxShadow = '';
                        }}
                        @dragstart=${(e: DragEvent) => this._onGridCardDragStart(t.id, t.name, e)}
                        @dragover=${(e: DragEvent) => this._onGridCardDragOver(e)}
                        @dragenter=${(e: DragEvent) => this._onGridCardDragEnter(t.id, e)}
                        @dragleave=${() => this._onGridCardDragLeave()}
                        @drop=${(e: DragEvent) => this._onGridCardDrop(t.id, t.name, e)}
                    >
                        <!-- Card Header -->
                        <div style="display:flex;align-items:center;gap:12px;margin-bottom:12px">
                            <div style="width:40px;height:40px;border-radius:10px;background:${color}15;display:flex;align-items:center;justify-content:center;font-size:18px;border:1px solid ${color}30">📐</div>
                            <div style="flex:1;min-width:0">
                                <div style="font-size:15px;font-weight:700;color:var(--saas-text-primary);white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${t.name}</div>
                                <div style="font-size:11px;color:var(--saas-text-muted)">v${t.version} · ${t.tenant_id}</div>
                            </div>
                        </div>

                        <!-- Description -->
                        <p style="font-size:12px;color:var(--saas-text-secondary);margin-bottom:16px;min-height:32px;line-height:1.5;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden">${t.description || 'No description'}</p>

                        <!-- Stats -->
                        <div style="display:flex;gap:20px;font-size:11px;color:var(--saas-text-muted);margin-bottom:12px">
                            <div style="display:flex;align-items:center;gap:4px">
                                <span style="font-weight:700;font-size:16px;color:var(--saas-text-primary)">${t.property_count}</span>
                                <span>properties</span>
                            </div>
                            <div style="display:flex;align-items:center;gap:4px">
                                <span style="font-weight:700;font-size:16px;color:var(--saas-text-primary)">${(t.instance_count || 0).toLocaleString()}</span>
                                <span>instances</span>
                            </div>
                        </div>

                        <!-- Link Badges -->
                        <div style="display:flex;flex-wrap:wrap;gap:6px">
                            ${typeLinks.slice(0, 4).map(l => html`
                            <span style="font-size:10px;padding:3px 8px;border-radius:var(--radius-full);background:var(--saas-info-bg);color:var(--saas-info);font-weight:500">${l.name}</span>
                            `)}
                            ${typeLinks.length > 4 ? html`<span style="font-size:10px;padding:3px 8px;border-radius:var(--radius-full);background:var(--saas-bg-hover);color:var(--saas-text-muted)">+${typeLinks.length - 4} more</span>` : ''}
                            ${typeLinks.length === 0 ? html`<span style="font-size:10px;color:var(--saas-text-muted)">No links</span>` : ''}
                        </div>

                        <!-- Created Date -->
                        <div style="font-size:10px;color:var(--saas-text-muted);margin-top:12px;padding-top:12px;border-top:1px solid var(--saas-border)">
                            Created ${t.created_at ? new Date(t.created_at).toLocaleDateString() : '—'}
                        </div>
                    </div>`;
                })}
                ${filteredTypes.length === 0 ? html`
                <div style="grid-column:1/-1;text-align:center;padding:80px;color:var(--saas-text-muted)">
                    ${this.searchQuery ? `No types match "${this.searchQuery}"` : 'No object types defined. Create your first type to start building your ontology.'}
                </div>` : ''}
            </div>

            <!-- 04 forward surfaces (04-4/05/06): expedition record · comments · semantics · G-10 = gap -->
            <section data-marker="${GAP_MARKER}" aria-label="Expedition record, comments and business semantics (forward)" style="margin:16px 32px 32px;padding:16px 20px;border:1px dashed var(--saas-border);border-radius:12px">
                <div style="display:flex;align-items:center;gap:8px;margin-bottom:8px">
                    <span data-marker="${GAP_MARKER}" style="font-size:11px;padding:3px 8px;border-radius:var(--radius-full);background:var(--saas-warning-bg);color:var(--saas-warning);font-weight:600">${GAP_MARKER}</span>
                    <h3 style="font-size:13px;font-weight:600;margin:0">Expedition record · object comments · business semantics</h3>
                </div>
                <p style="font-size:12px;color:var(--saas-text-secondary);line-height:1.5;margin:0">
                    The expedition record resource (findings / verdicts / rejected set), object comments and
                    the shared business-semantics layer have <strong>no backend</strong> — they render
                    <code>${GAP_MARKER}</code>, never a fabricated verdict, comment or approved definition.
                    The <strong>G-10</strong> promote-API requester≠approver guard is a
                    <strong>REQUIRED implementation item</strong> (double enforcement) and is
                    <strong>never “done”</strong> — it stays open regardless of UI state; the promote
                    affordance is human-only (REJECT-SELF).
                </p>
            </section>
        </div>`;
    }

}
