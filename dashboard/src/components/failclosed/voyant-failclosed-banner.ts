/**
 * The ONE fail-closed banner (O-44) — screens supply copy only.
 *
 * Single rendering surface for the shell's Region F banner slot across the
 * `degraded` (policy-store outage), `offline` and `denied` planes
 * (docs/design/screens/00-shell-navigation.md §3/§5). Screens never render
 * their own banner: they may call `setFailclosedCopy(kind, text)` to supply
 * copy and nothing else.
 *
 * AC-00-003: while the policy-store plane is degraded this component is also
 * the write-lockdown owner — every write affordance in the document is
 * disabled (deny-overrides; anything not explicitly marked
 * `data-voyant-read` is treated as a write) and read surfaces are marked
 * "unverified". AC-00-011: the offline variant shows the last-sync timestamp
 * and the queued writes as "pending review" — never silently retried.
 *
 * Mounting: the shell may place `<voyant-failclosed-banner>` in the
 * governance strip; otherwise `ensureFailclosedBanner()` mounts the singleton
 * overlay the first time a plane activates (never more than one instance).
 */

import { LitElement, html, nothing, type TemplateResult } from 'lit';
import { customElement, state } from 'lit/decorators.js';
import {
    getPlaneState,
    onPlaneChange,
    resubmitPendingWrite,
    discardPendingWrite,
    retryPolicyStore,
    type PendingWrite,
    type PlaneState,
} from '../../lib/api';
import { getActiveDenial, onDenialChange, type Denial } from '../../lib/auth';
import { t, onLocaleChange, effectiveLocale } from '../../lib/i18n';
import { formatBusinessTime, formatUtcTimestamp, truncateMiddle } from '../../lib/i18n/format';

export type FailclosedKind = 'degraded' | 'offline' | 'denied';

const copyOverrides = new Map<FailclosedKind, string>();
let bannerInstance: VoyantFailclosedBanner | null = null;

/**
 * Supply screen-specific copy for one banner state (the ONLY screen hook —
 * rendering lives here, per O-44).
 */
export function setFailclosedCopy(kind: FailclosedKind, text: string): void {
    copyOverrides.set(kind, text);
    bannerInstance?.requestUpdate();
}

/** Mount the singleton banner as a fixed layer below the shell topbar
 *  (annex Region F slot body; never overlaps the 52px topbar). If the shell
 *  already placed a `<voyant-failclosed-banner>`, that one is the banner.
 *  The band is click-through (it must never swallow nav/palette clicks —
 *  write-lockdown is enforced programmatically, not by interception) and
 *  only the banner's own controls capture. */
export function ensureFailclosedBanner(): void {
    if (document.querySelector('voyant-failclosed-banner')) return;
    const layer = document.createElement('div');
    layer.className = 'voyant-failclosed-layer';
    layer.style.pointerEvents = 'none';
    layer.appendChild(document.createElement('voyant-failclosed-banner'));
    document.body.appendChild(layer);
}

// ── body reservation (the band's own height) ──────────────────────────────
// The band is a fixed layer just below the shell topbar (52px) and the body
// only reserves that 52px. While the band is visible it therefore reserves
// its own rendered height on the body — `padding-top: calc(52px + H)` — so
// content below shifts clear of it, marks `data-failclosed-band="active"` on
// the body for CSS/telemetry observability, and publishes the measured height
// as `--vy-failclosed-band-h` for the scoped drop-below rules in globals.css
// (sidebar rail + governance pill). Mount captures the previous
// inline values verbatim; teardown restores them byte-exactly (same
// mount/teardown discipline as the denial host's positioning). One
// ResizeObserver re-applies the reservation when the band's height changes
// (copy wrap, queue drawer) on a short debounce and is disconnected on
// teardown. Only the fixed band layer reserves: a shell-placed banner inside
// the governance strip pill never does.
const SHELL_TOPBAR_PX = 52;
const BODY_RESIZE_DEBOUNCE_MS = 100;
const BAND_HEIGHT_VAR = '--vy-failclosed-band-h';

let bodyPadBefore: string | null = null;
let bodyAttrBefore: string | null = null;
let bodyVarBefore: string | null = null;
let bodyPadOwner: HTMLElement | null = null;
let bodyPadObserver: ResizeObserver | null = null;
let bodyPadTimer = 0;

function reserveBodySpace(owner: HTMLElement, band: HTMLElement): void {
    const apply = (): void => {
        const height = Math.ceil(band.getBoundingClientRect().height);
        document.body.style.paddingTop = `calc(${SHELL_TOPBAR_PX}px + ${height}px)`;
        // Publish the measured height for the scoped drop-below rules in
        // globals.css (sidebar rail + governance pill shift clear of the band).
        document.body.style.setProperty(BAND_HEIGHT_VAR, `${height}px`);
    };
    if (bodyPadBefore === null) {
        bodyPadBefore = document.body.style.paddingTop;
        bodyAttrBefore = document.body.getAttribute('data-failclosed-band');
        bodyVarBefore = document.body.style.getPropertyValue(BAND_HEIGHT_VAR);
        bodyPadOwner = owner;
        document.body.setAttribute('data-failclosed-band', 'active');
        bodyPadObserver = new ResizeObserver(() => {
            window.clearTimeout(bodyPadTimer);
            bodyPadTimer = window.setTimeout(apply, BODY_RESIZE_DEBOUNCE_MS);
        });
        bodyPadObserver.observe(band);
    }
    apply();
}

function releaseBodySpace(owner: HTMLElement): void {
    if (bodyPadBefore === null || bodyPadOwner !== owner) return;
    document.body.style.paddingTop = bodyPadBefore;
    bodyPadBefore = null;
    if (bodyVarBefore === null || bodyVarBefore === '') {
        document.body.style.removeProperty(BAND_HEIGHT_VAR);
    } else {
        document.body.style.setProperty(BAND_HEIGHT_VAR, bodyVarBefore);
    }
    bodyVarBefore = null;
    if (bodyAttrBefore === null) {
        document.body.removeAttribute('data-failclosed-band');
    } else {
        document.body.setAttribute('data-failclosed-band', bodyAttrBefore);
    }
    bodyAttrBefore = null;
    bodyPadOwner = null;
    bodyPadObserver?.disconnect();
    bodyPadObserver = null;
    window.clearTimeout(bodyPadTimer);
}

// ── write lockdown (AC-00-003) ────────────────────────────────────────────

const WRITE_SELECTOR =
    'button, [role="button"], input:not([type="hidden"]), select, textarea, [contenteditable="true"], a[data-voyant-write], [data-voyant-write]';
const READ_SELECTOR = '[data-voyant-read], table, voyant-data-table, voyant-pivot-table, voyant-metric-card';
const DISABLED_MARK = 'data-voyant-prev-disabled';
let lockdownObserver: MutationObserver | null = null;

function lockWriteAffordances(root: ParentNode): void {
    for (const el of root.querySelectorAll<HTMLElement>(WRITE_SELECTOR)) {
        if (el.closest('voyant-failclosed-banner') || el.hasAttribute('data-voyant-keep')) continue;
        if (el.hasAttribute('data-voyant-read')) continue;
        if (el.hasAttribute(DISABLED_MARK)) continue;
        const control = el as HTMLInputElement;
        el.setAttribute(DISABLED_MARK, control.disabled ? 'true' : 'false');
        control.disabled = true;
        el.setAttribute('aria-disabled', 'true');
    }
    for (const el of root.querySelectorAll<HTMLElement>(READ_SELECTOR)) {
        el.setAttribute('data-voyant-unverified', 'true');
        if (!el.hasAttribute('title')) el.setAttribute('title', t('failclosed.unverified.title'));
    }
}

function releaseWriteAffordances(root: ParentNode): void {
    for (const el of root.querySelectorAll<HTMLElement>(`[${DISABLED_MARK}]`)) {
        const wasDisabled = el.getAttribute(DISABLED_MARK) === 'true';
        el.removeAttribute(DISABLED_MARK);
        (el as HTMLInputElement).disabled = wasDisabled;
        if (wasDisabled) {
            el.setAttribute('aria-disabled', 'true');
        } else {
            el.removeAttribute('aria-disabled');
        }
    }
    for (const el of root.querySelectorAll<HTMLElement>('[data-voyant-unverified]')) {
        el.removeAttribute('data-voyant-unverified');
    }
}

function applyLockdown(): void {
    document.documentElement.classList.add('voyant-failclosed');
    lockWriteAffordances(document);
    if (lockdownObserver) return;
    lockdownObserver = new MutationObserver((records) => {
        for (const record of records) {
            for (const node of record.addedNodes) {
                if (node instanceof HTMLElement) lockWriteAffordances(node.parentNode ?? document);
            }
        }
    });
    lockdownObserver.observe(document.body, { childList: true, subtree: true });
}

function releaseLockdown(): void {
    document.documentElement.classList.remove('voyant-failclosed');
    lockdownObserver?.disconnect();
    lockdownObserver = null;
    releaseWriteAffordances(document);
}

// ── banner element ────────────────────────────────────────────────────────

@customElement('voyant-failclosed-banner')
export class VoyantFailclosedBanner extends LitElement {
    @state() private plane: PlaneState = getPlaneState();
    @state() private denial: Denial | null = getActiveDenial();
    @state() private queueOpen = false;
    @state() private queueFeedback: string | null = null;

    private disposers: Array<() => void> = [];

    createRenderRoot() {
        return this;
    }

    connectedCallback() {
        super.connectedCallback();
        bannerInstance = this;
        this.disposers.push(onPlaneChange((plane) => {
            this.plane = plane;
            if (plane.degraded) {
                applyLockdown();
            } else {
                releaseLockdown();
            }
        }));
        this.disposers.push(onDenialChange((denial) => {
            this.denial = denial;
        }));
        this.disposers.push(onLocaleChange(() => this.requestUpdate()));
        if (this.plane.degraded) applyLockdown();
    }

    disconnectedCallback() {
        super.disconnectedCallback();
        for (const dispose of this.disposers) dispose();
        this.disposers = [];
        releaseBodySpace(this);
        if (bannerInstance === this) bannerInstance = null;
    }

    /** Reserve the body's space for the fixed band layer while the band is
     *  visible (see the reservation helpers above); release it the moment the
     *  band is idle (or this element leaves the DOM). A shell-placed banner
     *  in the strip pill is not the fixed layer and reserves nothing. */
    private syncBodyReservation(): void {
        const parent = this.parentElement;
        const band = parent?.classList.contains('voyant-failclosed-layer') ? parent : null;
        if (band && this.activeKind()) {
            reserveBodySpace(this, band);
        } else {
            releaseBodySpace(this);
        }
    }

    protected updated(): void {
        this.syncBodyReservation();
    }

    /** Priority: denied (403) · degraded (policy store) · offline. */
    private activeKind(): FailclosedKind | null {
        if (this.denial) return 'denied';
        if (this.plane.degraded) return 'degraded';
        if (this.plane.offline) return 'offline';
        return null;
    }

    private lastSyncLabel(): string {
        const { lastSyncAt } = this.plane;
        return lastSyncAt ? formatBusinessTime(lastSyncAt, effectiveLocale()) : '';
    }

    private renderQueueEntry(entry: PendingWrite): TemplateResult {
        return html`
            <li class="voyant-banner-queue-entry">
                <code class="voyant-mono">${entry.method} ${truncateMiddle(entry.path, 36)}</code>
                <span class="voyant-chip voyant-chip-warning">${t('offline.queue.status')}</span>
                <span class="voyant-mono voyant-banner-queue-time">${formatUtcTimestamp(entry.queuedAt)}</span>
                <button class="voyant-btn" data-voyant-keep style="pointer-events: auto"
                    ?disabled=${this.plane.offline || this.plane.degraded}
                    title=${this.plane.offline || this.plane.degraded ? t('offline.queue.send_disabled') : t('offline.queue.send_now')}
                    @click=${() => void this.resubmit(entry.id)}>
                    ${t('offline.queue.send_now')}
                </button>
                <button class="voyant-btn voyant-btn-ghost" data-voyant-keep style="pointer-events: auto" @click=${() => discardPendingWrite(entry.id)}>
                    ${t('offline.queue.discard')}
                </button>
            </li>`;
    }

    private async resubmit(id: string): Promise<void> {
        const result = await resubmitPendingWrite(id);
        this.queueFeedback = result.ok ? null : result.error ?? t('shell.copy_failed');
    }

    private renderDegraded(): TemplateResult {
        return html`
            <div class="voyant-banner voyant-banner-degraded" role="status" aria-live="polite">
                <span class="voyant-banner-glyph" aria-hidden="true">⊘</span>
                <div class="voyant-banner-body">
                    <strong class="voyant-banner-title">${copyOverrides.get('degraded') ?? t('failclosed.degraded.banner')}</strong>
                    <p class="voyant-banner-detail">${t('failclosed.degraded.detail')}</p>
                    <p class="voyant-banner-detail">${t('failclosed.degraded.scope')}</p>
                </div>
                <button class="voyant-btn" data-voyant-keep style="pointer-events: auto" @click=${() => void retryPolicyStore()}>
                    ${t('failclosed.degraded.retry')}
                </button>
            </div>`;
    }

    private renderOffline(): TemplateResult {
        const { pendingWrites, lastSyncAt } = this.plane;
        return html`
            <div class="voyant-banner voyant-banner-offline" role="status" aria-live="polite">
                <span class="voyant-banner-glyph" aria-hidden="true">⚠</span>
                <div class="voyant-banner-body">
                    <strong class="voyant-banner-title">${
                        copyOverrides.get('offline')
                        ?? (lastSyncAt
                            ? t('offline.banner', { time: this.lastSyncLabel() })
                            : t('offline.banner_no_sync'))
                    }</strong>
                    ${lastSyncAt ? html`<p class="voyant-banner-detail">${t('offline.last_sync', { time: this.lastSyncLabel() })} · <span class="voyant-mono">${formatUtcTimestamp(lastSyncAt)}</span></p>` : nothing}
                    <p class="voyant-banner-detail">${t('offline.queue.count', { count: pendingWrites.length })} — ${t('offline.queue.note')}</p>
                    <p class="voyant-banner-detail">${t('offline.undo.disabled')}</p>
                    ${pendingWrites.length ? html`
                        <details class="voyant-banner-queue" ?open=${this.queueOpen} @toggle=${(e: Event) => { this.queueOpen = (e.target as HTMLDetailsElement).open; }}>
                            <summary style="pointer-events: auto">${t('offline.queue.title')}</summary>
                            <ul class="voyant-banner-queue-list">
                                ${pendingWrites.map((entry) => this.renderQueueEntry(entry))}
                            </ul>
                        </details>` : nothing}
                    ${this.queueFeedback ? html`<p class="voyant-banner-detail voyant-mono">${this.queueFeedback}</p>` : nothing}
                </div>
            </div>`;
    }

    private renderDenied(): TemplateResult {
        const denial = this.denial as Denial;
        return html`
            <div class="voyant-banner voyant-banner-denied" role="alert">
                <span class="voyant-banner-glyph" aria-hidden="true">⛔</span>
                <div class="voyant-banner-body">
                    <strong class="voyant-banner-title">${copyOverrides.get('denied') ?? t('denied.title')}</strong>
                    <p class="voyant-banner-detail voyant-mono voyant-clamp-3" title=${denial.reason}>${denial.reason}</p>
                </div>
            </div>`;
    }

    render() {
        const kind = this.activeKind();
        if (!kind) return nothing;
        if (kind === 'degraded') return this.renderDegraded();
        if (kind === 'offline') return this.renderOffline();
        return this.renderDenied();
    }
}

declare global {
    interface HTMLElementTagNameMap {
        'voyant-failclosed-banner': VoyantFailclosedBanner;
    }
}
