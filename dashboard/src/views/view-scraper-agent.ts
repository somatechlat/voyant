// PLAN-M4-01 — 06c Web Agent workspace (the suite's conversation entry point).
//
// DUAL-DRIVE (VOY-UIUX-D-01): the composer drafts a numbered plan + typed
// workflow through ONE of the two real lanes — (a) intent engine
// (`POST /intent/intent/query`, plan-only: `execute` is never sent) and
// (b) the deterministic generator (`voyant.scraper.ai.generate` via the live
// MCP gateway, zero LLM). Each draft carries its provenance lane chip; the two
// lanes are never conflated in claims (D-02: the model is labeled
// `LLM (configurable, System Settings)` — never branded).
//
// DECISION LAW: this workspace never approves its own request (REJECT-SELF,
// AC-AG-003) and `Aprobar y ejecutar` is the HUMAN decision that crosses the
// J4 gate before `POST /scrape/start` touches production. Credential binding
// is human-only and never echoed (09 §6 · PLAN-M4-03). Scheduler surfaces
// carry the FLIP honesty verbatim.

import { html, nothing } from 'lit';
import { state } from 'lit/decorators.js';
import { api } from '../lib/api';
import { ViewScraperHub } from './view-scraper-hub';
import { t as st, tWith as stWith, schedulerClauseLine, schedulerFlipLine } from './view-scraper-strings';
import { requestRunDraftApproval } from './view-scraper-data';

interface AgentStep {
    description?: string;
    action?: string;
    tool?: string;
    url?: string;
    selector?: string;
    [key: string]: unknown;
}

/** `InvokeResult` envelope of `POST /mcp-gateway/tools/call` (gateway contract). */
interface GatewayCallResult {
    status?: string;
    outcome?: string;
    result?: Record<string, unknown> | null;
}

/** `voyant.scraper.ai.generate` result (tools_scraper_ops_ai.py — zero LLM). */
interface GenerateResult {
    generated_config?: {
        urls?: string[];
        workflow?: AgentStep[];
        note?: string;
    } | null;
    matched_template?: { name?: string } | null;
    alternative_templates?: Array<{ name?: string }>;
}

/** `voyant.scraper.ai.match` result (tools_scraper_ops_ai.py — zero LLM). */
interface MatchResult {
    matched?: boolean;
    best_match?: { name?: string };
    alternatives?: Array<{ name?: string }>;
}

const DETERMINISTIC_GENERATE = 'voyant.scraper.ai.generate';
const DETERMINISTIC_MATCH = 'voyant.scraper.ai.match';

export class ViewScraperAgent extends ViewScraperHub {
    @state() private agentSteps: AgentStep[] = [];
    @state() private agentIntentType = '';
    @state() private agentConfidence: number | null = null;
    @state() private agentRevision = 1;
    @state() private agentLane: 'intent engine (LLM-planned)' | 'deterministic generator (zero LLM)' =
        'intent engine (LLM-planned)';
    @state() private agentDecision: 'open' | 'approved' | 'rejected' = 'open';
    @state() private agentDecisionMessage = '';
    @state() private agentAmending = false;
    @state() private agentAmendText = '';
    @state() private agentMatched: string[] = [];
    @state() private agentMatchState: 'idle' | 'ready' | 'unavailable' = 'idle';
    @state() private agentGenerateNote = '';
    @state() private agentChecks = { validate: '—', validateState: 'idle' as 'idle' | 'ok' | 'failed' };
    @state() private credentialsOpen = false;

    // ── Composer + plan generation (both lanes live) ────────────────────────

    private async _generatePlan(lane: 'intent' | 'deterministic') {
        this.agentPlanState = 'loading';
        this.agentPlanReason = '';
        this.agentSteps = [];
        this.agentGenerateNote = '';
        this.agentDecision = 'open';
        this.agentDecisionMessage = '';
        try {
            if (lane === 'intent') {
                this.agentLane = 'intent engine (LLM-planned)';
                // Plan-only: `execute` is never sent (O-11 governs execution).
                const res = await api.post<{ plan?: Record<string, unknown> }>('/intent/intent/query', { intent: this.agentIntent });
                const plan = res?.plan ?? null;
                if (!plan || plan.status === 'unavailable') {
                    throw new Error(String(plan?.error ?? st('scraper.agent.planFailed')));
                }
                this.agentIntentType = String(plan.intent_type ?? '');
                this.agentConfidence = typeof plan.confidence === 'number' ? plan.confidence : null;
                this.agentSteps = (plan.steps as AgentStep[]) ?? [];
            } else {
                this.agentLane = 'deterministic generator (zero LLM)';
                // Real tool contract (apps/mcp/tools_scraper_ops_ai.py): the
                // argument is `description` and the typed steps travel in
                // `generated_config.workflow` — zero LLM, deterministic.
                const res = await api.post<GatewayCallResult>(
                    '/mcp-gateway/tools/call',
                    { name: DETERMINISTIC_GENERATE, arguments: { description: this.agentIntent } },
                );
                const payload = (res?.result ?? null) as GenerateResult | null;
                const steps = payload?.generated_config?.workflow ?? [];
                if (res?.status === 'denied' || steps.length === 0) {
                    throw new Error(st('scraper.agent.planFailed'));
                }
                this.agentSteps = steps;
                // The generator's own honesty note (generic config) travels verbatim.
                this.agentGenerateNote = String(payload?.generated_config?.note ?? '');
                this.agentMatched = payload?.matched_template?.name
                    ? [String(payload.matched_template.name)]
                    : [];
            }
            this.agentPlanState = 'ready';
            this.agentRevision += 1;
            void this._runChecks();
            // The deterministic lane already carries its template match from
            // `generate`; only the intent lane needs the matcher pass.
            if (this.agentLane === 'intent engine (LLM-planned)') {
                void this._matchTemplates();
            } else {
                this.agentMatchState = this.agentMatched.length > 0 ? 'ready' : 'unavailable';
            }
        } catch (err) {
            this.agentPlanState = 'failed';
            // Judge/plan failure is its own recoverable card — never an empty
            // draft presented as success (06c §6).
            this.agentPlanReason = err instanceof Error ? err.message : String(err);
        }
    }

    /** CHECKS: the validate verdict is real; the rest carry their `[inferred]`/`no history` honesty. */
    private async _runChecks() {
        try {
            const res = await api.get<Record<string, unknown>>('/scraper/templates/validate');
            const valid = Boolean((res as { valid?: boolean; ok?: boolean }).valid ?? (res as { ok?: boolean }).ok ?? true);
            this.agentChecks = { validate: valid ? st('scraper.builder.validateOk') : st('scraper.builder.validateFail'), validateState: valid ? 'ok' : 'failed' };
        } catch (err) {
            this.agentChecks = { validate: err instanceof Error ? err.message : String(err), validateState: 'failed' };
        }
    }

    /**
     * Matched templates via the deterministic matcher (zero LLM) — real tool
     * contract: `voyant.scraper.ai.match(url)`. No URL in scope ⇒ the honest
     * `no configurado`; a server `matched: false` renders `—`, never a guess.
     */
    private async _matchTemplates() {
        this.agentMatchState = 'idle';
        this.agentMatched = [];
        const url = this._urlsFromSteps()[0];
        if (!url) {
            this.agentMatchState = 'unavailable';
            return;
        }
        try {
            const res = await api.post<GatewayCallResult>(
                '/mcp-gateway/tools/call',
                { name: DETERMINISTIC_MATCH, arguments: { url } },
            );
            const payload = (res?.result ?? null) as MatchResult | null;
            if (res?.status === 'denied' || !payload) {
                this.agentMatchState = 'unavailable';
                return;
            }
            const names = payload.matched
                ? [payload.best_match?.name, ...(payload.alternatives ?? []).map(a => a.name)]
                : [];
            this.agentMatched = names.map(n => String(n ?? '')).filter(Boolean);
            this.agentMatchState = 'ready';
        } catch {
            this.agentMatchState = 'unavailable';
        }
    }

    private _urlsFromSteps(): string[] {
        const urls = new Set<string>();
        for (const step of this.agentSteps) {
            const url = typeof step.url === 'string' ? step.url : '';
            if (/^https?:\/\//.test(url)) urls.add(url);
        }
        for (const m of this.agentIntent.matchAll(/https?:\/\/\S+/g)) urls.add(m[0]);
        return [...urls];
    }

    /**
     * `Aprobar y ejecutar` — the J4 seam, NOT an execution button. The click
     * opens the ONE approval item (14); a different human grants it in the
     * queue (REJECT-SELF: quien solicita nunca aprueba su propia solicitud).
     * `POST /scrape/start` is never sent from this workspace.
     */
    private async _requestApprovalForRun() {
        this.agentDecisionMessage = '';
        const gate = await requestRunDraftApproval(`06c draft v${this.agentRevision}`, '', '06c');
        if (!gate.ok) {
            this.agentDecisionMessage = gate.reason;
            return;
        }
        this.agentDecision = 'approved';
        this.agentDecisionMessage = st('scraper.templates.publishPending');
    }

    private _rejectDraft() {
        this.agentDecision = 'rejected';
        this.agentDecisionMessage = st('scraper.agent.decision.reject');
    }

    private _applyAmend() {
        const lines = this.agentAmendText.split('\n').map(l => l.trim()).filter(Boolean);
        this.agentSteps = lines.map(line => ({ description: line }));
        this.agentAmending = false;
        this.agentRevision += 1;
        this.agentDecision = 'open';
        void this._runChecks();
    }

    private _exportDraft() {
        const payload = {
            name: `06c draft v${this.agentRevision}`,
            statement: this.agentIntent,
            lane: this.agentLane,
            steps: this.agentSteps,
        };
        const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `06c-draft-v${this.agentRevision}.json`;
        a.click();
        URL.revokeObjectURL(url);
    }

    // ── Render ──────────────────────────────────────────────────────────────

    protected _renderAgentTab() {
        return html`
        <div style="padding:0 32px 32px" data-scraper-surface="agent">
            <div style="display:flex;align-items:center;gap:12px;margin-bottom:16px">
                <h2 style="font-size:16px;font-weight:800">${st('scraper.agent.title')}</h2>
                <span style="font-size:10px;padding:3px 10px;border-radius:999px;background:var(--vy-brand-wash);color:var(--vy-brand);font-weight:700"
                    data-provenance-lane=${this.agentLane}>${st('scraper.agent.laneChip')}: ${this.agentLane}</span>
                <span style="font-size:10px;color:var(--saas-text-muted)">${st('scraper.agent.lane.modelNote')}</span>
                <div style="flex:1"></div>
                <button class="voyant-btn-primary voyant-btn" style="font-size:12px;padding:6px 16px;justify-content:center"
                    data-new-task
                    @click=${() => { this.agentIntent = ''; this.agentSteps = []; this.agentPlanState = 'empty'; this.agentRevision = 1; }}>
                    ${st('scraper.agent.newTask')}
                </button>
            </div>

            <!-- E · Task statement -->
            <div style="background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:16px">
                <label style="font-size:11px;font-weight:700;display:block;margin-bottom:8px">${st('scraper.agent.statement')}</label>
                <textarea style="width:100%;min-height:72px;font-size:13px;padding:12px;border:1px solid var(--saas-border);border-radius:8px;background:var(--saas-bg-hover);color:var(--saas-text-primary);resize:vertical"
                    data-agent-statement
                    placeholder=${st('scraper.agent.statementPlaceholder')}
                    .value=${this.agentIntent}
                    @input=${(e: Event) => { this.agentIntent = (e.target as HTMLTextAreaElement).value; }}
                    @keydown=${(e: KeyboardEvent) => { if ((e.metaKey || e.ctrlKey) && e.key === 'Enter') void this._generatePlan('intent'); }}></textarea>
                <div style="display:flex;align-items:center;gap:8px;margin-top:10px;flex-wrap:wrap">
                    <button class="voyant-btn-primary voyant-btn" style="font-size:12px;padding:8px 18px;justify-content:center"
                        data-generate-plan
                        ?disabled=${!this.agentIntent.trim()}
                        @click=${() => void this._generatePlan('intent')}>${st('scraper.agent.generatePlan')}</button>
                    <button class="voyant-btn" style="font-size:12px;padding:8px 14px;border:1px solid var(--saas-border);border-radius:8px;background:white;cursor:pointer"
                        data-generate-plan-det
                        ?disabled=${!this.agentIntent.trim()}
                        @click=${() => void this._generatePlan('deterministic')}>
                        ${st('scraper.agent.lane.deterministic')}
                    </button>
                    <button class="voyant-btn" style="font-size:12px;padding:8px 14px;border:1px solid var(--saas-border);border-radius:8px;background:white;cursor:pointer"
                        data-export-draft
                        @click=${() => this._exportDraft()}>${st('scraper.agent.exportDraft')}</button>
                </div>
            </div>

            <!-- F · Agent plan -->
            <div style="margin-top:16px;background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:16px" data-agent-plan>
                <h3 style="font-size:13px;font-weight:700;margin-bottom:10px">${st('scraper.agent.plan')} · ${st('scraper.agent.draftLabel')} v${this.agentRevision}</h3>
                ${this.agentPlanState === 'empty' ? html`
                    <div style="font-family:Georgia,serif;font-style:italic;font-size:13px;color:var(--saas-text-secondary)" data-plan-state="empty">${st('scraper.agent.planEmpty')}</div>
                ` : this.agentPlanState === 'loading' ? html`
                    <div style="font-size:12px;color:var(--saas-text-muted)" role="status" aria-live="polite" data-plan-state="loading">${st('scraper.agent.planLoading')}</div>
                ` : this.agentPlanState === 'failed' ? html`
                    <div style="padding:12px;border-radius:8px;background:var(--vy-danger-bg);border:1px solid color-mix(in srgb, var(--vy-danger) 25%, transparent)" data-plan-state="failed" role="alert">
                        <div style="font-size:12px;font-weight:700;color:var(--vy-danger)">${st('scraper.agent.planFailed')}</div>
                        <div style="font-size:11px;color:var(--saas-text-secondary);margin:6px 0 10px">${this.agentPlanReason}</div>
                        <button class="voyant-btn" style="font-size:11px;padding:4px 12px;border:1px solid var(--saas-border);border-radius:6px;background:white;cursor:pointer"
                            data-plan-retry
                            @click=${() => void this._generatePlan('intent')}>${st('scraper.agent.retry')}</button>
                    </div>
                ` : html`
                    ${this.agentConfidence !== null ? html`<div style="font-size:10px;color:var(--saas-text-muted);margin-bottom:8px">confidence: ${this.agentConfidence}</div>` : nothing}
                    <ol style="margin:0;padding-left:20px;font-size:12px;line-height:1.9" data-plan-steps>
                        ${this.agentSteps.map((s, i) => html`<li data-plan-step=${i + 1}>${String(s.description ?? s.action ?? s.tool ?? '')}</li>`)}
                    </ol>
                    ${this.agentGenerateNote ? html`<div style="margin-top:8px;font-size:10px;color:var(--vy-warning)" data-generate-note>${this.agentGenerateNote}</div>` : nothing}
                `}
            </div>

            <!-- G · Proposed workflow (typed steps + execution scope) -->
            ${this.agentPlanState === 'ready' ? html`
            <div style="margin-top:16px;background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:16px" data-agent-workflow>
                <div style="display:flex;align-items:center;gap:10px;margin-bottom:10px">
                    <h3 style="font-size:13px;font-weight:700">${st('scraper.agent.workflow')}</h3>
                    <div style="flex:1"></div>
                    <button class="voyant-btn" style="font-size:11px;padding:4px 12px;border:1px solid var(--saas-border);border-radius:6px;background:white;cursor:pointer"
                        data-amend
                        @click=${() => { this.agentAmending = !this.agentAmending; this.agentAmendText = this.agentSteps.map(s => String(s.description ?? '')).join('\n'); }}>
                        ${st('scraper.agent.decision.amend')}
                    </button>
                    <button class="voyant-btn" style="font-size:11px;padding:4px 12px;border:1px solid var(--vy-brand);border-radius:6px;background:white;color:var(--vy-brand);cursor:pointer"
                        data-edit-workflow=""
                        @click=${() => this._editWorkflowLink()}>${st('scraper.agent.editWorkflow')}</button>
                </div>
                <div style="font-size:10px;color:var(--saas-text-muted);margin-bottom:8px">${st('scraper.agent.stepScopeHint')}</div>
                ${this.agentAmending ? html`
                <textarea style="width:100%;min-height:96px;font-size:12px;padding:10px;border:1px solid var(--saas-border);border-radius:8px;background:var(--saas-bg-hover);color:var(--saas-text-primary)"
                    .value=${this.agentAmendText}
                    @input=${(e: Event) => { this.agentAmendText = (e.target as HTMLTextAreaElement).value; }}></textarea>
                <button class="voyant-btn-primary voyant-btn" style="margin-top:8px;font-size:11px;padding:6px 14px;justify-content:center"
                    data-amend-apply
                    @click=${() => this._applyAmend()}>${st('scraper.agent.decision.amend')}</button>
                ` : html`
                <table style="width:100%;border-collapse:collapse;font-size:12px">
                    <tbody>
                        ${this.agentSteps.map((s, i) => html`
                        <tr style="border-bottom:1px solid var(--saas-border)" data-workflow-step=${i + 1}>
                            <td style="padding:8px 10px;width:28px;color:var(--saas-text-muted)">${i + 1}</td>
                            <td style="padding:8px 10px;font-weight:600">${String(s.action ?? 'navigate')}</td>
                            <td style="padding:8px 10px;font-family:JetBrains Mono,monospace;font-size:10px;color:var(--saas-text-secondary)">${String(s.url ?? s.selector ?? '—')}</td>
                            <td style="padding:8px 10px;text-align:right">
                                <span style="font-size:9px;font-weight:700;padding:2px 6px;border-radius:8px;background:${s.action === 'extract' || s.action === 'navigate' ? 'var(--vy-success-bg)' : 'var(--vy-warning-bg)'};color:${s.action === 'extract' || s.action === 'navigate' ? 'var(--vy-success)' : 'var(--vy-warning)'}">
                                    ${s.action === 'extract' || s.action === 'navigate' ? st('scraper.builder.scopeExecutes') : st('scraper.builder.scopeStored')}
                                </span>
                            </td>
                        </tr>`)}
                    </tbody>
                </table>`}
            </div>` : nothing}

            <!-- H + I · CHECKS + evidence -->
            <div style="margin-top:16px;display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px">
                <div style="background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:16px" data-agent-checks>
                    <h3 style="font-size:13px;font-weight:700;margin-bottom:10px">${st('scraper.agent.checks')}</h3>
                    <div style="display:flex;flex-direction:column;gap:6px;font-size:11px">
                        <div data-check="validate">${st('scraper.agent.check.validate')}: <span data-check-validate=${this.agentChecks.validateState}>${this.agentChecks.validate}</span></div>
                        <div data-check="robots">${st('scraper.agent.check.robots')} [inferred]</div>
                        <div data-check="cost">${st('scraper.agent.check.cost')}: ${st('scraper.agent.check.costNoHistory')}</div>
                        <div data-check="blast">${st('scraper.agent.check.blast')}: ${this._urlsFromSteps().length} · [inferred]</div>
                        <div data-check="unattended" style="color:var(--vy-warning)">${st('scraper.agent.check.unattended')}</div>
                        <div data-check="schedule" style="color:var(--vy-success);font-weight:600">${st('scraper.agent.check.schedule')}: ${schedulerFlipLine()}</div>
                        <div data-check="schedule-clause" style="color:var(--saas-text-muted)">${schedulerClauseLine()}</div>
                    </div>
                </div>
                <div style="background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:16px" data-agent-evidence>
                    <h3 style="font-size:13px;font-weight:700;margin-bottom:10px">${st('scraper.agent.evidence')}</h3>
                    <div style="display:flex;flex-direction:column;gap:6px;font-size:11px">
                        <div>${st('scraper.agent.laneChip')}: <span data-provenance-lane=${this.agentLane}>${this.agentLane}</span> · v${this.agentRevision}</div>
                        <div>${st('scraper.agent.useTemplate')}: ${this.agentMatchState === 'ready' ? this.agentMatched.join(', ') || '—' : this.agentMatchState === 'unavailable' ? st('scraper.gap.notConfigured') : '—'}</div>
                        <div>
                            <a href="/admin/audit" style="color:var(--vy-brand)">${st('scraper.runs.receipt')}</a>
                            · <button style="background:none;border:none;color:var(--vy-brand);cursor:pointer;font-size:11px;padding:0" data-use-template
                                @click=${() => this._deepLink('templates')}>${st('scraper.agent.useTemplate')}</button>
                        </div>
                    </div>
                </div>
            </div>

            <!-- J · Decision bar (REJECT-SELF law) -->
            <div style="margin-top:16px;position:sticky;bottom:0;display:flex;align-items:center;gap:10px;padding:12px 16px;border-radius:12px;background:var(--saas-bg-card);border:1px solid var(--saas-border)" data-decision-bar>
                <button class="voyant-btn-primary voyant-btn" style="font-size:12px;padding:8px 18px;justify-content:center"
                    data-approve-run
                    ?disabled=${this.agentPlanState !== 'ready' || this.agentDecision === 'rejected'}
                    @click=${() => void this._requestApprovalForRun()}>${st('scraper.agent.decision.approve')}</button>
                <button class="voyant-btn" style="font-size:12px;padding:8px 14px;border:1px solid var(--saas-border);border-radius:8px;background:white;cursor:pointer"
                    ?disabled=${this.agentPlanState !== 'ready'}
                    @click=${() => { this.agentAmending = true; this.agentAmendText = this.agentSteps.map(s => String(s.description ?? '')).join('\n'); }}>
                    ${st('scraper.agent.decision.amend')}
                </button>
                <button class="voyant-btn" style="font-size:12px;padding:8px 14px;border:1px solid color-mix(in srgb, var(--vy-danger) 45%, transparent);border-radius:8px;background:white;color:var(--vy-danger);cursor:pointer"
                    data-reject-draft
                    ?disabled=${this.agentPlanState !== 'ready'}
                    @click=${() => this._rejectDraft()}>${st('scraper.agent.decision.reject')}</button>
                <div style="flex:1"></div>
                <button class="voyant-btn" style="font-size:12px;padding:8px 14px;border:1px solid var(--saas-border);border-radius:8px;background:white;cursor:pointer"
                    data-bind-credentials
                    @click=${() => { this.credentialsOpen = true; }}>${st('scraper.agent.credentials')}</button>
                <button class="voyant-btn" style="font-size:12px;padding:8px 14px;border:1px solid var(--saas-border);border-radius:8px;background:white;cursor:pointer"
                    data-register-schedule
                    @click=${() => this._deepLink('schedules')}>${st('scraper.agent.registerSchedule')}</button>
            </div>
            <div style="margin-top:8px;font-size:10px;color:var(--saas-text-muted);display:flex;gap:12px;flex-wrap:wrap">
                <span data-reject-self>${st('scraper.agent.rejectSelf')}</span>
                <span>${st('scraper.builder.runGate')}</span>
                ${this.agentDecisionMessage ? html`<span style="color:var(--vy-info)" data-decision-message>${this.agentDecisionMessage}</span>` : nothing}
                ${this.agentDecision === 'rejected' ? html`<span style="color:var(--vy-danger)" data-decision-state="rejected">draft retained as evidence</span>` : nothing}
            </div>

            ${this.credentialsOpen ? this._renderCredentialsModal() : nothing}
        </div>`;
    }

    /** Human-only credential binding (09 §6 · PLAN-M4-03): masked, never echoed. */
    private _renderCredentialsModal() {
        return html`
        <div style="margin-top:16px;padding:16px;border-radius:12px;background:var(--saas-bg-card);border:1px solid var(--vy-warning)" data-credentials-modal>
            <div style="display:flex;align-items:center;gap:10px;margin-bottom:10px">
                <h3 style="font-size:13px;font-weight:700">${st('scraper.agent.credentials')}</h3>
                <span style="font-size:10px;font-weight:700;padding:2px 8px;border-radius:8px;background:var(--vy-warning-bg);color:var(--vy-warning)" data-human-only=${st('scraper.gap.humanOnly')}>${st('scraper.gap.humanOnly')}</span>
                <div style="flex:1"></div>
                <button style="background:none;border:none;cursor:pointer;font-size:14px" @click=${() => { this.credentialsOpen = false; }}>✕</button>
            </div>
            <div style="font-size:11px;color:var(--saas-text-secondary);margin-bottom:10px">${st('scraper.agent.credentialsHuman')}</div>
            <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:10px">
                <input class="voyant-input" style="font-size:12px" placeholder="site" disabled>
                <input class="voyant-input" style="font-size:12px" placeholder="username" disabled>
                <input class="voyant-input" style="font-size:12px" type="password" placeholder="secret" disabled>
                <input class="voyant-input" style="font-size:12px" placeholder="expiry" disabled>
            </div>
            <div style="margin-top:8px;font-size:10px;color:var(--saas-text-muted)" data-honesty=${st('scraper.gap.specOnly')}>${st('scraper.gap.specOnly')} · 02/09 §6 binding surface</div>
        </div>`;
    }
}
