import { LitElement, html, svg, type TemplateResult } from 'lit';
import { customElement, property } from 'lit/decorators.js';
import { t } from './shell-strings';

/**
 * Shell topbar — PLAN-M0-02 chrome region (the [R4] mockup topbar).
 *
 * Carries the three pane-toggles (`Menú` · `Inspector` · `YACHAQ.AI`), the
 * inbox bell (opens the inbox pane window) and the command-palette trigger.
 * Locale/theme toggles and the tenant switcher are NOT rendered here: they are
 * owned by the theme/i18n and tenant-binding planes (annex §4 Region F) — no
 * second control surface is invented in this region.
 *
 * Every button dispatches `voyant-shell-command` (bubbling) and `shell-chrome`
 * owns the state; this region renders state only.
 */
@customElement('shell-topbar')
export class ShellTopbar extends LitElement {
    @property({ type: String }) routeLabel = '';
    @property({ type: String }) routePath = '';
    @property({ type: Boolean, attribute: 'nav-hidden' }) navHidden = false;
    @property({ type: Boolean, attribute: 'detail-open' }) detailOpen = false;
    @property({ type: Boolean, attribute: 'agent-open' }) agentOpen = false;
    @property({ type: Number, attribute: 'inbox-unread' }) inboxUnread = 0;

    createRenderRoot() { return this; }

    private _command(command: string) {
        this.dispatchEvent(new CustomEvent('voyant-shell-command', {
            detail: { command },
            bubbles: true,
            composed: true,
        }));
    }

    private _icon(paths: TemplateResult): TemplateResult {
        return html`<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor"
            stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths}</svg>`;
    }

    render() {
        const unread = this.inboxUnread > 0;
        return html`
        <header class="voyant-shell-topbar" role="banner">
            <div class="voyant-topbar-title">
                <span class="t">${this.routeLabel || t('shell.topbar.title')}</span>
                <span class="s">${this.routePath}</span>
            </div>
            <div class="voyant-topbar-actions">
                <button class="voyant-pane-toggle" aria-pressed=${this.navHidden ? 'false' : 'true'}
                    title=${t('shell.topbar.menu')} @click=${() => this._command('toggle-nav')}>
                    ${this._icon(svg`<line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="18" x2="21" y2="18"/>`)}
                    ${t('shell.topbar.menu')}
                </button>
                <button class="voyant-pane-toggle" aria-pressed=${this.detailOpen ? 'true' : 'false'}
                    title=${t('shell.topbar.inspector')} @click=${() => this._command('toggle-detail')}>
                    ${this._icon(svg`<rect x="3" y="4" width="18" height="16" rx="2"/><line x1="15" y1="4" x2="15" y2="20"/>`)}
                    ${t('shell.topbar.inspector')}
                </button>
                <button class="voyant-pane-toggle" aria-pressed=${this.agentOpen ? 'true' : 'false'}
                    title=${t('shell.topbar.agent')} @click=${() => this._command('toggle-agent')}>
                    ${this._icon(svg`<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>`)}
                    ${t('shell.topbar.agent')}
                </button>
                <button class="voyant-icon-btn" title=${t('shell.topbar.inbox')}
                    aria-label=${t('shell.topbar.inbox')} @click=${() => this._command('open-inbox')}>
                    ${this._icon(svg`<path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/>`)}
                    ${unread ? html`<span class="voyant-badge" aria-label=${`${this.inboxUnread} ${t('shell.inbox.unread')}`}>${this.inboxUnread}</span>` : ''}
                </button>
                <button class="voyant-palette-trigger" title=${t('shell.topbar.paletteLabel')}
                    aria-label=${t('shell.topbar.paletteLabel')} @click=${() => this._command('open-palette')}>
                    ${this._icon(svg`<circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>`)}
                    <span>${t('shell.topbar.palette')}</span>
                    <span class="kbd">⌘K</span>
                </button>
            </div>
        </header>`;
    }
}

declare global {
    interface HTMLElementTagNameMap {
        'shell-topbar': ShellTopbar;
    }
}
