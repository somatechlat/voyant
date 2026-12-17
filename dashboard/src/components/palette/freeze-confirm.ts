import { LitElement, html, nothing } from 'lit';
import { customElement, state } from 'lit/decorators.js';
import { t } from '../shell/shell-strings';
import { getSessionIdentity } from '../shell/shell-session';
import { emitRailAction } from '../shell/shell-telemetry';
import { FREEZE_COMMAND_ID } from './palette-commands';

/**
 * Freeze typed confirmation — F-00-04 / AC-00-004 (the launcher half of the
 * ONE freeze command, screen 01 `voyant.mc.freeze_global`).
 *
 * ONE confirm phrase everywhere (G-01): the operator must type
 * `FREEZE <tenant-id>` EXACTLY (the real tenant id from the session). The
 * confirm button stays disabled until the typed text matches — a single
 * stroke can never fire this (AC-00-004). On confirm the documented
 * `voyant:freeze-command` CustomEvent carries the command id, and this dialog
 * renders the honest `spec-only · gap` for the global freeze transaction
 * (G4: no server-side freeze transaction exists) — a frozen state is NEVER
 * faked (register §1.1). Freeze authority = tenant admin (G-01, screen 01);
 * the agent lane carries zero freeze affordances (AC-00-012).
 */
@customElement('freeze-confirm')
export class FreezeConfirm extends LitElement {
    @state() private _open = false;
    @state() private _typed = '';
    @state() private _issued = false;

    private _triggerEl: HTMLElement | null = null;

    createRenderRoot() { return this; }

    override connectedCallback() {
        super.connectedCallback();
        document.addEventListener('voyant:freeze-launch', this._onLaunch);
        document.addEventListener('voyant:escape', this._onEscape);
    }

    override disconnectedCallback() {
        document.removeEventListener('voyant:freeze-launch', this._onLaunch);
        document.removeEventListener('voyant:escape', this._onEscape);
        super.disconnectedCallback();
    }

    private _onLaunch = () => this.open();

    private _onEscape = () => {
        if (this._open) this.close();
    };

    open() {
        this._triggerEl = document.activeElement instanceof HTMLElement ? document.activeElement : null;
        this._open = true;
        this._typed = '';
        this._issued = false;
        this.updateComplete.then(() => {
            this.renderRoot.querySelector<HTMLInputElement>('input[type="text"]')?.focus();
        });
    }

    close() {
        this._open = false;
        this._triggerEl?.focus();
        this._triggerEl = null;
    }

    private _phrase(): string | null {
        const tenant = getSessionIdentity().tenantId;
        return tenant ? `FREEZE ${tenant}` : null;
    }

    private _confirm() {
        const phrase = this._phrase();
        if (!phrase || this._typed !== phrase) return;
        // The ONE freeze command id travels to the screen-01-owned state
        // machine; this dialog is a launcher only (O-01). The typed-confirm
        // decision is the human `freeze` verb of the §13 rail_action enum.
        document.dispatchEvent(new CustomEvent('voyant:freeze-command', {
            detail: {
                command: FREEZE_COMMAND_ID,
                typed_confirmed: true,
                tenant: getSessionIdentity().tenantId,
            },
        }));
        emitRailAction('freeze');
        this._issued = true;
    }

    render() {
        if (!this._open) return nothing;
        const phrase = this._phrase();
        return html`
        <div class="voyant-dialog-scrim" @click=${() => this.close()}></div>
        <div class="voyant-dialog" role="alertdialog" aria-modal="true" aria-label=${t('freeze.title')}>
            <h2>${t('freeze.title')}</h2>
            <div class="voyant-dialog-note">${t('freeze.ownership')}</div>
            <div class="voyant-dialog-note">${t('freeze.agentNote')}</div>

            ${phrase
                ? html`
                    <span class="phrase">${phrase}</span>
                    <label class="voyant-dialog-note" for="voyant-freeze-typed">${t('freeze.phraseLabel')}</label>
                    <input id="voyant-freeze-typed" type="text" .value=${this._typed}
                        placeholder=${t('freeze.placeholder')} autocomplete="off" spellcheck="false"
                        ?disabled=${this._issued}
                        @input=${(e: Event) => { this._typed = (e.target as HTMLInputElement).value; }} />`
                : html`<div class="voyant-honesty-note">${t('freeze.tenantGap')}</div>`}

            ${this._issued
                ? html`
                    <div class="voyant-honesty-note">
                        ${t('freeze.issued')} · ${FREEZE_COMMAND_ID} · ${t('freeze.transactionGap')}
                    </div>`
                : nothing}

            <div class="voyant-dialog-actions">
                <button class="voyant-btn danger" ?disabled=${!phrase || this._typed !== phrase || this._issued}
                    @click=${() => this._confirm()}>${t('freeze.confirm')}</button>
                <button class="voyant-btn ghost" @click=${() => this.close()}>${t('freeze.cancel')}</button>
            </div>
        </div>`;
    }
}

declare global {
    interface HTMLElementTagNameMap {
        'freeze-confirm': FreezeConfirm;
    }
}
