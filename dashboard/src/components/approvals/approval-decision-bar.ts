import { LitElement, html } from 'lit';
import { customElement, property, state } from 'lit/decorators.js';
import { t } from './approvals-strings';

/* ── Types ─────────────────────────────────────────────────────────────────── */

export type DecisionVerb = 'approve' | 'reject';

export interface DecisionSubmitDetail {
    verb: DecisionVerb;
    reason: string;
}

/** Server-computed block reasons (`decide_block_reason`, the exact contract values). */
export type DecisionBlockReason = 'self_request' | 'no_write_approvals' | 'not_pending' | 'identity_unverified';

/** Honest why-state (visible — never silently absent). */
type DecisionGate = 'decide' | DecisionBlockReason | 'verdict-missing' | 'blocked-unspecified';

/**
 * REASON MAP — server `decide_block_reason` → honest why-state copy keys.
 * This map is the entire contract surface: no value is interpreted beyond its
 * label, and anything outside it fails closed (`blocked-unspecified`).
 *
 * Server precedence (frozen — `apps/approvals/decision_gate.py::
 * decision_block_reason`): `identity_unverified` → `not_pending` →
 * `self_request` → `no_write_approvals`; exactly ONE reason is emitted per
 * item and `can_decide = (decide_block_reason is None)`. The UI maps the
 * single value — no client precedence is needed or implemented.
 */
const BLOCK_REASON_STATE: Record<DecisionBlockReason, { titleKey: string; noteKey: string }> = {
    self_request: {
        titleKey: 'approvals.decision.ownRequestTitle',
        noteKey: 'approvals.decision.ownRequestNote',
    },
    no_write_approvals: {
        titleKey: 'approvals.decision.readOnlyTitle',
        noteKey: 'approvals.decision.readOnlyNote',
    },
    not_pending: {
        titleKey: 'approvals.decision.notPendingTitle',
        noteKey: 'approvals.decision.notPendingNote',
    },
    identity_unverified: {
        titleKey: 'approvals.decision.identityTitle',
        noteKey: 'approvals.decision.identityNote',
    },
};

function isBlockReason(value: string | null): value is DecisionBlockReason {
    return value !== null && Object.prototype.hasOwnProperty.call(BLOCK_REASON_STATE, value);
}

/* ── Component ─────────────────────────────────────────────────────────────── */

/**
 * Decision bar for screen 14 (annex `14-approvals-inbox.md` region J) —
 * AC-14-003 / RFP-S14-017 REJECT-SELF affordance law (UI half).
 *
 * SR-08 (consumption only): this bar gates PURELY on the server verdict —
 * `can_decide` + `decide_block_reason` emitted by `_serialize_request`
 * (`apps/approvals/api.py`) from the T-05 gate's own predicates
 * (`apps/approvals/decision_gate.py::decision_block_reason` ·
 * `gate_decision`, the authority that refuses `self_approval_denied` with a
 * denial receipt). The console NEVER re-derives a verdict: the former
 * client-side `requester_id == subject` id-match branch is gone entirely,
 * and the view mounts this bar unconditionally — it never inspects `status`
 * to decide what renders (the server's `not_pending` verdict is the sole
 * authority for resolved items).
 *
 * Fail-closed tolerance (annex §8):
 *  - `can_decide` absent / not a boolean (older or skewed server) → no
 *    affordances and the honest `Veredicto del servidor ausente` state.
 *    `spec-only · gap`: the expected field `can_decide` (sibling
 *    `decide_block_reason`, both emitted by `_serialize_request` as of the
 *    2026-12-16 backend landing) is missing on this item — the console never
 *    falls back to deriving the verdict from `requester_id`.
 *  - `can_decide: false` with a missing/unknown `decide_block_reason` → no
 *    affordances and the generic blocked state.
 *  - `can_decide: true` is the single positive authority (a non-null block
 *    reason alongside it is inconsistent data and is ignored — the explicit
 *    positive verdict stands).
 *
 * Hidden states are visible-honest (Spanish-canonical copy, EN i18n keys):
 * the reason is rendered, never silently absent. UI copy never claims server
 * enforcement beyond what the verdict says.
 *
 * G-04 (T-04) single-approver truth: this bar renders ONE decider path and
 * never any co-approval / "awaiting co-approval" display — multi-approver
 * (`required_approvers_count > 1`) is not functional and must never be
 * displayed as such until the API enforces > 1 (annex gap register (b)).
 *
 * D-02: zero model-brand strings — copy is Spanish-canonical via EN keys.
 */
@customElement('approval-decision-bar')
export class ApprovalDecisionBar extends LitElement {
    /**
     * Server verdict — may this subject decide? `undefined` = field absent
     * (older server) → fail-closed. Never derived in the console.
     */
    @property({ attribute: false }) canDecide: boolean | undefined = undefined;
    /** Server block reason (`self_request` | `no_write_approvals` | `not_pending` | `identity_unverified` | null). */
    @property({ attribute: false }) blockReason: string | null = null;
    /** True while a decision PUT is in flight (view-owned). */
    @property({ type: Boolean }) acting = false;

    @state() private reason = '';

    // Light DOM — the view's utility classes + shell honesty classes apply.
    createRenderRoot() { return this; }

    /* ── Gate (server verdict consumed; fail-closed on anything unusable) ──── */

    private get gate(): DecisionGate {
        // `spec-only · gap`: expected field `can_decide` absent — never re-derive.
        if (typeof this.canDecide !== 'boolean') return 'verdict-missing';
        if (this.canDecide) return 'decide';
        return isBlockReason(this.blockReason) ? this.blockReason : 'blocked-unspecified';
    }

    /* ── Events ────────────────────────────────────────────────────────────── */

    private submit(verb: DecisionVerb) {
        this.dispatchEvent(new CustomEvent<DecisionSubmitDetail>('approval-decision', {
            detail: { verb, reason: this.reason },
            bubbles: true,
            composed: true,
        }));
    }

    /* ── Render ────────────────────────────────────────────────────────────── */

    render() {
        const gate = this.gate;
        if (gate !== 'decide') return this.renderWhy(gate);

        return html`
            <div class="text-xs text-ink-2 uppercase tracking-wider mb-2">
                ${t('approvals.decision.title')}
                <span class="ml-2 px-2 py-0.5 text-xs font-mono rounded border bg-success-bg text-success border-success/30">${t('approvals.decision.neqChip')}</span>
            </div>
            <textarea class="w-full px-3 py-2 text-sm border border-line rounded-lg h-20 resize-none mb-3"
                placeholder=${t('approvals.decision.reasonPlaceholder')}
                .value=${this.reason}
                @input=${(e: Event) => { this.reason = (e.target as HTMLTextAreaElement).value; }}></textarea>
            <div class="flex gap-2">
                <button class="flex-1 px-4 py-2 text-sm font-semibold bg-success text-on-brand rounded-lg hover:bg-success transition-colors ${this.acting ? 'opacity-50 pointer-events-none' : ''}"
                    @click=${() => this.submit('approve')}>
                    ${this.acting ? t('approvals.decision.processing') : t('approvals.decision.approve')}
                </button>
                <button class="flex-1 px-4 py-2 text-sm font-semibold bg-danger text-on-brand rounded-lg hover:bg-danger transition-colors ${this.acting ? 'opacity-50 pointer-events-none' : ''}"
                    @click=${() => this.submit('reject')}>
                    ${this.acting ? t('approvals.decision.processing') : t('approvals.decision.reject')}
                </button>
            </div>`;
    }

    /** The hidden state states WHY — visible-honest, never silently absent. */
    private renderWhy(gate: Exclude<DecisionGate, 'decide'>) {
        const why = gate === 'verdict-missing'
            ? { title: t('approvals.decision.verdictMissingTitle'), note: t('approvals.decision.verdictMissingNote') }
            : gate === 'blocked-unspecified'
                ? { title: t('approvals.decision.blockedTitle'), note: t('approvals.decision.blockedNote') }
                : { title: t(BLOCK_REASON_STATE[gate].titleKey), note: t(BLOCK_REASON_STATE[gate].noteKey) };
        return html`
            <div class="bg-surface border border-line rounded-lg p-3" role="status" aria-live="polite">
                <div class="text-sm font-semibold text-ink">${why.title}</div>
                <div class="voyant-honesty-note">${why.note}</div>
            </div>`;
    }
}

declare global {
    interface HTMLElementTagNameMap {
        'approval-decision-bar': ApprovalDecisionBar;
    }
}
