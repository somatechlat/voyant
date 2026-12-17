/**
 * Language toggle (PLAN-M0-01 · SR-01) — es-EC (canonical, default) · en
 * (full parity) · Kichwa (glossary only: the UI stays in es-EC and the
 * selector states so — "glosario — interfaz en es-EC"; no false completeness,
 * VOYANT-DESIGN-07 §8.3).
 */

import { LitElement, html } from 'lit';
import { customElement, state } from 'lit/decorators.js';
import {
    getLocale,
    onLocaleChange,
    setLocale,
    t,
    type UiLocale,
} from '../../lib/i18n';
import { KICHWA_SELECTOR_VALUE } from '../../lib/i18n/catalog';

@customElement('voyant-language-toggle')
export class VoyantLanguageToggle extends LitElement {
    @state() private locale: UiLocale = getLocale();

    private disposers: Array<() => void> = [];

    createRenderRoot() {
        return this;
    }

    connectedCallback() {
        super.connectedCallback();
        this.disposers.push(onLocaleChange((locale) => { this.locale = locale; }));
    }

    disconnectedCallback() {
        super.disconnectedCallback();
        for (const dispose of this.disposers) dispose();
        this.disposers = [];
    }

    private onSelect(event: Event): void {
        setLocale((event.target as HTMLSelectElement).value as UiLocale);
    }

    render() {
        return html`
            <label class="voyant-language-toggle">
                <span class="voyant-visually-hidden">${t('language.label')}</span>
                <select class="voyant-select" data-voyant-read aria-label=${t('language.label')}
                    @change=${(e: Event) => this.onSelect(e)}>
                    <option value="es-EC" ?selected=${this.locale === 'es-EC'}>${t('language.es')}</option>
                    <option value="en" ?selected=${this.locale === 'en'}>${t('language.en')}</option>
                    <option value=${KICHWA_SELECTOR_VALUE} ?selected=${this.locale === KICHWA_SELECTOR_VALUE}>
                        ${t('language.kichwa')} — ${t('language.kichwa_status')}
                    </option>
                </select>
            </label>`;
    }
}

declare global {
    interface HTMLElementTagNameMap {
        'voyant-language-toggle': VoyantLanguageToggle;
    }
}
