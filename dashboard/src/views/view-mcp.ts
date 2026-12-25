import { LitElement, html } from 'lit';
import { customElement, state } from 'lit/decorators.js';
import { api } from '../lib/api';
import { parseGatewayCatalog, resolveTool, CHIP_TEXT, SIMULATED_TOOL_BEHAVIOUR, type ToolChipKind } from '../lib/tool-map';
import { t as tm, tWith } from '../components/gateway/tool-map-strings';
import { t as vt, tWith as vtWith, viewMcpCategoryKeys } from './view-mcp-strings';
import '../components/saas-sidebar';

/* ── Types ─────────────────────────────────────────────────────────────────── */

interface McpTool {
    name: string;
    category: string;
    description: string;
    params: Record<string, unknown>;
}

/** One `tools/list` entry — the gateway payload shape (`to_mcp_tool`). */
interface GatewayToolEntry {
    name: string;
    description?: string;
    inputSchema?: Record<string, unknown>;
}

/**
 * `POST /mcp-gateway/tools/call` response — `InvokeResult.as_dict()` verbatim.
 * The UI renders the gateway's own status/reasons/receipts (honesty law:
 * receipts-or-it-did-not-happen) and NEVER a guessed tool result.
 */
interface GatewayInvokeResult {
    tool: string;
    status: string;
    outcome?: string;
    result?: unknown;
    required_permission?: string;
    reasons?: string[];
    policy_refs?: string[];
    error_type?: string | null;
    error_message?: string | null;
    receipt_id?: string | null;
    audit_id?: string | null;
}

interface ToolResult {
    success: boolean;
    data: unknown;
    duration_ms: number;
    timestamp: string;
    /** Gateway honesty fields (rendered fail-closed with reason + retry). */
    status?: string;
    required_permission?: string;
    reasons?: string[];
    receipt_id?: string | null;
    audit_id?: string | null;
    error_type?: string | null;
}

/**
 * Display grouping derived from the tool-name family — presentation only,
 * never a tool fact. Rows themselves come from the live gateway payload.
 */
function categoryFor(name: string): string {
    if (name.startsWith('voyant.kpi_templates') || name.startsWith('voyant.jobs')) return 'Streaming';
    if (name.startsWith('voyant.ontology')) return 'Ontology';
    if (name.startsWith('scrape.') || name.startsWith('voyant.scraper') || name.startsWith('voyant.templates')) return 'Scraper';
    if (name.startsWith('voyant.quotas') || name.startsWith('voyant.preset') || name.startsWith('voyant.governance')) return 'Governance';
    if (name.startsWith('voyant.sql') || name.startsWith('voyant.tables') || name.startsWith('voyant.search') || name.startsWith('voyant.kpi')) return 'Data Ops';
    if (name.startsWith('voyant.sources') || name.startsWith('voyant.discover') || name.startsWith('voyant.connect') || name.startsWith('voyant.lineage')) return 'Catalog';
    if (name.startsWith('voyant.ingest') || name.startsWith('voyant.profile') || name.startsWith('voyant.quality') || name.startsWith('voyant.analyze') || name.startsWith('voyant.status') || name.startsWith('voyant.artifact') || name.startsWith('voyant.vector')) return 'ML';
    return 'Other';
}

const TOOL_CATEGORIES = ['Data Ops', 'Catalog', 'Scraper', 'Ontology', 'Governance', 'ML', 'Streaming'];

const CATEGORY_ICONS: Record<string, string> = {
    'Data Ops': '⚡',
    'Catalog': '📚',
    'Scraper': '🕷️',
    'Ontology': '🧬',
    'Governance': '🛡️',
    'ML': '🤖',
    'Streaming': '📡',
};

/* ── Component ─────────────────────────────────────────────────────────────── */

@customElement('view-mcp')
export class ViewMcp extends LitElement {
    @state() selectedCategory = '';
    @state() selectedTool: McpTool | null = null;
    @state() searchQuery = '';
    /** Rows = exactly the live gateway payload (AC-07-001) — never a static catalog. */
    @state() tools: McpTool[] = [];

    /**
     * Catalog load state — the surface's truth whenever the list comes back
     * empty (AC-13-002 silent-empty-list law): an empty list is a DEFECT unless
     * the surface says WHY it is empty. `unavailable` is the fail-closed error
     * state: reason + `↻ reintentar` + zero rows — never a bare `tools = []`
     * that would read as "this caller has zero tools", a guessed permission.
     * Same vocabulary as the shared picker loader (`view-agents-base.ts`).
     */
    @state() toolCatalogState: 'loading' | 'ready' | 'unavailable' = 'loading';
    @state() toolCatalogError = '';

    // Test panel
    @state() paramValues: Record<string, unknown> = {};
    @state() paramJson = '';
    @state() running = false;
    @state() result: ToolResult | null = null;
    @state() resultHistory: ToolResult[] = [];

    /** Live gateway catalog (PLAN-M3-01): name-registration truth, fail-closed. */
    @state() private _catalog: Set<string> | null = null;

    createRenderRoot() { return this; }

    async connectedCallback() {
        super.connectedCallback();
        await this._loadGatewayCatalog();
    }

    /**
     * AC-07-001 re-point (RFP-S07-006 · 07 §4 marker 1): discovery binds the
     * REAL gateway only — `GET /mcp-gateway/tools/list`, the permission-filtered
     * payload. Rows render exactly this payload: a tool the gateway denies
     * never appears (not greyed, not counted — AC-07-001). Unreachable or
     * malformed payload fails CLOSED: zero rows, `unavailable` state — never a
     * static fallback list.
     */
    private async _loadGatewayCatalog() {
        this.toolCatalogState = 'loading';
        try {
            const payload = await api.get<{ tools?: GatewayToolEntry[] }>('/mcp-gateway/tools/list');
            const names = parseGatewayCatalog(payload);
            if (names === null) throw new Error(vt('mcp.badPayloadShape'));
            this._catalog = names;
            this.tools = (payload.tools ?? []).map((entry) => ({
                name: entry.name,
                category: categoryFor(entry.name),
                description: entry.description ?? '',
                params: entry.inputSchema ?? { type: 'object', properties: {} },
            }));
            this.toolCatalogError = '';
            this.toolCatalogState = 'ready';
        } catch (err) {
            // AC-13-002 + AC-07-001 fail-closed: the ERROR STATE is the surface's
            // truth — reason + retry + zero rows. Never a silent `tools = []`:
            // a bare empty list reads as "this caller has zero tools", i.e. a
            // guessed permission state.
            this._catalog = null;
            this.tools = [];
            this.toolCatalogError = err instanceof Error ? err.message : String(err);
            this.toolCatalogState = 'unavailable';
        }
    }

    private get categoryOrder(): string[] {
        const present = new Set(this.tools.map(t => t.category));
        return [...TOOL_CATEGORIES.filter(c => present.has(c)), ...[...present].filter(c => !TOOL_CATEGORIES.includes(c))];
    }

    private get categoryTree(): Record<string, McpTool[]> {
        const tree: Record<string, McpTool[]> = {};
        for (const cat of this.categoryOrder) {
            tree[cat] = this.tools.filter(t => t.category === cat);
        }
        return tree;
    }

    private get filteredTools(): McpTool[] {
        let tools = this.selectedCategory
            ? this.tools.filter(t => t.category === this.selectedCategory)
            : this.tools;
        if (this.searchQuery) {
            const q = this.searchQuery.toLowerCase();
            tools = tools.filter(t => t.name.toLowerCase().includes(q) || t.description.toLowerCase().includes(q));
        }
        return tools;
    }

    private selectTool(tool: McpTool) {
        this.selectedTool = tool;
        this.result = null;
        // Initialize param values from schema
        const props = (tool.params as { properties?: Record<string, Record<string, unknown>> }).properties ?? {};
        const defaults: Record<string, unknown> = {};
        for (const [key, schema] of Object.entries(props)) {
            if (schema.default !== undefined) defaults[key] = schema.default;
            else if (schema.type === 'boolean') defaults[key] = false;
            else if (schema.type === 'integer' || schema.type === 'number') defaults[key] = 0;
            else defaults[key] = '';
        }
        this.paramValues = defaults;
        this.paramJson = JSON.stringify(defaults, null, 2);
    }

    /**
     * AC-07-001 re-point (RFP-S07-006): invocation binds the REAL gateway
     * only — `POST /mcp-gateway/tools/call` with `{name, arguments}`
     * (`ToolCallIn`). No guessed fallbacks: on deny / timeout / unreachable the
     * inspector renders the fail-closed card with reason + retry — never a
     * guessed tool result.
     */
    private async runTool() {
        if (!this.selectedTool) return;
        this.running = true;
        this.result = null;
        const start = performance.now();

        let params: Record<string, unknown>;
        try {
            params = JSON.parse(this.paramJson);
        } catch {
            params = this.paramValues;
        }

        try {
            const data = await api.post<GatewayInvokeResult>('/mcp-gateway/tools/call', {
                name: this.selectedTool.name,
                arguments: params,
            });
            const elapsed = Math.round(performance.now() - start);
            this.result = {
                success: data.status === 'allowed',
                data: data.status === 'allowed' ? data.result : data,
                duration_ms: elapsed,
                timestamp: new Date().toISOString(),
                status: data.status,
                required_permission: data.required_permission,
                reasons: data.reasons,
                receipt_id: data.receipt_id ?? null,
                audit_id: data.audit_id ?? null,
                error_type: data.error_type ?? null,
            };
        } catch (e: unknown) {
            // Gateway unreachable / timeout / non-2xx — fail-closed (AC-07-001).
            const elapsed = Math.round(performance.now() - start);
            this.result = {
                success: false,
                data: {
                    error_type: 'gateway_unreachable',
                    error_message: e instanceof Error ? e.message : vt('mcp.gatewayUnreachable'),
                },
                duration_ms: elapsed,
                timestamp: new Date().toISOString(),
                status: 'unavailable',
                error_type: 'gateway_unreachable',
            };
        } finally {
            this.running = false;
            if (this.result) {
                this.resultHistory = [this.result, ...this.resultHistory.slice(0, 19)];
            }
        }
    }

    private handleParamInput(key: string, value: string) {
        // Update both the structured and JSON representations
        const updated = { ...this.paramValues, [key]: value };
        this.paramValues = updated;
        this.paramJson = JSON.stringify(updated, null, 2);
    }

    /* ── PLAN-M3-01/M3b — tool-name mapping honesty (RFP-S07 §4 markers 2/4) ── */

    /**
     * The honest row badge. Since the AC-07-001 re-point these rows ARE the
     * live `tools/list` payload — every rendered name is registered and
     * permission-visible (AC-07-001), so the name-registration state is
     * `registered` and the badge carries the PERMANENT marker-2 behaviours:
     * `skill.execute` = `simulated` (`echo` of config), `ai.generate|match` =
     * deterministic keyword scoring · zero LLM — never rendered as live AI.
     * Catalog unreachable ⇒ `unavailable` (marker 4) — never a guessed state.
     */
    private _rowBadge(name: string) {
        const behaviour = SIMULATED_TOOL_BEHAVIOUR[name];
        const badgeState: ToolChipKind = behaviour === 'simulated' ? 'simulated'
            : behaviour === 'deterministic' ? 'deterministic'
            : 'registered';
        const nameState: ToolChipKind = this._catalog === null ? 'unavailable' : 'registered';
        const badge = CHIP_TEXT[badgeState];
        const note = badgeState === 'simulated' ? tm('toolmap.sim.skillExecute')
            : badgeState === 'deterministic' ? tm('toolmap.sim.aiDeterministic')
            : tm('toolmap.registeredNote');
        const cls = badgeState === 'registered' ? 'bg-success-bg text-success border-success/30'
            : 'bg-info-bg text-info border-info/30';
        return html`<span class="px-1.5 py-0.5 text-[10px] rounded border ${cls}"
            data-tool-badge data-tool-state=${badgeState} data-tool-name-state=${nameState}
            title=${note} aria-label=${`${name} · ${badge} · ${note}`}>${badge}</span>`;
    }

    /* ── Render ─────────────────────────────────────────────────────────────── */

    render() {
        return html`
        <saas-sidebar currentPath="/admin/mcp"></saas-sidebar>
        <main class="ml-60 min-h-screen bg-surface" role="main" aria-label=${vt('mcp.landmark')}>
            <div class="p-8">
                <div class="flex items-center justify-between mb-6">
                    <div>
                        <h1 class="text-2xl font-black font-display tracking-tight">${vt('mcp.title')}</h1>
                        <p class="text-sm text-ink-2 mt-1">${this.toolCatalogState === 'ready'
                            ? html`${vtWith('mcp.subtitle.counts', { tools: this.tools.length, categories: this.categoryOrder.length })}`
                            : this.toolCatalogState === 'loading' ? vt('mcp.catalogLoading') : tm('toolmap.catalogUnavailable')}</p>
                        <div class="flex flex-wrap gap-2 mt-2" role="note" aria-label=${vt('mcp.playgroundBindingAria')}>
                            <span class="px-1.5 py-0.5 text-[10px] rounded border bg-success-bg text-success border-success/30" data-tool-state="registered" data-tool-bound>${tm('toolmap.playground.bound')}</span>
                            ${this.toolCatalogState === 'unavailable' ? html`<span class="px-1.5 py-0.5 text-[10px] rounded border bg-warning-bg text-warning border-warning/30" data-tool-state="unavailable" data-tool-catalog-unavailable>${tm('toolmap.catalogUnavailable')}</span>` : ''}
                        </div>
                    </div>
                </div>

                <div class="flex gap-6" style="height: calc(100vh - 180px);">
                    <!-- Left Panel: Category Tree + Tool List -->
                    <div class="w-80 flex flex-col gap-4 flex-shrink-0">
                        <!-- Search -->
                        <div class="relative" role="search" aria-label=${vt('mcp.searchAria')}>
                            <input type="text" class="w-full pl-9 pr-3 py-2 text-sm border border-line rounded-lg bg-card" aria-label=${vt('mcp.searchInputAria')} placeholder=${vt('mcp.searchPlaceholder')} .value=${this.searchQuery} @input=${(e: Event) => { this.searchQuery = (e.target as HTMLInputElement).value; }} />
                            <svg class="absolute left-3 top-2.5 h-4 w-4 text-ink-2" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
                        </div>

                        <!-- Category Tree -->
                        <div class="bg-card rounded-xl border border-line overflow-hidden flex-1">
                            <div class="p-3 border-b border-line">
                                ${this.toolCatalogState === 'ready' ? html`
                                <button class="w-full text-left px-2 py-1.5 text-xs font-semibold rounded ${this.selectedCategory === '' ? 'bg-brand text-on-brand' : 'text-ink-2 hover:bg-card-hover'}" @click=${() => { this.selectedCategory = ''; }}>
                                    ${vt('mcp.allTools')} (${this.tools.length})
                                </button>` : ''}
                            </div>
                            <div class="overflow-y-auto" style="max-height: calc(100% - 44px);">
                                <!-- AC-13-002: the tree never renders bare-empty — the load
                                     state says WHY there are no rows. -->
                                ${this.toolCatalogState === 'loading' ? html`<p class="p-3 text-xs text-ink-2" role="status">${vt('mcp.catalogLoading')}</p>` : ''}
                                ${this.toolCatalogState === 'unavailable' ? html`<p class="p-3 text-xs text-warning" role="alert" data-tool-tree-unavailable>${tm('toolmap.catalogUnavailable')}</p>` : ''}
                                ${this.categoryOrder.map(cat => {
                                    const tools = this.categoryTree[cat] ?? [];
                                    const isActive = this.selectedCategory === cat;
                                    return html`
                                    <div>
                                        <button class="w-full flex items-center justify-between px-3 py-2 text-sm font-medium transition-colors ${isActive ? 'bg-brand/5 text-brand' : 'text-ink hover:bg-card-hover'}" aria-expanded=${isActive} @click=${() => { this.selectedCategory = isActive ? '' : cat; }}>
                                            <span class="flex items-center gap-2">
                                                <span>${CATEGORY_ICONS[cat] || '📦'}</span>
                                                <span>${vt(viewMcpCategoryKeys[cat] ?? cat)}</span>
                                            </span>
                                            <span class="text-xs text-ink-2">${tools.length}</span>
                                        </button>
                                        ${isActive ? html`
                                        <div class="border-t border-line">
                                            ${tools.map(t => html`
                                            <button class="w-full text-left px-6 py-1.5 text-xs transition-colors ${this.selectedTool?.name === t.name ? 'bg-brand/10 text-brand font-semibold' : 'text-ink-2 hover:bg-card-hover hover:text-ink'}" @click=${() => this.selectTool(t)}>
                                                <span class="font-mono">${t.name.split('.').pop()}</span>
                                            </button>`)}
                                        </div>` : ''}
                                    </div>`;
                                })}
                            </div>
                        </div>
                    </div>

                    <!-- Right Panel: Tool Detail + Test -->
                    <div class="flex-1 flex flex-col gap-4 min-w-0">
                        ${this.selectedTool ? this.renderToolDetail() : this.renderToolList()}
                    </div>
                </div>
            </div>
        </main>`;
    }

    private renderToolList() {
        return html`
        <div class="flex-1 bg-card rounded-xl border border-line overflow-hidden">
            <div class="p-4 border-b border-line">
                <h3 class="text-sm font-semibold text-ink-2">
                    ${this.selectedCategory || vt('mcp.allTools')} — ${this.filteredTools.length} ${vt('mcp.toolsUnit')}
                </h3>
            </div>
            ${this.toolCatalogState === 'unavailable' ? html`
            <!-- Fail-closed (AC-07-001 · AC-13-002): the error state IS the
                 surface's truth — reason + retry, zero rows. Never a silent
                 empty list, never a static fallback row. -->
            <div class="p-6" role="alert" data-tool-catalog-unavailable>
                <div class="flex items-center gap-2 flex-wrap">
                    <span class="px-1.5 py-0.5 text-[10px] rounded border bg-warning-bg text-warning border-warning/30" data-tool-state="unavailable">${CHIP_TEXT.unavailable}</span>
                    <span class="text-sm text-ink">${tm('toolmap.catalogUnavailable')}</span>
                </div>
                ${this.toolCatalogError ? html`<p class="text-xs font-mono text-danger mt-1" data-tool-failreason>${this.toolCatalogError}</p>` : ''}
                <button class="mt-2 px-3 py-1.5 text-xs border border-line rounded-lg bg-card hover:bg-card-hover" data-tool-retry @click=${() => this._loadGatewayCatalog()}>↻ ${tm('toolmap.playground.retry')}</button>
            </div>` : this.toolCatalogState === 'loading' ? html`
            <div class="p-6 text-sm text-ink-2" role="status">${vt('mcp.catalogLoading')}</div>` : html`
            ${this.filteredTools.length === 0 ? html`
            <!-- AC-13-002: an empty list must say WHY it is empty. -->
            <div class="p-6" data-tool-empty>
                <p class="text-sm text-ink">${this.tools.length === 0
                    ? vt('mcp.emptyGateway')
                    : vt('mcp.emptyFilter')}</p>
            </div>` : ''}
            <div class="overflow-y-auto divide-y divide-line" style="max-height: calc(100% - 52px);">
                ${this.filteredTools.map(t => html`
                <button class="w-full text-left px-4 py-3 hover:bg-card-hover transition-colors" data-testid="mcp-tool-row" data-tool-name=${t.name} aria-label="${vtWith('mcp.rowAria', { name: t.name, description: t.description })}" @click=${() => this.selectTool(t)}>
                    <div class="flex items-center justify-between">
                        <div class="flex items-center gap-2">
                            <span class="text-xs font-mono font-semibold text-brand">${t.name}</span>
                            <span class="px-1.5 py-0.5 text-[10px] rounded bg-surface text-ink-2">${t.category}</span>
                            ${this._rowBadge(t.name)}
                        </div>
                        <svg class="h-4 w-4 text-ink-2" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="9 18 15 12 9 6"/></svg>
                    </div>
                    <p class="text-xs text-ink-2 mt-0.5">${t.description}</p>
                </button>`)}
            </div>`}
        </div>`;
    }

    private renderToolDetail() {
        const t = this.selectedTool!;
        const props = (t.params as Record<string, Record<string, unknown>>)?.properties || {};
        const required = (t.params as Record<string, string[]>)?.required || [];
        const propEntries = Object.entries(props);

        return html`
        <div class="flex gap-4 flex-1 min-h-0">
            <!-- Tool Detail + Params -->
            <div class="flex-1 flex flex-col gap-4 min-w-0">
                <!-- Header -->
                <div class="bg-card rounded-xl border border-line p-5">
                    <div class="flex items-center justify-between mb-2">
                        <div class="flex items-center gap-3">
                            <span class="text-lg font-mono font-bold">${t.name}</span>
                            <span class="px-2 py-0.5 text-xs rounded bg-surface text-ink-2">${t.category}</span>
                            ${this._rowBadge(t.name)}
                        </div>
                        <button class="px-3 py-1.5 text-xs border border-line rounded-lg bg-card hover:bg-card-hover" @click=${() => { this.selectedTool = null; }}>${vt('mcp.backToList')}</button>
                    </div>
                    <p class="text-sm text-ink-2">${t.description}</p>
                </div>

                <!-- Parameters Form -->
                <div class="bg-card rounded-xl border border-line flex-1 overflow-hidden flex flex-col">
                    <div class="px-5 py-3 border-b border-line flex items-center justify-between">
                        <h3 class="text-xs font-semibold text-ink-2 uppercase">${vt('mcp.parameters')}</h3>
                        <span class="text-[10px] text-ink-2">${vtWith('mcp.paramCounts', { params: propEntries.length, required: required.length })}</span>
                    </div>
                    <div class="flex-1 overflow-y-auto p-5 space-y-4">
                        ${propEntries.length === 0 ? html`
                        <div class="text-sm text-ink-2 text-center py-8">${vt('mcp.noParameters')}</div>` : ''}

                        ${propEntries.map(([key, schema]) => {
                            const isRequired = required.includes(key);
                            const s = schema as Record<string, unknown>;
                            return html`
                            <div>
                                <label class="flex items-center gap-1 mb-1">
                                    <span class="text-xs font-medium text-ink font-mono">${key}</span>
                                    ${isRequired ? html`<span class="text-[10px] text-danger">*</span>` : ''}
                                    <span class="text-[10px] text-ink-2 ml-1">${s.type as string}${s.default !== undefined ? ` = ${JSON.stringify(s.default)}` : ''}</span>
                                </label>
                                ${s.description ? html`<p class="text-[10px] text-ink-2 mb-1">${s.description as string}</p>` : ''}
                                ${s.type === 'boolean' ? html`
                                <select class="w-full px-3 py-2 text-sm border border-line rounded-lg bg-card" @change=${(e: Event) => this.handleParamInput(key, (e.target as HTMLSelectElement).value)}>
                                    <option value="false">false</option>
                                    <option value="true">true</option>
                                </select>` : s.type === 'string' && s.enum ? html`
                                <select class="w-full px-3 py-2 text-sm border border-line rounded-lg bg-card" @change=${(e: Event) => this.handleParamInput(key, (e.target as HTMLSelectElement).value)}>
                                    ${(s.enum as string[]).map(v => html`<option value="${v}">${v}</option>`)}
                                </select>` : html`
                                <input type=${s.type === 'integer' || s.type === 'number' ? 'number' : 'text'}
                                    class="w-full px-3 py-2 text-sm border border-line rounded-lg font-mono"
                                    placeholder=${s.type === 'array' ? '["item1", "item2"]' : s.type === 'object' ? '{"key": "value"}' : String(s.type)}
                                    .value=${String(this.paramValues[key] ?? '')}
                                    @input=${(e: Event) => this.handleParamInput(key, (e.target as HTMLInputElement).value)} />`}
                            </div>`;
                        })}

                        <!-- Raw JSON editor -->
                        <div>
                            <label class="block text-xs font-medium text-ink-2 mb-1">${vt('mcp.rawJson')}</label>
                            <textarea class="w-full px-3 py-2 text-sm border border-line rounded-lg font-mono h-32 resize-none" .value=${this.paramJson} @input=${(e: Event) => { this.paramJson = (e.target as HTMLTextAreaElement).value; }}></textarea>
                        </div>
                    </div>

                    <!-- Run Button -->
                    <div class="px-5 py-3 border-t border-line flex items-center gap-3">
                        <button class="px-5 py-2 text-sm font-bold bg-brand text-on-brand rounded-lg hover:bg-brand-hover transition-colors ${this.running ? 'opacity-50' : ''}" data-testid="mcp-run-tool" ?disabled=${this.running} aria-label="${this.running ? vt('mcp.runningAria') : vt('mcp.runAria')}" @click=${() => this.runTool()}>
                            ${this.running ? html`<span class="animate-spin inline-block mr-1">⏳</span> ${vt('mcp.running')}` : vt('mcp.run')}
                        </button>
                        ${this.result ? html`
                        <span class="text-xs ${this.result.success ? 'text-success' : 'text-danger'}">
                            ${this.result.success ? vt('mcp.success') : vt('mcp.error')} · ${this.result.duration_ms}ms
                        </span>` : ''}
                        <span class="px-1.5 py-0.5 text-[10px] rounded border bg-success-bg text-success border-success/30" data-tool-state="registered" data-tool-bound>${tm('toolmap.playground.bound')}</span>
                    </div>
                </div>
            </div>

            <!-- Result Panel -->
            <div class="w-[420px] flex flex-col gap-4 flex-shrink-0">
                <!-- JSON Schema -->
                <div class="bg-card rounded-xl border border-line overflow-hidden">
                    <div class="px-4 py-3 border-b border-line">
                        <h3 class="text-xs font-semibold text-ink-2 uppercase">${vt('mcp.jsonSchema')}</h3>
                    </div>
                    <div class="p-4 max-h-48 overflow-y-auto">
                        <pre class="text-xs font-mono text-ink whitespace-pre-wrap">${JSON.stringify(t.params, null, 2)}</pre>
                    </div>
                </div>

                <!-- Response -->
                <div class="bg-card rounded-xl border border-line flex-1 overflow-hidden flex flex-col" aria-live="polite">
                    <div class="px-4 py-3 border-b border-line flex items-center justify-between">
                        <h3 class="text-xs font-semibold text-ink-2 uppercase">${vt('mcp.response')}</h3>
                        ${this.result ? html`
                        <span class="text-[10px] font-mono ${this.result.success ? 'text-success' : 'text-danger'}">${this.result.timestamp}</span>` : ''}
                    </div>
                    <div class="flex-1 overflow-y-auto p-4">
                        ${this.result ? (this.result.success ? html`
                        <div class="space-y-2" data-tool-result>
                            ${(this.result.receipt_id || this.result.audit_id) ? html`
                            <div class="flex flex-wrap gap-2" data-tool-receipts>
                                ${this.result.receipt_id ? html`<span class="px-1.5 py-0.5 text-[10px] rounded border bg-surface text-ink-2 border-line" title=${this.result.receipt_id}>${tm('toolmap.playground.receipt')}: ${this.result.receipt_id}</span>` : ''}
                                ${this.result.audit_id ? html`<span class="px-1.5 py-0.5 text-[10px] rounded border bg-surface text-ink-2 border-line" title=${this.result.audit_id}>audit: ${this.result.audit_id}</span>` : ''}
                            </div>` : ''}
                            <pre class="text-xs font-mono whitespace-pre-wrap text-ink">${JSON.stringify(this.result.data, null, 2)}</pre>
                        </div>` : html`
                        <!-- AC-07-001: fail-closed card — reason + retry, never a guessed result. -->
                        <div class="space-y-2" data-tool-failclosed role="alert">
                            <div class="flex items-center gap-2 flex-wrap">
                                <span class="px-1.5 py-0.5 text-[10px] rounded border bg-warning-bg text-warning border-warning/30" data-tool-state="unavailable">${CHIP_TEXT.unavailable}</span>
                                <span class="text-xs text-danger font-semibold" data-tool-failstatus>${this.result.status === 'unavailable' ? tm('toolmap.playground.unreachable') : tm('toolmap.playground.denied')}</span>
                            </div>
                            <p class="text-xs text-ink">${tm('toolmap.playground.failClosed')}</p>
                            ${this.result.error_type || (this.result.data as { error_message?: string } | null)?.error_message ? html`
                            <p class="text-xs font-mono text-danger" data-tool-failreason>${this.result.error_type ?? ''} ${(this.result.data as { error_message?: string } | null)?.error_message ?? ''}</p>` : ''}
                            ${(this.result.reasons ?? []).length > 0 ? html`
                            <ul class="text-xs font-mono text-danger list-disc pl-4" data-tool-failreason>
                                ${(this.result.reasons ?? []).map(r => html`<li>${r}</li>`)}
                            </ul>` : ''}
                            ${this.result.required_permission ? html`
                            <p class="text-xs font-mono text-ink-2">${tm('toolmap.playground.requiredPermission')}: ${this.result.required_permission}</p>` : ''}
                            ${this.result.receipt_id ? html`
                            <p class="text-xs font-mono text-ink-2">${tm('toolmap.playground.receipt')}: ${this.result.receipt_id}</p>` : ''}
                            <button class="px-3 py-1.5 text-xs border border-line rounded-lg bg-card hover:bg-card-hover" data-tool-retry @click=${() => this.runTool()}>↻ ${tm('toolmap.playground.retry')}</button>
                        </div>`) : html`
                        <div class="text-sm text-ink-2 text-center py-8">${vt('mcp.emptyPrompt')}</div>`}
                    </div>
                </div>

                <!-- History -->
                ${this.resultHistory.length > 0 ? html`
                <div class="bg-card rounded-xl border border-line overflow-hidden">
                    <div class="px-4 py-3 border-b border-line">
                        <h3 class="text-xs font-semibold text-ink-2 uppercase">${vt('mcp.history')} (${this.resultHistory.length})</h3>
                    </div>
                    <div class="max-h-32 overflow-y-auto divide-y divide-line">
                        ${this.resultHistory.slice(0, 5).map((r, i) => html`
                        <div class="px-4 py-2 flex items-center justify-between text-xs">
                            <span class="${r.success ? 'text-success' : 'text-danger'}">${r.success ? '✓' : '✗'}</span>
                            <span class="font-mono text-ink-2">${r.duration_ms}ms</span>
                            <span class="text-ink-2">${new Date(r.timestamp).toLocaleTimeString()}</span>
                        </div>`)}
                    </div>
                </div>` : ''}
            </div>
        </div>`;
    }
}
