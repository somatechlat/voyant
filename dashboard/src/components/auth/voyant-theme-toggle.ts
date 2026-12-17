/**
 * Theme toggle (PLAN-M0-01) — light ↔ dark, both resolved exclusively from
 * named design tokens (AC-00-008): `data-theme="dark"` selects the dark token
 * block in `styles/generated/tokens.css`; no component ever hardcodes a
 * color.
 */

import { LitElement, html } from 'lit';
import { customElement, state } from 'lit/decorators.js';
import { getTheme, onThemeChange, toggleTheme, type Theme } from '../../lib/auth';
import { t, onLocaleChange } from '../../lib/i18n';

@customElement('voyant-theme-toggle')
export class VoyantThemeToggle extends LitElement {
    @state() private theme: Theme = getTheme();

    private disposers: Array<() => void> = [];

    createRenderRoot() {
        return this;
    }

    connectedCallback() {
        super.connectedCallback();
        this.disposers.push(onThemeChange((theme) => { this.theme = theme; }));
        this.disposers.push(onLocaleChange(() => this.requestUpdate()));
    }

    disconnectedCallback() {
        super.disconnectedCallback();
        for (const dispose of this.disposers) dispose();
        this.disposers = [];
    }

    render() {
        const next = this.theme === 'dark' ? t('theme.light') : t('theme.dark');
        return html`
            <button class="voyant-btn voyant-btn-ghost voyant-theme-toggle" data-voyant-read
                title=${t('theme.toggle.title')} aria-label=${`${t('theme.toggle.title')}: ${next}`}
                @click=${toggleTheme}>
                <span aria-hidden="true">${this.theme === 'dark' ? '☾' : '☀'}</span>
                <span class="voyant-theme-toggle-label">${next}</span>
            </button>`;
    }
}

declare global {
    interface HTMLElementTagNameMap {
        'voyant-theme-toggle': VoyantThemeToggle;
    }
}
