// Structural split (650-line rule): members moved verbatim from view-agents.ts.

import { LitElement, html } from 'lit';
import { state } from 'lit/decorators.js';
import { api, ApiError, reportUnavailable } from '../lib/api';
import { getToken } from '../lib/api';
import type { AgentDef, AgentEvalSummary, GatewayToolEntry, LiveSession, ToolPickerRow } from './view-agents-types';
import { categoryForTool, TOOL_CATEGORIES } from './view-agents-types';
import { parseGatewayCatalog } from '../lib/tool-map';
import { renderIdChip } from '../lib/i18n/id';
import { t as tm } from '../components/gateway/tool-map-strings';

export class ViewAgentsBase extends LitElement {
    @state() tab: 'definitions' | 'sessions' | 'evaluations' | 'deployments' = 'definitions';
    @state() agents: AgentDef[] = [];
    @state() evaluations: AgentEvalSummary[] = [];
    @state() sessions: LiveSession[] = [];
    @state() loading = true;

    // Deployment monitoring
    @state() deployments: Array<{
        id: string; name: string; status: string; endpoint_path: string;
        invocation_count: number; avg_latency_ms: number;
        model_name?: string; model_version?: string;
    }> = [];
    @state() deploymentMetrics: Record<string, Array<{
        timestamp: string; latency_p50: number; latency_p95: number;
        latency_p99: number; throughput_rps: number; error_rate: number;
    }>> = {};
    @state() deploymentsLoading = false;

    // Agent detail/edit
    @state() selectedAgent: AgentDef | null = null;
    @state() showEditModal = false;
    @state() editAgent: Partial<AgentDef> = {};
    @state() saving = false;
    @state() saveResult = '';

    // Tool picker (source of truth = GET /mcp-gateway/tools/list, AC-07-001)
    @state() toolSearch = '';
    @state() toolCategoryFilter = '';
    /** The live gateway payload. `null` = fail-closed (loading or unavailable) —
     * the picker NEVER falls back to a guessed/static tool list (07 §10). */
    @state() toolCatalog: GatewayToolEntry[] | null = null;
    @state() toolCatalogState: 'loading' | 'ready' | 'unavailable' = 'loading';
    @state() toolCatalogError = '';

    // Evaluation
    @state() showEvalModal = false;
    @state() evalAgentId = '';
    @state() evalName = '';
    @state() evalTestCases = '';
    @state() creatingEval = false;

    // WebSocket state
    @state() wsConnected: boolean = false;
    @state() wsReconnecting: boolean = false;
    private _ws: WebSocket | null = null;
    private _wsReconnectTimer: ReturnType<typeof setTimeout> | null = null;
    private _wsReconnectAttempts: number = 0;
    private readonly _wsMaxReconnectAttempts: number = 10;
    private readonly _wsBaseDelay: number = 1000;

    createRenderRoot() { return this; }

    async connectedCallback() {
        super.connectedCallback();
        await this.loadAgents();
        void this.loadToolCatalog();
        this._connectWebSocket();
    }

    disconnectedCallback() {
        super.disconnectedCallback();
        this._disconnectWebSocket();
    }

    /* ── WebSocket ──────────────────────────────────────────────────────────── */

    private _connectWebSocket() {
        if (this._ws) return;

        const token = getToken();
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const host = window.location.host;
        const url = `${protocol}//${host}/ws/agents/${token ? `?token=${encodeURIComponent(token)}` : ''}`;

        try {
            this._ws = new WebSocket(url);
        } catch {
            this.wsConnected = false;
            this.wsReconnecting = false;
            return;
        }

        this._ws.onopen = () => {
            this.wsConnected = true;
            this.wsReconnecting = false;
            this._wsReconnectAttempts = 0;
            // Subscribe to agent events channel
            this._ws?.send(JSON.stringify({
                action: 'subscribe',
                channels: ['agent_events'],
            }));
        };

        this._ws.onmessage = (event: MessageEvent) => {
            try {
                const msg = JSON.parse(event.data);
                this._handleWsMessage(msg);
            } catch { /* ignore parse errors */ }
        };

        this._ws.onclose = () => {
            this.wsConnected = false;
            this._ws = null;
            this._scheduleReconnect();
        };

        this._ws.onerror = () => {
            this.wsConnected = false;
        };
    }

    private _disconnectWebSocket() {
        if (this._wsReconnectTimer) {
            clearTimeout(this._wsReconnectTimer);
            this._wsReconnectTimer = null;
        }
        if (this._ws) {
            this._ws.onclose = null; // prevent reconnect on intentional close
            this._ws.close();
            this._ws = null;
        }
        this.wsConnected = false;
        this.wsReconnecting = false;
    }

    private _scheduleReconnect() {
        if (this._wsReconnectAttempts >= this._wsMaxReconnectAttempts) return;
        this.wsReconnecting = true;
        const delay = Math.min(
            this._wsBaseDelay * Math.pow(2, this._wsReconnectAttempts),
            30000,
        );
        this._wsReconnectTimer = setTimeout(() => {
            this._wsReconnectAttempts++;
            this._connectWebSocket();
        }, delay);
    }

    private _handleWsMessage(msg: Record<string, unknown>) {
        const msgType = msg.type as string;

        // Handle subscription confirmation
        if (msgType === 'subscription.confirmed' || msgType === 'authenticated' || msgType === 'connected') {
            return;
        }

        // Handle agent events on the agent_events channel
        if (msgType === 'event' && msg.channel === 'agent_events') {
            const data = msg.data as Record<string, unknown>;
            const eventType = data.event_type as string;

            // Agent definition lifecycle
            if (eventType === 'agent_definition.created' || eventType === 'agent_definition.updated' || eventType === 'agent_definition.deleted') {
                this.loadAgents();
            }

            // Agent session events
            if (eventType === 'agent_session.started' || eventType === 'agent_session.updated' || eventType === 'agent_session.ended') {
                this._upsertSession(data);
            }

            // Evaluation completed
            if (eventType === 'agent_evaluation.completed') {
                this._updateEvaluationScore(data);
            }
        }
    }

    private _upsertSession(data: Record<string, unknown>) {
        const sessionId = data.session_id as string;
        if (!sessionId) return;

        const existing = this.sessions.find(s => s.id === sessionId);
        const session: LiveSession = {
            id: sessionId,
            agent_id: (data.agent_id as string) || '',
            agent_name: (data.agent_name as string) || 'Unknown',
            user: (data.user as string) || 'Unknown',
            started_at: (data.started_at as string) || new Date().toISOString(),
            messages: (data.messages as number) || 0,
            status: (data.status as string) || 'online',
        };

        if (data.event_type === 'agent_session.ended') {
            session.status = 'ended';
        }

        if (existing) {
            const idx = this.sessions.indexOf(existing);
            this.sessions = [...this.sessions.slice(0, idx), session, ...this.sessions.slice(idx + 1)];
        } else {
            this.sessions = [session, ...this.sessions];
        }
    }

    private _updateEvaluationScore(data: Record<string, unknown>) {
        const evalId = data.evaluation_id as string;
        if (!evalId) return;

        const existing = this.evaluations.find(e => e.id === evalId);
        if (existing) {
            const score = data.overall_score as number;
            const passed = data.passed_count as number;
            this.evaluations = this.evaluations.map(e =>
                e.id === evalId
                    ? { ...e, overall_score: score ?? e.overall_score, passed_count: passed ?? e.passed_count, status: 'completed' }
                    : e,
            );
        } else {
            // Reload evaluations to pick up the new one
            this.loadEvaluations();
        }
    }

    /**
     * AC-07-001 re-point (07 §10 REQUIRED wiring fix, picker half): the tool
     * picker binds the REAL gateway only — `GET /mcp-gateway/tools/list`, the
     * permission-filtered payload. Rows render exactly this payload; a tool the
     * gateway denies never appears (not greyed, not counted). Unreachable,
     * denied or malformed payload fails CLOSED (`unavailable` + reason + retry)
     * — never a guessed/static tool list.
     */
    async loadToolCatalog() {
        this.toolCatalogState = 'loading';
        try {
            const payload = await api.get<{ tools?: GatewayToolEntry[] }>('/mcp-gateway/tools/list');
            const names = parseGatewayCatalog(payload);
            if (names === null) throw new Error('payload sin forma tools/list');
            this.toolCatalog = (payload.tools ?? []).map((entry) => ({
                name: entry.name,
                description: entry.description ?? '',
                inputSchema: entry.inputSchema ?? { type: 'object', properties: {} },
            }));
            this.toolCatalogError = '';
            this.toolCatalogState = 'ready';
        } catch (err) {
            // Fail-closed (AC-07-001): without the payload nothing is claimed
            // registered and no static fallback row exists.
            this.toolCatalog = null;
            this.toolCatalogError = err instanceof Error ? err.message : String(err);
            this.toolCatalogState = 'unavailable';
        }
    }

    /** The picker's registration-truth names (`null` = unverifiable). */
    protected get toolCatalogNames(): Set<string> | null {
        return this.toolCatalog === null ? null : new Set(this.toolCatalog.map(t => t.name));
    }

    /**
     * D-02 · ID display law (shared by every model surface of this family):
     * the governed config id only — middle-truncated mono value, full value in
     * `title` + `aria-label`, copy affordance (`renderIdChip`). No config
     * renders the honest `no configurado` state — never a brand, never a
     * default. Tolerates the data layer's empty default: empty id → empty
     * state, honestly.
     */
    protected configIdChip(value: string | undefined) {
        if (!value) {
            return html`<span class="px-1.5 py-0.5 text-[10px] rounded border bg-warning-bg text-warning border-warning/30"
                data-d02-no-config data-tool-state="unavailable">${tm('toolmap.configHome.noConfig')}</span>`;
        }
        return html`<span data-d02-config-id>${renderIdChip(value, 24)}</span>`;
    }

    async loadAgents() {
        this.loading = true;
        try {
            this.agents = await api.get<AgentDef[]>('/ml/agents');
        } catch (err) {
            // AC-13-002 / AC-13-005: hard-denial state or `unavailable` card —
            // never a silent empty list. A 403 is already reported verbatim by
            // the api layer; every other failure surfaces `unavailable`.
            this.agents = [];
            if (!(err instanceof ApiError && err.status === 403)) {
                reportUnavailable('GET /ml/agents', err);
            }
        }
        finally { this.loading = false; }
    }

    async loadEvaluations() {
        if (this.agents.length === 0) return;
        try {
            const allEvals: AgentEvalSummary[] = [];
            for (const agent of this.agents) {
                try {
                    const evals = await api.get<AgentEvalSummary[]>(`/ml/agents/${agent.id}/evaluations`);
                    allEvals.push(...evals.map(e => ({ ...e, agent_name: agent.name } as AgentEvalSummary & { agent_name: string })));
                } catch (err) {
                    // AC-13-002/005: per-agent fetch failure → `unavailable`, never a
                    // silently shrunken evaluations list.
                    if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /ml/agents/:id/evaluations', err);
                }
            }
            this.evaluations = allEvals;
        } catch (err) { this.evaluations = []; if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /ml/agents/:id/evaluations', err); }
    }

    async loadDeployments() {
        this.deploymentsLoading = true;
        try {
            this.deployments = await api.get<Array<{
                id: string; name: string; status: string; endpoint_path: string;
                invocation_count: number; avg_latency_ms: number;
                model_name?: string; model_version?: string;
            }>>('/ml/endpoints');
        } catch (err) { this.deployments = []; if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /ml/endpoints', err); }
        finally { this.deploymentsLoading = false; }
    }

    async loadDeploymentMetrics(endpointId: string) {
        try {
            const metrics = await api.get<Array<{
                timestamp: string; latency_p50: number; latency_p95: number;
                latency_p99: number; throughput_rps: number; error_rate: number;
            }>>(`/ml/endpoints/${endpointId}/metrics`);
            this.deploymentMetrics = { ...this.deploymentMetrics, [endpointId]: metrics };
        } catch (err) {
            // AC-13-002/005: fetch failure → `unavailable`, never a silent empty chart.
            if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /ml/endpoints/:id/metrics', err);
        }
    }

    async loadAgentDetail(id: string) {
        try {
            const detail = await api.get<AgentDef>(`/ml/agents/${id}`);
            this.selectedAgent = detail;
        } catch (err) {
            // AC-13-002/005: fetch failure → `unavailable`, never a silent empty state.
            if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /ml/agents/:id', err);
        }
    }

    async saveAgent() {
        this.saving = true;
        this.saveResult = '';
        try {
            if (this.editAgent.id) {
                await api.put(`/ml/agents/${this.editAgent.id}`, this.editAgent);
                this.saveResult = 'Agent updated successfully';
            } else {
                const res = await api.post<{ id: string }>('/ml/agents', this.editAgent);
                this.saveResult = `Agent created: ${res.id}`;
            }
            this.showEditModal = false;
            await this.loadAgents();
        } catch (e: unknown) {
            this.saveResult = `Error: ${e instanceof Error ? e.message : 'Failed'}`;
        } finally { this.saving = false; }
    }

    async deleteAgent(id: string) {
        if (!confirm('Delete this agent definition?')) return;
        try {
            await api.del(`/ml/agents/${id}`);
            this.selectedAgent = null;
            await this.loadAgents();
        } catch { /* empty */ }
    }

    async createEvaluation() {
        if (!this.evalAgentId || !this.evalTestCases.trim()) return;
        this.creatingEval = true;
        try {
            let testCases: Array<Record<string, unknown>>;
            try {
                testCases = JSON.parse(this.evalTestCases);
            } catch {
                // Build a simple test case from lines
                testCases = this.evalTestCases.split('\n').filter(l => l.trim()).map(line => ({
                    input: line.trim(),
                    expected: 'Should provide a useful answer',
                }));
            }
            await api.post(`/ml/agents/${this.evalAgentId}/evaluations`, {
                name: this.evalName || `eval-${Date.now()}`,
                test_cases: testCases,
            });
            this.showEvalModal = false;
            this.evalTestCases = '';
            this.evalName = '';
            await this.loadEvaluations();
        } catch { /* empty */ }
        finally { this.creatingEval = false; }
    }

    async runEvaluation(evalId: string) {
        try {
            await api.post(`/ml/evaluations/${evalId}/run`);
            // Refresh
            await this.loadEvaluations();
        } catch { /* empty */ }
    }

    /**
     * D-02 (VOY-UIUX-D-02 · RFP-NF-005): the create modal seeds NO model
     * default — no brand, no provider, no model id (never a default, example
     * or placeholder). Both fields start EMPTY: the Model field renders the
     * honest `no configurado` state, and whatever the backend stores (the data
     * layer's default is empty) round-trips as the governed config id.
     * Provider/model config is screen 18's write surface (O-18), never 07.
     */
    openCreateModal() {
        this.editAgent = {
            name: '',
            description: '',
            system_prompt: 'You are a helpful data analyst agent.',
            model_provider: '',
            model_name: '',
            temperature: 0.1,
            max_tokens: 4096,
            tools: [],
            guardrails: { max_queries_per_session: 50, max_sql_rows: 10000 },
        };
        this.showEditModal = true;
    }

    openEditModal(agent: AgentDef) {
        this.editAgent = { ...agent };
        this.showEditModal = true;
    }

    protected toggleTool(toolName: string) {
        const tools = [...(this.editAgent.tools || [])];
        const idx = tools.indexOf(toolName);
        if (idx >= 0) tools.splice(idx, 1);
        else tools.push(toolName);
        this.editAgent = { ...this.editAgent, tools };
    }

    /** Picker rows = the live gateway payload, filtered (display filters only). */
    protected get filteredTools(): ToolPickerRow[] {
        let tools: ToolPickerRow[] = (this.toolCatalog ?? []).map(t => ({
            name: t.name,
            category: categoryForTool(t.name),
            description: t.description ?? '',
        }));
        if (this.toolCategoryFilter) {
            tools = tools.filter(t => t.category === this.toolCategoryFilter);
        }
        if (this.toolSearch) {
            const q = this.toolSearch.toLowerCase();
            tools = tools.filter(t => t.name.toLowerCase().includes(q) || t.description.toLowerCase().includes(q));
        }
        return tools;
    }

    /** Category groups actually present in the payload (display-only grouping). */
    protected get pickerCategories(): string[] {
        const present = new Set((this.toolCatalog ?? []).map(t => categoryForTool(t.name)));
        return [
            ...TOOL_CATEGORIES.filter(c => present.has(c)),
            ...[...present].filter(c => !TOOL_CATEGORIES.includes(c)),
        ];
    }

    protected statusBadge(s: string) {
        const colors: Record<string, string> = {
            active: 'bg-success-bg text-success border-success/30',
            draft: 'bg-warning-bg text-warning border-warning/30',
            archived: 'bg-surface text-ink-2 border-line',
            completed: 'bg-success-bg text-success border-success/30',
            running: 'bg-info-bg text-info border-info/30',
            pending: 'bg-warning-bg text-warning border-warning/30',
            online: 'bg-success-bg text-success border-success/30',
        };
        return html`<span class="px-2 py-0.5 text-xs font-medium rounded border ${colors[s] || colors.draft}">${s}</span>`;
    }

    protected scoreBar(score: number) {
        const pct = Math.round(score * 100);
        const color = pct >= 80 ? 'bg-success' : pct >= 60 ? 'bg-warning' : 'bg-danger';
        return html`
            <div class="flex items-center gap-2">
                <div class="w-24 bg-surface rounded-full h-1.5">
                    <div class="${color} h-1.5 rounded-full" style="width:${pct}%"></div>
                </div>
                <span class="text-xs font-mono">${pct}%</span>
            </div>`;
    }

}
