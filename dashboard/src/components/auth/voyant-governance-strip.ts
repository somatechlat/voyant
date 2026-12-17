/**
 * Governance strip host — annex §4 Region F (screens/00-shell-navigation.md):
 * tenant switcher truth, locale, theme toggle and the ONE fail-closed banner
 * slot (O-44) live in this strip and nowhere else.
 *
 * PLAN-M0-01 (login → theme → language) requires the toggles to exist on
 * every authenticated surface, but no view or chrome region may be rewritten
 * to mount them — so this host self-mounts as a singleton the first time the
 * app boots (`lib/api.ts` calls `ensureGovernanceStrip()`), and every child it
 * mounts is individually dedupe-guarded so the lead can place any of these
 * elements at a curated mount point later without duplication.
 */

import { LitElement, html } from 'lit';
import { customElement, state } from 'lit/decorators.js';
import { isAuthenticated } from '../../lib/api';
import { onBindingChange, getBindingStatus, type BindingStatus } from '../../lib/auth';
import { onLocaleChange } from '../../lib/i18n';
import './voyant-tenant-chip';
import './voyant-theme-toggle';
import './voyant-language-toggle';

let stripInstance: VoyantGovernanceStrip | null = null;

/** Mount the singleton governance strip (Region F) unless already present. */
export function ensureGovernanceStrip(): void {
    if (document.querySelector('voyant-governance-strip')) return;
    const strip = document.createElement('voyant-governance-strip');
    document.body.appendChild(strip);
}

@customElement('voyant-governance-strip')
export class VoyantGovernanceStrip extends LitElement {
    @state() private authed = isAuthenticated();
    @state() private binding: BindingStatus = getBindingStatus();

    private disposers: Array<() => void> = [];

    createRenderRoot() {
        return this;
    }

    connectedCallback() {
        super.connectedCallback();
        stripInstance = this;
        this.disposers.push(onBindingChange((binding) => {
            this.binding = binding;
            this.authed = isAuthenticated();
        }));
        this.disposers.push(onLocaleChange(() => this.requestUpdate()));
    }

    disconnectedCallback() {
        super.disconnectedCallback();
        for (const dispose of this.disposers) dispose();
        this.disposers = [];
        if (stripInstance === this) stripInstance = null;
    }

    render() {
        return html`
            <div class="voyant-governance-strip" data-region="F" aria-label="Region F">
                <div class="voyant-governance-controls" ?hidden=${!this.authed}>
                    <voyant-tenant-chip></voyant-tenant-chip>
                </div>
                <voyant-theme-toggle></voyant-theme-toggle>
                <voyant-language-toggle></voyant-language-toggle>
            </div>`;
    }
}

declare global {
    interface HTMLElementTagNameMap {
        'voyant-governance-strip': VoyantGovernanceStrip;
    }
}
