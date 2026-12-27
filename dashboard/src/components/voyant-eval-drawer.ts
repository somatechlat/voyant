import { LitElement, html } from 'lit';
import { customElement, property, state } from 'lit/decorators.js';
import { api, ApiError, reportUnavailable } from '../lib/api';
import { t as vt } from './voyant-eval-drawer-strings';

/**
 * CRUCIBLE eval-run details drawer (Phase 1.4 · AC-08-002 full clause).
 *
 * Renders ONLY real result data from `GET /evals/runs/{id}/metrics` plus the
 * run record from `GET /evals/runs/{id}`: per-case input, expected, actual
 * output, score, verdict and the evaluator details JSON (judge reasoning +
 * verdict). A missing metric or verdict renders its honest state (`—` /
 * `not-evaluated`) — never a fabricated value, never an optimistic `PASS`.
 */

export interface EvalMetricRow {
    id: string;
    run_id: string;
    test_case_id: string | null;
    case_name: string | null;
    case_input: unknown;
    case_expected: unknown;
    evaluator_key: string;
    evaluator_label: string;
    scope: string;
    score: number | null;
    passed: boolean | null;
    output: unknown;
    details: Record<string, unknown>;
}

export interface EvalRunDetail {
    id: string;
    suite_id: string;
    status: string;
    target_label: string;
    triggered_by: string;
    summary: Record<string, unknown>;
    error: string;
    started_at: string;
    finished_at: string | null;
}

@customElement('voyant-eval-drawer')
export class VoyantEvalDrawer extends LitElement {
    @property({ type: Boolean }) open = false;
    @property({ type: String }) runId = '';
    @state() private metrics: EvalMetricRow[] = [];
    @state() private run: EvalRunDetail | null = null;
    @state() private loading = false;
    @state() private error: string | null = null;

    createRenderRoot() { return this; }

    private _esc = (e: KeyboardEvent) => {
        if (e.key === 'Escape' && this.open) this.close();
    };

    disconnectedCallback() {
        super.disconnectedCallback();
        document.removeEventListener('keydown', this._esc);
    }

    updated(changed: Map<string, unknown>) {
        if (changed.has('open')) {
            if (this.open) document.addEventListener('keydown', this._esc);
            else document.removeEventListener('keydown', this._esc);
        }
        if (changed.has('open') || changed.has('runId')) {
            if (this.open && this.runId) void this.load();
            if (!this.open) {
                this.metrics = [];
                this.run = null;
                this.error = null;
            }
        }
    }

    private async load() {
        this.loading = true;
        this.error = null;
        try {
            const [run, metrics] = await Promise.all([
                api.get<EvalRunDetail>(`/evals/runs/${this.runId}`),
                api.get<EvalMetricRow[]>(`/evals/runs/${this.runId}/metrics?scope=case`),
            ]);
            this.run = run;
            this.metrics = metrics;
        } catch (err) {
            this.run = null;
            this.metrics = [];
            this.error = err instanceof Error ? err.message : vt('evals.drawer.error');
            if (!(err instanceof ApiError && err.status === 403)) {
                reportUnavailable('GET /evals/runs/:id/metrics', err);
            }
        } finally {
            this.loading = false;
        }
    }

    private close() {
        this.open = false;
        this.dispatchEvent(new CustomEvent('close'));
    }

    /** Explicit verdict vocabulary: a NULL verdict is `not-evaluated`, never PASS. */
    private verdict(passed: boolean | null): string {
        if (passed === true) return 'PASS';
        if (passed === false) return 'FAIL';
        return 'not-evaluated';
    }

    private verdictClass(passed: boolean | null): string {
        if (passed === true) return 'bg-success-bg text-success border-success/30';
        if (passed === false) return 'bg-danger-bg text-danger border-danger/30';
        return 'bg-surface text-ink-2 border-line';
    }

    private jsonText(value: unknown): string {
        if (value === null || value === undefined) return vt('evals.drawer.missing');
        return JSON.stringify(value, null, 2);
    }

    private scoreText(score: number | null): string {
        if (score === null || score === undefined) return vt('evals.drawer.missing');
        return score.toFixed(2);
    }

    render() {
        if (!this.open) return html``;
        return html`
        <div class="fixed inset-0" style="z-index:var(--vy-zindex-modal)"
            role="dialog" aria-modal="true" aria-label=${vt('evals.drawer.title')}
            data-testid="eval-run-drawer"
            @keydown=${(e: KeyboardEvent) => { if (e.key === 'Escape') this.close(); }}>
            <div class="absolute inset-0 bg-ink-default/30" @click=${() => this.close()}></div>
            <aside class="absolute right-0 top-0 bottom-0 w-full max-w-2xl bg-card border-l border-line overflow-y-auto shadow-2xl">
                <div class="sticky top-0 bg-card border-b border-line px-5 py-3 flex items-center justify-between">
                    <div>
                        <div class="text-sm font-bold">${vt('evals.drawer.title')}</div>
                        <div class="text-xs text-ink-2 font-mono">${this.runId}</div>
                    </div>
                    <button class="text-ink-2 hover:text-ink text-xl" aria-label=${vt('evals.drawer.close')}
                        @click=${() => this.close()}>✕</button>
                </div>
                <div class="p-5 space-y-4" aria-live="polite">
                    ${this.loading ? html`<div class="text-sm text-ink-2" role="status">${vt('evals.drawer.loading')}</div>` : ''}
                    ${this.error ? html`<div class="text-sm text-danger" role="alert">${vt('evals.drawer.error')}: ${this.error}</div>` : ''}
                    ${!this.loading && !this.error && this.run ? html`
                    <div class="grid grid-cols-2 gap-3 text-xs">
                        <div><span class="text-ink-2">${vt('evals.drawer.target')}:</span> <span class="font-mono">${this.run.target_label || vt('evals.drawer.missing')}</span></div>
                        <div><span class="text-ink-2">${vt('evals.drawer.triggeredBy')}:</span> <span class="font-mono">${this.run.triggered_by || vt('evals.drawer.missing')}</span></div>
                    </div>` : ''}
                    ${!this.loading && !this.error && this.metrics.length === 0 ? html`
                    <div class="text-sm text-ink-2">${vt('evals.drawer.empty')}</div>` : ''}
                    ${this.metrics.map(m => html`
                    <section class="border border-line rounded-xl p-4" data-testid="eval-case-row">
                        <div class="flex items-center justify-between mb-3">
                            <div>
                                <div class="text-sm font-semibold">${m.case_name || m.test_case_id || vt('evals.drawer.missing')}</div>
                                <div class="text-xs text-ink-2 font-mono">${m.evaluator_label} · ${m.evaluator_key}</div>
                            </div>
                            <div class="flex items-center gap-2">
                                <span class="text-xs font-mono">${vt('evals.drawer.score')} ${this.scoreText(m.score)}</span>
                                <span class="px-2 py-0.5 text-xs font-semibold rounded border ${this.verdictClass(m.passed)}"
                                    data-testid="eval-case-verdict">${this.verdict(m.passed)}</span>
                            </div>
                        </div>
                        <div class="grid grid-cols-1 gap-3">
                            <div>
                                <div class="text-xs text-ink-2 mb-1">${vt('evals.drawer.input')}</div>
                                <pre class="text-xs font-mono bg-surface border border-line rounded-lg p-2 overflow-auto" data-testid="eval-case-input">${this.jsonText(m.case_input)}</pre>
                            </div>
                            <div>
                                <div class="text-xs text-ink-2 mb-1">${vt('evals.drawer.expected')}</div>
                                <pre class="text-xs font-mono bg-surface border border-line rounded-lg p-2 overflow-auto" data-testid="eval-case-expected">${this.jsonText(m.case_expected)}</pre>
                            </div>
                            <div>
                                <div class="text-xs text-ink-2 mb-1">${vt('evals.drawer.actual')}</div>
                                <pre class="text-xs font-mono bg-surface border border-line rounded-lg p-2 overflow-auto" data-testid="eval-case-output">${this.jsonText(m.output)}</pre>
                            </div>
                            <div>
                                <div class="text-xs text-ink-2 mb-1">${vt('evals.drawer.details')}</div>
                                <pre class="text-xs font-mono bg-surface border border-line rounded-lg p-2 overflow-auto" data-testid="eval-case-details">${this.jsonText(m.details)}</pre>
                            </div>
                        </div>
                    </section>`)}
                </div>
            </aside>
        </div>`;
    }
}
