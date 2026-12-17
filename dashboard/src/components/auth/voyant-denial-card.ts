/**
 * Hard-denial card (AC-00-002) — the denied state is a first-class rendering
 * state, never an empty table.
 *
 * Trigger: a 403 from tenant binding (JWT ↔ X-Tenant-ID mismatch) or from a
 * permission verdict. The server reason renders VERBATIM (SR-08) under
 * "Motivo (verbatim del servidor)"; the request id is mono and copyable
 * (error grammar, VOYANT-DESIGN-07 §5); next steps are the two grammar steps,
 * scoped to the denial kind. The card never substitutes data and never
 * re-derives the server's reason.
 *
 * Mounting: `ensureDenialCard()` mounts the singleton the first time a denial
 * state activates (api.ts calls it); the shell may instead place
 * `<voyant-denial-card>` in the content region — the element renders nothing
 * while no denial is active. Per annex 00:117 / mockup 00:92 the card is a
 * CONTENT-REGION replacement: it mounts into the `main`/view region whose
 * table it replaces — there is no viewport scrim, so nav, strip and topbar
 * stay visible and operable ("nav remains usable for permitted routes").
 * The container is click-through and only the card itself captures its own
 * buttons and copy. The layer exists ONLY while a denial is active and is
 * torn down the moment the state clears.
 */

import { LitElement, html, nothing, type TemplateResult } from 'lit';
import { customElement, state } from 'lit/decorators.js';
import { getActiveDenial, onDenialChange, clearDenial, type Denial } from '../../lib/auth';
import { retryDeniedRequest } from '../../lib/api';
import { t, onLocaleChange } from '../../lib/i18n';
import { formatUtcTimestamp } from '../../lib/i18n/format';
import { renderIdChip } from '../../lib/i18n/id';

let denialInstance: VoyantDenialCard | null = null;
let denialLayer: HTMLElement | null = null;
let positionedHost: HTMLElement | null = null;

// The layer is torn down the moment the denial state clears: an empty layer
// would otherwise linger over the content region after a successful retry or
// rebind.
onDenialChange((denial) => {
    if (denial || !denialLayer) return;
    denialLayer.remove();
    denialLayer = null;
    if (positionedHost) {
        positionedHost.style.position = '';
        positionedHost = null;
    }
});

/** Mount the singleton denial card unless the shell already placed one. */
export function ensureDenialCard(): void {
    if (document.querySelector('voyant-denial-card')) return;
    // The content region whose table the card replaces: the current view's
    // `main` (every view owns one). Body is the fallback for non-shell routes.
    const mains = document.querySelectorAll<HTMLElement>('main');
    const host = mains[mains.length - 1] ?? document.body;
    const layer = document.createElement('div');
    layer.className = 'voyant-denial-layer';
    // Click-through container: only the card captures (see header).
    layer.style.pointerEvents = 'none';
    // Fill the host region, not the viewport — the stylesheet's fixed-overlay
    // geometry is superseded here (content-region replacement, not a scrim).
    layer.style.position = 'absolute';
    layer.style.inset = '0';
    if (getComputedStyle(host).position === 'static') {
        host.style.position = 'relative';
        positionedHost = host;
    }
    layer.appendChild(document.createElement('voyant-denial-card'));
    host.appendChild(layer);
    denialLayer = layer;
    // The region is replaced as a whole; bring the card into view if the page
    // was scrolled deep into the (now hidden) table (52px shell topbar).
    layer.style.scrollMarginTop = '52px';
    layer.scrollIntoView({ block: 'start' });
}

@customElement('voyant-denial-card')
export class VoyantDenialCard extends LitElement {
    @state() private denial: Denial | null = getActiveDenial();

    private disposers: Array<() => void> = [];

    createRenderRoot() {
        return this;
    }

    connectedCallback() {
        super.connectedCallback();
        denialInstance = this;
        this.disposers.push(onDenialChange((denial) => {
            this.denial = denial;
        }));
        this.disposers.push(onLocaleChange(() => this.requestUpdate()));
    }

    disconnectedCallback() {
        super.disconnectedCallback();
        for (const dispose of this.disposers) dispose();
        this.disposers = [];
        if (denialInstance === this) denialInstance = null;
    }

    private renderReason(denial: Denial): TemplateResult {
        return html`
            <div class="voyant-denial-reason">
                <h3 class="voyant-denial-label">${t('denied.why_label')}</h3>
                <p class="voyant-denial-verbatim voyant-mono" lang="en">${denial.reason}</p>
            </div>`;
    }

    private renderRequestId(denial: Denial): TemplateResult {
        return html`
            <div class="voyant-denial-request">
                <span class="voyant-denial-label">${t('denied.request_id')}</span>
                ${renderIdChip(denial.requestId, 24)}
            </div>`;
    }

    render() {
        // Exactly ONE denial card renders: the first mounted instance wins
        // (the api layer may auto-mount alongside an inline view placement).
        if (denialInstance !== this) return nothing;
        const denial = this.denial;
        if (!denial) return nothing;
        const unavailable = denial.kind === 'unavailable';
        return html`
            <section class="voyant-denial" role="alert" aria-labelledby="voyant-denial-title"
                style="pointer-events: auto"
                data-voyant-state=${unavailable ? 'unavailable' : 'denied'}>
                <h2 class="voyant-denial-title" id="voyant-denial-title">${unavailable ? t('error.unavailable.title') : t('denied.title')}</h2>
                <p class="voyant-denial-what">${unavailable ? t('error.unavailable.what') : t('denied.what')}</p>
                <dl class="voyant-denial-meta">
                    <div><dt>${t('denied.tenant_label')}</dt><dd class="voyant-mono">${denial.tenant ?? '—'}</dd></div>
                    <div><dt>HTTP</dt><dd class="voyant-mono">${unavailable ? '—' : denial.status} · ${denial.method} ${denial.path}</dd></div>
                    <div><dt>UTC</dt><dd class="voyant-mono">${formatUtcTimestamp(denial.at)}</dd></div>
                </dl>
                ${this.renderReason(denial)}
                <div class="voyant-denial-next">
                    <h3 class="voyant-denial-label">${t('denied.next_label')}</h3>
                    <ul>
                        ${unavailable
                            ? html`<li>${t('error.unavailable.next')}</li>`
                            : html`<li>${denial.kind === 'tenant-binding' ? t('denied.next.tenant') : t('denied.next.permission')}</li>`}
                        <li>${t('denied.no_substitution')}</li>
                    </ul>
                </div>
                ${denial.requestId ? this.renderRequestId(denial) : nothing}
                <div class="voyant-denial-actions">
                    ${unavailable
                        ? html`<button class="voyant-btn voyant-btn-primary" data-voyant-keep @click=${() => window.location.reload()}>
                                ${t('error.unavailable.reload')}
                            </button>`
                        : html`<button class="voyant-btn voyant-btn-primary" data-voyant-keep @click=${() => void retryDeniedRequest()}>
                                ${t('denied.action.retry')}
                            </button>
                            ${denial.kind === 'tenant-binding' ? html`
                                <button class="voyant-btn" data-voyant-keep @click=${() => { clearDenial(); }}>
                                    ${t('denied.action.rebind')}
                                </button>` : nothing}
                            <button class="voyant-btn voyant-btn-ghost" data-voyant-keep
                                @click=${() => { localStorage.clear(); window.location.href = '/admin/login'; }}>
                                ${t('denied.action.logout')}
                            </button>`}
                </div>
            </section>`;
    }
}

declare global {
    interface HTMLElementTagNameMap {
        'voyant-denial-card': VoyantDenialCard;
    }
}
