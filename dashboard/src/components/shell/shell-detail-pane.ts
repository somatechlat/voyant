import { LitElement, html, svg, nothing } from 'lit';
import { customElement, property, state } from 'lit/decorators.js';
import { api } from '../../lib/api';
import { getShortcuts, getSequences, type Shortcut, type SequenceShortcut } from '../../lib/keyboard';
import { t } from './shell-strings';
import { getSessionIdentity } from './shell-session';

interface ServiceRow {
    name: string;
    status: string;
    detail?: string;
}

/**
 * Detail pane (inspector) — PLAN-M0-02 chrome region.
 *
 * Honest data only (register §1.1 honest-status semantics):
 *  · services come from the live `GET /v1/admin/dashboard` `services` payload;
 *  · the readiness probe is wired to the documented `GET /ready` path and
 *    renders `unavailable` + the `spec-only · gap` marker when the dashboard
 *    proxy does not expose it (verified: `vite.config.ts` / `nginx.conf` proxy
 *    only `/v1/`, `/mcp`, `/ws/`);
 *  · session rows read the real session stores (or `unavailable`);
 *  · the keyboard-map card renders the ONE active map from `lib/keyboard.ts`.
 */
@customElement('shell-detail-pane')
export class ShellDetailPane extends LitElement {
    @property({ type: Boolean, reflect: true }) open = false;

    @state() private _services: ServiceRow[] = [];
    @state() private _servicesError = false;
    @state() private _ready: { status: string; checks: Array<{ name: string; status: string }> } | null = null;
    @state() private _readyUnavailable = true;

    createRenderRoot() { return this; }

    override async connectedCallback() {
        super.connectedCallback();
        await this.refresh();
    }

    /** Fetch the real status sources; failures render honest `unavailable`. */
    async refresh() {
        this._servicesError = false;
        try {
            const overview = await api.get<{ services?: Array<{ name: string; status: string; details?: string }> }>('/admin/dashboard');
            this._services = (overview.services || []).map(s => ({
                name: s.name,
                status: s.status,
                detail: s.details,
            }));
        } catch {
            this._services = [];
            this._servicesError = true;
        }

        // Documented probe path (voyant_project/urls.py `ready`) — not exposed
        // by the dashboard proxy today: spec-only · gap at this call site.
        this._readyUnavailable = true;
        this._ready = null;
        try {
            const res = await fetch('/ready', { headers: { 'Accept': 'application/json' } });
            if (res.ok) {
                const body = await res.json() as { status?: string; checks?: Record<string, { status?: string }> };
                const checks = Object.entries(body.checks || {}).map(([name, c]) => ({
                    name,
                    status: typeof c?.status === 'string' ? c.status : String(c?.status ?? 'unknown'),
                }));
                this._ready = { status: String(body.status ?? 'unknown'), checks };
                this._readyUnavailable = false;
            }
        } catch { /* stays unavailable — never fabricated */ }
    }

    private _close() {
        this.dispatchEvent(new CustomEvent('voyant-shell-command', {
            detail: { command: 'toggle-detail' },
            bubbles: true,
            composed: true,
        }));
    }

    private _chordGlyphs(s: Shortcut | SequenceShortcut): string {
        const mods = 'modifiers' in s ? s.modifiers || [] : [];
        let glyphs = '';
        if (mods.includes('meta')) glyphs += '⌘';
        if (mods.includes('ctrl')) glyphs += '⌃';
        if (mods.includes('alt')) glyphs += '⌥';
        if (mods.includes('shift')) glyphs += '⇧';
        if ('prefix' in s) return `${s.prefix} ${s.key}`;
        if (s.key === 'Escape') return `${glyphs}Esc`;
        return `${glyphs}${s.key.length === 1 ? s.key.toUpperCase() : s.key}`;
    }

    private _keymapRows() {
        const rows: Array<{ glyphs: string; description: string }> = [];
        for (const s of getShortcuts()) rows.push({ glyphs: this._chordGlyphs(s), description: s.description });
        for (const s of getSequences()) rows.push({ glyphs: this._chordGlyphs(s), description: s.description });
        return rows;
    }

    render() {
        if (!this.open) return nothing;
        const session = getSessionIdentity();
        const theme = document.documentElement.getAttribute('data-theme');
        const lang = document.documentElement.getAttribute('lang');
        return html`
        <aside class="voyant-shell-detail" role="complementary" aria-label=${t('shell.detail.title')}>
            <div class="voyant-detail-head">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"
                    stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                    ${svg`<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>`}
                </svg>
                <span class="t">${t('shell.detail.title')}</span>
                <button class="voyant-icon-btn" style="margin-left:auto" aria-label=${t('shell.pane.hide')}
                    title=${t('shell.pane.hide')} @click=${this._close}>
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"
                        stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                        ${svg`<polyline points="9 18 15 12 9 6"/>`}
                    </svg>
                </button>
            </div>

            <div class="voyant-detail-section">
                <div class="eyebrow">${t('shell.detail.system')}</div>
                ${this._servicesError || this._services.length === 0
                    ? html`<div class="voyant-kv"><span class="k">${t('shell.detail.system')}</span>
                            <span class="v"><span class="voyant-chip gap">${t('shell.detail.unavailable')}</span></span></div>`
                    : this._services.map(s => html`
                        <div class="voyant-kv">
                            <span class="k">${s.name}</span>
                            <span class="v">
                                <span class="voyant-chip ${s.status === 'healthy' || s.status === 'up' ? 'ok' : s.status === 'down' ? 'danger' : ''}">${s.status}</span>
                            </span>
                        </div>`)}
                <div class="voyant-kv">
                    <span class="k">${t('shell.detail.readiness')}</span>
                    <span class="v">${this._ready
                        ? html`<span class="voyant-chip ${this._ready.status === 'ready' ? 'ok' : 'danger'}">${this._ready.status}</span>`
                        : html`<span class="voyant-chip gap">${t('shell.detail.unavailable')}</span>`}</span>
                </div>
                ${this._readyUnavailable
                    ? html`<div class="voyant-honesty-note">${t('shell.detail.readinessGap')}</div>`
                    : this._ready?.checks.map(c => html`
                        <div class="voyant-kv"><span class="k">${c.name}</span>
                            <span class="v"><span class="voyant-chip ${c.status === 'up' ? 'ok' : c.status === 'down' ? 'danger' : ''}">${c.status}</span></span></div>`)}
            </div>

            <div class="voyant-detail-section">
                <div class="eyebrow">${t('shell.detail.session')}</div>
                <div class="voyant-kv"><span class="k">${t('shell.detail.tenant')}</span>
                    <span class="v">${session.tenantId ?? t('shell.detail.unavailable')}</span></div>
                <div class="voyant-kv"><span class="k">${t('shell.detail.user')}</span>
                    <span class="v">${session.username ?? t('shell.detail.unavailable')}</span></div>
                <div class="voyant-kv"><span class="k">${t('shell.detail.roles')}</span>
                    <span class="v">${session.roles.length > 0 ? session.roles.join(' · ') : t('shell.detail.unavailable')}</span></div>
            </div>

            <div class="voyant-detail-section">
                <div class="eyebrow">${t('shell.detail.env')}</div>
                <div class="voyant-kv"><span class="k">${t('shell.detail.theme')}</span>
                    <span class="v">${theme ?? t('shell.detail.unavailable')}</span></div>
                <div class="voyant-kv"><span class="k">${t('shell.detail.locale')}</span>
                    <span class="v">${lang ?? t('shell.detail.unavailable')}</span></div>
                <div class="voyant-kv"><span class="k">${t('shell.detail.routes')}</span>
                    <span class="v">${t('shell.detail.routesValue')}</span></div>
            </div>

            <div class="voyant-detail-section">
                <div class="eyebrow">${t('shell.detail.keymap')}</div>
                <div class="voyant-honesty-note" style="border-style:solid;border-color:var(--saas-border);background:var(--saas-bg-surface);color:var(--saas-text-secondary)">
                    ${t('shell.detail.keymapNote')} · ${t('shell.detail.singleMap')}
                </div>
                ${this._keymapRows().map(r => html`
                    <div class="voyant-map-row">
                        <span class="desc">${r.description}</span>
                        <span class="voyant-chip">${r.glyphs}</span>
                    </div>`)}
                <div class="voyant-honesty-note">${t('shell.detail.forwardIAGap')}</div>
            </div>
        </aside>`;
    }
}

declare global {
    interface HTMLElementTagNameMap {
        'shell-detail-pane': ShellDetailPane;
    }
}
