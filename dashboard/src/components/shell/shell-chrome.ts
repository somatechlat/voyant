import { LitElement, html, nothing } from 'lit';
import { customElement, state } from 'lit/decorators.js';
import { isAuthenticated, onPlaneChange } from '../../lib/api';
import { setHelpToggle, setHelpVisible, isHelpVisible, getShortcuts, getSequences, type Shortcut, type SequenceShortcut } from '../../lib/keyboard';
import { emitShellDegraded } from './shell-telemetry';
import { matchRoute, type ShellRoute } from './shell-routes';
import { t } from './shell-strings';
import './shell-topbar';
import './shell-detail-pane';
import './shell-inbox-pane';
import './shell-tool-sheet';
import './shell-agent-fab';
import '../palette/command-palette';
import '../palette/freeze-confirm';
import './shell-chrome.css';

/**
 * Shell chrome host — PLAN-M0-02 (RFP-S00 · annex 00): one mount carrying every
 * chrome region of the approved [R4] target:
 *
 *   sidebar (existing `saas-sidebar`, CSS-collapsed) · topbar with the three
 *   pane-toggles (Menú · Inspector · agent window) · detail pane · inbox pane
 *   (bell → window) · bottom tool-sheet · agent-fab · command palette (⌘K) ·
 *   freeze typed confirmation (⌘⇧F) · `?` help overlay.
 *
 * The chrome is an overlay layer over the views: views keep rendering their
 * own `<saas-sidebar>` + `<main class="ml-60">`, and this host drives them via
 * body state classes (`shell-chrome.css`) — no view is rewritten.
 *
 * The `?` overlay lists exactly ONE active map — the registry in
 * `lib/keyboard.ts` — never two (AC-00-005). The O-44 degraded/offline banner
 * is NOT here: the ONE banner surface is owned by the fail-closed plane
 * (`components/failclosed/**`, AC-00-003); a second banner is forbidden.
 */
@customElement('voyant-shell-chrome')
export class VoyantShellChrome extends LitElement {
    @state() private _active = false;
    @state() private _route: ShellRoute | undefined;
    @state() private _navHidden = false;
    @state() private _detailOpen = false;
    @state() private _inboxOpen = false;
    @state() private _helpVisible = false;
    @state() private _sheetOpen = true;
    @state() private _toast = '';
    @state() private _inboxUnread = 0;

    @state() private _agentOpen = false;

    private _toastTimer: number | undefined;
    private _planeUnsub: (() => void) | null = null;
    private _degradedReported = false;

    createRenderRoot() { return this; }

    override connectedCallback() {
        super.connectedCallback();
        window.addEventListener('popstate', this._onPopstate);
        this.addEventListener('voyant-shell-command', this._onCommand);
        document.addEventListener('voyant-agent-state', this._onAgentState as EventListener);
        document.addEventListener('voyant-shell-toast', this._onToast as EventListener);
        document.addEventListener('voyant-inbox-count', this._onInboxCount as EventListener);
        document.addEventListener('voyant:escape', this._onEscape);
        setHelpToggle(() => this._toggleHelp());
        // §13 `voyant.shell.degraded` — edge-triggered at the fail-closed
        // plane's REAL activation (lib/api activates the ONE O-44 banner in the
        // same act; a second banner is forbidden here). Recovery resets the
        // edge so a later outage emits again — one emission per activation.
        this._planeUnsub = onPlaneChange((state) => {
            if (state.degraded && !this._degradedReported) {
                this._degradedReported = true;
                emitShellDegraded();
            } else if (!state.degraded) {
                this._degradedReported = false;
            }
        });
        this._sync();
    }

    override disconnectedCallback() {
        window.removeEventListener('popstate', this._onPopstate);
        this.removeEventListener('voyant-shell-command', this._onCommand);
        document.removeEventListener('voyant-agent-state', this._onAgentState as EventListener);
        document.removeEventListener('voyant-shell-toast', this._onToast as EventListener);
        document.removeEventListener('voyant-inbox-count', this._onInboxCount as EventListener);
        document.removeEventListener('voyant:escape', this._onEscape);
        this._planeUnsub?.();
        this._planeUnsub = null;
        setHelpToggle(null);
        super.disconnectedCallback();
    }

    private _onPopstate = () => this._sync();

    private _sync() {
        const active = isAuthenticated() && window.location.pathname !== '/admin/login';
        this._active = active;
        this._route = matchRoute(window.location.pathname);
        document.body.classList.toggle('voyant-shell-active', active);
        document.body.classList.toggle('voyant-shell-nav-hidden', active && this._navHidden);
        document.body.classList.toggle('voyant-shell-detail-open', active && this._detailOpen);
    }

    private _onToast = (e: Event) => {
        const detail = (e as CustomEvent<{ message?: string }>).detail;
        this._toast = detail?.message ?? '';
        window.clearTimeout(this._toastTimer);
        this._toastTimer = window.setTimeout(() => { this._toast = ''; }, 2500);
    };

    private _onAgentState = (e: Event) => {
        this._agentOpen = Boolean((e as CustomEvent<{ open?: boolean }>).detail?.open);
    };

    private _onInboxCount = (e: Event) => {
        this._inboxUnread = Number((e as CustomEvent<{ count?: number }>).detail?.count ?? 0);
    };

    private _onEscape = () => {
        if (isHelpVisible()) this._toggleHelp();
    };

    private _onCommand = (e: Event) => {
        const command = (e as CustomEvent<{ command?: string }>).detail?.command;
        switch (command) {
            case 'toggle-nav':
                this._navHidden = !this._navHidden;
                this._sync();
                break;
            case 'toggle-detail':
                this._detailOpen = !this._detailOpen;
                this._sync();
                break;
            case 'toggle-agent':
                this.renderRoot.querySelector('shell-agent-fab')?.toggle();
                break;
            case 'focus-agent':
                document.dispatchEvent(new CustomEvent('voyant:agent-focus'));
                break;
            case 'open-inbox':
                this._inboxOpen = true;
                break;
            case 'close-inbox':
                this._inboxOpen = false;
                break;
            case 'open-palette':
                this.renderRoot.querySelector('command-palette')?.open();
                break;
            case 'freeze-launch':
                document.dispatchEvent(new CustomEvent('voyant:freeze-launch'));
                break;
            case 'toggle-help':
                this._toggleHelp();
                break;
            case 'toggle-sheet':
                this._sheetOpen = !this._sheetOpen;
                break;
        }
    };

    private _toggleHelp() {
        this._helpVisible = !this._helpVisible;
        setHelpVisible(this._helpVisible);
        if (this._helpVisible) {
            this.updateComplete.then(() => {
                this.renderRoot.querySelector('.voyant-dialog')?.querySelector<HTMLButtonElement>('button')?.focus();
            });
        }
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

    private _renderHelp() {
        if (!this._helpVisible) return nothing;
        const rows = [
            ...getShortcuts().map(s => ({ glyphs: this._chordGlyphs(s), description: s.description, seq: '' })),
            ...getSequences().map(s => ({ glyphs: this._chordGlyphs(s), description: s.description, seq: `${s.prefix}…` })),
        ];
        return html`
        <div class="voyant-dialog-scrim" @click=${() => this._toggleHelp()}></div>
        <div class="voyant-dialog" role="dialog" aria-modal="true" aria-label=${t('shell.help.title')}>
            <h2>${t('shell.help.title')}</h2>
            <div class="voyant-dialog-note">${t('shell.help.note')}</div>
            ${rows.map(r => html`
                <div class="voyant-map-row">
                    <span class="desc">${r.description}${r.seq ? html`<span class="seq">${r.seq}</span>` : nothing}</span>
                    <span class="voyant-chip">${r.glyphs}</span>
                </div>`)}
            <div class="voyant-dialog-actions">
                <button class="voyant-btn" @click=${() => this._toggleHelp()}>${t('shell.help.close')}</button>
            </div>
        </div>`;
    }

    render() {
        if (!this._active) return nothing;
        return html`
        <shell-topbar
            .routeLabel=${this._route?.label ?? t('shell.topbar.title')}
            .routePath=${window.location.pathname}
            .navHidden=${this._navHidden}
            .detailOpen=${this._detailOpen}
            .agentOpen=${this._agentOpen}
            .inboxUnread=${this._inboxUnread}>
        </shell-topbar>
        <a class="voyant-shell-skip" href="#app">${t('shell.skip.toCanvas')}</a>
        <shell-detail-pane .open=${this._detailOpen}></shell-detail-pane>
        <shell-inbox-pane .open=${this._inboxOpen}></shell-inbox-pane>
        <shell-tool-sheet .open=${this._sheetOpen}></shell-tool-sheet>
        <shell-agent-fab></shell-agent-fab>
        <command-palette></command-palette>
        <freeze-confirm></freeze-confirm>
        ${this._renderHelp()}
        ${this._toast ? html`<div class="voyant-toast" role="status">${this._toast}</div>` : nothing}`;
    }
}

declare global {
    interface HTMLElementTagNameMap {
        'voyant-shell-chrome': VoyantShellChrome;
    }
}
