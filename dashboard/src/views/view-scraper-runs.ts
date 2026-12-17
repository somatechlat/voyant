// PLAN-M4-01 — Runs tab (06 + 06e merged): real ScrapeRun rows from
// `/scraper/v2/runs`, the full run state matrix, live audit inspection and the
// `Retry as new run` seam (`POST /scrape/start` — new receipt, never a silent
// retry). Every feed is fail-closed: `loading | ready | unavailable` + reason +
// retry (SR-08).

import { html, nothing } from 'lit';
import { state } from 'lit/decorators.js';
import { api } from '../lib/api';
import { ViewScraperJobs } from './view-scraper-jobs';
import { t as st } from './view-scraper-strings';
import { t as vt } from './view-scraper-tabs-strings';
import { receiptHref, runStateColor, runStateLabel, tabHref } from './view-scraper-data';
import type { ScrapeRunRow, SurfaceState } from './view-scraper-types';

export class ViewScraperRuns extends ViewScraperJobs {
    @state() inspectedRun: ScrapeRunRow | null = null;
    @state() runAuditFeed: string[] = [];
    @state() runAuditState: 'idle' | 'loading' | 'ready' | 'unavailable' = 'idle';
    @state() runAuditReason = '';
    @state() retryMessage = '';
    private _runAuditTimer = 0;

    disconnectedCallback() {
        if (this._runAuditTimer) clearInterval(this._runAuditTimer);
        super.disconnectedCallback();
    }

    // ── Runs tab ────────────────────────────────────────────────────────────

    protected _renderRunsTab() {
        return html`
        <div style="padding:0 32px 32px" data-scraper-surface="runs">
            <div style="display:flex;align-items:baseline;gap:12px;margin-bottom:16px">
                <h2 style="font-size:16px;font-weight:800">${st('scraper.runs.title')}</h2>
                <span style="font-size:11px;color:var(--saas-text-muted)">${st('scraper.runs.subtitle')}</span>
                <div style="flex:1"></div>
                <button class="voyant-btn" style="font-size:12px;padding:6px 16px;border:1px solid var(--saas-border);border-radius:6px;background:white;cursor:pointer"
                    data-retry-surface="runs"
                    @click=${() => void this._loadRuns()}>${st('scraper.agent.retry')}</button>
            </div>
            ${this.retryMessage ? html`<div style="font-size:11px;color:var(--vy-info);margin-bottom:12px" role="status" aria-live="polite">${this.retryMessage}</div>` : ''}
            ${this._renderRunsSurface(this.runsState)}
            ${this.inspectedRun ? this._renderRunInspector() : nothing}
        </div>`;
    }

    private _renderRunsSurface(surface: SurfaceState<ScrapeRunRow>) {
        if (surface.status === 'loading') {
            return html`<div style="text-align:center;padding:40px;color:var(--saas-text-muted)" role="status" aria-live="polite" data-surface-state="loading">${st('scraper.loading')}</div>`;
        }
        if (surface.status === 'unavailable') {
            return this._renderSurfaceUnavailable('runs', surface.reason);
        }
        if (surface.rows.length === 0) {
            return html`<div style="background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:24px;text-align:center;color:var(--saas-text-muted)" data-surface-state="ready">${st('scraper.runs.empty')}</div>`;
        }
        return html`
        <div style="background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;overflow:hidden" data-surface-state="ready">
            <table style="width:100%;border-collapse:collapse;font-size:12px" role="table" aria-label=${st('scraper.runs.title')}>
                <thead>
                    <tr style="border-bottom:1px solid var(--saas-border)">
                        <th style="text-align:left;padding:12px 16px;font-weight:600;color:var(--saas-text-muted);font-size:11px;text-transform:uppercase">${st('scraper.runs.col.run')}</th>
                        <th style="text-align:left;padding:12px 16px;font-weight:600;color:var(--saas-text-muted);font-size:11px;text-transform:uppercase">${st('scraper.runs.col.task')}</th>
                        <th style="text-align:left;padding:12px 16px;font-weight:600;color:var(--saas-text-muted);font-size:11px;text-transform:uppercase">${st('scraper.runs.col.status')}</th>
                        <th style="text-align:right;padding:12px 16px;font-weight:600;color:var(--saas-text-muted);font-size:11px;text-transform:uppercase">${st('scraper.runs.col.rows')}</th>
                        <th style="text-align:right;padding:12px 16px;font-weight:600;color:var(--saas-text-muted);font-size:11px;text-transform:uppercase">${st('scraper.runs.col.duration')}</th>
                        <th style="text-align:left;padding:12px 16px;font-weight:600;color:var(--saas-text-muted);font-size:11px;text-transform:uppercase">${st('scraper.runs.col.trace')}</th>
                        <th style="text-align:left;padding:12px 16px;font-weight:600;color:var(--saas-text-muted);font-size:11px;text-transform:uppercase">${st('scraper.runs.col.started')}</th>
                        <th style="text-align:center;padding:12px 16px;font-weight:600;color:var(--saas-text-muted);font-size:11px;text-transform:uppercase">${vt('scraper.col.actions')}</th>
                    </tr>
                </thead>
                <tbody>
                    ${surface.rows.map(run => html`
                    <tr style="border-bottom:1px solid var(--saas-border)" data-run-row=${run.id}>
                        <td style="padding:12px 16px;font-family:JetBrains Mono,monospace;font-size:11px">${run.id.slice(0, 8)}</td>
                        <td style="padding:12px 16px;font-family:JetBrains Mono,monospace;font-size:11px;color:var(--saas-text-secondary)">${run.task_id.slice(0, 8)}</td>
                        <td style="padding:12px 16px">
                            <span data-run-status=${run.status} style="display:inline-flex;align-items:center;gap:6px;padding:3px 10px;border-radius:12px;font-size:10px;font-weight:600;background:color-mix(in srgb, ${runStateColor(run.status)} 12%, transparent);color:${runStateColor(run.status)}">
                                <span style="width:6px;height:6px;border-radius:50%;background:${runStateColor(run.status)}"></span>
                                ${runStateLabel(run.status)}
                            </span>
                        </td>
                        <td style="padding:12px 16px;text-align:right;font-weight:600">${run.rows_extracted}</td>
                        <td style="padding:12px 16px;text-align:right">${run.duration_ms != null ? `${run.duration_ms} ms` : '—'}</td>
                        <td style="padding:12px 16px;font-family:JetBrains Mono,monospace;font-size:10px;color:var(--saas-text-muted)">${run.trace_id || '—'}</td>
                        <td style="padding:12px 16px;color:var(--saas-text-muted)">${this._formatDate(run.started_at || run.created_at)}</td>
                        <td style="padding:12px 16px;text-align:center">
                            <div style="display:flex;gap:6px;justify-content:center;flex-wrap:wrap">
                                <button style="font-size:11px;padding:4px 10px;border:1px solid var(--saas-border);border-radius:6px;background:white;cursor:pointer"
                                    data-run-inspect=${run.id}
                                    @click=${() => void this._inspectRun(run)}>
                                    ${st('scraper.runs.inspect')}
                                </button>
                                <button style="font-size:11px;padding:4px 10px;border:1px solid var(--saas-border);border-radius:6px;background:white;cursor:pointer"
                                    data-run-retry=${run.id}
                                    @click=${() => void this._retryRun(run)}>
                                    ${st('scraper.runs.retry')}
                                </button>
                                <a href=${receiptHref(run)} style="font-size:11px;padding:4px 10px;border:1px solid var(--saas-border);border-radius:6px;background:white;cursor:pointer;text-decoration:none;color:inherit"
                                    data-run-receipt=${run.id}>
                                    ${st('scraper.runs.receipt')}
                                </a>
                            </div>
                        </td>
                    </tr>`)}
                </tbody>
            </table>
        </div>
        <div style="margin-top:12px;font-size:10px;color:var(--saas-text-muted)" data-honesty=${st('scraper.gap.specOnly')}>
            ${st('scraper.runs.exportEvidence')}: ${st('scraper.gap.specOnly')} · 21 (O-31) — ${st('scraper.runs.retryNote')}
        </div>`;
    }

    protected _retrySurface(name: string) {
        if (name === 'runs') return this._loadRuns();
        if (name === 'schedules') return this._loadSchedules();
        if (name === 'firings' && this.firingsFor) return this._loadFirings(this.firingsFor);
        if (name === 'exports') return this._loadExports();
        return super._retrySurface(name);
    }

    // ── Inspector (audit polls `GET /scraper/jobs/{task_id}/audit/live`) ────

    protected async _inspectRun(run: ScrapeRunRow) {
        this.inspectedRun = run;
        this.runAuditState = 'loading';
        this.runAuditReason = '';
        this.runAuditFeed = [];
        if (this._runAuditTimer) clearInterval(this._runAuditTimer);
        const poll = async () => {
            try {
                const live = await api.get<{ feed?: string[] }>(`/scraper/jobs/${encodeURIComponent(run.task_id)}/audit/live`);
                this.runAuditFeed = live?.feed ?? [];
                this.runAuditState = 'ready';
            } catch (err) {
                this.runAuditState = 'unavailable';
                this.runAuditReason = err instanceof Error ? err.message : String(err);
            }
        };
        await poll();
        this._runAuditTimer = window.setInterval(poll, 4000);
    }

    private _renderRunInspector() {
        const run = this.inspectedRun;
        if (!run) return nothing;
        return html`
        <div style="margin-top:16px;background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:16px" data-run-inspector=${run.id}>
            <div style="display:flex;align-items:center;gap:12px;margin-bottom:12px">
                <h3 style="font-size:13px;font-weight:700">${st('scraper.runs.inspect')} · ${run.id.slice(0, 8)}</h3>
                <span style="font-family:JetBrains Mono,monospace;font-size:10px;color:var(--saas-text-muted)">${run.trace_id || '—'}</span>
                <div style="flex:1"></div>
                <button style="background:none;border:none;cursor:pointer;font-size:14px" @click=${() => { this.inspectedRun = null; if (this._runAuditTimer) clearInterval(this._runAuditTimer); }}>✕</button>
            </div>
            <h4 style="font-size:11px;font-weight:700;color:var(--saas-text-muted);text-transform:uppercase;letter-spacing:0.05em;margin-bottom:8px">${st('scraper.runs.audit')}</h4>
            ${this.runAuditState === 'unavailable' ? html`
                <div style="font-size:12px;color:var(--vy-danger)" data-audit-state="unavailable">${this.runAuditReason}</div>
                <button class="voyant-btn" style="margin-top:8px;font-size:11px;padding:4px 12px;border:1px solid var(--saas-border);border-radius:6px;background:white;cursor:pointer"
                    data-surface-retry="audit"
                    @click=${() => void this._inspectRun(run)}>${st('scraper.agent.retry')}</button>
            ` : this.runAuditFeed.length === 0 ? html`
                <div style="font-size:12px;color:var(--saas-text-muted)" data-audit-state="ready">${st('scraper.runs.auditEmpty')}</div>
            ` : html`
                <div style="font-family:JetBrains Mono,monospace;font-size:11px;line-height:1.8;background:var(--saas-bg-hover);border-radius:8px;padding:12px;max-height:220px;overflow-y:auto" data-audit-state="ready">
                    ${this.runAuditFeed.map(line => html`<div>${line}</div>`)}
                </div>`}
            <div style="margin-top:12px;font-size:10px;color:var(--saas-text-muted)">
                <a href=${tabHref('schedules')} style="color:var(--vy-brand)">${st('scraper.tab.schedules')}</a> · ${st('scraper.runs.retryNote')}
            </div>
        </div>`;
    }

    /**
     * `Retry as new run` (06 §4): `POST /scrape/start` again — a NEW receipt,
     * never a silent retry. URLs come from the job record (server truth); when
     * they are unknown the control is honestly inert (`no configurado`).
     */
    protected async _retryRun(run: ScrapeRunRow) {
        this.retryMessage = '';
        if (this.jobs.length === 0) await this._loadJobs();
        const job = this.jobs.find(j => j.job_id === run.task_id);
        const urls = job?.urls?.filter(Boolean) ?? [];
        if (urls.length === 0) {
            this.retryMessage = `${st('scraper.runs.retry')}: ${st('scraper.gap.notConfigured')} — ${st('scraper.schedules.form.targetHelp')}`;
            return;
        }
        try {
            await api.post('/scrape/start', { urls });
            this.retryMessage = st('scraper.runs.retryNote');
            await this._loadRuns();
        } catch (err) {
            this.retryMessage = err instanceof Error ? err.message : String(err);
        }
    }
}
