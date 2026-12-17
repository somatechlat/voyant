/**
 * Id presentation law — SR-05 + VOYANT-DESIGN-07 §4 ("ids"):
 * ids/URNs render in mono, middle-truncated, with a copy affordance and the
 * full value in `title` + `aria-label` (never clipped without recovery).
 *
 * `renderIdChip` is the shared template helper every screen should use for
 * ids; `truncateMiddle` is the pure transform behind it.
 */

import { html, type TemplateResult } from 'lit';
import { truncateMiddle, copyText } from './format';
import { t } from './index';

export { truncateMiddle, copyText };

/**
 * One id chip: middle-truncated mono value, full value in `title` +
 * `aria-label`, copy button that reports success in the UI locale.
 */
export function renderIdChip(value: string, maxLength = 24, extraClass = ''): TemplateResult {
    const shown = truncateMiddle(value, maxLength);
    return html`
        <span class="voyant-id-chip ${extraClass}" title=${value} aria-label=${value}>
            <code class="voyant-mono">${shown}</code>
            <button class="voyant-id-copy voyant-btn voyant-btn-ghost" data-voyant-keep
                title=${t('id.copy_title')} aria-label=${`${t('shell.copy')}: ${value}`}
                @click=${async (e: Event) => {
                    const button = e.currentTarget as HTMLButtonElement;
                    const ok = await copyText(value);
                    button.textContent = ok ? t('shell.copied') : t('shell.copy_failed');
                    button.classList.toggle('voyant-id-copy-failed', !ok);
                }}>
                ${t('shell.copy')}
            </button>
        </span>`;
}

/** Plain mono id text with full value on hover/focus (no copy affordance). */
export function renderIdText(value: string, maxLength = 24): TemplateResult {
    return html`<code class="voyant-mono" title=${value} aria-label=${value}>${truncateMiddle(value, maxLength)}</code>`;
}
