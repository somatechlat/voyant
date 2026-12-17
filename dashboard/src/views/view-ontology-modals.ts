// Structural split (650-line rule): members moved verbatim from view-ontology.ts.

import { html } from 'lit';
import { PARAM_TYPES, PROPERTY_TYPES, PYTHON_TEMPLATE, RULE_TYPES, SIDE_EFFECT_TYPES, TYPESCRIPT_TEMPLATE, UNDO_RULE_TYPES } from './view-ontology-types';
import { ViewOntologyDetail } from './view-ontology-detail';

export class ViewOntologyModals extends ViewOntologyDetail {
    /* ── Render: Type Builder Modal ────────────────────────────────────── */

    protected _renderTypeBuilderModal() {
        if (!this.typeBuilderOpen) return html``;
        return html`
        <div style="position:fixed;inset:0;z-index:var(--vy-zindex-modal);display:flex;align-items:center;justify-content:center" role="dialog" aria-modal="true" aria-label="Create object type"
            @keydown=${(e: KeyboardEvent) => { if (e.key === 'Escape') this._closeTypeBuilder(); }}>
            <div style="position:fixed;inset:0;background:rgba(0,0,0,0.5)" @click=${() => this._closeTypeBuilder()}></div>
            <div style="position:relative;width:780px;max-height:85vh;background:var(--saas-bg-card);border-radius:var(--radius-lg);border:1px solid var(--saas-border);box-shadow:0 24px 48px rgba(0,0,0,0.3);overflow-y:auto;z-index:var(--vy-zindex-base)" tabindex="-1">
                <!-- Header -->
                <div style="display:flex;align-items:center;justify-content:space-between;padding:20px 24px;border-bottom:1px solid var(--saas-border);position:sticky;top:0;background:var(--saas-bg-card);z-index:var(--vy-zindex-sticky)">
                    <h3 style="font-size:16px;font-weight:700">Create Object Type</h3>
                    <button style="background:none;border:none;color:var(--saas-text-muted);cursor:pointer;font-size:18px" aria-label="Close create type dialog" @click=${() => this._closeTypeBuilder()}>✕</button>
                </div>

                <div style="padding:24px">
                    <!-- Basic Info -->
                    <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-bottom:24px">
                        <div>
                            <label style="font-size:12px;font-weight:600;color:var(--saas-text-muted);display:block;margin-bottom:6px">Name *</label>
                            <input class="voyant-input" style="width:100%" placeholder="e.g. Customer" .value=${this.typeName}
                                @input=${(e: Event) => { this.typeName = (e.target as HTMLInputElement).value; }} />
                        </div>
                        <div>
                            <label style="font-size:12px;font-weight:600;color:var(--saas-text-muted);display:block;margin-bottom:6px">Description</label>
                            <input class="voyant-input" style="width:100%" placeholder="Description..." .value=${this.typeDescription}
                                @input=${(e: Event) => { this.typeDescription = (e.target as HTMLInputElement).value; }} />
                        </div>
                    </div>

                    <!-- Properties Palette -->
                    <div style="margin-bottom:24px">
                        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px">
                            <h4 style="font-size:13px;font-weight:600">Properties (${this.typeProperties.length})</h4>
                            <button class="voyant-btn" style="font-size:11px" @click=${() => this._addTypeProperty()}>+ Add Property</button>
                        </div>

                        <div style="display:flex;flex-direction:column;gap:8px">
                            ${this.typeProperties.map((p, i) => html`
                            <div style="display:flex;gap:8px;align-items:center;padding:12px;border-radius:var(--radius-md);border:1px solid var(--saas-border);background:var(--saas-bg-hover)">
                                <input class="voyant-input" style="flex:2;font-size:12px" placeholder="Property name" .value=${p.name}
                                    @input=${(e: Event) => this._updateTypeProperty(i, 'name', (e.target as HTMLInputElement).value)} />
                                <select class="voyant-input" style="flex:1.5;font-size:12px" .value=${p.property_type}
                                    @change=${(e: Event) => this._updateTypeProperty(i, 'property_type', (e.target as HTMLSelectElement).value)}>
                                    ${PROPERTY_TYPES.map(t => html`<option value=${t}>${t}</option>`)}
                                </select>
                                <label style="display:flex;align-items:center;gap:4px;font-size:11px;color:var(--saas-text-muted);white-space:nowrap">
                                    <input type="checkbox" .checked=${p.required}
                                        @change=${(e: Event) => this._updateTypeProperty(i, 'required', (e.target as HTMLInputElement).checked)} />
                                    Req
                                </label>
                                <input class="voyant-input" style="flex:1;font-size:11px" placeholder="Default" .value=${p.default_value}
                                    @input=${(e: Event) => this._updateTypeProperty(i, 'default_value', (e.target as HTMLInputElement).value)} />
                                <button style="background:none;border:none;color:var(--saas-danger);cursor:pointer;font-size:14px;padding:4px"
                                    @click=${() => this._removeTypeProperty(i)}>✕</button>
                            </div>

                            <!-- Validation row -->
                            ${p.property_type === 'string' || p.property_type === 'integer' || p.property_type === 'float' ? html`
                            <div style="display:flex;gap:8px;padding:0 12px 8px">
                                ${p.property_type === 'string' ? html`
                                <input class="voyant-input" style="flex:1;font-size:11px" placeholder="Regex validation" .value=${p.validation_regex}
                                    @input=${(e: Event) => this._updateTypeProperty(i, 'validation_regex', (e.target as HTMLInputElement).value)} />
                                ` : ''}
                                ${p.property_type === 'integer' || p.property_type === 'float' ? html`
                                <input class="voyant-input" style="flex:1;font-size:11px" placeholder="Min" .value=${p.validation_min}
                                    @input=${(e: Event) => this._updateTypeProperty(i, 'validation_min', (e.target as HTMLInputElement).value)} />
                                <input class="voyant-input" style="flex:1;font-size:11px" placeholder="Max" .value=${p.validation_max}
                                    @input=${(e: Event) => this._updateTypeProperty(i, 'validation_max', (e.target as HTMLInputElement).value)} />
                                ` : ''}
                            </div>` : ''}
                            `)}
                            ${this.typeProperties.length === 0 ? html`
                            <div style="text-align:center;padding:24px;color:var(--saas-text-muted);font-size:12px;border:1px dashed var(--saas-border);border-radius:var(--radius-md)">
                                No properties yet. Click "Add Property" to define the schema.
                            </div>` : ''}
                        </div>
                    </div>

                    <!-- JSON Preview -->
                    <div style="margin-bottom:24px">
                        <button class="voyant-btn" style="font-size:11px;margin-bottom:8px"
                            @click=${() => { this.typeShowPreview = !this.typeShowPreview; }}>
                            ${this.typeShowPreview ? 'Hide' : 'Show'} JSON Schema Preview
                        </button>
                        ${this.typeShowPreview ? html`
                        <pre style="background:var(--saas-bg-hover);padding:16px;border-radius:var(--radius-md);font-size:12px;font-family:monospace;overflow-x:auto;max-height:300px;border:1px solid var(--saas-border)">${this._typeSchemaPreview()}</pre>
                        ` : ''}
                    </div>

                    <!-- Actions -->
                    <div style="display:flex;gap:8px;justify-content:flex-end">
                        <button class="voyant-btn" @click=${() => this._closeTypeBuilder()}>Cancel</button>
                        <button class="voyant-btn-primary voyant-btn" @click=${() => this._submitTypeBuilder()} .disabled=${this.typeSubmitting}>
                            ${this.typeSubmitting ? 'Creating...' : 'Create Type'}
                        </button>
                    </div>
                </div>
            </div>
        </div>`;
    }

    /* ── Render: Action Builder Modal ──────────────────────────────────── */

    protected _renderActionBuilderModal() {
        if (!this.actionBuilderOpen) return html``;
        return html`
        <div style="position:fixed;inset:0;z-index:var(--vy-zindex-modal);display:flex;align-items:center;justify-content:center" role="dialog" aria-modal="true" aria-label="Create action type"
            @keydown=${(e: KeyboardEvent) => { if (e.key === 'Escape') this._closeActionBuilder(); }}>
            <div style="position:fixed;inset:0;background:rgba(0,0,0,0.5)" @click=${() => this._closeActionBuilder()}></div>
            <div style="position:relative;width:800px;max-height:85vh;background:var(--saas-bg-card);border-radius:var(--radius-lg);border:1px solid var(--saas-border);box-shadow:0 24px 48px rgba(0,0,0,0.3);overflow-y:auto;z-index:var(--vy-zindex-base)" tabindex="-1">
                <!-- Header -->
                <div style="display:flex;align-items:center;justify-content:space-between;padding:20px 24px;border-bottom:1px solid var(--saas-border);position:sticky;top:0;background:var(--saas-bg-card);z-index:var(--vy-zindex-sticky)">
                    <h3 style="font-size:16px;font-weight:700">Create Action Type</h3>
                    <button style="background:none;border:none;color:var(--saas-text-muted);cursor:pointer;font-size:18px" aria-label="Close create action dialog" @click=${() => this._closeActionBuilder()}>✕</button>
                </div>

                <div style="padding:24px">
                    <!-- Basic Info -->
                    <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-bottom:20px">
                        <div>
                            <label style="font-size:12px;font-weight:600;color:var(--saas-text-muted);display:block;margin-bottom:6px">Name *</label>
                            <input class="voyant-input" style="width:100%" placeholder="e.g. assign_ticket" .value=${this.actionName}
                                @input=${(e: Event) => { this.actionName = (e.target as HTMLInputElement).value; }} />
                        </div>
                        <div>
                            <label style="font-size:12px;font-weight:600;color:var(--saas-text-muted);display:block;margin-bottom:6px">Description</label>
                            <input class="voyant-input" style="width:100%" placeholder="Description..." .value=${this.actionDescription}
                                @input=${(e: Event) => { this.actionDescription = (e.target as HTMLInputElement).value; }} />
                        </div>
                    </div>

                    <div style="margin-bottom:20px">
                        <label style="font-size:12px;font-weight:600;color:var(--saas-text-muted);display:block;margin-bottom:6px">Target Object Type</label>
                        <select class="voyant-input" style="max-width:300px" .value=${this.actionTargetType}
                            @change=${(e: Event) => { this.actionTargetType = (e.target as HTMLSelectElement).value; }}>
                            <option value="">None (global)</option>
                            ${this.types.map(t => html`<option value=${t.id}>${t.name}</option>`)}
                        </select>
                    </div>

                    <!-- Parameters -->
                    <div style="margin-bottom:20px">
                        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">
                            <h4 style="font-size:13px;font-weight:600">Parameters (${this.actionParams.length})</h4>
                            <button class="voyant-btn" style="font-size:11px" @click=${() => this._addActionParam()}>+ Add Parameter</button>
                        </div>
                        ${this.actionParams.map((p, i) => html`
                        <div style="display:flex;gap:8px;align-items:center;padding:8px;margin-bottom:6px;border:1px solid var(--saas-border);border-radius:var(--radius-md);background:var(--saas-bg-hover)">
                            <input class="voyant-input" style="flex:2;font-size:12px" placeholder="Name" .value=${p.name}
                                @input=${(e: Event) => this._updateActionParam(i, 'name', (e.target as HTMLInputElement).value)} />
                            <select class="voyant-input" style="flex:1;font-size:12px" .value=${p.param_type}
                                @change=${(e: Event) => this._updateActionParam(i, 'param_type', (e.target as HTMLSelectElement).value)}>
                                ${PARAM_TYPES.map(t => html`<option value=${t}>${t}</option>`)}
                            </select>
                            <label style="display:flex;align-items:center;gap:4px;font-size:11px;white-space:nowrap">
                                <input type="checkbox" .checked=${p.required}
                                    @change=${(e: Event) => this._updateActionParam(i, 'required', (e.target as HTMLInputElement).checked)} /> Req
                            </label>
                            <input class="voyant-input" style="flex:1;font-size:11px" placeholder="Default" .value=${p.default_value}
                                @input=${(e: Event) => this._updateActionParam(i, 'default_value', (e.target as HTMLInputElement).value)} />
                            <button style="background:none;border:none;color:var(--saas-danger);cursor:pointer;font-size:14px" @click=${() => this._removeActionParam(i)}>✕</button>
                        </div>`)}
                    </div>

                    <!-- Rules (Pre-conditions) -->
                    <div style="margin-bottom:20px">
                        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">
                            <h4 style="font-size:13px;font-weight:600">Pre-condition Rules (${this.actionRules.length})</h4>
                            <button class="voyant-btn" style="font-size:11px" @click=${() => this._addActionRule()}>+ Add Rule</button>
                        </div>
                        ${this.actionRules.map((r, i) => html`
                        <div style="display:flex;gap:8px;align-items:center;padding:8px;margin-bottom:6px;border:1px solid var(--saas-border);border-radius:var(--radius-md);background:var(--saas-bg-hover)">
                            <select class="voyant-input" style="flex:1;font-size:12px" .value=${r.rule_type}
                                @change=${(e: Event) => this._updateActionRule(i, 'rule_type', (e.target as HTMLSelectElement).value)}>
                                ${RULE_TYPES.map(t => html`<option value=${t}>${t}</option>`)}
                            </select>
                            <input class="voyant-input" style="flex:1;font-size:12px" placeholder="Field" .value=${r.field}
                                @input=${(e: Event) => this._updateActionRule(i, 'field', (e.target as HTMLInputElement).value)} />
                            <input class="voyant-input" style="flex:1;font-size:12px" placeholder="Expected value" .value=${r.expected_value}
                                @input=${(e: Event) => this._updateActionRule(i, 'expected_value', (e.target as HTMLInputElement).value)} />
                            <button style="background:none;border:none;color:var(--saas-danger);cursor:pointer;font-size:14px" @click=${() => this._removeActionRule(i)}>✕</button>
                        </div>`)}
                    </div>

                    <!-- Side Effects -->
                    <div style="margin-bottom:20px">
                        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">
                            <h4 style="font-size:13px;font-weight:600">Side Effects (${this.actionSideEffects.length})</h4>
                            <button class="voyant-btn" style="font-size:11px" @click=${() => this._addActionSideEffect()}>+ Add Side Effect</button>
                        </div>
                        ${this.actionSideEffects.map((s, i) => html`
                        <div style="display:flex;gap:8px;align-items:center;padding:8px;margin-bottom:6px;border:1px solid var(--saas-border);border-radius:var(--radius-md);background:var(--saas-bg-hover)">
                            <select class="voyant-input" style="flex:1;font-size:12px" .value=${s.effect_type}
                                @change=${(e: Event) => this._updateActionSideEffect(i, 'effect_type', (e.target as HTMLSelectElement).value)}>
                                ${SIDE_EFFECT_TYPES.map(t => html`<option value=${t}>${t}</option>`)}
                            </select>
                            ${s.effect_type === 'webhook' ? html`
                            <input class="voyant-input" style="flex:2;font-size:12px" placeholder="Webhook URL" .value=${s.url}
                                @input=${(e: Event) => this._updateActionSideEffect(i, 'url', (e.target as HTMLInputElement).value)} />
                            ` : ''}
                            ${s.effect_type === 'notification' ? html`
                            <input class="voyant-input" style="flex:2;font-size:12px" placeholder="Notification channel" .value=${s.channel}
                                @input=${(e: Event) => this._updateActionSideEffect(i, 'channel', (e.target as HTMLInputElement).value)} />
                            ` : ''}
                            ${s.effect_type === 'audit_log' || s.effect_type === 'field_update' ? html`
                            <span style="flex:2;font-size:12px;color:var(--saas-text-muted)">Auto-configured</span>
                            ` : ''}
                            <button style="background:none;border:none;color:var(--saas-danger);cursor:pointer;font-size:14px" @click=${() => this._removeActionSideEffect(i)}>✕</button>
                        </div>`)}
                    </div>

                    <!-- Undo Config -->
                    <div style="margin-bottom:24px;padding:16px;border:1px solid var(--saas-border);border-radius:var(--radius-md)">
                        <label style="display:flex;align-items:center;gap:8px;font-size:13px;font-weight:600;margin-bottom:12px">
                            <input type="checkbox" .checked=${this.actionUndoable}
                                @change=${(e: Event) => { this.actionUndoable = (e.target as HTMLInputElement).checked; }} />
                            Enable Undo
                        </label>
                        ${this.actionUndoable ? html`
                        <div style="margin-top:8px">
                            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">
                                <span style="font-size:12px;color:var(--saas-text-muted)">Undo Rules (${this.actionUndoRules.length})</span>
                                <button class="voyant-btn" style="font-size:11px" @click=${() => this._addActionUndoRule()}>+ Add Undo Rule</button>
                            </div>
                            ${this.actionUndoRules.map((r, i) => html`
                            <div style="display:flex;gap:8px;align-items:center;padding:6px;margin-bottom:4px">
                                <select class="voyant-input" style="flex:1;font-size:12px" .value=${r.rule_type}
                                    @change=${(e: Event) => this._updateActionUndoRule(i, 'rule_type', (e.target as HTMLSelectElement).value)}>
                                    ${UNDO_RULE_TYPES.map(t => html`<option value=${t}>${t}</option>`)}
                                </select>
                                <input class="voyant-input" style="flex:1;font-size:12px" placeholder="Field" .value=${r.field}
                                    @input=${(e: Event) => this._updateActionUndoRule(i, 'field', (e.target as HTMLInputElement).value)} />
                                <button style="background:none;border:none;color:var(--saas-danger);cursor:pointer;font-size:14px" @click=${() => this._removeActionUndoRule(i)}>✕</button>
                            </div>`)}
                        </div>` : ''}
                    </div>

                    <!-- Actions -->
                    <div style="display:flex;gap:8px;justify-content:flex-end">
                        <button class="voyant-btn" @click=${() => this._closeActionBuilder()}>Cancel</button>
                        <button class="voyant-btn-primary voyant-btn" @click=${() => this._submitActionBuilder()} .disabled=${this.actionSubmitting}>
                            ${this.actionSubmitting ? 'Creating...' : 'Create Action'}
                        </button>
                    </div>
                </div>
            </div>
        </div>`;
    }

    /* ── Render: Function Editor Modal ─────────────────────────────────── */

    protected _renderFunctionEditorModal() {
        if (!this.functionEditorOpen) return html``;
        return html`
        <div style="position:fixed;inset:0;z-index:var(--vy-zindex-modal);display:flex;align-items:center;justify-content:center" role="dialog" aria-modal="true" aria-label="Function editor"
            @keydown=${(e: KeyboardEvent) => { if (e.key === 'Escape') this._closeFunctionEditor(); }}>
            <div style="position:fixed;inset:0;background:rgba(0,0,0,0.5)" @click=${() => this._closeFunctionEditor()}></div>
            <div style="position:relative;width:900px;max-height:90vh;background:var(--saas-bg-card);border-radius:var(--radius-lg);border:1px solid var(--saas-border);box-shadow:0 24px 48px rgba(0,0,0,0.3);display:flex;flex-direction:column;z-index:var(--vy-zindex-base)" tabindex="-1">
                <!-- Header -->
                <div style="display:flex;align-items:center;justify-content:space-between;padding:16px 24px;border-bottom:1px solid var(--saas-border)">
                    <h3 style="font-size:16px;font-weight:700">Function Editor</h3>
                    <div style="display:flex;gap:8px;align-items:center">
                        <select class="voyant-input" style="font-size:12px;width:140px" .value=${this.functionLanguage}
                            @change=${(e: Event) => {
                                const lang = (e.target as HTMLSelectElement).value as 'python' | 'typescript';
                                this.functionLanguage = lang;
                                if (!this.functionSourceCode || this.functionSourceCode === PYTHON_TEMPLATE || this.functionSourceCode === TYPESCRIPT_TEMPLATE) {
                                    this.functionSourceCode = lang === 'python' ? PYTHON_TEMPLATE : TYPESCRIPT_TEMPLATE;
                                }
                            }}>
                            <option value="python">Python</option>
                            <option value="typescript">TypeScript</option>
                        </select>
                        <button class="voyant-btn" style="font-size:11px" @click=${() => this._closeFunctionEditor()}>✕</button>
                    </div>
                </div>

                <div style="display:flex;flex:1;overflow:hidden">
                    <!-- Left: Config + Editor -->
                    <div style="flex:3;display:flex;flex-direction:column;overflow:hidden">
                        <!-- Function Name / Description -->
                        <div style="display:flex;gap:8px;padding:12px 16px;border-bottom:1px solid var(--saas-border)">
                            <input class="voyant-input" style="flex:1;font-size:12px" placeholder="Function name" .value=${this.functionName}
                                @input=${(e: Event) => { this.functionName = (e.target as HTMLInputElement).value; }} />
                            <input class="voyant-input" style="flex:1;font-size:12px" placeholder="Description" .value=${this.functionDescription}
                                @input=${(e: Event) => { this.functionDescription = (e.target as HTMLInputElement).value; }} />
                        </div>

                        <!-- Monaco Editor -->
                        <div style="flex:1;min-height:300px">
                            <voyant-monaco-editor
                                .language=${this.functionLanguage === 'python' ? 'python' : 'typescript'}
                                .value=${this.functionSourceCode}
                                .height=${'100%'}
                                @change=${(e: CustomEvent) => this._onFunctionCodeChange(e)}
                                @run=${(e: CustomEvent) => this._onFunctionRun(e)}
                            ></voyant-monaco-editor>
                        </div>

                        <!-- Run bar -->
                        <div style="display:flex;gap:8px;padding:10px 16px;border-top:1px solid var(--saas-border);align-items:center">
                            <button class="voyant-btn-primary voyant-btn" style="font-size:12px" @click=${() => this._runFunction()} .disabled=${this.functionRunning}>
                                ${this.functionRunning ? '⏳ Running...' : '▶ Run (Ctrl+Enter)'}
                            </button>
                            <span style="font-size:11px;color:var(--saas-text-muted)">Press Ctrl+Enter in editor to run</span>
                        </div>
                    </div>

                    <!-- Right: Schemas + Output -->
                    <div style="flex:1;min-width:240px;border-left:1px solid var(--saas-border);display:flex;flex-direction:column;overflow-y:auto">
                        <!-- Input Schema -->
                        <div style="padding:12px;border-bottom:1px solid var(--saas-border)">
                            <label style="font-size:11px;font-weight:600;color:var(--saas-text-muted);display:block;margin-bottom:6px">Input Schema (JSON)</label>
                            <textarea class="voyant-input" style="width:100%;height:60px;font-size:11px;font-family:monospace;resize:vertical" .value=${this.functionInputSchema}
                                @input=${(e: Event) => { this.functionInputSchema = (e.target as HTMLTextAreaElement).value; }}></textarea>
                        </div>

                        <!-- Output Schema -->
                        <div style="padding:12px;border-bottom:1px solid var(--saas-border)">
                            <label style="font-size:11px;font-weight:600;color:var(--saas-text-muted);display:block;margin-bottom:6px">Output Schema (JSON)</label>
                            <textarea class="voyant-input" style="width:100%;height:60px;font-size:11px;font-family:monospace;resize:vertical" .value=${this.functionOutputSchema}
                                @input=${(e: Event) => { this.functionOutputSchema = (e.target as HTMLTextAreaElement).value; }}></textarea>
                        </div>

                        <!-- Output Panel -->
                        <div style="flex:1;padding:12px">
                            <label style="font-size:11px;font-weight:600;color:var(--saas-text-muted);display:block;margin-bottom:6px">Output</label>
                            ${this.functionError ? html`
                            <pre style="background:var(--vy-danger-bg);color:var(--vy-danger);padding:10px;border-radius:6px;font-size:11px;font-family:monospace;max-height:200px;overflow:auto;white-space:pre-wrap">${this.functionError}</pre>
                            ` : this.functionOutput ? html`
                            <pre style="background:var(--saas-bg-hover);padding:10px;border-radius:6px;font-size:11px;font-family:monospace;max-height:200px;overflow:auto;white-space:pre-wrap">${this.functionOutput}</pre>
                            ` : html`
                            <div style="font-size:11px;color:var(--saas-text-muted);padding:20px;text-align:center">Run the function to see output</div>
                            `}
                        </div>

                        <!-- Save button -->
                        <div style="padding:12px;border-top:1px solid var(--saas-border)">
                            <button class="voyant-btn-primary voyant-btn" style="width:100%;font-size:12px;justify-content:center"
                                @click=${() => this._submitFunction()} .disabled=${this.functionSubmitting}>
                                ${this.functionSubmitting ? 'Saving...' : '💾 Save Function'}
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        </div>`;
    }

    /* ── Render: Edit Instance Modal ────────────────────────────────────── */

    protected _renderEditInstanceModal() {
        if (!this.editInstanceOpen || !this.editInstanceData) return html``;
        const inst = this.editInstanceData;
        const entries = Object.entries(this.editInstanceProps);
        return html`
        <div style="position:fixed;inset:0;z-index:var(--vy-zindex-modal);display:flex;align-items:center;justify-content:center" role="dialog" aria-modal="true" aria-label="Edit instance"
            @keydown=${(e: KeyboardEvent) => { if (e.key === 'Escape') this._closeEditInstance(); }}>
            <div style="position:fixed;inset:0;background:rgba(0,0,0,0.5)" @click=${() => this._closeEditInstance()}></div>
            <div style="position:relative;width:600px;max-height:80vh;background:var(--saas-bg-card);border-radius:var(--radius-lg);border:1px solid var(--saas-border);box-shadow:0 24px 48px rgba(0,0,0,0.3);overflow-y:auto;z-index:var(--vy-zindex-base)" tabindex="-1">
                <!-- Header -->
                <div style="display:flex;align-items:center;justify-content:space-between;padding:20px 24px;border-bottom:1px solid var(--saas-border);position:sticky;top:0;background:var(--saas-bg-card);z-index:var(--vy-zindex-sticky)">
                    <h3 style="font-size:16px;font-weight:700">Edit Instance</h3>
                    <button style="background:none;border:none;color:var(--saas-text-muted);cursor:pointer;font-size:18px" aria-label="Close edit instance dialog" @click=${() => this._closeEditInstance()}>✕</button>
                </div>
                <div style="padding:24px">
                    <div style="display:flex;gap:8px;margin-bottom:16px">
                        <span class="voyant-badge voyant-badge-info">${inst.object_type_name || inst.object_type}</span>
                        <span class="voyant-badge" style="background:var(--saas-bg-hover);color:var(--saas-text-muted)">v${inst.version}</span>
                        <span style="font-family:monospace;font-size:11px;color:var(--saas-text-muted)">${inst.id.slice(0, 12)}…</span>
                    </div>
                    <div style="display:flex;flex-direction:column;gap:10px;margin-bottom:24px">
                        ${entries.map(([key, value]) => html`
                        <div>
                            <label style="font-size:12px;font-weight:600;color:var(--saas-text-muted);display:block;margin-bottom:4px">${key}</label>
                            <input class="voyant-input" style="width:100%;font-size:12px" .value=${value}
                                @input=${(e: Event) => this._updateEditInstanceProp(key, (e.target as HTMLInputElement).value)} />
                        </div>`)}
                        ${entries.length === 0 ? html`
                        <div style="font-size:12px;color:var(--saas-text-muted);text-align:center;padding:16px">No properties to edit</div>` : ''}
                    </div>
                    <div style="display:flex;gap:8px;justify-content:flex-end">
                        <button class="voyant-btn" @click=${() => this._closeEditInstance()}>Cancel</button>
                        <button class="voyant-btn-primary voyant-btn" @click=${() => this._submitEditInstance()} .disabled=${this.editInstanceSubmitting}>
                            ${this.editInstanceSubmitting ? 'Saving...' : '💾 Save Changes'}
                        </button>
                    </div>
                </div>
            </div>
        </div>`;
    }

}
