import { LitElement, html } from 'lit';
import { customElement } from 'lit/decorators.js';
import '../components/saas-sidebar';

import { ViewAgentsTabs } from './view-agents-tabs';
import { resolveTool, CHIP_TEXT, type ToolChipKind } from '../lib/tool-map';
import { t as tm, tWith } from '../components/gateway/tool-map-strings';
/* ── Component ─────────────────────────────────────────────────────────────── */

@customElement('view-agents')
export class ViewAgents extends ViewAgentsTabs {

    /**
     * The picker's honest tool-name chip (PLAN-M3-01 · RFP-S07 §4 markers 2/4):
     * `registrado` only when `GET /mcp-gateway/tools/list` contains the name,
     * `unavailable` when the catalog cannot be verified (AC-07-001 — never a
     * guessed permission state), `simulated` / `deterministic · zero-LLM` for
     * the permanent marker-2 behaviours, `spec-only · gap` when absent.
     */
    private _toolChip(name: string) {
        const state = resolveTool(name, this.toolCatalogNames);
        const kind: ToolChipKind = this.toolCatalogNames === null ? 'unavailable'
            : state === 'registered' ? 'registered'
            : state === 'simulated' ? 'simulated'
            : state === 'deterministic' ? 'deterministic'
            : 'spec-only · gap';
        const text = CHIP_TEXT[kind];
        let note: string;
        if (kind === 'unavailable') note = tm('toolmap.catalogUnavailable');
        else if (kind === 'registered') note = tm('toolmap.registeredNote');
        else if (kind === 'simulated') note = tm('toolmap.sim.skillExecute');
        else if (kind === 'deterministic') note = tm('toolmap.sim.aiDeterministic');
        else note = tWith('toolmap.gap.unregistered', { name });
        const cls = kind === 'registered' ? 'bg-success-bg text-success border-success/30'
            : kind === 'simulated' || kind === 'deterministic' ? 'bg-info-bg text-info border-info/30'
            : 'bg-warning-bg text-warning border-warning/30';
        return html`<span class="px-1.5 py-0.5 text-[10px] rounded border ${cls}" data-tool-chip data-tool-state=${kind} data-tool-name-state=${kind}
            title=${note} aria-label=${`${name} · ${text} · ${note}`}>${text}</span>`;
    }
    /* ── Render ─────────────────────────────────────────────────────────────── */

    render() {
        return html`
        <saas-sidebar currentPath="/admin/agents"></saas-sidebar>
        <main class="ml-60 min-h-screen bg-surface p-8" role="main" aria-label="Agent Control Center">
            <div class="flex items-center justify-between mb-6">
                <div>
                    <h1 class="text-2xl font-black font-display tracking-tight">Agent Control Center</h1>
                    <p class="text-sm text-ink-2 mt-1">Define, test, and evaluate AI agents with MCP tool access</p>
                </div>
                <div class="flex gap-2">
                    <!-- Connection status indicator -->
                    <div class="flex items-center gap-2 px-3 py-1.5 text-xs border border-line rounded-lg bg-card" role="status" aria-label="WebSocket ${this.wsConnected ? 'connected' : this.wsReconnecting ? 'reconnecting' : 'disconnected'}">
                        <span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:${this.wsConnected ? 'var(--vy-success)' : this.wsReconnecting ? 'var(--vy-warning)' : 'var(--vy-danger)'}"></span>
                        <span class="text-ink-2">${this.wsConnected ? 'Live' : this.wsReconnecting ? 'Reconnecting...' : 'Offline'}</span>
                    </div>
                    <button class="px-4 py-1.5 text-sm font-semibold bg-brand text-on-brand rounded-lg hover:bg-brand-hover transition-colors"
                        aria-label="Create new agent definition" @click=${() => this.openCreateModal()}>+ New Agent</button>
                </div>
            </div>

            <!-- Tab Bar -->
            <div class="flex gap-1 mb-6 bg-card rounded-lg p-1 border border-line w-fit" role="tablist" aria-label="Agent sections">
                ${(['definitions', 'sessions', 'evaluations', 'deployments'] as const).map(t => html`
                <button class="px-4 py-2 text-sm font-semibold rounded-md transition-colors ${this.tab === t ? 'bg-brand text-on-brand' : 'text-ink-2 hover:text-ink'}"
                    role="tab" aria-selected=${this.tab === t}
                    @click=${() => {
                        this.tab = t;
                        if (t === 'evaluations') this.loadEvaluations();
                        if (t === 'deployments') this.loadDeployments();
                    }}>
                    ${t === 'definitions' ? 'Definitions' : t === 'sessions' ? 'Live Sessions' : t === 'evaluations' ? 'Evaluations' : 'Deployments'}
                </button>`)}
            </div>

            ${this.loading ? html`<div class="text-center text-ink-2 py-16" role="status" aria-live="polite">Loading...</div>` : ''}

            <!-- Definitions Tab -->
            ${this.tab === 'definitions' && !this.loading ? this.renderDefinitions() : ''}

            <!-- Live Sessions Tab -->
            ${this.tab === 'sessions' && !this.loading ? this.renderSessions() : ''}

            <!-- Evaluations Tab -->
            ${this.tab === 'evaluations' && !this.loading ? this.renderEvaluations() : ''}

            <!-- Deployments Tab -->
            ${this.tab === 'deployments' && !this.loading ? this.renderDeployments() : ''}

            ${this.saveResult ? html`
            <div class="fixed bottom-6 right-6 px-4 py-3 rounded-xl shadow-lg text-sm font-semibold ${this.saveResult.startsWith('Error') ? 'bg-danger text-on-brand' : 'bg-success text-on-brand'}" style="z-index:var(--vy-zindex-toast)">
                ${this.saveResult}
            </div>` : ''}
        </main>

        ${this.showEditModal ? this.renderEditModal() : ''}
        ${this.showEvalModal ? this.renderEvalModal() : ''}
        ${this.selectedAgent ? this.renderDetailDrawer() : ''}
        `;
    }

    /* ── Edit/Create Modal ──────────────────────────────────────────────────── */

    private renderEditModal() {
        const a = this.editAgent;
        return html`
        <div class="fixed inset-0 flex items-center justify-center" style="z-index:var(--vy-zindex-modal)" role="dialog" aria-modal="true" aria-label="${a.id ? 'Edit Agent' : 'Create Agent'}"
            @keydown=${(e: KeyboardEvent) => { if (e.key === 'Escape') { this.showEditModal = false; } }}>
            <div class="absolute inset-0 bg-ink-default/30" @click=${() => { this.showEditModal = false; }}></div>
            <div class="relative w-full max-w-4xl max-h-[90vh] bg-card rounded-2xl shadow-2xl overflow-hidden flex flex-col" tabindex="-1">
                <!-- Header -->
                <div class="flex items-center justify-between px-6 py-4 border-b border-line">
                    <h2 class="text-lg font-bold">${a.id ? 'Edit Agent' : 'Create Agent'}</h2>
                    <button class="text-ink-2 hover:text-ink text-xl" aria-label="Close dialog" @click=${() => { this.showEditModal = false; }}>✕</button>
                </div>

                <!-- Body -->
                <div class="flex-1 overflow-y-auto p-6 space-y-6">
                    <div class="grid grid-cols-2 gap-6">
                        <!-- Left column: basic info -->
                        <div class="space-y-4">
                            <div>
                                <label class="block text-xs font-medium text-ink-2 mb-1">Name *</label>
                                <input type="text" class="w-full px-3 py-2 text-sm border border-line rounded-lg" placeholder="Sales Analyst" .value=${a.name || ''} @input=${(e: Event) => { this.editAgent = { ...this.editAgent, name: (e.target as HTMLInputElement).value }; }} />
                            </div>
                            <div>
                                <label class="block text-xs font-medium text-ink-2 mb-1">Description</label>
                                <input type="text" class="w-full px-3 py-2 text-sm border border-line rounded-lg" placeholder="Analyzes sales data and generates reports" .value=${a.description || ''} @input=${(e: Event) => { this.editAgent = { ...this.editAgent, description: (e.target as HTMLInputElement).value }; }} />
                            </div>
                            <div data-d02-model-field>
                                <label class="block text-xs font-medium text-ink-2 mb-1">${tm('toolmap.configHome.llmLabel')}</label>
                                <div class="flex items-center gap-2 flex-wrap">
                                    ${this.configIdChip(a.model_name)}
                                    <a class="px-1.5 py-0.5 text-[10px] rounded border bg-surface text-ink-2 border-line hover:bg-line-hover"
                                        href="/admin/settings" data-d02-config-home>${tm('toolmap.configHome.homeChip')}</a>
                                </div>
                                <p class="text-[10px] text-ink-2 mt-1">${tm('toolmap.configHome.note')}</p>
                            </div>
                            <div class="grid grid-cols-2 gap-4">
                                <div>
                                    <label class="block text-xs font-medium text-ink-2 mb-1">Temperature</label>
                                    <input type="number" step="0.05" min="0" max="2" class="w-full px-3 py-2 text-sm border border-line rounded-lg" .value=${String(a.temperature ?? 0.1)} @input=${(e: Event) => { this.editAgent = { ...this.editAgent, temperature: parseFloat((e.target as HTMLInputElement).value) || 0.1 }; }} />
                                </div>
                                <div>
                                    <label class="block text-xs font-medium text-ink-2 mb-1">Max Tokens</label>
                                    <input type="number" step="256" min="256" class="w-full px-3 py-2 text-sm border border-line rounded-lg" .value=${String(a.max_tokens ?? 4096)} @input=${(e: Event) => { this.editAgent = { ...this.editAgent, max_tokens: parseInt((e.target as HTMLInputElement).value) || 4096 }; }} />
                                </div>
                            </div>
                            <div>
                                <label class="block text-xs font-medium text-ink-2 mb-1">Status</label>
                                <select class="w-full px-3 py-2 text-sm border border-line rounded-lg bg-card" .value=${a.status || 'draft'} @change=${(e: Event) => { this.editAgent = { ...this.editAgent, status: (e.target as HTMLSelectElement).value }; }}>
                                    <option value="draft">Draft</option>
                                    <option value="active">Active</option>
                                    <option value="archived">Archived</option>
                                </select>
                            </div>
                        </div>

                        <!-- Right column: system prompt -->
                        <div>
                            <label class="block text-xs font-medium text-ink-2 mb-1">System Prompt</label>
                            <textarea class="w-full px-3 py-2 text-sm border border-line rounded-lg font-mono h-[calc(100%-24px)] resize-none" placeholder="You are a helpful data analyst agent..." .value=${a.system_prompt || ''} @input=${(e: Event) => { this.editAgent = { ...this.editAgent, system_prompt: (e.target as HTMLTextAreaElement).value }; }}></textarea>
                        </div>
                    </div>

                    <!-- Tool Picker (AC-07-001: rows = exactly the
                         GET /mcp-gateway/tools/list payload — never a static/guessed list) -->
                    <div data-tool-picker>
                        <div class="flex items-center justify-between mb-3">
                            <label class="text-xs font-medium text-ink-2">MCP Tools (${(a.tools || []).length} selected${this.toolCatalog ? ` / ${this.toolCatalog.length} total` : ''})</label>
                            <div class="flex gap-2">
                                <input type="text" class="px-2 py-1 text-xs border border-line rounded-md w-48" aria-label="Search MCP tools" placeholder="Search tools..." .value=${this.toolSearch} @input=${(e: Event) => { this.toolSearch = (e.target as HTMLInputElement).value; }} />
                                <select class="px-2 py-1 text-xs border border-line rounded-md bg-card" ?disabled=${this.toolCatalog === null} @change=${(e: Event) => { this.toolCategoryFilter = (e.target as HTMLSelectElement).value; }}>
                                    <option value="">All Categories</option>
                                    ${this.pickerCategories.map(c => html`<option value="${c}">${c}</option>`)}
                                </select>
                            </div>
                        </div>
                        <div class="flex flex-wrap gap-2 mb-2" role="note" aria-label="Tool catalog binding">
                            <span class="px-1.5 py-0.5 text-[10px] rounded border bg-success-bg text-success border-success/30" data-tool-resolved>${tm('toolmap.gap.staticCatalog')}</span>
                        </div>
                        ${this.toolCatalogState === 'unavailable' ? html`
                        <!-- Fail-closed (AC-07-001): reason + retry, never a guessed tool list. -->
                        <div class="p-4 border border-warning/30 rounded-lg" role="alert" data-tool-catalog-unavailable>
                            <div class="flex items-center gap-2 flex-wrap">
                                <span class="px-1.5 py-0.5 text-[10px] rounded border bg-warning-bg text-warning border-warning/30" data-tool-state="unavailable">${CHIP_TEXT.unavailable}</span>
                                <span class="text-xs text-ink">${tm('toolmap.catalogUnavailable')}</span>
                            </div>
                            ${this.toolCatalogError ? html`<p class="text-xs font-mono text-danger mt-1" data-tool-failreason>${this.toolCatalogError}</p>` : ''}
                            <button class="mt-2 px-3 py-1.5 text-xs border border-line rounded-lg bg-card hover:bg-card-hover" data-tool-retry @click=${() => this.loadToolCatalog()}>↻ ${tm('toolmap.playground.retry')}</button>
                        </div>` : this.toolCatalogState === 'loading' ? html`
                        <div class="p-4 text-xs text-ink-2" role="status">Loading…</div>` : html`
                        <div class="border border-line rounded-lg max-h-56 overflow-y-auto divide-y divide-line">
                            ${this.filteredTools.map(t => {
                                const checked = (a.tools || []).includes(t.name);
                                return html`
                                <label class="flex items-center gap-3 px-4 py-2 hover:bg-card-hover cursor-pointer">
                                    <input type="checkbox" class="rounded border-line-hover" .checked=${checked} @change=${() => this.toggleTool(t.name)} />
                                    <div class="flex-1 min-w-0">
                                        <div class="flex items-center gap-2">
                                            <span class="text-xs font-mono font-semibold" data-tool-name=${t.name}>${t.name}</span>
                                            <span class="px-1.5 py-0.5 text-[10px] rounded bg-surface text-ink-2">${t.category}</span>
                                            ${this._toolChip(t.name)}
                                        </div>
                                        <div class="text-xs text-ink-2 truncate">${t.description}</div>
                                    </div>
                                </label>`;
                            })}
                        </div>`}
                    </div>

                    <!-- Guardrails -->
                    <div>
                        <label class="block text-xs font-medium text-ink-2 mb-2">Guardrails (JSON)</label>
                        <textarea class="w-full px-3 py-2 text-sm border border-line rounded-lg font-mono h-28 resize-none" .value=${JSON.stringify(a.guardrails || {}, null, 2)} @input=${(e: Event) => {
                            try {
                                const val = JSON.parse((e.target as HTMLTextAreaElement).value);
                                this.editAgent = { ...this.editAgent, guardrails: val };
                            } catch { /* ignore parse errors while typing */ }
                        }}></textarea>
                        <p class="text-[10px] text-ink-2 mt-1">max_queries_per_session, blocked_tables, max_sql_rows, blocked_tools, require_approval, cost_limit_usd</p>
                    </div>
                </div>

                <!-- Footer -->
                <div class="flex items-center justify-between px-6 py-4 border-t border-line bg-surface">
                    <span class="text-xs text-ink-2">${this.saveResult}</span>
                    <div class="flex gap-2">
                        <button class="px-4 py-2 text-sm border border-line rounded-lg bg-card hover:bg-card-hover" @click=${() => { this.showEditModal = false; }}>Cancel</button>
                        <button class="px-4 py-2 text-sm font-semibold bg-brand text-on-brand rounded-lg hover:bg-brand-hover transition-colors ${this.saving ? 'opacity-50' : ''}" ?disabled=${this.saving} @click=${() => this.saveAgent()}>
                            ${this.saving ? 'Saving...' : a.id ? 'Update Agent' : 'Create Agent'}
                        </button>
                    </div>
                </div>
            </div>
        </div>`;
    }

    /* ── Evaluation Modal ───────────────────────────────────────────────────── */

    private renderEvalModal() {
        return html`
        <div class="fixed inset-0 flex items-center justify-center" style="z-index:var(--vy-zindex-modal)" role="dialog" aria-modal="true" aria-label="Create evaluation"
            @keydown=${(e: KeyboardEvent) => { if (e.key === 'Escape') { this.showEvalModal = false; } }}>
            <div class="absolute inset-0 bg-ink-default/30" @click=${() => { this.showEvalModal = false; }}></div>
            <div class="relative w-full max-w-2xl bg-card rounded-2xl shadow-2xl overflow-hidden" tabindex="-1">
                <div class="flex items-center justify-between px-6 py-4 border-b border-line">
                    <h2 class="text-lg font-bold">Create Evaluation</h2>
                    <button class="text-ink-2 hover:text-ink text-xl" aria-label="Close dialog" @click=${() => { this.showEvalModal = false; }}>✕</button>
                </div>
                <div class="p-6 space-y-4">
                    <div>
                        <label class="block text-xs font-medium text-ink-2 mb-1">Agent</label>
                        <select class="w-full px-3 py-2 text-sm border border-line rounded-lg bg-card" .value=${this.evalAgentId} @change=${(e: Event) => { this.evalAgentId = (e.target as HTMLSelectElement).value; }}>
                            ${this.agents.map(a => html`<option value="${a.id}">${a.name}</option>`)}
                        </select>
                    </div>
                    <div>
                        <label class="block text-xs font-medium text-ink-2 mb-1">Evaluation Name</label>
                        <input type="text" class="w-full px-3 py-2 text-sm border border-line rounded-lg" placeholder="smoke-test-v1" .value=${this.evalName} @input=${(e: Event) => { this.evalName = (e.target as HTMLInputElement).value; }} />
                    </div>
                    <div>
                        <label class="block text-xs font-medium text-ink-2 mb-1">Test Cases (JSON array or one query per line)</label>
                        <textarea class="w-full px-3 py-2 text-sm border border-line rounded-lg font-mono h-40 resize-none" placeholder=${`[\n  {"input": "How many customers signed up last month?", "expected": "Should query customers table"},\n  {"input": "Show top 10 products by revenue", "expected": "Should query products with ORDER BY"}\n]`} .value=${this.evalTestCases} @input=${(e: Event) => { this.evalTestCases = (e.target as HTMLTextAreaElement).value; }}></textarea>
                    </div>
                </div>
                <div class="flex justify-end gap-2 px-6 py-4 border-t border-line bg-surface">
                    <button class="px-4 py-2 text-sm border border-line rounded-lg bg-card hover:bg-card-hover" @click=${() => { this.showEvalModal = false; }}>Cancel</button>
                    <button class="px-4 py-2 text-sm font-semibold bg-brand text-on-brand rounded-lg hover:bg-brand-hover transition-colors ${this.creatingEval ? 'opacity-50' : ''}" ?disabled=${this.creatingEval} @click=${() => this.createEvaluation()}>
                        ${this.creatingEval ? 'Creating...' : 'Create Evaluation'}
                    </button>
                </div>
            </div>
        </div>`;
    }

    /* ── Detail Drawer ──────────────────────────────────────────────────────── */

    private renderDetailDrawer() {
        const a = this.selectedAgent!;
        return html`
        <div class="fixed inset-0 flex justify-end" style="z-index:var(--vy-zindex-overlay)" role="dialog" aria-modal="true" aria-label="Agent detail: ${a.name}"
            @keydown=${(e: KeyboardEvent) => { if (e.key === 'Escape') { this.selectedAgent = null; } }}>
            <div class="absolute inset-0 bg-ink-default/20" @click=${() => { this.selectedAgent = null; }}></div>
            <div class="relative w-[520px] bg-card h-full overflow-y-auto shadow-2xl border-l border-line" tabindex="-1">
                <div class="sticky top-0 bg-card border-b border-line px-6 py-4 flex items-center justify-between" style="z-index:var(--vy-zindex-sticky)">
                    <div>
                        <h2 class="font-bold text-lg">${a.name}</h2>
                        <div class="flex items-center gap-2 mt-1">
                            ${this.statusBadge(a.status)}
                            ${this.configIdChip(a.model_name)}
                        </div>
                    </div>
                    <button class="text-ink-2 hover:text-ink" aria-label="Close agent detail" @click=${() => { this.selectedAgent = null; }}>✕</button>
                </div>
                <div class="p-6 space-y-6">
                    ${a.description ? html`
                    <div>
                        <h4 class="text-xs font-semibold text-ink-2 uppercase mb-1">Description</h4>
                        <p class="text-sm text-ink">${a.description}</p>
                    </div>` : ''}

                    <div class="grid grid-cols-2 gap-4">
                        <div><span class="text-xs text-ink-2">${tm('toolmap.configHome.llmLabel')}</span><div class="font-semibold text-sm">${this.configIdChip(a.model_name)}</div></div>
                        <div><span class="text-xs text-ink-2">Temperature</span><div class="font-semibold text-sm">${a.temperature}</div></div>
                        <div><span class="text-xs text-ink-2">Max Tokens</span><div class="font-semibold text-sm">${a.max_tokens?.toLocaleString()}</div></div>
                        <div><span class="text-xs text-ink-2">Created</span><div class="text-sm">${new Date(a.created_at).toLocaleString()}</div></div>
                    </div>

                    <div>
                        <h4 class="text-xs font-semibold text-ink-2 uppercase mb-2">System Prompt</h4>
                        <pre class="p-3 bg-surface rounded-lg text-xs font-mono overflow-auto max-h-40 whitespace-pre-wrap">${a.system_prompt}</pre>
                    </div>

                    <div>
                        <h4 class="text-xs font-semibold text-ink-2 uppercase mb-2">Tools (${(a.tools || []).length})</h4>
                        <div class="flex flex-wrap gap-1.5">
                            ${(a.tools || []).map(t => html`
                            <span class="px-2 py-0.5 text-xs bg-info-bg text-info rounded border border-info/30 font-mono">${t}</span>`)}
                        </div>
                    </div>

                    ${a.guardrails && Object.keys(a.guardrails).length > 0 ? html`
                    <div>
                        <h4 class="text-xs font-semibold text-ink-2 uppercase mb-2">Guardrails</h4>
                        <pre class="p-3 bg-surface rounded-lg text-xs font-mono overflow-auto max-h-32">${JSON.stringify(a.guardrails, null, 2)}</pre>
                    </div>` : ''}

                    ${a.evaluations && a.evaluations.length > 0 ? html`
                    <div>
                        <h4 class="text-xs font-semibold text-ink-2 uppercase mb-2">Evaluations (${a.evaluations.length})</h4>
                        <div class="space-y-2">
                            ${a.evaluations.map(e => html`
                            <div class="flex items-center justify-between p-3 bg-surface rounded-lg">
                                <div>
                                    <div class="text-sm font-semibold">${e.name}</div>
                                    <div class="text-xs text-ink-2">${e.run_count} runs</div>
                                </div>
                                <div class="flex items-center gap-3">
                                    ${this.scoreBar(e.overall_score)}
                                    ${this.statusBadge(e.status)}
                                </div>
                            </div>`)}
                        </div>
                    </div>` : ''}

                    <div class="flex gap-2 pt-4 border-t border-line">
                        <button class="px-4 py-2 text-sm font-semibold bg-brand text-on-brand rounded-lg hover:bg-brand-hover transition-colors" aria-label="Edit agent ${a.name}" @click=${() => { this.openEditModal(a); }}>Edit Agent</button>
                        <button class="px-4 py-2 text-sm font-semibold text-danger border border-danger/30 rounded-lg hover:bg-danger-bg" aria-label="Delete agent ${a.name}" @click=${() => { this.deleteAgent(a.id); }}>Delete</button>
                    </div>
                </div>
            </div>
        </div>`;
    }
}
