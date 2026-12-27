// PLAN-M4-01 — Hub tab (06 + 06a merged intake): the suite's front door.
// intent deep-link + quick-start chips route prefilled (AC-06A-008).
// spec-only · gap: scheduler not implemented (storage-only) — stealth pillar label (AC-06A-006/010).
//
// Every KPI/counter renders a LIVE feed value or the honest
// `no configurado` — SR-08 forbids client-side derivation of server truth, so
// `filas extraídas hoy` and `tasa de éxito` render `no configurado` until a
// server feed carries them. Pillars deep-link the family (06b/06c/06d) and the
// stealth card is honestly human-only + `spec-only · gap` (PLAN-M4-03);
// CAPTCHA is `ausente por diseño`. The scheduler column carries the FLIP
// honesty verbatim.

import { html } from 'lit';
import { ViewScraperSchedules } from './view-scraper-schedules';
import type { ScraperTab } from './view-scraper-base';
import { t as st, tWith as stWith, schedulerClauseLine, schedulerFlipLine } from './view-scraper-strings';

export class ViewScraperHub extends ViewScraperSchedules {
    protected _renderHubTab() {
        return html`
        <div style="padding:0 32px 32px" data-scraper-surface="hub">
            <!-- Hero -->
            <div style="padding:24px 28px;border-radius:16px;background:var(--vy-brand);color:var(--vy-text-on-brand)">
                <div style="display:inline-flex;align-items:center;gap:8px;padding:5px 12px;border-radius:999px;background:color-mix(in srgb, var(--vy-text-on-brand) 16%, transparent);font-size:11px;font-weight:600">
                    ${st('scraper.hub.hero.pill')}
                </div>
                <h2 style="font-size:30px;font-weight:900;margin:14px 0 10px;letter-spacing:-0.02em">${st('scraper.hub.hero.title')}</h2>
                <p style="font-size:14px;line-height:1.6;max-width:780px;opacity:0.92">${st('scraper.hub.hero.lede')}</p>
                <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:16px">
                    ${([
                        ['scraper.hub.chip.prices', 'E-commerce'],
                        ['scraper.hub.chip.leads', 'Business'],
                        ['scraper.hub.chip.serp', 'SERP'],
                        ['scraper.hub.chip.docs', 'Documents'],
                    ] as Array<[string, string]>).map(([key, category]) => html`
                    <button style="padding:6px 14px;border-radius:999px;border:1px solid color-mix(in srgb, var(--vy-text-on-brand) 30%, transparent);background:color-mix(in srgb, var(--vy-text-on-brand) 12%, transparent);color:var(--vy-text-on-brand);font-size:12px;cursor:pointer"
                        data-quickstart=${category}
                        @click=${() => this._deepLink('templates', { category })}>
                        ${st(key)}
                    </button>`)}
                    <button style="padding:6px 14px;border-radius:999px;border:1px solid color-mix(in srgb, var(--vy-text-on-brand) 30%, transparent);background:color-mix(in srgb, var(--vy-text-on-brand) 12%, transparent);color:var(--vy-text-on-brand);font-size:12px;cursor:pointer"
                        data-quickstart="agent"
                        @click=${() => this._deepLink('agent')}>
                        ${st('scraper.hub.chip.browse')}
                    </button>
                </div>
            </div>

            <!-- KPI tiles (live feed or no configurado — never fabricated) -->
            <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px;margin-top:20px">
                ${this._kpiTile('scraper.hub.kpi.rowsToday', '', 'runs')}
                ${this._kpiTile('scraper.hub.kpi.running', this._runningJobsValue(), 'runs')}
                ${this._kpiTile('scraper.hub.kpi.successRate', '', 'runs')}
                ${this._kpiTile('scraper.hub.kpi.templates', String(this.templates.length), 'templates')}
            </div>

            <!-- Three pillars -->
            <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px;margin-top:20px">
                <div style="background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:20px">
                    <div style="font-size:12px;font-weight:800;letter-spacing:0.04em;color:var(--vy-brand)">${st('scraper.hub.pillar.agent')}</div>
                    <p style="font-size:12px;color:var(--saas-text-secondary);margin:10px 0 14px;line-height:1.6">${st('scraper.hub.pillar.agentBody')}</p>
                    <button class="voyant-btn" style="font-size:12px;padding:6px 14px;border:1px solid var(--saas-border);border-radius:8px;background:white;cursor:pointer"
                        data-pillar="agent"
                        @click=${() => this._openWebAgent('')}>${st('scraper.hub.pillar.agentCta')}</button>
                </div>
                <div style="background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:20px">
                    <div style="font-size:12px;font-weight:800;letter-spacing:0.04em;color:var(--vy-brand)">${st('scraper.hub.pillar.stealth')}</div>
                    <!-- PLAN-M4-03: stealth/proxy/fingerprint are human-only; CAPTCHA is absent by design -->
                    <div style="margin:8px 0;display:flex;gap:6px;flex-wrap:wrap">
                        <span style="padding:2px 8px;border-radius:8px;font-size:10px;font-weight:700;background:var(--vy-warning-bg);color:var(--vy-warning)" data-human-only=${st('scraper.gap.humanOnly')}>${st('scraper.gap.humanOnly')}</span>
                        <span style="padding:2px 8px;border-radius:8px;font-size:10px;font-weight:700;background:var(--saas-bg-hover);color:var(--saas-text-secondary)" data-honesty=${st('scraper.gap.specOnly')}>${st('scraper.gap.specOnly')}</span>
                        <span style="padding:2px 8px;border-radius:8px;font-size:10px;font-weight:700;background:var(--saas-bg-hover);color:var(--saas-text-secondary)" data-captcha=${st('scraper.hub.captcha.absent')}>CAPTCHA · ${st('scraper.hub.captcha.absent')}</span>
                    </div>
                    <p style="font-size:12px;color:var(--saas-text-secondary);margin:0 0 14px;line-height:1.6">${st('scraper.hub.pillar.stealthBody')}</p>
                    <button class="voyant-btn" style="font-size:12px;padding:6px 14px;border:1px solid var(--saas-border);border-radius:8px;background:white;cursor:pointer"
                        disabled
                        data-pillar="stealth"
                        title=${st('scraper.gap.specOnly')}>${st('scraper.hub.pillar.stealthCta')}</button>
                </div>
                <div style="background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:20px">
                    <div style="font-size:12px;font-weight:800;letter-spacing:0.04em;color:var(--vy-brand)">${st('scraper.hub.pillar.cloud')}</div>
                    <p style="font-size:12px;color:var(--saas-text-secondary);margin:10px 0 6px;line-height:1.6">${st('scraper.hub.pillar.cloudBody')}</p>
                    <!-- Scheduler FLIP honesty (verbatim) -->
                    <div style="font-size:10px;color:var(--vy-success);font-weight:600" data-scheduler-flip-line>${schedulerFlipLine()}</div>
                    <div style="font-size:10px;color:var(--saas-text-muted)" data-scheduler-clause>${schedulerClauseLine()}</div>
                    <button class="voyant-btn" style="margin-top:14px;font-size:12px;padding:6px 14px;border:1px solid var(--saas-border);border-radius:8px;background:white;cursor:pointer"
                        data-pillar="cloud"
                        @click=${() => this._deepLink('schedules')}>${st('scraper.hub.pillar.cloudCta')}</button>
                </div>
            </div>

            <!-- Governed assets -->
            <div style="margin-top:24px;font-size:11px;font-weight:700;letter-spacing:0.05em;text-transform:uppercase;color:var(--saas-text-muted)">${st('scraper.hub.assets.eyebrow')}</div>
            <div style="margin-top:12px;background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;overflow:hidden">
                ${this._assetRow('templates', 'scraper.hub.assets.templates', stWith('scraper.hub.assets.templatesSub', { n: this.templates.length }))}
                ${this._assetRow('builder', 'scraper.hub.assets.builder', st('scraper.hub.assets.builderSub'))}
                ${this._assetRow('runs', 'scraper.hub.assets.runs', st('scraper.hub.assets.runsSub'))}
                ${this._assetRow('schedules', 'scraper.hub.assets.schedules', st('scraper.hub.assets.schedulesSub'))}
            </div>

            <!-- Workflows read-only (O-37): 06d owns Save — this is the seam -->
            <div style="margin-top:20px;background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:16px" data-hub-workflows>
                <div style="display:flex;align-items:center;gap:12px">
                    <h3 style="font-size:13px;font-weight:700">${st('scraper.hub.assets.builder')}</h3>
                    <div style="flex:1"></div>
                    <button class="voyant-btn" style="font-size:11px;padding:4px 12px;border:1px solid var(--vy-brand);border-radius:6px;background:white;color:var(--vy-brand);cursor:pointer"
                        data-edit-workflow=""
                        @click=${() => this._editWorkflowLink()}>${st('scraper.templates.editWorkflow')}</button>
                </div>
                ${this.workflowsState.status === 'loading' && this.workflowsState.rows.length === 0
                    ? html`<div style="font-size:12px;color:var(--saas-text-muted);margin-top:10px" role="status" aria-live="polite" data-surface-state="loading">${st('scraper.loading')}</div>`
                    : this.workflowsState.status === 'unavailable' ? this._renderSurfaceUnavailable('workflows', this.workflowsState.reason)
                    : this.workflowsState.rows.length === 0 ? html`
                    <div style="font-size:12px;color:var(--saas-text-muted);margin-top:10px" data-surface-state="ready">${st('scraper.schedules.empty')}</div>
                    ` : html`
                    <div style="margin-top:10px;display:flex;flex-direction:column;gap:6px">
                        ${this.workflowsState.rows.map(wf => html`
                        <div style="display:flex;align-items:center;gap:10px;padding:8px 10px;border-radius:8px;background:var(--saas-bg-hover);font-size:12px" data-workflow-row=${wf.id}>
                            <span style="font-weight:600;flex:1">${wf.name}</span>
                            <span style="color:var(--saas-text-muted);font-size:10px">${wf.steps?.length ?? 0}</span>
                            <button style="font-size:11px;padding:3px 10px;border:1px solid var(--vy-brand);border-radius:6px;background:white;color:var(--vy-brand);cursor:pointer"
                                data-edit-workflow=${wf.id}
                                @click=${() => this._editWorkflowLink(wf.id)}>${st('scraper.templates.editWorkflow')}</button>
                        </div>`)}
                    </div>`}
            </div>

            <!-- Scheduler honesty footer (06e) -->
            <div style="margin-top:16px;padding:10px 14px;border-radius:8px;background:var(--vy-success-bg);font-size:11px" data-scheduler-flip>
                <div style="font-weight:700;color:var(--vy-success)" data-scheduler-flip-line>${schedulerFlipLine()}</div>
                <div style="color:var(--saas-text-secondary)" data-scheduler-clause>${schedulerClauseLine()}</div>
            </div>
        </div>`;
    }

    /** One KPI tile — live value or the honest `no configurado` (SR-08). */
    private _kpiTile(labelKey: string, value: string, target: string) {
        const known = value !== '';
        return html`
        <button style="text-align:left;background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:16px;cursor:pointer"
            data-kpi=${labelKey}
            @click=${() => this._deepLink(target === 'templates' ? 'templates' : 'runs')}>
            <div style="font-size:22px;font-weight:900" data-kpi-value=${known ? 'live' : 'unknown'}>${known ? value : '—'}</div>
            <div style="font-size:11px;color:var(--saas-text-secondary);margin-top:4px">${st(labelKey)}</div>
            <div style="font-size:10px;color:var(--saas-text-muted);margin-top:2px" data-kpi-source=${known ? 'live' : st('scraper.gap.notConfigured')}>
                ${known ? st('scraper.hub.kpi.fromFeed') : st('scraper.gap.notConfigured')}
            </div>
        </button>`;
    }

    /**
     * `Trabajos en ejecución` = the LENGTH of the SERVER-filtered feed
     * (`GET /scraper/jobs?status=running`) — never a client-side filter of a
     * mixed payload (SR-08). loading/unavailable renders `no configurado`.
     */
    private _runningJobsValue(): string {
        return this.runningFeed.status === 'ready' ? String(this.runningFeed.rows.length) : '';
    }

    private _assetRow(target: ScraperTab, titleKey: string, subtitle: string) {
        return html`
        <button style="display:flex;align-items:center;gap:12px;width:100%;padding:14px 16px;border:none;border-bottom:1px solid var(--saas-border);background:none;cursor:pointer;text-align:left"
            data-asset=${target}
            @click=${() => this._deepLink(target)}>
            <div style="flex:1">
                <div style="font-size:13px;font-weight:700">${st(titleKey)}</div>
                <div style="font-size:11px;color:var(--saas-text-secondary);margin-top:2px">${subtitle}</div>
            </div>
            <span style="color:var(--saas-text-muted)">›</span>
        </button>`;
    }
}
