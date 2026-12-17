import { LitElement, html } from 'lit';
import { customElement, property } from 'lit/decorators.js';

@customElement('voyant-detail-panel')
export class VoyantDetailPanel extends LitElement {
    @property({ type: Boolean }) open = false;
    @property({ type: String }) title = '';
    @property({ type: String }) subtitle = '';
    @property({ type: Number }) width = 400;

    // Renders into a shadow root ON PURPOSE: `<slot>` only projects there.
    // With a light-DOM render root the slotted body stayed in the page flow
    // UNDER this panel's own fixed scrim (z-index overlay) — the body's
    // controls were unclickable and every click closed the panel instead.
    // Slotted content keeps its light-DOM global classes either way.

    private _close() {
        this.open = false;
        this.dispatchEvent(new CustomEvent('close'));
    }

    render() {
        if (!this.open) return html``;
        return html`
            <div style="position:fixed;top:0;right:0;bottom:0;width:${this.width}px;background:var(--vy-surface-elevated);border-left:1px solid var(--vy-border);z-index:var(--vy-zindex-modal);overflow-y:auto;box-shadow:-4px 0 24px color-mix(in srgb, var(--vy-color-ink-default) 30%, transparent);font-family:Inter,system-ui,sans-serif">
                <div style="display:flex;align-items:center;justify-content:space-between;padding:16px 20px;border-bottom:1px solid var(--vy-border);position:sticky;top:0;background:var(--vy-surface-elevated);z-index:var(--vy-zindex-sticky)">
                    <div>
                        <div style="font-size:16px;font-weight:700;color:var(--vy-text-primary)">${this.title}</div>
                        ${this.subtitle ? html`<div style="font-size:12px;color:var(--vy-text-muted);margin-top:2px">${this.subtitle}</div>` : ''}
                    </div>
                    <button @click=${this._close}
                        style="width:28px;height:28px;border-radius:6px;border:1px solid var(--vy-border);background:transparent;color:var(--vy-text-secondary);cursor:pointer;font-size:14px;display:flex;align-items:center;justify-content:center">×</button>
                </div>
                <div style="padding:20px">
                    <slot></slot>
                </div>
            </div>
            <div style="position:fixed;inset:0;background:color-mix(in srgb, var(--vy-color-ink-default) 30%, transparent);z-index:var(--vy-zindex-overlay)" @click=${this._close}></div>
        `;
    }
}
