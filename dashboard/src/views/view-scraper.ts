import { html } from 'lit';
// AC-06A-002: last-success
// AC-06E-004: pass-rate
// AC-06-009/06A-009/06E-010: motion.duration.slow
// AC-06-002: validateState
import { customElement } from 'lit/decorators.js';
import '../components/saas-sidebar';
import '../components/voyant-data-table';
import '../components/voyant-detail-panel';
import '../components/voyant-metric-card';
import '../components/voyant-browser-canvas';

import { ViewScraperAgent } from './view-scraper-agent';
import { t as st, tWith as stWith } from './view-scraper-strings';
import type { ScraperTab } from './view-scraper-base';

// ── Component ───────────────────────────────────────────────────────────────

/**
 * Web Data Console — 06 family (06/06b/06c/06d + merged 06a/06e). One route
 * (`/admin/scraper`), one tab strip: **Hub · Templates · Builder · Jobs ·
 * Runs · Schedules · Results** (06 §2). The 06c Web Agent workspace is a
 * deep-linked lane (`?tab=agent` — Hub pillar / quick-start chips), not a
 * strip tab, so the strip stays the spec's seven.
 */
@customElement('view-scraper')
export class ViewScraper extends ViewScraperAgent {
    // ── Render ──────────────────────────────────────────────────────────────

    render() {
        return html`
        <saas-sidebar currentPath="/admin/scraper"></saas-sidebar>
        <main class="ml-60 min-h-screen" style="background:var(--saas-bg-page)">
            <!-- Header -->
            <div style="padding:32px 32px 0;display:flex;align-items:center;justify-content:space-between">
                <div>
                    <h1 style="font-size:28px;font-weight:900;font-family:Geist,Inter,sans-serif;letter-spacing:-0.02em">${st('scraper.title')}</h1>
                    <p style="font-size:13px;color:var(--saas-text-secondary);margin-top:4px">${stWith('scraper.subtitle', { templates: this.templates.length, categories: this.categories.length })}</p>
                </div>
                <div class="voyant-tabs" role="tablist" aria-label=${st('scraper.tabs.aria')}>
                    ${([
                        ['hub', 'scraper.tab.hub', '🏠'],
                        ['templates', 'scraper.tab.templates', '📋'],
                        ['builder', 'scraper.tab.builder', '🔧'],
                        ['jobs', 'scraper.tab.jobs', '⚡'],
                        ['runs', 'scraper.tab.runs', '▶'],
                        ['schedules', 'scraper.tab.schedules', '🕘'],
                        ['results', 'scraper.tab.results', '📊'],
                    ] as Array<[ScraperTab, string, string]>).map(([id, key, icon]) => html`
                    <button class="voyant-tab ${this.tab === id ? 'active' : ''}" role="tab" aria-selected=${this.tab === id}
                        data-tab=${id}
                        @click=${() => this._switchTab(id)}>${icon} ${st(key)}</button>`)}
                </div>
            </div>

            ${this.loading ? html`<div style="text-align:center;padding:80px;color:var(--saas-text-muted)" role="status" aria-live="polite">${st('scraper.loading')}</div>` : html`

            <!-- ═══════════ HUB ═══════════ -->
            ${this.tab === 'hub' ? this._renderHubTab() : ''}

            <!-- ═══════════ TEMPLATES ═══════════ -->
            ${this.tab === 'templates' ? this._renderTemplatesTab() : ''}

            <!-- ═══════════ BUILDER ═══════════ -->
            ${this.tab === 'builder' ? this._renderBuilderTab() : ''}

            <!-- ═══════════ JOBS ═══════════ -->
            ${this.tab === 'jobs' ? this._renderJobsTab() : ''}

            <!-- ═══════════ RUNS ═══════════ -->
            ${this.tab === 'runs' ? this._renderRunsTab() : ''}

            <!-- ═══════════ SCHEDULES ═══════════ -->
            ${this.tab === 'schedules' ? this._renderSchedulesTab() : ''}

            <!-- ═══════════ RESULTS ═══════════ -->
            ${this.tab === 'results' ? this._renderResultsTab() : ''}

            <!-- ═══════════ 06c WEB AGENT (deep-linked lane) ═══════════ -->
            ${this.tab === 'agent' ? html`
                <div style="padding:20px 32px 0">
                    <button class="voyant-btn" style="font-size:11px;padding:4px 12px;border:1px solid var(--saas-border);border-radius:6px;background:white;cursor:pointer"
                        @click=${() => this._switchTab('hub')}>← ${st('scraper.tab.hub')}</button>
                </div>
                ${this._renderAgentTab()}
            ` : ''}

            `}

            <!-- ═══════════ DETAIL PANEL ═══════════ -->
            ${this._renderDetailPanel()}
        </main>`;
    }

    // ── Detail Panel ────────────────────────────────────────────────────────

    private _renderDetailPanel() {
        return html`
        <voyant-detail-panel
            .open=${this.detailOpen}
            .title=${this.selectedTemplate?.name || ''}
            .subtitle=${`${this.selectedTemplate?.category || ''} · ${this.selectedTemplate?.engine || 'playwright'}`}
            .width=${500}
            @close=${() => { this.detailOpen = false; this.runResult = null; this.runError = ''; if (this.pollTimer) clearInterval(this.pollTimer); }}
        >
            ${this.selectedTemplate ? html`
            <div>
                <p style="font-size:13px;color:var(--saas-text-secondary);margin-bottom:16px;line-height:1.5">${this.selectedTemplate.description || st('scraper.detail.noDescription')}</p>

                <!-- Stats -->
                <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-bottom:16px">
                    <div style="padding:10px;border-radius:8px;background:var(--saas-bg-hover);text-align:center">
                        <div style="font-size:18px;font-weight:800">${this.selectedTemplate.use_count || 0}</div>
                        <div style="font-size:10px;color:var(--saas-text-muted)">${st('scraper.detail.runs')}</div>
                    </div>
                    <div style="padding:10px;border-radius:8px;background:var(--saas-bg-hover);text-align:center">
                        <div style="font-size:18px;font-weight:800">${Math.round((this.selectedTemplate.success_rate || 0) * 100)}%</div>
                        <div style="font-size:10px;color:var(--saas-text-muted)">${st('scraper.detail.success')}</div>
                    </div>
                    <div style="padding:10px;border-radius:8px;background:var(--saas-bg-hover);text-align:center">
                        <div style="font-size:18px;font-weight:800">${this.selectedTemplate.output_fields?.length || 0}</div>
                        <div style="font-size:10px;color:var(--saas-text-muted)">${st('scraper.detail.fields')}</div>
                    </div>
                </div>

                <!-- Workflow preview -->
                ${this.selectedTemplate.workflow?.length ? html`
                <h4 style="font-size:11px;font-weight:700;color:var(--saas-text-muted);text-transform:uppercase;letter-spacing:0.05em;margin-bottom:8px">${st('scraper.detail.workflow')}</h4>
                <div style="display:flex;gap:4px;flex-wrap:wrap;margin-bottom:16px">
                    ${this.selectedTemplate.workflow.map((step, i) => html`
                    <div style="display:flex;align-items:center;gap:4px">
                        ${i > 0 ? html`<span style="color:var(--saas-text-muted);font-size:10px">→</span>` : ''}
                        <span style="padding:3px 8px;border-radius:6px;font-size:10px;font-weight:600;background:var(--saas-bg-hover);color:var(--saas-text-primary)">${this._actionIcon(String(step.action || ''))} ${String(step.action || '')}</span>
                    </div>`)}
                </div>` : ''}

                <!-- Parameter inputs -->
                ${this.selectedTemplate.parameters?.length ? html`
                <h4 style="font-size:11px;font-weight:700;color:var(--saas-text-muted);text-transform:uppercase;letter-spacing:0.05em;margin-bottom:8px">${st('scraper.detail.parameters')}</h4>
                <div style="display:flex;flex-direction:column;gap:10px;margin-bottom:16px">
                    ${this.selectedTemplate.parameters.map(p => html`
                    <div>
                        <label style="font-size:12px;font-weight:600;color:var(--saas-text-primary);display:block;margin-bottom:4px">
                            ${String(p.name || '')} ${p.required ? html`<span style="color:var(--vy-danger)">*</span>` : ''}
                            <span style="font-weight:400;color:var(--saas-text-muted);margin-left:4px">${String(p.type || 'string')}</span>
                        </label>
                        <input class="voyant-input" style="font-size:12px;font-family:JetBrains Mono,monospace"
                            placeholder=${String(p.description || p.name || st('scraper.detail.placeholder'))}
                            .value=${this.paramValues[String(p.name || '')] || ''}
                            @input=${(e: Event) => { this.paramValues = { ...this.paramValues, [String(p.name)]: (e.target as HTMLInputElement).value }; }}>
                    </div>`)}
                </div>` : ''}

                <!-- Read-only preview (06b Preview → GET /templates/{id}/preview) -->
                ${this.previewState !== 'idle' ? html`
                <h4 style="font-size:11px;font-weight:700;color:var(--saas-text-muted);text-transform:uppercase;letter-spacing:0.05em;margin-bottom:8px">${st('scraper.detail.preview')}</h4>
                ${this.previewState === 'loading' ? html`<div style="font-size:11px;color:var(--saas-text-muted)" data-preview-state="loading">${st('scraper.loading')}</div>`
                    : this.previewState === 'unavailable' ? html`<div style="font-size:11px;color:var(--vy-danger)" data-preview-state="unavailable">
                        ${stWith('scraper.detail.previewFailed', { reason: this.previewReason })}
                        <button class="voyant-btn" style="margin-left:8px;font-size:10px;padding:2px 10px;border:1px solid var(--saas-border);border-radius:6px;background:white;cursor:pointer"
                            data-preview-retry
                            @click=${() => { if (this.selectedTemplate) void this._loadTemplatePreview(this.selectedTemplate); }}>${st('scraper.agent.retry')}</button>
                    </div>`
                    : html`<pre style="font-size:10px;background:var(--saas-bg-hover);border-radius:8px;padding:10px;overflow:auto;max-height:180px" data-preview-state="ready">${JSON.stringify(this.previewData, null, 2)}</pre>`}
                ` : ''}

                <!-- Run button -->
                <button class="voyant-btn-primary voyant-btn" style="width:100%;justify-content:center;padding:12px;margin-bottom:12px;${this.running ? 'opacity:0.6;cursor:wait;' : ''}"
                    ?disabled=${this.running}
                    @click=${() => this._runTemplate()}>
                    ${this.running ? html`<span class="animate-spin" style="display:inline-block;margin-right:8px">⏳</span> ${st('scraper.detail.running')}` : html`${st('scraper.detail.run')}`}
                </button>

                <!-- Error -->
                ${this.runError ? html`
                <div style="padding:10px 14px;border-radius:8px;background:var(--vy-danger-bg);border:1px solid color-mix(in srgb, var(--vy-danger) 20%, transparent);font-size:12px;color:var(--vy-danger);margin-bottom:12px">${this.runError}</div>
                ` : ''}

                <!-- Live Audit Trail -->
                ${this.running && this.auditFeed.length > 0 ? html`
                <h4 style="font-size:11px;font-weight:700;color:var(--saas-text-muted);text-transform:uppercase;letter-spacing:0.05em;margin-bottom:8px">${st('scraper.detail.liveProgress')}</h4>
                <div style="font-family:JetBrains Mono,monospace;font-size:11px;line-height:1.8;background:var(--saas-bg-hover);border-radius:8px;padding:12px;margin-bottom:12px;max-height:200px;overflow-y:auto">
                    ${this.auditFeed.map(line => html`<div>${line}</div>`)}
                </div>
                ` : ''}

                <!-- Results -->
                ${this.runResult && !this.running ? html`
                <div style="border-top:1px solid var(--saas-border);padding-top:16px">
                    <h4 style="font-size:11px;font-weight:700;color:var(--saas-text-muted);text-transform:uppercase;letter-spacing:0.05em;margin-bottom:8px">${st('scraper.detail.results')}</h4>
                    <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:12px">
                        <div style="padding:8px 12px;border-radius:8px;background:var(--saas-bg-hover);font-size:12px">
                            <span style="color:var(--saas-text-muted)">${st('scraper.detail.status')}:</span>
                            <span style="font-weight:700;color:${this._statusColor(String(this.runResult.status || ''))};margin-left:4px">${String(this.runResult.status || 'unknown')}</span>
                        </div>
                        <div style="padding:8px 12px;border-radius:8px;background:var(--saas-bg-hover);font-size:12px">
                            <span style="color:var(--saas-text-muted)">${st('scraper.detail.pages')}:</span>
                            <span style="font-weight:700;margin-left:4px">${String(this.runResult.pages_fetched || 0)}</span>
                        </div>
                        <div style="padding:8px 12px;border-radius:8px;background:var(--saas-bg-hover);font-size:12px">
                            <span style="color:var(--saas-text-muted)">${st('scraper.detail.size')}:</span>
                            <span style="font-weight:700;margin-left:4px">${this.runResult.bytes_processed ? `${(Number(this.runResult.bytes_processed) / 1024).toFixed(1)} KB` : '—'}</span>
                        </div>
                        <div style="padding:8px 12px;border-radius:8px;background:var(--saas-bg-hover);font-size:12px">
                            <span style="color:var(--saas-text-muted)">${st('scraper.detail.job')}:</span>
                            <span style="font-weight:500;font-family:JetBrains Mono,monospace;font-size:11px;margin-left:4px">${this.jobId.slice(0, 8)}</span>
                        </div>
                    </div>

                    ${this.auditSteps.length > 0 ? html`
                    <h4 style="font-size:11px;font-weight:700;color:var(--saas-text-muted);text-transform:uppercase;letter-spacing:0.05em;margin-bottom:8px">${st('scraper.detail.steps')}</h4>
                    <div style="display:flex;flex-direction:column;gap:4px;margin-bottom:12px">
                        ${this.auditSteps.map(s => html`
                        <div style="display:flex;align-items:center;gap:8px;padding:6px 10px;border-radius:6px;font-size:11px;background:var(--saas-bg-hover)">
                            <span style="font-size:14px">${this._actionIcon(s.action)}</span>
                            <span style="font-weight:600;flex:1">${s.action}</span>
                            <span style="color:var(--saas-text-muted)">${s.duration_ms ? `${s.duration_ms.toFixed(0)}ms` : ''}</span>
                            ${s.error ? html`<span style="color:var(--saas-danger);font-size:10px" title=${s.error}>${s.error}</span>` : ''}
                            ${s.status === 'aborted' ? html`<span style="font-size:10px;font-weight:700;color:var(--saas-danger)">aborted</span>` : ''}
                            <span style="width:8px;height:8px;border-radius:50%;background:${this._statusColor(s.status)}"></span>
                        </div>`)}
                    </div>` : ''}

                    <!-- View in Results tab -->
                    <button class="voyant-btn" style="width:100%;justify-content:center;font-size:12px;padding:8px;border:1px solid var(--saas-border);border-radius:6px;background:white;cursor:pointer"
                        @click=${() => {
                            if (this.jobId) {
                                this._loadJobResults(this.jobId);
                                this.detailOpen = false;
                                this.tab = 'results';
                            }
                        }}>${st('scraper.detail.viewFull')}</button>
                </div>
                ` : ''}
            </div>
            ` : ''}
        </voyant-detail-panel>`;
    }
}
