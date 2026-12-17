// PLAN-M4-01 — Schedules tab (06 + 06e merged): live `/scraper/v2/schedules`
// CRUD + the firing ledger (`GET /schedules/{id}/firings`, newest slot first).
//
// Scheduler honesty (FLIP — lead ruling): the runner IS implemented
// (`implementado · runner en repo (SchedulerRunner.tick · exactamente-una vez
// vía ScheduleFiring)`) and the Kestra adapter target is still open
// (`target: Kestra via PKG-W1 adapter (not shipped)`). `next run` renders the
// REAL `next_fire_utc` or `—`, never a fabricated time (SR-08).
//
// Trigger-enable contract (VOY-19-013 · AC-19-015): schedules are created
// `disabled: true`; the enable control opens the ONE approval item (14) —
// never an instant enable, and a rejection never enables.

import { html, nothing } from 'lit';
import { ViewScraperRuns } from './view-scraper-runs';
import { t as st, schedulerClauseLine, schedulerFlipLine } from './view-scraper-strings';
import { t as vt } from './view-scraper-tabs-strings';
import {
    enableApprovalCell,
    nextFireCell,
    tabHref,
} from './view-scraper-data';
import type { ScheduleRow, SurfaceState } from './view-scraper-types';

export class ViewScraperSchedules extends ViewScraperRuns {
    // ── Schedules tab ───────────────────────────────────────────────────────

    protected _renderSchedulesTab() {
        return html`
        <div style="padding:0 32px 32px" data-scraper-surface="schedules">
            <div style="display:flex;align-items:baseline;gap:12px;margin-bottom:8px">
                <h2 style="font-size:16px;font-weight:800">${st('scraper.schedules.title')}</h2>
                <span style="font-size:11px;color:var(--saas-text-muted)">${st('scraper.schedules.subtitle')}</span>
                <div style="flex:1"></div>
                <button class="voyant-btn" style="font-size:12px;padding:6px 16px;border:1px solid var(--saas-border);border-radius:6px;background:white;cursor:pointer"
                    data-pause-all
                    @click=${() => void this._pauseAllSchedules()}>${st('scraper.schedules.pauseAll')}</button>
                <button class="voyant-btn" style="font-size:12px;padding:6px 16px;border:1px solid var(--saas-border);border-radius:6px;background:white;cursor:pointer"
                    data-retry-surface="schedules"
                    @click=${() => void this._loadSchedules()}>${st('scraper.agent.retry')}</button>
            </div>

            <!-- Scheduler FLIP honesty (verbatim — never re-worded) -->
            <div style="margin-bottom:16px;padding:10px 14px;border-radius:8px;background:var(--vy-success-bg);border:1px solid color-mix(in srgb, var(--vy-success) 25%, transparent);font-size:11px" data-scheduler-flip>
                <div style="font-weight:700;color:var(--vy-success)" data-scheduler-flip-line>${schedulerFlipLine()}</div>
                <div style="color:var(--saas-text-secondary);margin-top:2px" data-scheduler-clause>${schedulerClauseLine()}</div>
                <div style="color:var(--saas-text-muted);margin-top:2px" data-scheduler-enable-clause>${st('scraper.scheduler.disabledOnCreate')}</div>
            </div>

            ${this.scheduleMessage ? html`<div style="font-size:11px;color:var(--vy-info);margin-bottom:12px" role="status" aria-live="polite" data-schedule-message>${this.scheduleMessage}</div>` : ''}

            ${this._renderSchedulesSurface(this.schedulesState)}
            ${this._renderScheduleForm()}
            ${this.firingsFor ? this._renderFiringsPanel() : nothing}
        </div>`;
    }

    private _renderSchedulesSurface(surface: SurfaceState<ScheduleRow>) {
        if (surface.status === 'loading') {
            return html`<div style="text-align:center;padding:40px;color:var(--saas-text-muted)" role="status" aria-live="polite" data-surface-state="loading">${st('scraper.loading')}</div>`;
        }
        if (surface.status === 'unavailable') {
            return this._renderSurfaceUnavailable('schedules', surface.reason);
        }
        if (surface.rows.length === 0) {
            return html`<div style="background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:24px;text-align:center;color:var(--saas-text-muted)" data-surface-state="ready">${st('scraper.schedules.empty')}</div>`;
        }
        return html`
        <div style="background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;overflow:hidden" data-surface-state="ready">
            <table style="width:100%;border-collapse:collapse;font-size:12px" role="table" aria-label=${st('scraper.schedules.title')}>
                <thead>
                    <tr style="border-bottom:1px solid var(--saas-border)">
                        <th style="text-align:left;padding:12px 16px;font-weight:600;color:var(--saas-text-muted);font-size:11px;text-transform:uppercase">${st('scraper.schedules.col.schedule')}</th>
                        <th style="text-align:left;padding:12px 16px;font-weight:600;color:var(--saas-text-muted);font-size:11px;text-transform:uppercase">${st('scraper.schedules.col.cron')}</th>
                        <th style="text-align:left;padding:12px 16px;font-weight:600;color:var(--saas-text-muted);font-size:11px;text-transform:uppercase">${st('scraper.schedules.col.tz')}</th>
                        <th style="text-align:left;padding:12px 16px;font-weight:600;color:var(--saas-text-muted);font-size:11px;text-transform:uppercase">${st('scraper.schedules.col.enabled')}</th>
                        <th style="text-align:left;padding:12px 16px;font-weight:600;color:var(--saas-text-muted);font-size:11px;text-transform:uppercase">${st('scraper.schedules.col.nextRun')}</th>
                        <th style="text-align:left;padding:12px 16px;font-weight:600;color:var(--saas-text-muted);font-size:11px;text-transform:uppercase">${st('scraper.schedules.col.approval')}</th>
                        <th style="text-align:center;padding:12px 16px;font-weight:600;color:var(--saas-text-muted);font-size:11px;text-transform:uppercase">${vt('scraper.col.actions')}</th>
                    </tr>
                </thead>
                <tbody>
                    ${surface.rows.map(row => html`
                    <tr style="border-bottom:1px solid var(--saas-border)" data-schedule-row=${row.id}>
                        <td style="padding:12px 16px;font-family:JetBrains Mono,monospace;font-size:11px">
                            ${row.id.slice(0, 8)}
                            <div style="color:var(--saas-text-muted);font-size:10px">${st('scraper.schedules.form.target')}: ${row.task_id.slice(0, 8)}</div>
                        </td>
                        <td style="padding:12px 16px;font-family:JetBrains Mono,monospace;font-size:11px">${row.cron_expr}</td>
                        <td style="padding:12px 16px;font-size:11px">${row.timezone}</td>
                        <td style="padding:12px 16px">
                            <span data-schedule-enabled=${row.enabled ? 'true' : 'false'} style="font-size:11px;font-weight:600;color:${row.enabled ? 'var(--vy-success)' : 'var(--saas-text-muted)'}">
                                ${row.enabled ? '●' : '○'}
                            </span>
                        </td>
                        <!-- Real next_fire_utc or — never fabricated -->
                        <td style="padding:12px 16px;font-family:JetBrains Mono,monospace;font-size:11px" data-next-run=${nextFireCell(row)}>${nextFireCell(row)}</td>
                        <td style="padding:12px 16px;font-size:10px" data-enable-approval=${row.enable_approval ?? 'missing'}>${enableApprovalCell(row)}</td>
                        <td style="padding:12px 16px;text-align:center">
                            <div style="display:flex;gap:6px;justify-content:center;flex-wrap:wrap">
                                <button style="font-size:11px;padding:4px 10px;border:1px solid var(--saas-border);border-radius:6px;background:white;cursor:pointer"
                                    data-schedule-firings=${row.id}
                                    @click=${() => void this._loadFirings(row.id)}>
                                    ${st('scraper.schedules.firings')}
                                </button>
                                <button style="font-size:11px;padding:4px 10px;border:1px solid var(--saas-border);border-radius:6px;background:white;cursor:pointer"
                                    data-schedule-edit=${row.id}
                                    @click=${() => this._editSchedule(row)}>
                                    ${st('scraper.schedules.edit')}
                                </button>
                                ${row.enabled ? html`
                                <button style="font-size:11px;padding:4px 10px;border:1px solid var(--saas-border);border-radius:6px;background:white;cursor:pointer"
                                    data-schedule-disable=${row.id}
                                    @click=${() => void this._disableSchedule(row.id)}>
                                    ${st('scraper.schedules.disable')}
                                </button>` : html`
                                <button style="font-size:11px;padding:4px 10px;border:1px solid var(--vy-brand);border-radius:6px;background:white;color:var(--vy-brand);cursor:pointer"
                                    data-schedule-enable=${row.id}
                                    @click=${() => void this._requestEnable(row.id)}>
                                    ${st('scraper.schedules.enableRequest')}
                                </button>`}
                                <button style="font-size:11px;padding:4px 10px;border:1px solid color-mix(in srgb, var(--vy-danger) 40%, transparent);border-radius:6px;background:white;color:var(--vy-danger);cursor:pointer"
                                    data-schedule-delete=${row.id}
                                    @click=${() => void this._deleteSchedule(row.id)}>
                                    ${st('scraper.schedules.delete')}
                                </button>
                            </div>
                        </td>
                    </tr>`)}
                </tbody>
            </table>
        </div>`;
    }

    // ── Schedule form (06 §5 shared) ────────────────────────────────────────

    private _renderScheduleForm() {
        const jobsReady = this.jobs.length > 0;
        return html`
        <div style="margin-top:16px;background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:16px" data-schedule-form>
            <h3 style="font-size:13px;font-weight:700;margin-bottom:12px">${st('scraper.schedules.form.title')}</h3>
            <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px">
                <div>
                    <label style="font-size:11px;font-weight:600;display:block;margin-bottom:4px">${st('scraper.schedules.form.target')}</label>
                    <select class="voyant-input" style="font-size:12px" data-schedule-target
                        .value=${this.scheduleForm.task_id}
                        @change=${(e: Event) => this._onScheduleFormChange('task_id', (e.target as HTMLSelectElement).value)}>
                        <option value="">${jobsReady ? '—' : st('scraper.gap.notConfigured')}</option>
                        ${this.jobs.map(j => html`<option value="${j.job_id}">${j.job_id.slice(0, 8)} — ${j.status}</option>`)}
                    </select>
                    <div style="font-size:10px;color:var(--saas-text-muted);margin-top:2px">${st('scraper.schedules.form.targetHelp')}</div>
                </div>
                <div>
                    <label style="font-size:11px;font-weight:600;display:block;margin-bottom:4px">${st('scraper.schedules.form.cron')}</label>
                    <input class="voyant-input" style="font-size:12px;font-family:JetBrains Mono,monospace" data-schedule-cron
                        placeholder=${st('scraper.schedules.form.cronPlaceholder')}
                        .value=${this.scheduleForm.cron_expr}
                        @input=${(e: Event) => this._onScheduleFormChange('cron_expr', (e.target as HTMLInputElement).value)}>
                </div>
                <div>
                    <label style="font-size:11px;font-weight:600;display:block;margin-bottom:4px">${st('scraper.schedules.form.timezone')}</label>
                    <input class="voyant-input" style="font-size:12px" data-schedule-tz
                        .value=${this.scheduleForm.timezone}
                        @input=${(e: Event) => this._onScheduleFormChange('timezone', (e.target as HTMLInputElement).value)}>
                </div>
                <div>
                    <label style="font-size:11px;font-weight:600;display:block;margin-bottom:4px">${st('scraper.schedules.form.export')}</label>
                    <select class="voyant-input" style="font-size:12px" data-schedule-export
                        .value=${this.scheduleForm.export_id}
                        @change=${(e: Event) => this._onScheduleFormChange('export_id', (e.target as HTMLSelectElement).value)}>
                        <option value="">${this.exportsState.rows.length ? '—' : st('scraper.gap.notConfigured')}</option>
                        ${this.exportsState.rows.map(x => html`<option value="${x.id}">${x.name || x.id.slice(0, 8)} · ${x.format}</option>`)}
                    </select>
                    <div style="font-size:10px;color:var(--saas-text-muted);margin-top:2px">${st('scraper.schedules.form.exportHelp')}</div>
                </div>
            </div>
            <div style="display:flex;align-items:center;gap:12px;margin-top:14px;flex-wrap:wrap">
                <label style="display:flex;align-items:center;gap:6px;font-size:12px;cursor:pointer" data-enable-request-label>
                    <input type="checkbox" style="accent-color:var(--vy-brand)" data-enable-request
                        .checked=${this.scheduleForm.enable_request}
                        @change=${(e: Event) => this._onScheduleFormChange('enable_request', (e.target as HTMLInputElement).checked)}>
                    ${st('scraper.schedules.form.enable')}
                </label>
                <!-- trigger-enable = approval item (14) — never an instant enable -->
                <span style="font-size:10px;color:var(--vy-warning)" data-honesty="trigger-enable = approval item (14)">${st('scraper.schedules.form.enableHelp')}</span>
                <div style="flex:1"></div>
                <button class="voyant-btn-primary voyant-btn" style="font-size:12px;padding:8px 16px;justify-content:center"
                    data-schedule-submit
                    ?disabled=${!this.scheduleForm.task_id || !this.scheduleForm.cron_expr}
                    @click=${() => void this._submitSchedule()}>
                    ${this.scheduleEditingId ? st('scraper.schedules.form.save') : st('scraper.schedules.form.submit')}
                </button>
            </div>
            <div style="margin-top:8px;font-size:10px;color:var(--saas-text-muted)">
                <a href=${tabHref('runs')} style="color:var(--vy-brand)">${st('scraper.tab.runs')}</a>
                · ${st('scraper.scheduler.disabledOnCreate')}
            </div>
        </div>`;
    }

    // ── Firing ledger (newest claimed slot first) ────────────────────────────

    private _renderFiringsPanel() {
        const surface = this.firingsState;
        return html`
        <div style="margin-top:16px;background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:16px" data-firings-panel=${this.firingsFor}>
            <div style="display:flex;align-items:center;gap:12px;margin-bottom:12px">
                <h3 style="font-size:13px;font-weight:700">${st('scraper.schedules.firings.title')} · ${this.firingsFor.slice(0, 8)}</h3>
                <div style="flex:1"></div>
                <button style="background:none;border:none;cursor:pointer;font-size:14px" @click=${() => { this.firingsFor = ''; this.firingsState = { status: 'loading', rows: [], reason: '' }; }}>✕</button>
            </div>
            ${surface.status === 'loading' ? html`
                <div style="text-align:center;padding:24px;color:var(--saas-text-muted)" role="status" aria-live="polite" data-surface-state="loading">${st('scraper.loading')}</div>
            ` : surface.status === 'unavailable' ? this._renderSurfaceUnavailable('firings', surface.reason)
            : surface.rows.length === 0 ? html`
                <div style="text-align:center;padding:24px;color:var(--saas-text-muted)" data-surface-state="ready">${st('scraper.schedules.firings.empty')}</div>
            ` : html`
                <table style="width:100%;border-collapse:collapse;font-size:12px" data-surface-state="ready">
                    <thead>
                        <tr style="border-bottom:1px solid var(--saas-border)">
                            <th style="text-align:left;padding:8px 12px;font-weight:600;color:var(--saas-text-muted);font-size:11px;text-transform:uppercase">${st('scraper.schedules.firings.col.slot')}</th>
                            <th style="text-align:left;padding:8px 12px;font-weight:600;color:var(--saas-text-muted);font-size:11px;text-transform:uppercase">${st('scraper.schedules.firings.col.status')}</th>
                            <th style="text-align:left;padding:8px 12px;font-weight:600;color:var(--saas-text-muted);font-size:11px;text-transform:uppercase">${st('scraper.schedules.firings.col.firedAt')}</th>
                            <th style="text-align:left;padding:8px 12px;font-weight:600;color:var(--saas-text-muted);font-size:11px;text-transform:uppercase">${st('scraper.schedules.firings.col.run')}</th>
                            <th style="text-align:left;padding:8px 12px;font-weight:600;color:var(--saas-text-muted);font-size:11px;text-transform:uppercase">${st('scraper.schedules.firings.col.job')}</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${surface.rows.map(f => html`
                        <tr style="border-bottom:1px solid var(--saas-border)" data-firing-row=${f.slot_utc}>
                            <td style="padding:8px 12px;font-family:JetBrains Mono,monospace;font-size:11px">${f.slot_utc}</td>
                            <td style="padding:8px 12px;font-size:11px" data-firing-status=${f.status}>${f.status}</td>
                            <td style="padding:8px 12px;font-family:JetBrains Mono,monospace;font-size:11px">${f.fired_at ?? '—'}</td>
                            <td style="padding:8px 12px;font-family:JetBrains Mono,monospace;font-size:11px">${f.run_id ?? '—'}</td>
                            <td style="padding:8px 12px;font-family:JetBrains Mono,monospace;font-size:11px">${f.job_id}</td>
                        </tr>`)}
                    </tbody>
                </table>`}
            <div style="margin-top:8px;font-size:10px;color:var(--saas-text-muted)">${schedulerFlipLine()} · ${schedulerClauseLine()}</div>
        </div>`;
    }
}
