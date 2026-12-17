import { LitElement, html, nothing, type TemplateResult } from 'lit';
import { customElement, state } from 'lit/decorators.js';
import { api } from '../../lib/api';
import { t } from './shell-strings';
import { emitRailMessage, emitShellDeniedFromError } from './shell-telemetry';

interface McpTool {
    name: string;
    description?: string;
    inputSchema?: unknown;
}

interface PlanStep {
    [key: string]: unknown;
    description?: string;
    action?: string;
    tool?: string;
}

interface IntentPlanView {
    intent_type?: string;
    confidence?: number;
    steps?: PlanStep[];
    assumptions?: string[];
    status?: string;
    error?: string;
}

interface TranscriptRow {
    who: 'me' | 'agent';
    text: string;
    plan?: IntentPlanView | null;
    gap?: boolean;
}

/**
 * Agent fab + agent window — PLAN-M0-02 chrome region (draggable bubble → big
 * chat window; the mockup agent dock behavior).
 *
 * LANE LAW (AC-00-012 / O-01): this lane PLANS only. The composer binds
 * `POST /v1/intent/intent/query` with `execute` never set — governed execution
 * goes through the Approvals queue — and the lane renders ZERO Freeze-class
 * affordances (the ONE freeze launcher lives in the palette per screen 01).
 *
 * TOOL PARITY (AC-00-006): the tool list renders EXACTLY the live
 * `GET /v1/mcp-gateway/tools/list` `{tools: [...]}` payload (name · description
 * · inputSchema), permission-filtered server-side. On failure the list is
 * empty and the `spec-only · gap` marker is shown — never invented tools.
 */
/**
 * AC-00-012 lane-exclusion law — capability classes this lane can NEVER render
 * as the agent's own actions. `write:settings`-class = settings writes;
 * `Freeze`-class = the O-01 global-freeze family (the ONE freeze launcher lives
 * in the palette; the human typed `FREEZE <tenant-id>` confirm is its only
 * dispatch path). Both render as VISIBLE exclusions in the lane (fail-closed,
 * never hidden) and are only ever REQUESTABLE through the approval route — the
 * agent never freezes or lifts itself (00 §3) and never writes settings.
 */
export const AGENT_LANE_EXCLUDED = [
    { capability: 'Freeze (O-01 · voyant.mc.freeze_global)', kind: 'freeze' },
    { capability: 'write:settings', kind: 'settings' },
] as const;

export type AgentLaneExclusion = (typeof AGENT_LANE_EXCLUDED)[number];

@customElement('shell-agent-fab')
export class ShellAgentFab extends LitElement {
    @state() private _open = false;
    @state() private _maximized = false;
    @state() private _tools: McpTool[] = [];
    @state() private _toolsUnavailable = false;
    @state() private _rows: TranscriptRow[] = [];
    @state() private _draft = '';
    @state() private _busy = false;

    private _drag: { dx: number; dy: number } | null = null;

    createRenderRoot() { return this; }

    override connectedCallback() {
        super.connectedCallback();
        document.addEventListener('voyant:agent-focus', this._onFocus);
        document.addEventListener('voyant:escape', this._onEscape);
    }

    override disconnectedCallback() {
        document.removeEventListener('voyant:agent-focus', this._onFocus);
        document.removeEventListener('voyant:escape', this._onEscape);
        super.disconnectedCallback();
    }

    private _onFocus = () => {
        this._setOpen(true);
        this.updateComplete.then(() => {
            this.renderRoot.querySelector<HTMLInputElement>('.voyant-composer input')?.focus();
        });
    };

    private _onEscape = () => {
        if (this._open) this._setOpen(false);
    };

    /** Open/close state events let the topbar pane-toggle reflect reality. */
    private _setOpen(open: boolean) {
        this._open = open;
        this._maximized = open ? this._maximized : false;
        if (open) void this._loadTools();
        document.dispatchEvent(new CustomEvent('voyant-agent-state', {
            detail: { open },
        }));
    }

    /** Public toggle used by the topbar pane-toggle (chrome host). */
    toggle() {
        this._setOpen(!this._open);
    }

    /** EXACTLY the live tool list — failures render empty + honest gap. */
    private async _loadTools() {
        if (this._tools.length > 0 || this._toolsUnavailable) return;
        try {
            const payload = await api.get<{ tools?: McpTool[] }>('/mcp-gateway/tools/list');
            this._tools = payload.tools || [];
        } catch (err) {
            emitShellDeniedFromError(err);
            this._tools = [];
            this._toolsUnavailable = true;
        }
    }

    private _toggleOpen() {
        this._setOpen(!this._open);
    }

    private async _send() {
        const text = this._draft.trim();
        if (!text || this._busy) return;
        this._rows = [...this._rows, { who: 'me', text }];
        this._draft = '';
        this._busy = true;
        // §13 `voyant.shell.rail_message` — one emission per sent message.
        // `has_context` = the message joins an ongoing transcript (context is
        // present); the first message of a session carries none.
        emitRailMessage(text.length, this._rows.length > 1);
        try {
            // Plan-only: `execute` is never sent — execution is governed
            // through Approvals (O-11), never run from this lane.
            const res = await api.post<{ plan?: IntentPlanView }>('/intent/intent/query', { intent: text });
            const plan = res.plan ?? null;
            if (!plan || plan.status === 'unavailable') {
                this._rows = [...this._rows, {
                    who: 'agent',
                    text: t('shell.agent.planUnavailable'),
                    gap: true,
                    plan,
                }];
            } else {
                this._rows = [...this._rows, { who: 'agent', text: String(plan.intent_type ?? ''), plan }];
            }
        } catch (err) {
            emitShellDeniedFromError(err);
            this._rows = [...this._rows, {
                who: 'agent',
                text: `${t('shell.agent.planUnavailable')} · ${t('shell.agent.intentDown')}`,
                gap: true,
            }];
        }
        this._busy = false;
    }

    /**
     * AC-00-012 enforcement at render time: a plan step touching an excluded
     * capability class (`Freeze`-class / `write:settings`-class) is marked
     * EXCLUDED — it never renders as a runnable action of this lane, only as
     * an approval-routed request.
     */
    private _exclusionFor(step: PlanStep): string | null {
        const text = JSON.stringify(step);
        if (/write:settings/i.test(text)) return 'write:settings';
        if (/freeze/i.test(text)) return 'Freeze (O-01)';
        return null;
    }

    private _renderPlan(plan: IntentPlanView | null | undefined): TemplateResult | typeof nothing {
        if (!plan) return nothing;
        const steps = plan.steps || [];
        return html`
        <div class="voyant-plan-block">
            ${plan.confidence !== undefined
                ? html`<div class="step">${t('shell.agent.confidence')}: ${plan.confidence}</div>`
                : nothing}
            ${steps.map((s, i) => {
                const excluded = this._exclusionFor(s);
                return html`
                <div class="step">
                    ${i + 1}. ${String(s.description ?? s.action ?? s.tool ?? JSON.stringify(s))}
                    ${excluded
                        ? html`<span class="voyant-chip gap"><code>${excluded}</code> · ${t('shell.agent.excludedMark')}</span>`
                        : html`<span class="voyant-chip">${t('shell.agent.approvalRoute')}</span>`}
                </div>`;
            })}
            ${(plan.assumptions || []).length > 0
                ? html`<div class="step">${t('shell.agent.assumptions')}: ${plan.assumptions?.join(' · ')}</div>`
                : nothing}
            ${plan.status && plan.status !== 'ok'
                ? html`<div class="step"><span class="voyant-chip gap">${plan.status}</span>${plan.error ? ` ${plan.error}` : ''}</div>`
                : nothing}
        </div>`;
    }

    private _renderWindow() {
        return html`
        <div class="voyant-window-scrim" @click=${() => this._setOpen(false)}></div>
        <div class="voyant-window ${this._maximized ? 'maximized' : ''}" role="dialog" aria-modal="true"
            aria-label=${t('shell.topbar.agent')}>
            <div class="voyant-window-handle">
                <div>
                    <div class="t">${t('shell.topbar.agent')}</div>
                    <div class="s">${t('shell.agent.subtitle')}</div>
                </div>
                <div class="voyant-win-controls">
                    <button class="voyant-btn ghost xs" @click=${() => { this._maximized = !this._maximized; }}>
                        ${this._maximized ? t('shell.agent.minimize') : t('shell.agent.maximize')}
                    </button>
                    <button class="voyant-icon-btn" aria-label=${t('shell.agent.close')} title=${t('shell.agent.close')}
                        @click=${() => this._setOpen(false)}>×</button>
                </div>
            </div>
            <div class="voyant-window-body">
                <div class="voyant-inbox-group">${t('shell.agent.tools')}</div>
                ${this._toolsUnavailable
                    ? html`<div class="voyant-honesty-note">${t('shell.agent.toolsNote')} · ${t('shell.detail.unavailable')}</div>`
                    : this._tools.length === 0
                        ? html`<div class="voyant-inbox-empty">${t('shell.detail.unavailable')}</div>`
                        : html`
                            <div class="voyant-tool-list">
                                ${this._tools.map(tool => html`
                                    <div class="tool">
                                        <div class="n">${tool.name}</div>
                                        <div class="d">${tool.description ?? ''}</div>
                                        ${tool.inputSchema
                                            ? html`<div class="d"><code>${JSON.stringify(tool.inputSchema)}</code></div>`
                                            : nothing}
                                    </div>`)}
                            </div>
                            <div class="voyant-honesty-note">${t('shell.agent.toolsNote')}</div>`}

                <div class="voyant-inbox-group">${t('shell.agent.excludedTitle')}</div>
                <div class="voyant-tool-list">
                    ${AGENT_LANE_EXCLUDED.map((c) => html`
                        <div class="tool">
                            <div class="n"><code>${c.capability}</code></div>
                            <div class="d">${t('shell.agent.excludedMark')}</div>
                        </div>`)}
                </div>

                <div class="voyant-inbox-group">${t('shell.topbar.agent')}</div>
                ${this._rows.length === 0
                    ? html`<div class="voyant-inbox-empty">${t('shell.agent.empty')}</div>`
                    : this._rows.map(row => html`
                        <div class="voyant-agent-msg ${row.who === 'me' ? 'me' : ''}">
                            <span class="avatar">${row.who === 'me' ? t('shell.agent.you') : t('shell.agent.agentMark')}</span>
                            <div class="bubble">
                                ${row.text}
                                ${this._renderPlan(row.plan)}
                                ${row.gap ? html`<span class="mark">${t('shell.agent.planUnavailable')}</span>` : nothing}
                            </div>
                        </div>`)}
                <div class="voyant-honesty-note">${t('freeze.agentNote')}</div>
            </div>
            <div class="voyant-composer">
                <input type="text" .value=${this._draft} placeholder=${t('shell.agent.composer')}
                    aria-label=${t('shell.agent.composer')}
                    ?disabled=${this._busy}
                    @input=${(e: Event) => { this._draft = (e.target as HTMLInputElement).value; }}
                    @keydown=${(e: KeyboardEvent) => { if (e.key === 'Enter') void this._send(); }} />
                <button class="voyant-btn primary" ?disabled=${this._busy || this._draft.trim().length === 0}
                    @click=${() => void this._send()}>${t('shell.agent.send')}</button>
            </div>
        </div>`;
    }

    render() {
        return html`
        <button class="voyant-fab" aria-label=${t('shell.topbar.agent')} title=${t('shell.topbar.agent')}
            @click=${() => this._toggleOpen()}
            @pointerdown=${(e: PointerEvent) => {
                const fab = e.currentTarget as HTMLElement;
                const rect = fab.getBoundingClientRect();
                this._drag = { dx: e.clientX - rect.left, dy: e.clientY - rect.top };
                fab.setPointerCapture(e.pointerId);
            }}
            @pointermove=${(e: PointerEvent) => {
                if (!this._drag) return;
                const fab = e.currentTarget as HTMLElement;
                fab.style.left = `${e.clientX - this._drag.dx}px`;
                fab.style.top = `${e.clientY - this._drag.dy}px`;
                fab.style.right = 'auto';
                fab.style.bottom = 'auto';
                fab.style.position = 'fixed';
            }}
            @pointerup=${() => { this._drag = null; }}>
            ${t('shell.topbar.agent')}
        </button>
        ${this._open ? this._renderWindow() : nothing}`;
    }
}

declare global {
    interface HTMLElementTagNameMap {
        'shell-agent-fab': ShellAgentFab;
    }
}
