// Structural split (650-line rule): Jobs + Results tab renderers moved
// verbatim from view-scraper-tabs.ts, then wired for PLAN-M4-01 §4 controls.

import { html } from 'lit';
import { ViewScraperTabs } from './view-scraper-tabs';
import { t as vt, tWith as vtWith } from './view-scraper-tabs-strings';
import { t as st } from './view-scraper-strings';

export class ViewScraperJobs extends ViewScraperTabs {
    // ── Jobs Tab ────────────────────────────────────────────────────────────

    protected _renderJobsTab() {
        return html`
        <div style="padding:0 32px 32px" data-scraper-surface="jobs">
            <!-- Toolbar -->
            <div style="display:flex;align-items:center;gap:12px;margin-bottom:16px">
                <select class="voyant-input" style="font-size:12px;width:160px"
                    .value=${this.jobsFilter}
                    @change=${(e: Event) => { this.jobsFilter = (e.target as HTMLSelectElement).value; this._loadJobs(); }}>
                    <option value="">${vt('scraper.jobs.allStatuses')}</option>
                    <option value="queued">${vt('scraper.jobs.queued')}</option>
                    <option value="running">${vt('scraper.jobs.running')}</option>
                    <option value="succeeded">${vt('scraper.jobs.succeeded')}</option>
                    <option value="failed">${vt('scraper.jobs.failed')}</option>
                </select>
                <div style="flex:1"></div>
                <button class="voyant-btn" style="font-size:12px;padding:6px 16px;border:1px solid var(--saas-border);border-radius:6px;background:white;cursor:pointer"
                    @click=${() => this._loadJobs()}>${vt('scraper.jobs.refresh')}</button>
            </div>

            ${this.jobsError ? this._renderSurfaceUnavailable('jobs', this.jobsError)
                : this.jobsLoading ? html`<div style="text-align:center;padding:40px;color:var(--saas-text-muted)" role="status" aria-live="polite" data-surface-state="loading">${vt('scraper.jobs.loading')}</div>` : html`
            ${this.jobs.length === 0 ? html`
            <div style="background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:24px">
                <div style="text-align:center;padding:60px;opacity:0.4">
                    <div style="font-size:40px;margin-bottom:12px">⚡</div>
                    <div style="font-size:13px">${vt('scraper.jobs.empty')}</div>
                </div>
            </div>` : html`
            <div style="background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;overflow:hidden" aria-live="polite">
                <table style="width:100%;border-collapse:collapse;font-size:12px" role="table" aria-label=${vt('scraper.jobs.aria')}>
                    <thead>
                        <tr style="border-bottom:1px solid var(--saas-border)">
                            <th style="text-align:left;padding:12px 16px;font-weight:600;color:var(--saas-text-muted);font-size:11px;text-transform:uppercase">${vt('scraper.col.jobId')}</th>
                            <th style="text-align:left;padding:12px 16px;font-weight:600;color:var(--saas-text-muted);font-size:11px;text-transform:uppercase">${vt('scraper.col.status')}</th>
                            <th style="text-align:left;padding:12px 16px;font-weight:600;color:var(--saas-text-muted);font-size:11px;text-transform:uppercase">URL</th>
                            <th style="text-align:right;padding:12px 16px;font-weight:600;color:var(--saas-text-muted);font-size:11px;text-transform:uppercase">${vt('scraper.col.pages')}</th>
                            <th style="text-align:right;padding:12px 16px;font-weight:600;color:var(--saas-text-muted);font-size:11px;text-transform:uppercase">${vt('scraper.col.size')}</th>
                            <th style="text-align:left;padding:12px 16px;font-weight:600;color:var(--saas-text-muted);font-size:11px;text-transform:uppercase">${vt('scraper.col.created')}</th>
                            <th style="text-align:center;padding:12px 16px;font-weight:600;color:var(--saas-text-muted);font-size:11px;text-transform:uppercase">${vt('scraper.col.actions')}</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${this.jobs.map(j => html`
                        <tr style="border-bottom:1px solid var(--saas-border);cursor:pointer;transition:background 120ms"
                            @mouseenter=${(e: Event) => { (e.currentTarget as HTMLElement).style.background = 'var(--saas-bg-hover)'; }}
                            @mouseleave=${(e: Event) => { (e.currentTarget as HTMLElement).style.background = ''; }}>
                            <td style="padding:12px 16px">
                                <span style="font-family:JetBrains Mono,monospace;font-size:11px">${j.job_id.slice(0, 8)}</span>
                            </td>
                            <td style="padding:12px 16px">
                                <span style="display:inline-flex;align-items:center;gap:6px;padding:3px 10px;border-radius:12px;font-size:10px;font-weight:600;background:color-mix(in srgb, ${this._statusColor(j.status)} 12%, transparent);color:${this._statusColor(j.status)}">
                                    <span style="width:6px;height:6px;border-radius:50%;background:${this._statusColor(j.status)}"></span>
                                    ${j.status}
                                </span>
                            </td>
                            <td style="padding:12px 16px;max-width:200px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:var(--saas-text-secondary)">
                                ${j.urls?.[0] || '—'}
                            </td>
                            <td style="padding:12px 16px;text-align:right;font-weight:600">${j.pages_fetched || 0}</td>
                            <td style="padding:12px 16px;text-align:right">${this._formatBytes(j.bytes_processed || 0)}</td>
                            <td style="padding:12px 16px;color:var(--saas-text-muted)">${this._formatDate(j.created_at)}</td>
                            <td style="padding:12px 16px;text-align:center">
                                <div style="display:flex;gap:6px;justify-content:center">
                                    <button style="font-size:11px;padding:4px 10px;border:1px solid var(--saas-border);border-radius:6px;background:white;cursor:pointer"
                                        @click=${(e: Event) => { e.stopPropagation(); this._loadJobResults(j.job_id); this.tab = 'results'; }}>
                                        ${vt('scraper.jobs.results')}
                                    </button>
                                    <button style="font-size:11px;padding:4px 10px;border:1px solid color-mix(in srgb, var(--vy-danger) 40%, transparent);border-radius:6px;background:white;color:var(--vy-danger);cursor:pointer"
                                        data-cancel-job=${j.job_id}
                                        @click=${(e: Event) => { e.stopPropagation(); this._cancelJob(j.job_id); }}>
                                        ${st('scraper.jobs.cancel')}
                                    </button>
                                </div>
                            </td>
                        </tr>`)}
                    </tbody>
                </table>
            </div>`}`}
        </div>`;
    }

    // ── Results Tab ─────────────────────────────────────────────────────────

    protected _renderResultsTab() {
        return html`
        <div style="padding:0 32px 32px" data-scraper-surface="results">
            ${this.resultsError ? this._renderSurfaceUnavailable('results', this.resultsError)
                : !this.selectedJobResults ? html`
            <!-- No results selected -->
            <div style="background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:24px">
                <div style="display:flex;align-items:center;gap:12px;margin-bottom:20px">
                    <h3 style="font-size:14px;font-weight:700">${vt('scraper.results.selectJob')}</h3>
                    <select class="voyant-input" style="font-size:12px;flex:1"
                        @change=${(e: Event) => {
                            const jobId = (e.target as HTMLSelectElement).value;
                            if (jobId) this._loadJobResults(jobId);
                        }}>
                        <option value="">${vt('scraper.results.chooseJob')}</option>
                        ${this.jobs.map(j => html`
                        <option value="${j.job_id}">${j.job_id.slice(0, 8)} — ${j.status} — ${j.urls?.[0] || vt('scraper.results.noUrl')}</option>`)}
                    </select>
                    <button class="voyant-btn" style="font-size:12px;padding:6px 16px;border:1px solid var(--saas-border);border-radius:6px;background:white;cursor:pointer"
                        @click=${() => this._loadJobs()}>${vt('scraper.results.loadJobs')}</button>
                </div>
                <div style="text-align:center;padding:40px;opacity:0.4">
                    <div style="font-size:40px;margin-bottom:12px">📊</div>
                    <div style="font-size:13px">${vt('scraper.results.selectPrompt')}</div>
                </div>
            </div>` : html`
            <!-- Results display -->
            <div style="background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:24px">
                <div style="display:flex;align-items:center;gap:12px;margin-bottom:20px">
                    <h3 style="font-size:14px;font-weight:700">${vt('scraper.results.extracted')}</h3>
                    <span style="font-family:JetBrains Mono,monospace;font-size:11px;color:var(--saas-text-muted)">${vtWith('scraper.results.job', { id: this.selectedJobId.slice(0, 8) })}</span>
                    <div style="flex:1"></div>
                    <select class="voyant-input" style="font-size:12px"
                        @change=${(e: Event) => {
                            const jobId = (e.target as HTMLSelectElement).value;
                            if (jobId) this._loadJobResults(jobId);
                        }}>
                        <option value="">${vt('scraper.results.switchJob')}</option>
                        ${this.jobs.map(j => html`
                        <option value="${j.job_id}" .selected=${j.job_id === this.selectedJobId}>${j.job_id.slice(0, 8)} — ${j.status}</option>`)}
                    </select>
                </div>

                <!-- Summary -->
                <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-bottom:20px">
                    <div style="padding:10px;border-radius:8px;background:var(--saas-bg-hover);text-align:center">
                        <div style="font-size:16px;font-weight:800">${String((this.selectedJobResults as Record<string, unknown>).status || '—')}</div>
                        <div style="font-size:10px;color:var(--saas-text-muted)">${vt('scraper.summary.status')}</div>
                    </div>
                    <div style="padding:10px;border-radius:8px;background:var(--saas-bg-hover);text-align:center">
                        <div style="font-size:16px;font-weight:800">${String((this.selectedJobResults as Record<string, unknown>).pages_fetched || 0)}</div>
                        <div style="font-size:10px;color:var(--saas-text-muted)">${vt('scraper.summary.pages')}</div>
                    </div>
                    <div style="padding:10px;border-radius:8px;background:var(--saas-bg-hover);text-align:center">
                        <div style="font-size:16px;font-weight:800">${this._formatBytes(Number((this.selectedJobResults as Record<string, unknown>).bytes_processed || 0))}</div>
                        <div style="font-size:10px;color:var(--saas-text-muted)">${vt('scraper.summary.size')}</div>
                    </div>
                    <div style="padding:10px;border-radius:8px;background:var(--saas-bg-hover);text-align:center">
                        <div style="font-size:16px;font-weight:800">${((this.selectedJobResults as Record<string, unknown>).artifacts as unknown[])?.length || 0}</div>
                        <div style="font-size:10px;color:var(--saas-text-muted)">${vt('scraper.summary.artifacts')}</div>
                    </div>
                </div>

                <!-- Export buttons -->
                <div style="display:flex;gap:8px;margin-bottom:16px">
                    <button class="voyant-btn" style="font-size:11px;padding:6px 14px;border:1px solid var(--saas-border);border-radius:6px;background:white;cursor:pointer"
                        @click=${() => this._exportResults('json')}>${vt('scraper.results.exportJson')}</button>
                    <button class="voyant-btn" style="font-size:11px;padding:6px 14px;border:1px solid var(--saas-border);border-radius:6px;background:white;cursor:pointer"
                        @click=${() => this._exportResults('csv')}>${vt('scraper.results.exportCsv')}</button>
                    <button class="voyant-btn" style="font-size:11px;padding:6px 14px;border:1px solid var(--saas-border);border-radius:6px;background:white;cursor:pointer"
                        data-export-evidence
                        @click=${() => this._exportResults('csv')}>${st('scraper.runs.exportEvidence')}</button>
                    <span style="align-self:center;font-size:10px;color:var(--saas-text-muted)" data-honesty=${st('scraper.gap.specOnly')}
                        title="21 (O-31) export contract">${st('scraper.gap.specOnly')} · 21 (O-31)</span>
                </div>

                <!-- Results Data Table -->
                ${this._renderResultsData()}

                <!-- Artifacts -->
                ${((this.selectedJobResults as Record<string, unknown>).artifacts as unknown[])?.length ? html`
                <div style="margin-top:16px">
                    <h4 style="font-size:11px;font-weight:700;color:var(--saas-text-muted);text-transform:uppercase;letter-spacing:0.05em;margin-bottom:8px">${vt('scraper.results.artifacts')}</h4>
                    <div style="display:flex;flex-direction:column;gap:4px">
                        ${((this.selectedJobResults as Record<string, unknown>).artifacts as Array<Record<string, unknown>>).map(a => html`
                        <div style="display:flex;align-items:center;gap:12px;padding:8px 12px;border-radius:8px;background:var(--saas-bg-hover);font-size:12px">
                            <span style="font-size:14px">${a.type === 'json' ? '📄' : a.type === 'csv' ? '📊' : a.type === 'html' ? '🌐' : '📁'}</span>
                            <span style="font-weight:600;flex:1">${String(a.type)}</span>
                            <span style="color:var(--saas-text-muted)">${String(a.format)}</span>
                            <span style="color:var(--saas-text-muted)">${this._formatBytes(Number(a.size_bytes || 0))}</span>
                        </div>`)}
                    </div>
                </div>` : ''}
            </div>`}
        </div>`;
    }

    private _renderResultsData() {
        const results = (this.selectedJobResults as Record<string, unknown>)?.results as Record<string, unknown>;
        if (!results || Object.keys(results).length === 0) {
            return html`
            <div style="text-align:center;padding:24px;opacity:0.4;font-size:12px">
                ${vt('scraper.results.noData')}
            </div>`;
        }

        return html`
        <div style="border:1px solid var(--saas-border);border-radius:8px;overflow:hidden">
            <table style="width:100%;border-collapse:collapse;font-size:12px">
                <thead>
                    <tr style="background:var(--saas-bg-hover)">
                        <th style="text-align:left;padding:10px 16px;font-weight:600;color:var(--saas-text-muted);font-size:11px;border-bottom:1px solid var(--saas-border)">${vt('scraper.results.col.field')}</th>
                        <th style="text-align:left;padding:10px 16px;font-weight:600;color:var(--saas-text-muted);font-size:11px;border-bottom:1px solid var(--saas-border)">${vt('scraper.results.col.value')}</th>
                    </tr>
                </thead>
                <tbody>
                    ${Object.entries(results).map(([key, val]) => html`
                    <tr style="border-bottom:1px solid var(--saas-border)">
                        <td style="padding:10px 16px;font-weight:600;font-family:JetBrains Mono,monospace;font-size:11px;white-space:nowrap">${key}</td>
                        <td style="padding:10px 16px;color:var(--saas-text-secondary);max-width:400px;overflow:hidden;text-overflow:ellipsis">
                            ${typeof val === 'object' ? html`
                            <details>
                                <summary style="cursor:pointer;font-size:11px;color:var(--saas-text-muted)">${vtWith('scraper.results.objectKeys', { count: Object.keys(val as Record<string, unknown>).length })}</summary>
                                <pre style="font-size:11px;margin-top:4px;padding:8px;background:var(--saas-bg-hover);border-radius:6px;overflow:auto;max-height:200px">${JSON.stringify(val, null, 2)}</pre>
                            </details>` : html`${String(val ?? '—')}`}
                        </td>
                    </tr>`)}
                </tbody>
            </table>
        </div>`;
    }
}
