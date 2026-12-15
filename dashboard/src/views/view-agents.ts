import { LitElement, html } from 'lit';
import { customElement, state } from 'lit/decorators.js';
import { api } from '../lib/api';
import { getToken } from '../lib/api';
import '../components/saas-sidebar';

import { MCP_TOOLS, MODEL_OPTIONS, TOOL_CATEGORIES } from './view-agents-types';
import { ViewAgentsTabs } from './view-agents-tabs';
/* ── Component ─────────────────────────────────────────────────────────────── */

@customElement('view-agents')
export class ViewAgents extends ViewAgentsTabs {
    /* ── Render ─────────────────────────────────────────────────────────────── */

    render() {
        return html`
        <saas-sidebar currentPath="/admin/agents"></saas-sidebar>
        <main class="ml-60 min-h-screen bg-gray-50 p-8" role="main" aria-label="Agent Control Center">
            <div class="flex items-center justify-between mb-6">
                <div>
                    <h1 class="text-2xl font-black font-display tracking-tight">Agent Control Center</h1>
                    <p class="text-sm text-gray-500 mt-1">Define, test, and evaluate AI agents with MCP tool access</p>
                </div>
                <div class="flex gap-2">
                    <!-- Connection status indicator -->
                    <div class="flex items-center gap-2 px-3 py-1.5 text-xs border border-gray-200 rounded-lg bg-white" role="status" aria-label="WebSocket ${this.wsConnected ? 'connected' : this.wsReconnecting ? 'reconnecting' : 'disconnected'}">
                        <span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:${this.wsConnected ? '#22c55e' : this.wsReconnecting ? '#eab308' : '#ef4444'}"></span>
                        <span class="text-gray-500">${this.wsConnected ? 'Live' : this.wsReconnecting ? 'Reconnecting...' : 'Offline'}</span>
                    </div>
                    <button class="px-4 py-1.5 text-sm font-semibold bg-brand text-white rounded-lg hover:bg-black transition-colors"
                        aria-label="Create new agent definition" @click=${() => this.openCreateModal()}>+ New Agent</button>
                </div>
            </div>

            <!-- Tab Bar -->
            <div class="flex gap-1 mb-6 bg-white rounded-lg p-1 border border-gray-100 w-fit" role="tablist" aria-label="Agent sections">
                ${(['definitions', 'sessions', 'evaluations', 'deployments'] as const).map(t => html`
                <button class="px-4 py-2 text-sm font-semibold rounded-md transition-colors ${this.tab === t ? 'bg-brand text-white' : 'text-gray-500 hover:text-ink'}"
                    role="tab" aria-selected=${this.tab === t}
                    @click=${() => {
                        this.tab = t;
                        if (t === 'evaluations') this.loadEvaluations();
                        if (t === 'deployments') this.loadDeployments();
                    }}>
                    ${t === 'definitions' ? 'Definitions' : t === 'sessions' ? 'Live Sessions' : t === 'evaluations' ? 'Evaluations' : 'Deployments'}
                </button>`)}
            </div>

            ${this.loading ? html`<div class="text-center text-gray-500 py-16" role="status" aria-live="polite">Loading...</div>` : ''}

            <!-- Definitions Tab -->
            ${this.tab === 'definitions' && !this.loading ? this.renderDefinitions() : ''}

            <!-- Live Sessions Tab -->
            ${this.tab === 'sessions' && !this.loading ? this.renderSessions() : ''}

            <!-- Evaluations Tab -->
            ${this.tab === 'evaluations' && !this.loading ? this.renderEvaluations() : ''}

            <!-- Deployments Tab -->
            ${this.tab === 'deployments' && !this.loading ? this.renderDeployments() : ''}

            ${this.saveResult ? html`
            <div class="fixed bottom-6 right-6 px-4 py-3 rounded-xl shadow-lg text-sm font-semibold z-50 ${this.saveResult.startsWith('Error') ? 'bg-red-600 text-white' : 'bg-green-600 text-white'}">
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
        <div class="fixed inset-0 z-50 flex items-center justify-center" role="dialog" aria-modal="true" aria-label="${a.id ? 'Edit Agent' : 'Create Agent'}"
            @keydown=${(e: KeyboardEvent) => { if (e.key === 'Escape') { this.showEditModal = false; } }}>
            <div class="absolute inset-0 bg-black/30" @click=${() => { this.showEditModal = false; }}></div>
            <div class="relative w-full max-w-4xl max-h-[90vh] bg-white rounded-2xl shadow-2xl overflow-hidden flex flex-col" tabindex="-1">
                <!-- Header -->
                <div class="flex items-center justify-between px-6 py-4 border-b border-gray-100">
                    <h2 class="text-lg font-bold">${a.id ? 'Edit Agent' : 'Create Agent'}</h2>
                    <button class="text-gray-500 hover:text-ink text-xl" aria-label="Close dialog" @click=${() => { this.showEditModal = false; }}>✕</button>
                </div>

                <!-- Body -->
                <div class="flex-1 overflow-y-auto p-6 space-y-6">
                    <div class="grid grid-cols-2 gap-6">
                        <!-- Left column: basic info -->
                        <div class="space-y-4">
                            <div>
                                <label class="block text-xs font-medium text-gray-500 mb-1">Name *</label>
                                <input type="text" class="w-full px-3 py-2 text-sm border border-gray-200 rounded-lg" placeholder="Sales Analyst" .value=${a.name || ''} @input=${(e: Event) => { this.editAgent = { ...this.editAgent, name: (e.target as HTMLInputElement).value }; }} />
                            </div>
                            <div>
                                <label class="block text-xs font-medium text-gray-500 mb-1">Description</label>
                                <input type="text" class="w-full px-3 py-2 text-sm border border-gray-200 rounded-lg" placeholder="Analyzes sales data and generates reports" .value=${a.description || ''} @input=${(e: Event) => { this.editAgent = { ...this.editAgent, description: (e.target as HTMLInputElement).value }; }} />
                            </div>
                            <div>
                                <label class="block text-xs font-medium text-gray-500 mb-1">Model</label>
                                <select class="w-full px-3 py-2 text-sm border border-gray-200 rounded-lg bg-white" @change=${(e: Event) => {
                                    const idx = (e.target as HTMLSelectElement).selectedIndex;
                                    const opt = MODEL_OPTIONS[idx];
                                    if (opt) this.editAgent = { ...this.editAgent, model_provider: opt.provider, model_name: opt.name };
                                }}>
                                    ${MODEL_OPTIONS.map((m, i) => html`
                                    <option value="${m.name}" ?selected=${m.name === a.model_name}>${m.label}</option>`)}
                                </select>
                            </div>
                            <div class="grid grid-cols-2 gap-4">
                                <div>
                                    <label class="block text-xs font-medium text-gray-500 mb-1">Temperature</label>
                                    <input type="number" step="0.05" min="0" max="2" class="w-full px-3 py-2 text-sm border border-gray-200 rounded-lg" .value=${String(a.temperature ?? 0.1)} @input=${(e: Event) => { this.editAgent = { ...this.editAgent, temperature: parseFloat((e.target as HTMLInputElement).value) || 0.1 }; }} />
                                </div>
                                <div>
                                    <label class="block text-xs font-medium text-gray-500 mb-1">Max Tokens</label>
                                    <input type="number" step="256" min="256" class="w-full px-3 py-2 text-sm border border-gray-200 rounded-lg" .value=${String(a.max_tokens ?? 4096)} @input=${(e: Event) => { this.editAgent = { ...this.editAgent, max_tokens: parseInt((e.target as HTMLInputElement).value) || 4096 }; }} />
                                </div>
                            </div>
                            <div>
                                <label class="block text-xs font-medium text-gray-500 mb-1">Status</label>
                                <select class="w-full px-3 py-2 text-sm border border-gray-200 rounded-lg bg-white" .value=${a.status || 'draft'} @change=${(e: Event) => { this.editAgent = { ...this.editAgent, status: (e.target as HTMLSelectElement).value }; }}>
                                    <option value="draft">Draft</option>
                                    <option value="active">Active</option>
                                    <option value="archived">Archived</option>
                                </select>
                            </div>
                        </div>

                        <!-- Right column: system prompt -->
                        <div>
                            <label class="block text-xs font-medium text-gray-500 mb-1">System Prompt</label>
                            <textarea class="w-full px-3 py-2 text-sm border border-gray-200 rounded-lg font-mono h-[calc(100%-24px)] resize-none" placeholder="You are a helpful data analyst agent..." .value=${a.system_prompt || ''} @input=${(e: Event) => { this.editAgent = { ...this.editAgent, system_prompt: (e.target as HTMLTextAreaElement).value }; }}></textarea>
                        </div>
                    </div>

                    <!-- Tool Picker -->
                    <div>
                        <div class="flex items-center justify-between mb-3">
                            <label class="text-xs font-medium text-gray-500">MCP Tools (${(a.tools || []).length} selected / ${MCP_TOOLS.length} total)</label>
                            <div class="flex gap-2">
                                <input type="text" class="px-2 py-1 text-xs border border-gray-200 rounded-md w-48" aria-label="Search MCP tools" placeholder="Search tools..." .value=${this.toolSearch} @input=${(e: Event) => { this.toolSearch = (e.target as HTMLInputElement).value; }} />
                                <select class="px-2 py-1 text-xs border border-gray-200 rounded-md bg-white" @change=${(e: Event) => { this.toolCategoryFilter = (e.target as HTMLSelectElement).value; }}>
                                    <option value="">All Categories</option>
                                    ${TOOL_CATEGORIES.map(c => html`<option value="${c}">${c}</option>`)}
                                </select>
                            </div>
                        </div>
                        <div class="border border-gray-200 rounded-lg max-h-56 overflow-y-auto divide-y divide-gray-50">
                            ${this.filteredTools.map(t => {
                                const checked = (a.tools || []).includes(t.name);
                                return html`
                                <label class="flex items-center gap-3 px-4 py-2 hover:bg-gray-50 cursor-pointer">
                                    <input type="checkbox" class="rounded border-gray-300" .checked=${checked} @change=${() => this.toggleTool(t.name)} />
                                    <div class="flex-1 min-w-0">
                                        <div class="flex items-center gap-2">
                                            <span class="text-xs font-mono font-semibold">${t.name}</span>
                                            <span class="px-1.5 py-0.5 text-[10px] rounded bg-gray-100 text-gray-500">${t.category}</span>
                                        </div>
                                        <div class="text-xs text-gray-500 truncate">${t.description}</div>
                                    </div>
                                </label>`;
                            })}
                        </div>
                    </div>

                    <!-- Guardrails -->
                    <div>
                        <label class="block text-xs font-medium text-gray-500 mb-2">Guardrails (JSON)</label>
                        <textarea class="w-full px-3 py-2 text-sm border border-gray-200 rounded-lg font-mono h-28 resize-none" .value=${JSON.stringify(a.guardrails || {}, null, 2)} @input=${(e: Event) => {
                            try {
                                const val = JSON.parse((e.target as HTMLTextAreaElement).value);
                                this.editAgent = { ...this.editAgent, guardrails: val };
                            } catch { /* ignore parse errors while typing */ }
                        }}></textarea>
                        <p class="text-[10px] text-gray-500 mt-1">max_queries_per_session, blocked_tables, max_sql_rows, blocked_tools, require_approval, cost_limit_usd</p>
                    </div>
                </div>

                <!-- Footer -->
                <div class="flex items-center justify-between px-6 py-4 border-t border-gray-100 bg-gray-50">
                    <span class="text-xs text-gray-500">${this.saveResult}</span>
                    <div class="flex gap-2">
                        <button class="px-4 py-2 text-sm border border-gray-200 rounded-lg bg-white hover:bg-gray-50" @click=${() => { this.showEditModal = false; }}>Cancel</button>
                        <button class="px-4 py-2 text-sm font-semibold bg-brand text-white rounded-lg hover:bg-black transition-colors ${this.saving ? 'opacity-50' : ''}" ?disabled=${this.saving} @click=${() => this.saveAgent()}>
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
        <div class="fixed inset-0 z-50 flex items-center justify-center" role="dialog" aria-modal="true" aria-label="Create evaluation"
            @keydown=${(e: KeyboardEvent) => { if (e.key === 'Escape') { this.showEvalModal = false; } }}>
            <div class="absolute inset-0 bg-black/30" @click=${() => { this.showEvalModal = false; }}></div>
            <div class="relative w-full max-w-2xl bg-white rounded-2xl shadow-2xl overflow-hidden" tabindex="-1">
                <div class="flex items-center justify-between px-6 py-4 border-b border-gray-100">
                    <h2 class="text-lg font-bold">Create Evaluation</h2>
                    <button class="text-gray-500 hover:text-ink text-xl" aria-label="Close dialog" @click=${() => { this.showEvalModal = false; }}>✕</button>
                </div>
                <div class="p-6 space-y-4">
                    <div>
                        <label class="block text-xs font-medium text-gray-500 mb-1">Agent</label>
                        <select class="w-full px-3 py-2 text-sm border border-gray-200 rounded-lg bg-white" .value=${this.evalAgentId} @change=${(e: Event) => { this.evalAgentId = (e.target as HTMLSelectElement).value; }}>
                            ${this.agents.map(a => html`<option value="${a.id}">${a.name}</option>`)}
                        </select>
                    </div>
                    <div>
                        <label class="block text-xs font-medium text-gray-500 mb-1">Evaluation Name</label>
                        <input type="text" class="w-full px-3 py-2 text-sm border border-gray-200 rounded-lg" placeholder="smoke-test-v1" .value=${this.evalName} @input=${(e: Event) => { this.evalName = (e.target as HTMLInputElement).value; }} />
                    </div>
                    <div>
                        <label class="block text-xs font-medium text-gray-500 mb-1">Test Cases (JSON array or one query per line)</label>
                        <textarea class="w-full px-3 py-2 text-sm border border-gray-200 rounded-lg font-mono h-40 resize-none" placeholder=${`[\n  {"input": "How many customers signed up last month?", "expected": "Should query customers table"},\n  {"input": "Show top 10 products by revenue", "expected": "Should query products with ORDER BY"}\n]`} .value=${this.evalTestCases} @input=${(e: Event) => { this.evalTestCases = (e.target as HTMLTextAreaElement).value; }}></textarea>
                    </div>
                </div>
                <div class="flex justify-end gap-2 px-6 py-4 border-t border-gray-100 bg-gray-50">
                    <button class="px-4 py-2 text-sm border border-gray-200 rounded-lg bg-white hover:bg-gray-50" @click=${() => { this.showEvalModal = false; }}>Cancel</button>
                    <button class="px-4 py-2 text-sm font-semibold bg-brand text-white rounded-lg hover:bg-black transition-colors ${this.creatingEval ? 'opacity-50' : ''}" ?disabled=${this.creatingEval} @click=${() => this.createEvaluation()}>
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
        <div class="fixed inset-0 z-50 flex justify-end" role="dialog" aria-modal="true" aria-label="Agent detail: ${a.name}"
            @keydown=${(e: KeyboardEvent) => { if (e.key === 'Escape') { this.selectedAgent = null; } }}>
            <div class="absolute inset-0 bg-black/20" @click=${() => { this.selectedAgent = null; }}></div>
            <div class="relative w-[520px] bg-white h-full overflow-y-auto shadow-2xl border-l border-gray-200" tabindex="-1">
                <div class="sticky top-0 bg-white border-b border-gray-100 px-6 py-4 flex items-center justify-between z-10">
                    <div>
                        <h2 class="font-bold text-lg">${a.name}</h2>
                        <div class="flex items-center gap-2 mt-1">
                            ${this.statusBadge(a.status)}
                            <span class="text-xs text-gray-500 font-mono">${a.model_name}</span>
                        </div>
                    </div>
                    <button class="text-gray-500 hover:text-ink" aria-label="Close agent detail" @click=${() => { this.selectedAgent = null; }}>✕</button>
                </div>
                <div class="p-6 space-y-6">
                    ${a.description ? html`
                    <div>
                        <h4 class="text-xs font-semibold text-gray-500 uppercase mb-1">Description</h4>
                        <p class="text-sm text-gray-700">${a.description}</p>
                    </div>` : ''}

                    <div class="grid grid-cols-2 gap-4">
                        <div><span class="text-xs text-gray-500">Provider</span><div class="font-semibold text-sm">${a.model_provider}</div></div>
                        <div><span class="text-xs text-gray-500">Temperature</span><div class="font-semibold text-sm">${a.temperature}</div></div>
                        <div><span class="text-xs text-gray-500">Max Tokens</span><div class="font-semibold text-sm">${a.max_tokens?.toLocaleString()}</div></div>
                        <div><span class="text-xs text-gray-500">Created</span><div class="text-sm">${new Date(a.created_at).toLocaleString()}</div></div>
                    </div>

                    <div>
                        <h4 class="text-xs font-semibold text-gray-500 uppercase mb-2">System Prompt</h4>
                        <pre class="p-3 bg-gray-50 rounded-lg text-xs font-mono overflow-auto max-h-40 whitespace-pre-wrap">${a.system_prompt}</pre>
                    </div>

                    <div>
                        <h4 class="text-xs font-semibold text-gray-500 uppercase mb-2">Tools (${(a.tools || []).length})</h4>
                        <div class="flex flex-wrap gap-1.5">
                            ${(a.tools || []).map(t => html`
                            <span class="px-2 py-0.5 text-xs bg-blue-50 text-blue-700 rounded border border-blue-200 font-mono">${t}</span>`)}
                        </div>
                    </div>

                    ${a.guardrails && Object.keys(a.guardrails).length > 0 ? html`
                    <div>
                        <h4 class="text-xs font-semibold text-gray-500 uppercase mb-2">Guardrails</h4>
                        <pre class="p-3 bg-gray-50 rounded-lg text-xs font-mono overflow-auto max-h-32">${JSON.stringify(a.guardrails, null, 2)}</pre>
                    </div>` : ''}

                    ${a.evaluations && a.evaluations.length > 0 ? html`
                    <div>
                        <h4 class="text-xs font-semibold text-gray-500 uppercase mb-2">Evaluations (${a.evaluations.length})</h4>
                        <div class="space-y-2">
                            ${a.evaluations.map(e => html`
                            <div class="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                                <div>
                                    <div class="text-sm font-semibold">${e.name}</div>
                                    <div class="text-xs text-gray-500">${e.run_count} runs</div>
                                </div>
                                <div class="flex items-center gap-3">
                                    ${this.scoreBar(e.overall_score)}
                                    ${this.statusBadge(e.status)}
                                </div>
                            </div>`)}
                        </div>
                    </div>` : ''}

                    <div class="flex gap-2 pt-4 border-t border-gray-100">
                        <button class="px-4 py-2 text-sm font-semibold bg-brand text-white rounded-lg hover:bg-black transition-colors" aria-label="Edit agent ${a.name}" @click=${() => { this.openEditModal(a); }}>Edit Agent</button>
                        <button class="px-4 py-2 text-sm font-semibold text-red-600 border border-red-200 rounded-lg hover:bg-red-50" aria-label="Delete agent ${a.name}" @click=${() => { this.deleteAgent(a.id); }}>Delete</button>
                    </div>
                </div>
            </div>
        </div>`;
    }
}
