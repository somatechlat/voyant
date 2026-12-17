import { LitElement, html, nothing, svg } from 'lit';
import { customElement, property, state } from 'lit/decorators.js';
import { api } from '../../lib/api';
import {
    affordancesForScreen,
    chipKindFor,
    chipTextFor,
    parseGatewayCatalog,
    screenForPath,
    CHIP_TEXT,
    REGISTERED_TOOL_COUNT_PIN,
    type ToolAffordance,
    type ToolChipKind,
    type ToolScreenId,
} from '../../lib/tool-map';
import { t as tm, tWith } from '../gateway/tool-map-strings';
import { t } from './shell-strings';

/**
 * Bottom tool-sheet — PLAN-M0-02 chrome region (one sheet per screen carrying
 * the current screen's tools; the agent drives the same tools).
 *
 * PLAN-M3-01 (screens 07 · 08 · 24): the sheet's screen tools are mapped 1:1
 * to registered MCP tools. Every affordance carries the tool name it drives
 * (`GET /v1/mcp-gateway/tools/list` is the catalog of record) and renders an
 * honest chip — `registrado` only when the live payload contains the name,
 * `spec-only · gap` when the name is unregistered/renamed or the annex marks
 * the gap permanent, `unavailable` when the catalog cannot be verified
 * (RFP-S07 §4 marker 4 — never a guessed permission state), `simulated` /
 * `deterministic · zero-LLM` for the permanent 07 §4 marker-2 behaviours,
 * `solo humano` for the ops verbs no agent may ever execute. The mapping
 * table lives in `lib/tool-map.ts` (pure — the Playwright spec imports the
 * same rows and the same chip vocabulary).
 *
 * The chrome-wide controls rendered here are real where the backend contract
 * is real: inbox open, system status (inspector), X-Tenant-ID clipboard
 * (`Copy X-Tenant-ID` — the tenant-binding contract, O-40) and the keyboard
 * map. Theme/locale switching is owned by the theme/i18n planes and is NOT
 * shipped here — those entries render honestly as `spec-only · gap`.
 */
@customElement('shell-tool-sheet')
export class ShellToolSheet extends LitElement {
    @property({ type: Boolean, reflect: true }) open = true;

    /**
     * Screen override (test/mount hook). When empty the screen is derived
     * from the current route (`lib/tool-map.ts` SCREEN_ROUTES). Screen 24
     * has no shipped route — its rows render through this property.
     */
    @property({ type: String }) screen = '';

    /** Registered tool names from the live gateway catalog (fail-closed null). */
    @state() private _catalog: Set<string> | null = null;
    @state() private _catalogLoaded = false;

    createRenderRoot() { return this; }

    override connectedCallback() {
        super.connectedCallback();
        window.addEventListener('popstate', this._onPopstate);
        void this._loadCatalog();
    }

    override disconnectedCallback() {
        window.removeEventListener('popstate', this._onPopstate);
        super.disconnectedCallback();
    }

    /** Route changes re-derive the screen block (no shell-chrome edit needed). */
    private _onPopstate = () => {
        this.requestUpdate();
    };

    private async _loadCatalog() {
        if (this._catalogLoaded) return;
        try {
            const payload = await api.get<unknown>('/mcp-gateway/tools/list');
            this._catalog = parseGatewayCatalog(payload);
        } catch {
            // Fail-closed: without the payload nothing is claimed registered.
            this._catalog = null;
        } finally {
            this._catalogLoaded = true;
        }
    }

    private _command(command: string) {
        this.dispatchEvent(new CustomEvent('voyant-shell-command', {
            detail: { command },
            bubbles: true,
            composed: true,
        }));
    }

    private async _copyTenant() {
        let tenant: string | null = null;
        try {
            const raw = localStorage.getItem('voyant_user');
            if (raw) tenant = (JSON.parse(raw) as { tenant_id?: string }).tenant_id ?? null;
        } catch { /* ignore */ }
        if (!tenant) {
            // No bound tenant in the session — never copy a fabricated id.
            this.dispatchEvent(new CustomEvent('voyant-shell-toast', {
                detail: { message: t('freeze.tenantGap') },
                bubbles: true,
                composed: true,
            }));
            return;
        }
        try {
            await navigator.clipboard.writeText(tenant);
            this.dispatchEvent(new CustomEvent('voyant-shell-toast', {
                detail: { message: t('shell.sheet.copyTenantDone') },
                bubbles: true,
                composed: true,
            }));
        } catch { /* clipboard unavailable — nothing to claim */ }
    }

    private get _screen(): ToolScreenId | null {
        return (this.screen as ToolScreenId | null) || screenForPath(window.location.pathname);
    }

    /** Honest chip class for one resolved kind. */
    private _chipClass(kind: ToolChipKind): string {
        if (kind === 'registered') return 'ok';
        if (kind === 'spec-only · gap' || kind === 'simulated' || kind === 'deterministic' || kind === 'unavailable') return 'gap';
        return '';
    }

    /** The honest note copy rendered under the row (never a soft claim). */
    private _noteFor(row: ToolAffordance, kind: ToolChipKind): string {
        switch (kind) {
            case 'spec-only · gap':
                return row.gapKey
                    ? tm(row.gapKey)
                    : row.tool
                        ? tWith('toolmap.gap.unregistered', { name: row.tool })
                        : tm('toolmap.catalogUnavailable');
            case 'unavailable':
                return tm('toolmap.catalogUnavailable');
            case 'solo humano':
                return row.noteKey ? tm(row.noteKey) : '';
            case 'simulated':
                return row.noteKey ? tm(row.noteKey) : tm('toolmap.sim.skillExecute');
            case 'deterministic':
                return row.noteKey ? tm(row.noteKey) : tm('toolmap.sim.aiDeterministic');
            default:
                return row.noteKey ? tm(row.noteKey) : tm('toolmap.registeredNote');
        }
    }

    private _row(row: ToolAffordance) {
        const kind = chipKindFor(row, this._catalog);
        const text = chipTextFor(row, this._catalog);
        const label = row.labelFromTool && row.tool ? row.tool : tm(row.labelKey);
        const note = this._noteFor(row, kind);
        return html`
        <div class="voyant-tool-map-row" data-tool-affordance=${row.id} data-tool-state=${kind}
            data-tool-name=${row.tool ?? ''} role="group"
            aria-label=${`${label}${row.tool ? ` · ${row.tool}` : ''} · ${text}${note ? ` · ${note}` : ''}`}>
            <span class="voyant-tool-map-label">${label}</span>
            ${row.tool
                ? html`<span class="voyant-chip" data-tool-name-chip=${row.tool}><code>${row.tool}</code></span>`
                : nothing}
            <span class="voyant-chip ${this._chipClass(kind)}" data-tool-chip data-tool-state=${kind}>${text}</span>
            ${note ? html`<div class="voyant-tool-map-note">${note}</div>` : nothing}
        </div>`;
    }

    /** Per-screen mapping block — PLAN-M3-01 (screens 07 · 08 · 24). */
    private _toolMap() {
        const screen = this._screen;
        if (!screen) return nothing;
        const rows = affordancesForScreen(screen);
        const sections: Array<{ key: string; rows: ToolAffordance[] }> = [];
        for (const row of rows) {
            const last = sections[sections.length - 1];
            if (last && last.key === row.sectionKey) last.rows.push(row);
            else sections.push({ key: row.sectionKey, rows: [row] });
        }
        return html`
        <div class="voyant-tool-map" role="group" data-screen-tools=${screen}
            aria-label=${`${tm('toolmap.title')} · ${tm(`toolmap.screenName.${screen}`)}`}>
            <style>
                .voyant-tool-map { border-top: 1px solid var(--saas-border); padding: var(--sp-2) 0; margin-top: var(--sp-2); }
                .voyant-tool-map-head .t { display: block; font-family: var(--saas-font-mono, monospace); font-size: 11px; color: var(--saas-text-primary); }
                .voyant-tool-map-head .s, .voyant-tool-map .s { display: block; font-family: var(--saas-font-mono, monospace); font-size: 10px; color: var(--saas-text-secondary); margin: var(--sp-1) 0; }
                .voyant-tool-map-body { max-height: 32vh; overflow-y: auto; }
                .voyant-tool-map-section { margin: var(--sp-2) 0 var(--sp-1); }
                .voyant-tool-map-row { display: flex; flex-wrap: wrap; align-items: center; gap: var(--sp-2); padding: var(--sp-1) 0; border-bottom: 1px solid var(--saas-border); }
                .voyant-tool-map-label { font-family: var(--saas-font-mono, monospace); font-size: 11px; color: var(--saas-text-primary); }
                .voyant-tool-map-note { flex-basis: 100%; font-family: var(--saas-font-mono, monospace); font-size: 10px; line-height: 1.5; color: var(--saas-text-secondary); }
                .voyant-tool-map-foot { display: flex; flex-wrap: wrap; gap: var(--sp-2); margin-top: var(--sp-2); }
            </style>
            <div class="voyant-tool-map-head">
                <span class="t">${tm('toolmap.title')} · ${tm(`toolmap.screenName.${screen}`)}</span>
                <span class="s">${tm('toolmap.subtitle')}</span>
            </div>
            <div class="voyant-tool-map-body">
                ${sections.map((section) => html`
                    <div class="voyant-tool-map-section s" data-tool-section=${section.key}>${tm(section.key)}</div>
                    ${section.rows.map(r => this._row(r))}
                `)}
            </div>
            <div class="voyant-tool-map-foot">
                ${this._catalog !== null
                    ? html`<span class="voyant-chip" data-tool-catalog-count=${this._catalog.size}>${tWith('toolmap.catalogCount', { count: String(this._catalog.size) })}</span>`
                    : html`<span class="voyant-chip gap" data-tool-state="spec-only · gap" data-tool-catalog-unavailable>${tm('toolmap.catalogUnavailable')}</span>`}
                ${this._catalog !== null && this._catalog.size !== REGISTERED_TOOL_COUNT_PIN
                    ? html`<span class="voyant-chip gap" data-tool-state="spec-only · gap" data-tool-catalog-mismatch>${tWith('toolmap.catalogMismatch', { count: String(this._catalog.size), pin: String(REGISTERED_TOOL_COUNT_PIN) })}</span>`
                    : nothing}
                ${screen === '24'
                    ? html`<span class="voyant-chip gap" data-tool-state="spec-only · gap">${tm('toolmap.catalog82')}</span>`
                    : nothing}
            </div>
        </div>`;
    }

    render() {
        return html`
        <section class="voyant-sheet ${this.open ? 'open' : ''}" aria-label=${t('shell.sheet.title')}>
            <button class="voyant-sheet-handle" aria-expanded=${this.open ? 'true' : 'false'}
                @click=${() => this._command('toggle-sheet')}>
                <span class="grip" aria-hidden="true"></span>
                <span>
                    <span class="t">${t('shell.sheet.title')}</span>
                    <span class="s">${t('shell.sheet.screen')}</span>
                </span>
                <span class="collapse">${this.open
                    ? svg`<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="18 15 12 9 6 15"/></svg>`
                    : svg`<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="6 9 12 15 18 9"/></svg>`}</span>
            </button>
            <div class="voyant-tool-body">
                ${this._toolMap()}
                <button class="voyant-btn" @click=${() => this._command('open-inbox')}>${t('shell.sheet.openInbox')}</button>
                <button class="voyant-btn" @click=${() => this._command('toggle-detail')}>${t('shell.sheet.systemStatus')}</button>
                <button class="voyant-btn" @click=${() => void this._copyTenant()}>${t('shell.sheet.copyTenant')}</button>
                <button class="voyant-btn" @click=${() => this._command('toggle-help')}>${t('shell.sheet.keymap')}</button>
                <button class="voyant-btn" @click=${() => this._command('focus-agent')}>${t('shell.sheet.focusAgent')}</button>
                <span class="voyant-chip gap">${t('shell.sheet.themeGap')}</span>
                <span class="voyant-chip gap">${t('shell.sheet.localeGap')}</span>
            </div>
        </section>`;
    }
}

declare global {
    interface HTMLElementTagNameMap {
        'shell-tool-sheet': ShellToolSheet;
    }
}
