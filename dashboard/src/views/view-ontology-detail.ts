// Structural split (650-line rule): members moved verbatim from view-ontology.ts.

import { html } from 'lit';
import type { ObjectInstance, ObjectType } from './view-ontology-types';
import { FILTER_OPERATORS } from './view-ontology-types';
import { ViewOntologyViews } from './view-ontology-views';
import { t as vt, tWith as vtWith } from './view-ontology-detail-strings';

export class ViewOntologyDetail extends ViewOntologyViews {
    /* ── Render: Detail Panel Content ───────────────────────────────────── */

    protected _renderDetailContent() {
        if (!this.detailTarget) return html``;

        if (this.detailTarget.kind === 'type') {
            const t = this.detailTarget.data;
            return html`
            <!-- Detail Panel Tabs -->
            <div style="display:flex;gap:2px;background:var(--saas-bg-hover);border-radius:var(--radius-md);padding:3px;margin-bottom:16px">
                <button class="voyant-tab ${this.detailPanelTab === 'overview' ? 'active' : ''}" style="font-size:11px;padding:6px 12px;flex:1"
                    @click=${() => { this.detailPanelTab = 'overview'; }}>${vt('onto.tab.overview')}</button>
                <button class="voyant-tab ${this.detailPanelTab === 'actions' ? 'active' : ''}" style="font-size:11px;padding:6px 12px;flex:1"
                    @click=${() => { this.detailPanelTab = 'actions'; }}>⚡ ${vt('onto.tab.actions')} <span style="font-size:9px;opacity:0.7">${this.typeActions.length}</span></button>
                <button class="voyant-tab ${this.detailPanelTab === 'functions' ? 'active' : ''}" style="font-size:11px;padding:6px 12px;flex:1"
                    @click=${() => { this.detailPanelTab = 'functions'; }}>💻 ${vt('onto.tab.functions')} <span style="font-size:9px;opacity:0.7">${this.typeFunctions.length}</span></button>
            </div>
            ${this.detailPanelTab === 'overview' ? this._renderTypeDetail(t) : ''}
            ${this.detailPanelTab === 'actions' ? this._renderTypeActionsTab(t) : ''}
            ${this.detailPanelTab === 'functions' ? this._renderTypeFunctionsTab(t) : ''}
            `;
        }
        return this._renderInstanceDetail(this.detailTarget.data);
    }

    private _renderTypeDetail(t: ObjectType) {
        const connectedLinks = this.links.filter(l => l.source_type === t.name || l.target_type === t.name);

        return html`
        <div style="font-family:Inter,system-ui,sans-serif">
            <!-- Description -->
            <p style="font-size:13px;color:var(--saas-text-secondary);margin-bottom:24px;line-height:1.5">${t.description || vt('onto.detail.noDescription')}</p>

            <!-- Stats Grid -->
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:24px">
                <div style="padding:14px;border-radius:var(--radius-md);background:var(--saas-bg-hover)">
                    <div style="font-size:24px;font-weight:800;color:var(--saas-text-primary)">${t.property_count}</div>
                    <div style="font-size:11px;color:var(--saas-text-muted)">${vt('onto.stat.properties')}</div>
                </div>
                <div style="padding:14px;border-radius:var(--radius-md);background:var(--saas-bg-hover)">
                    <div style="font-size:24px;font-weight:800;color:var(--saas-text-primary)">${(t.instance_count || 0).toLocaleString()}</div>
                    <div style="font-size:11px;color:var(--saas-text-muted)">${vt('onto.stat.instances')}</div>
                </div>
                <div style="padding:14px;border-radius:var(--radius-md);background:var(--saas-bg-hover)">
                    <div style="font-size:24px;font-weight:800;color:var(--saas-text-primary)">${connectedLinks.length}</div>
                    <div style="font-size:11px;color:var(--saas-text-muted)">${vt('onto.stat.linkTypes')}</div>
                </div>
                <div style="padding:14px;border-radius:var(--radius-md);background:var(--saas-bg-hover)">
                    <div style="font-size:24px;font-weight:800;color:var(--saas-text-primary)">v${t.version}</div>
                    <div style="font-size:11px;color:var(--saas-text-muted)">${vt('onto.stat.version')}</div>
                </div>
            </div>

            <!-- Properties Table -->
            <h4 style="font-size:12px;font-weight:600;color:var(--saas-text-muted);text-transform:uppercase;letter-spacing:0.05em;margin-bottom:12px">${vt('onto.props.title')}</h4>
            <div style="margin-bottom:24px">
                ${this.detailProperties.length > 0 ? html`
                <table style="width:100%;border-collapse:collapse;font-size:12px" role="table" aria-label=${vt('onto.props.aria')}>
                    <thead>
                        <tr style="border-bottom:1px solid var(--saas-border)">
                            <th style="padding:8px 0;text-align:left;font-weight:600;color:var(--saas-text-muted);font-size:11px">${vt('onto.col.name')}</th>
                            <th style="padding:8px 0;text-align:left;font-weight:600;color:var(--saas-text-muted);font-size:11px">${vt('onto.col.type')}</th>
                            <th style="padding:8px 0;text-align:center;font-weight:600;color:var(--saas-text-muted);font-size:11px">${vt('onto.col.required')}</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${this.detailProperties.map(p => html`
                        <tr style="border-bottom:1px solid var(--saas-border)">
                            <td style="padding:8px 0;color:var(--saas-text-primary);font-weight:500">${p.name}</td>
                            <td style="padding:8px 0"><span class="voyant-badge voyant-badge-info">${p.property_type}</span></td>
                            <td style="padding:8px 0;text-align:center">${p.required ? html`<span style="color:var(--saas-success)">✓</span>` : html`<span style="color:var(--saas-text-muted)">—</span>`}</td>
                        </tr>`)}
                    </tbody>
                </table>
                ` : html`
                <div style="font-size:12px;color:var(--saas-text-muted);padding:12px;text-align:center;background:var(--saas-bg-hover);border-radius:var(--radius-md)">
                    ${vt('onto.props.loading')}
                </div>`}
            </div>

            <!-- Connected Link Types -->
            <h4 style="font-size:12px;font-weight:600;color:var(--saas-text-muted);text-transform:uppercase;letter-spacing:0.05em;margin-bottom:12px">${vt('onto.links.title')}</h4>
            <div style="display:flex;flex-direction:column;gap:8px;margin-bottom:24px">
                ${connectedLinks.map(l => html`
                <div style="display:flex;align-items:center;gap:8px;padding:10px;border-radius:var(--radius-md);border:1px solid var(--saas-border)">
                    <span style="font-size:14px">🔗</span>
                    <div style="flex:1">
                        <div style="font-size:12px;font-weight:600;color:var(--saas-text-primary)">${l.name}</div>
                        <div style="font-size:11px;color:var(--saas-text-muted)">${l.source_type} → ${l.target_type} · ${l.cardinality}</div>
                    </div>
                    <span class="voyant-badge voyant-badge-info">${l.instance_count ?? 0}</span>
                </div>`)}
                ${connectedLinks.length === 0 ? html`
                <div style="font-size:12px;color:var(--saas-text-muted);padding:12px;text-align:center">${vt('onto.links.empty')}</div>` : ''}
            </div>

            <!-- Metadata -->
            <h4 style="font-size:12px;font-weight:600;color:var(--saas-text-muted);text-transform:uppercase;letter-spacing:0.05em;margin-bottom:12px">${vt('onto.meta.title')}</h4>
            <div style="font-size:12px;color:var(--saas-text-secondary);margin-bottom:24px">
                <div style="display:flex;justify-content:space-between;padding:6px 0;border-bottom:1px solid var(--saas-border)">
                    <span>${vt('onto.meta.tenantId')}</span><span style="font-family:monospace;font-size:11px">${t.tenant_id}</span>
                </div>
                <div style="display:flex;justify-content:space-between;padding:6px 0;border-bottom:1px solid var(--saas-border)">
                    <span>${vt('onto.meta.created')}</span><span>${t.created_at ? new Date(t.created_at).toLocaleString() : '—'}</span>
                </div>
                <div style="display:flex;justify-content:space-between;padding:6px 0">
                    <span>${vt('onto.meta.objectId')}</span><span style="font-family:monospace;font-size:11px">${t.id.slice(0, 12)}…</span>
                </div>
            </div>

            <!-- Actions -->
            <h4 style="font-size:12px;font-weight:600;color:var(--saas-text-muted);text-transform:uppercase;letter-spacing:0.05em;margin-bottom:12px">${vt('onto.actions.title')}</h4>
            <div style="display:flex;flex-direction:column;gap:8px" role="group" aria-label=${vt('onto.actions.aria')}>
                <button class="voyant-btn-primary voyant-btn" style="width:100%;justify-content:center"
                    aria-label="${vtWith('onto.action.viewObjectsAria', { name: t.name })}"
                    @click=${() => { this.view = 'table'; this.tableSubTab = 'object-instances'; this.selectedInstanceTypeId = t.id; this._loadObjectInstances(t.id); this._closeDetail(); }}>
                    📦 ${vt('onto.action.viewObjects')}
                </button>
                <button class="voyant-btn" style="width:100%;justify-content:center"
                    aria-label="${vtWith('onto.action.editTypeAria', { name: t.name })}"
                    @click=${() => { this._editType(t); }}>
                    ✏️ ${vt('onto.action.editType')}
                </button>
                <button class="voyant-btn" style="width:100%;justify-content:center"
                    aria-label="${vtWith('onto.action.createActionAria', { name: t.name })}"
                    @click=${() => { this.actionTargetType = t.id; this._openActionBuilder(); }}>
                    ⚡ ${vt('onto.action.createAction')}
                </button>
                <button class="voyant-btn" style="width:100%;justify-content:center"
                    aria-label="${vtWith('onto.action.createFunctionAria', { name: t.name })}"
                    @click=${() => { this._openFunctionEditor(); }}>
                    💻 ${vt('onto.action.createFunction')}
                </button>
                <button class="voyant-btn" style="width:100%;justify-content:center;color:var(--saas-danger);border-color:var(--saas-danger)"
                    aria-label="${vtWith('onto.action.deleteTypeAria', { name: t.name })}"
                    @click=${() => this._deleteType(t.id, t.name)}>
                    🗑️ ${vt('onto.action.deleteType')}
                </button>
            </div>
        </div>`;
    }

    private _renderTypeActionsTab(t: ObjectType) {
        return html`
        <div style="font-family:Inter,system-ui,sans-serif">
            <p style="font-size:13px;color:var(--saas-text-secondary);margin-bottom:16px">${vt('onto.actionsTab.leadBefore')}<strong>${t.name}</strong>${vt('onto.actionsTab.leadAfter')}</p>
            ${this.loadingActions ? html`<div style="text-align:center;padding:24px;color:var(--saas-text-muted)">${vt('onto.actionsTab.loading')}</div>` : html`
            <div style="display:flex;flex-direction:column;gap:8px;margin-bottom:20px">
                ${this.typeActions.length > 0 ? this.typeActions.map(a => html`
                <div style="padding:12px;border-radius:var(--radius-md);border:1px solid var(--saas-border)">
                    <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:4px">
                        <span style="font-size:13px;font-weight:600;color:var(--saas-text-primary)">${a.name}</span>
                        <span class="voyant-badge" style="font-size:10px;background:${a.status === 'active' ? 'var(--saas-success)' : 'var(--saas-text-muted)'};color:white">${a.status}</span>
                    </div>
                    <div style="font-size:11px;color:var(--saas-text-muted)">
                        ${vtWith('onto.actionsTab.params', { n: a.parameters?.length || 0 })} · ${a.rules ? vt('onto.actionsTab.hasRules') : vt('onto.actionsTab.noRules')} · ${a.undoable ? vt('onto.actionsTab.undoable') : vt('onto.actionsTab.notUndoable')}
                    </div>
                </div>`) : html`
                <div style="font-size:12px;color:var(--saas-text-muted);padding:16px;text-align:center;background:var(--saas-bg-hover);border-radius:var(--radius-md)">
                    ${vt('onto.actionsTab.empty')}
                </div>`}
            </div>
            <button class="voyant-btn-primary voyant-btn" style="width:100%;justify-content:center"
                @click=${() => { this.actionTargetType = t.id; this._openActionBuilder(); }}>
                ⚡ ${vt('onto.actionsTab.create')}
            </button>
            `}
        </div>`;
    }

    private _renderTypeFunctionsTab(t: ObjectType) {
        return html`
        <div style="font-family:Inter,system-ui,sans-serif">
            <p style="font-size:13px;color:var(--saas-text-secondary);margin-bottom:16px">${vt('onto.funcTab.leadBefore')}<strong>${t.name}</strong>${vt('onto.funcTab.leadAfter')}</p>
            ${this.loadingFunctions ? html`<div style="text-align:center;padding:24px;color:var(--saas-text-muted)">${vt('onto.funcTab.loading')}</div>` : html`
            <div style="display:flex;flex-direction:column;gap:8px;margin-bottom:20px">
                ${this.typeFunctions.length > 0 ? this.typeFunctions.map(f => html`
                <div style="padding:12px;border-radius:var(--radius-md);border:1px solid var(--saas-border)">
                    <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:4px">
                        <span style="font-size:13px;font-weight:600;color:var(--saas-text-primary)">${f.name}</span>
                        <span style="font-size:10px;padding:2px 8px;border-radius:var(--radius-full);background:var(--saas-info-bg);color:var(--saas-info)">${f.language}</span>
                    </div>
                    <div style="font-size:11px;color:var(--saas-text-muted)">${vt('onto.funcTab.entry')} ${f.entry_point} · ${f.status}</div>
                    <div style="display:flex;gap:6px;margin-top:8px">
                        <button class="voyant-btn" style="font-size:11px;padding:3px 8px"
                            @click=${() => { this.funcEditorEditing = f; this.functionName = f.name; this.functionLanguage = f.language as 'python' | 'typescript'; this.functionSourceCode = f.source_code; this.functionInputSchema = JSON.stringify(f.input_schema || {}, null, 2); this.functionOutputSchema = JSON.stringify(f.output_schema || {}, null, 2); this.functionOutput = ''; this.functionError = ''; this.funcEditorOpen = true; }}>
                            ✏️ ${vt('onto.funcTab.edit')}
                        </button>
                        <button class="voyant-btn" style="font-size:11px;padding:3px 8px"
                            @click=${() => { this.functionSourceCode = f.source_code; this.functionLanguage = f.language as 'python' | 'typescript'; this._runFunction(); }}>
                            ▶️ ${vt('onto.funcTab.run')}
                        </button>
                    </div>
                </div>`) : html`
                <div style="font-size:12px;color:var(--saas-text-muted);padding:16px;text-align:center;background:var(--saas-bg-hover);border-radius:var(--radius-md)">
                    ${vt('onto.funcTab.empty')}
                </div>`}
            </div>
            <button class="voyant-btn-primary voyant-btn" style="width:100%;justify-content:center"
                @click=${() => { this.funcEditorEditing = null; this._openFunctionEditor(); }}>
                💻 ${vt('onto.funcTab.create')}
            </button>
            `}
        </div>`;
    }

    private _renderInstanceDetail(inst: ObjectInstance) {
        const entries = Object.entries(inst.properties || {});
        const outLinks = this.linkInstances.filter(lk => lk.source_object === inst.id);
        const inLinks = this.linkInstances.filter(lk => lk.target_object === inst.id);

        return html`
        <div style="font-family:Inter,system-ui,sans-serif">
            <!-- Header Info -->
            <div style="display:flex;gap:8px;margin-bottom:16px">
                <span class="voyant-badge voyant-badge-info">${inst.object_type_name || inst.object_type}</span>
                <span class="voyant-badge" style="background:var(--saas-bg-hover);color:var(--saas-text-muted)">v${inst.version}</span>
            </div>

            <!-- Properties Form -->
            <h4 style="font-size:12px;font-weight:600;color:var(--saas-text-muted);text-transform:uppercase;letter-spacing:0.05em;margin-bottom:12px">${vt('onto.props.title')}</h4>
            <div style="display:flex;flex-direction:column;gap:8px;margin-bottom:24px">
                ${entries.length > 0 ? entries.map(([key, value]) => html`
                <div style="padding:10px;border-radius:var(--radius-md);border:1px solid var(--saas-border)">
                    <div style="font-size:11px;font-weight:600;color:var(--saas-text-muted);margin-bottom:4px">${key}</div>
                    <div style="font-size:13px;color:var(--saas-text-primary);word-break:break-all">${typeof value === 'object' ? JSON.stringify(value) : String(value ?? '—')}</div>
                </div>`) : html`
                <div style="font-size:12px;color:var(--saas-text-muted);text-align:center;padding:12px">${vt('onto.inst.noProperties')}</div>`}
            </div>

            <!-- Outgoing Links -->
            <h4 style="font-size:12px;font-weight:600;color:var(--saas-text-muted);text-transform:uppercase;letter-spacing:0.05em;margin-bottom:12px">${vtWith('onto.inst.outgoing', { count: outLinks.length })}</h4>
            <div style="display:flex;flex-direction:column;gap:6px;margin-bottom:24px">
                ${outLinks.length > 0 ? outLinks.map(lk => html`
                <div style="display:flex;align-items:center;gap:8px;padding:8px;border-radius:var(--radius-md);border:1px solid var(--saas-border);font-size:12px">
                    <span style="color:var(--saas-info)">→</span>
                    <div style="flex:1">
                        <span style="font-weight:600">${lk.link_type_name}</span>
                        <span style="color:var(--saas-text-muted);margin-left:4px">→ ${lk.target_object.slice(0, 8)}…</span>
                    </div>
                </div>`) : html`
                <div style="font-size:12px;color:var(--saas-text-muted);text-align:center;padding:8px">${vt('onto.inst.noOutgoing')}</div>`}
            </div>

            <!-- Incoming Links -->
            <h4 style="font-size:12px;font-weight:600;color:var(--saas-text-muted);text-transform:uppercase;letter-spacing:0.05em;margin-bottom:12px">${vtWith('onto.inst.incoming', { count: inLinks.length })}</h4>
            <div style="display:flex;flex-direction:column;gap:6px;margin-bottom:24px">
                ${inLinks.length > 0 ? inLinks.map(lk => html`
                <div style="display:flex;align-items:center;gap:8px;padding:8px;border-radius:var(--radius-md);border:1px solid var(--saas-border);font-size:12px">
                    <span style="color:var(--saas-success)">←</span>
                    <div style="flex:1">
                        <span style="font-weight:600">${lk.link_type_name}</span>
                        <span style="color:var(--saas-text-muted);margin-left:4px">← ${lk.source_object.slice(0, 8)}…</span>
                    </div>
                </div>`) : html`
                <div style="font-size:12px;color:var(--saas-text-muted);text-align:center;padding:8px">${vt('onto.inst.noIncoming')}</div>`}
            </div>

            <!-- Metadata -->
            <h4 style="font-size:12px;font-weight:600;color:var(--saas-text-muted);text-transform:uppercase;letter-spacing:0.05em;margin-bottom:12px">${vt('onto.inst.audit')}</h4>
            <div style="font-size:12px;color:var(--saas-text-secondary)">
                <div style="display:flex;justify-content:space-between;padding:6px 0;border-bottom:1px solid var(--saas-border)">
                    <span>${vt('onto.meta.created')}</span><span>${inst.created_at ? new Date(inst.created_at).toLocaleString() : '—'}</span>
                </div>
                <div style="display:flex;justify-content:space-between;padding:6px 0;border-bottom:1px solid var(--saas-border)">
                    <span>${vt('onto.inst.tenant')}</span><span style="font-family:monospace;font-size:11px">${inst.tenant_id}</span>
                </div>
                <div style="display:flex;justify-content:space-between;padding:6px 0">
                    <span>${vt('onto.inst.id')}</span><span style="font-family:monospace;font-size:11px">${inst.id}</span>
                </div>
            </div>

            <!-- Actions -->
            <div style="margin-top:24px;display:flex;flex-direction:column;gap:8px">
                <button class="voyant-btn" style="width:100%;justify-content:center" @click=${() => this._openEditInstance(inst)}>✏️ ${vt('onto.inst.edit')}</button>
                <button class="voyant-btn" style="width:100%;justify-content:center;color:var(--saas-danger);border-color:var(--saas-danger)" @click=${() => this._deleteInstance(inst.id)}>🗑️ ${vt('onto.inst.delete')}</button>
            </div>
        </div>`;
    }

    /* ── Render: Filter Builder ────────────────────────────────────────── */

    protected _renderFilterBuilder() {
        const properties = this._getFilterableProperties();
        const filterColumns = this.filterResults.length > 0
            ? Object.keys(this.filterResults[0]?.properties || {}).slice(0, 8).map(k => ({
                key: `prop_${k}`, label: k, sortable: true,
            }))
            : [];
        const tableColumns = [
            { key: 'id', label: 'ID', sortable: false },
            { key: 'object_type_name', label: vt('onto.filter.col.type'), sortable: true },
            ...filterColumns,
            { key: 'created_at', label: vt('onto.filter.col.created'), sortable: true, format: 'date' as const },
        ];
        const tableRows = this.filterResults.map(inst => {
            const row: Record<string, unknown> = {
                _id: inst.id,
                id: inst.id.slice(0, 8) + '…',
                object_type_name: inst.object_type_name || inst.object_type,
                created_at: inst.created_at,
            };
            Object.entries(inst.properties || {}).forEach(([k, v]) => {
                row[`prop_${k}`] = typeof v === 'object' ? JSON.stringify(v) : v;
            });
            return row;
        });

        return html`
        <div style="padding:0 32px 32px">
            <div class="voyant-card" style="padding:24px">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:20px">
                    <h3 style="font-size:16px;font-weight:700">${vt('onto.filter.title')}</h3>
                    <div style="display:flex;gap:8px">
                        <button class="voyant-btn-primary voyant-btn" style="font-size:12px" @click=${() => this._applyFilter()}>${vt('onto.filter.apply')}</button>
                        <button class="voyant-btn" style="font-size:12px" @click=${() => this._clearFilter()}>${vt('onto.filter.clear')}</button>
                    </div>
                </div>

                <!-- Target Type Selector -->
                <div style="margin-bottom:16px">
                    <label style="font-size:12px;font-weight:600;color:var(--saas-text-muted);display:block;margin-bottom:6px">${vt('onto.filter.targetType')}</label>
                    <select class="voyant-input" style="max-width:300px" .value=${this.filterTargetType}
                        @change=${(e: Event) => { this.filterTargetType = (e.target as HTMLSelectElement).value; this.filterResults = []; }}>
                        <option value="">${vt('onto.filter.allTypes')}</option>
                        ${this.types.map(t => html`<option value=${t.id}>${t.name}</option>`)}
                    </select>
                </div>

                <!-- Logic Toggle -->
                <div style="display:flex;gap:8px;align-items:center;margin-bottom:16px">
                    <span style="font-size:12px;font-weight:600;color:var(--saas-text-muted)">${vt('onto.filter.logic')}</span>
                    <button class="voyant-btn ${this.filterLogic === 'AND' ? 'active' : ''}" style="font-size:11px;padding:4px 12px"
                        @click=${() => { this.filterLogic = 'AND'; }}>AND</button>
                    <button class="voyant-btn ${this.filterLogic === 'OR' ? 'active' : ''}" style="font-size:11px;padding:4px 12px"
                        @click=${() => { this.filterLogic = 'OR'; }}>OR</button>
                </div>

                <!-- Conditions -->
                <div style="display:flex;flex-direction:column;gap:10px;margin-bottom:16px">
                    ${this.filterConditions.map(c => html`
                    <div style="display:flex;gap:8px;align-items:center;padding:12px;border-radius:var(--radius-md);border:1px solid var(--saas-border);background:var(--saas-bg-hover)">
                        <select class="voyant-input" style="flex:2;font-size:12px" .value=${c.field}
                            @change=${(e: Event) => this._updateFilterCondition(c.id, 'field', (e.target as HTMLSelectElement).value)}>
                            <option value="">${vt('onto.filter.selectField')}</option>
                            ${properties.map(p => html`<option value=${p} .selected=${c.field === p}>${p}</option>`)}
                        </select>
                        <select class="voyant-input" style="flex:1;font-size:12px" .value=${c.operator}
                            @change=${(e: Event) => this._updateFilterCondition(c.id, 'operator', (e.target as HTMLSelectElement).value)}>
                            ${FILTER_OPERATORS.map(op => html`<option value=${op} .selected=${c.operator === op}>${op}</option>`)}
                        </select>
                        <input class="voyant-input" style="flex:2;font-size:12px" placeholder=${vt('onto.filter.valuePlaceholder')} .value=${c.value}
                            @input=${(e: Event) => this._updateFilterCondition(c.id, 'value', (e.target as HTMLInputElement).value)} />
                        <button style="background:none;border:none;color:var(--saas-danger);cursor:pointer;font-size:16px;padding:4px 8px"
                            @click=${() => this._removeFilterCondition(c.id)}>✕</button>
                    </div>`)}
                    <button class="voyant-btn" style="font-size:12px;align-self:flex-start" @click=${() => this._addFilterCondition()}>${vt('onto.filter.addCondition')}</button>
                </div>

                ${this.filterConditions.length === 0 ? html`
                <div style="text-align:center;padding:40px;color:var(--saas-text-muted);font-size:13px">
                    ${vt('onto.filter.prompt')}
                </div>` : ''}

                <!-- Results -->
                ${this.filterResults.length > 0 ? html`
                <div style="margin-top:20px;border-top:1px solid var(--saas-border);padding-top:20px">
                    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px">
                        <h4 style="font-size:14px;font-weight:600">${vtWith('onto.filter.results', { count: this.filterResults.length })}</h4>
                    </div>
                    <voyant-data-table .columns=${tableColumns} .rows=${tableRows} .exportable=${true} .filterable=${false}></voyant-data-table>
                </div>` : ''}

                ${this.filterLoading ? html`<div style="text-align:center;padding:20px;color:var(--saas-text-muted)">${vt('onto.filter.filtering')}</div>` : ''}
            </div>
        </div>`;
    }

}
