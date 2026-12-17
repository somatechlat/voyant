/**
 * Tenant-binding chip (F-13-13) — shows the JWT ↔ X-Tenant-ID binding truth.
 *
 * States (state matrix, screens/00 §5): `bound` (green — request identity
 * agrees with the token), `mismatch` (red — requests will 403; the server
 * adjudicates, this chip only surfaces the truth early), `anonymous` (gray —
 * no session). The full jwt/tenant values middle-truncate in the expanded
 * panel with the full value in `title` + copy (SR-05).
 */

import { LitElement, html, nothing, type TemplateResult } from 'lit';
import { customElement, state } from 'lit/decorators.js';
import {
    getBindingStatus,
    getBoundTenant,
    resolveTokenTenant,
    onBindingChange,
    type BindingStatus,
} from '../../lib/auth';
import { t, onLocaleChange } from '../../lib/i18n';
import { renderIdChip } from '../../lib/i18n/id';

@customElement('voyant-tenant-chip')
export class VoyantTenantChip extends LitElement {
    @state() private status: BindingStatus = getBindingStatus();
    @state() private expanded = false;

    private disposers: Array<() => void> = [];

    createRenderRoot() {
        return this;
    }

    connectedCallback() {
        super.connectedCallback();
        this.disposers.push(onBindingChange((status) => { this.status = status; }));
        this.disposers.push(onLocaleChange(() => this.requestUpdate()));
    }

    disconnectedCallback() {
        super.disconnectedCallback();
        for (const dispose of this.disposers) dispose();
        this.disposers = [];
    }

    private renderDetail(): TemplateResult {
        const jwtTenant = resolveTokenTenant();
        const boundTenant = getBoundTenant();
        return html`
            <div class="voyant-tenant-chip-detail">
                <div>
                    <span class="voyant-denial-label">${t('tenant.jwt_label')}</span>
                    ${renderIdChip(jwtTenant, 20)}
                </div>
                <div>
                    <span class="voyant-denial-label">${t('tenant.bound_label')}</span>
                    ${boundTenant ? renderIdChip(boundTenant, 20) : html`<span class="voyant-mono">—</span>`}
                </div>
            </div>`;
    }

    render() {
        const label = this.status === 'anonymous'
            ? t('denied.tenant_label')
            : this.status === 'bound'
                ? t('tenant.bound')
                : t('tenant.mismatch');
        const state = this.status;
        return html`
            <div class="voyant-tenant-chip" data-binding=${state}>
                <button class="voyant-tenant-chip-toggle voyant-btn voyant-btn-ghost" data-voyant-read
                    aria-expanded=${this.expanded} title=${t('tenant.chip.title')}
                    @click=${() => { this.expanded = !this.expanded; }}>
                    <span class="voyant-tenant-dot" data-binding=${state} aria-hidden="true"></span>
                    <span>${label}</span>
                </button>
                ${this.expanded && this.status !== 'anonymous' ? this.renderDetail() : nothing}
            </div>`;
    }
}

declare global {
    interface HTMLElementTagNameMap {
        'voyant-tenant-chip': VoyantTenantChip;
    }
}
