import { LitElement, html } from 'lit';
import { customElement, state } from 'lit/decorators.js';
import { api } from '../lib/api';
import '../components/saas-sidebar';
import '../components/voyant-data-table';
import '../components/voyant-detail-panel';
import '../components/voyant-metric-card';
import '../components/voyant-browser-canvas';

import type { Template } from './view-scraper-types';
import { ViewScraperTabs } from './view-scraper-tabs';
// ── Component ───────────────────────────────────────────────────────────────

@customElement('view-scraper')
export class ViewScraper extends ViewScraperTabs {
    // ── Render ──────────────────────────────────────────────────────────────

    render() {
        return html`
        <saas-sidebar currentPath="/admin/scraper"></saas-sidebar>
        <main class="ml-60 min-h-screen" style="background:var(--saas-bg-page)">
            <!-- Header -->
            <div style="padding:32px 32px 0;display:flex;align-items:center;justify-content:space-between">
                <div>
                    <h1 style="font-size:28px;font-weight:900;font-family:Geist,Inter,sans-serif;letter-spacing:-0.02em">Scraper Engine</h1>
                    <p style="font-size:13px;color:var(--saas-text-secondary);margin-top:4px">Visual web extraction · ${this.templates.length} templates · ${this.categories.length} categories · Agent-native MCP</p>
                </div>
                <div class="voyant-tabs" role="tablist" aria-label="Scraper sections">
                    <button class="voyant-tab ${this.tab === 'templates' ? 'active' : ''}" role="tab" aria-selected=${this.tab === 'templates'} @click=${() => this._switchTab('templates')}>📋 Templates</button>
                    <button class="voyant-tab ${this.tab === 'builder' ? 'active' : ''}" role="tab" aria-selected=${this.tab === 'builder'} @click=${() => this._switchTab('builder')}>🔧 Builder</button>
                    <button class="voyant-tab ${this.tab === 'jobs' ? 'active' : ''}" role="tab" aria-selected=${this.tab === 'jobs'} @click=${() => this._switchTab('jobs')}>⚡ Jobs</button>
                    <button class="voyant-tab ${this.tab === 'results' ? 'active' : ''}" role="tab" aria-selected=${this.tab === 'results'} @click=${() => this._switchTab('results')}>📊 Results</button>
                </div>
            </div>

            <!-- Stats -->
            <div style="display:grid;grid-template-columns:repeat(5,1fr);gap:16px;padding:24px 32px">
                <voyant-metric-card label="Templates" value="${this.templates.length}" icon="📋" color="#FF4D00"></voyant-metric-card>
                <voyant-metric-card label="Categories" value="${this.categories.length}" icon="📂" color="#3B82F6"></voyant-metric-card>
                <voyant-metric-card label="Octopus Arms" value="9" icon="🐙" color="#8B5CF6"></voyant-metric-card>
                <voyant-metric-card label="MCP Tools" value="8" icon="🔧" color="#22C55E" trend="Agent-accessible" trendDirection="up"></voyant-metric-card>
                <voyant-metric-card label="Playwright" value="Live" icon="🎭" color="#06B6D4" trend="JS rendering" trendDirection="up"></voyant-metric-card>
            </div>

            ${this.loading ? html`<div style="text-align:center;padding:80px;color:var(--saas-text-muted)" role="status" aria-live="polite">Loading...</div>` : html`

            <!-- ═══════════ TEMPLATES ═══════════ -->
            ${this.tab === 'templates' ? this._renderTemplatesTab() : ''}

            <!-- ═══════════ BUILDER ═══════════ -->
            ${this.tab === 'builder' ? this._renderBuilderTab() : ''}

            <!-- ═══════════ JOBS ═══════════ -->
            ${this.tab === 'jobs' ? this._renderJobsTab() : ''}

            <!-- ═══════════ RESULTS ═══════════ -->
            ${this.tab === 'results' ? this._renderResultsTab() : ''}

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
                <p style="font-size:13px;color:var(--saas-text-secondary);margin-bottom:16px;line-height:1.5">${this.selectedTemplate.description || 'No description'}</p>

                <!-- Stats -->
                <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-bottom:16px">
                    <div style="padding:10px;border-radius:8px;background:var(--saas-bg-hover);text-align:center">
                        <div style="font-size:18px;font-weight:800">${this.selectedTemplate.use_count || 0}</div>
                        <div style="font-size:10px;color:var(--saas-text-muted)">Runs</div>
                    </div>
                    <div style="padding:10px;border-radius:8px;background:var(--saas-bg-hover);text-align:center">
                        <div style="font-size:18px;font-weight:800">${Math.round((this.selectedTemplate.success_rate || 0) * 100)}%</div>
                        <div style="font-size:10px;color:var(--saas-text-muted)">Success</div>
                    </div>
                    <div style="padding:10px;border-radius:8px;background:var(--saas-bg-hover);text-align:center">
                        <div style="font-size:18px;font-weight:800">${this.selectedTemplate.output_fields?.length || 0}</div>
                        <div style="font-size:10px;color:var(--saas-text-muted)">Fields</div>
                    </div>
                </div>

                <!-- Workflow preview -->
                ${this.selectedTemplate.workflow?.length ? html`
                <h4 style="font-size:11px;font-weight:700;color:var(--saas-text-muted);text-transform:uppercase;letter-spacing:0.05em;margin-bottom:8px">Workflow</h4>
                <div style="display:flex;gap:4px;flex-wrap:wrap;margin-bottom:16px">
                    ${this.selectedTemplate.workflow.map((step, i) => html`
                    <div style="display:flex;align-items:center;gap:4px">
                        ${i > 0 ? html`<span style="color:var(--saas-text-muted);font-size:10px">→</span>` : ''}
                        <span style="padding:3px 8px;border-radius:6px;font-size:10px;font-weight:600;background:var(--saas-bg-hover);color:var(--saas-text-primary)">${this._actionIcon(String(step.action || ''))} ${String(step.action || '')}</span>
                    </div>`)}
                </div>` : ''}

                <!-- Parameter inputs -->
                ${this.selectedTemplate.parameters?.length ? html`
                <h4 style="font-size:11px;font-weight:700;color:var(--saas-text-muted);text-transform:uppercase;letter-spacing:0.05em;margin-bottom:8px">Parameters</h4>
                <div style="display:flex;flex-direction:column;gap:10px;margin-bottom:16px">
                    ${this.selectedTemplate.parameters.map(p => html`
                    <div>
                        <label style="font-size:12px;font-weight:600;color:var(--saas-text-primary);display:block;margin-bottom:4px">
                            ${String(p.name || '')} ${p.required ? html`<span style="color:#EF4444">*</span>` : ''}
                            <span style="font-weight:400;color:var(--saas-text-muted);margin-left:4px">${String(p.type || 'string')}</span>
                        </label>
                        <input class="voyant-input" style="font-size:12px;font-family:JetBrains Mono,monospace"
                            placeholder=${String(p.description || p.name || 'Enter value...')}
                            .value=${this.paramValues[String(p.name || '')] || ''}
                            @input=${(e: Event) => { this.paramValues = { ...this.paramValues, [String(p.name)]: (e.target as HTMLInputElement).value }; }}>
                    </div>`)}
                </div>` : ''}

                <!-- Run button -->
                <button class="voyant-btn-primary voyant-btn" style="width:100%;justify-content:center;padding:12px;margin-bottom:12px;${this.running ? 'opacity:0.6;cursor:wait;' : ''}"
                    ?disabled=${this.running}
                    @click=${() => this._runTemplate()}>
                    ${this.running ? html`<span class="animate-spin" style="display:inline-block;margin-right:8px">⏳</span> Scraping...` : html`▶ Run Template`}
                </button>

                <!-- Error -->
                ${this.runError ? html`
                <div style="padding:10px 14px;border-radius:8px;background:rgba(239,68,68,0.08);border:1px solid rgba(239,68,68,0.2);font-size:12px;color:#EF4444;margin-bottom:12px">${this.runError}</div>
                ` : ''}

                <!-- Live Audit Trail -->
                ${this.running && this.auditFeed.length > 0 ? html`
                <h4 style="font-size:11px;font-weight:700;color:var(--saas-text-muted);text-transform:uppercase;letter-spacing:0.05em;margin-bottom:8px">Live Progress</h4>
                <div style="font-family:JetBrains Mono,monospace;font-size:11px;line-height:1.8;background:var(--saas-bg-hover);border-radius:8px;padding:12px;margin-bottom:12px;max-height:200px;overflow-y:auto">
                    ${this.auditFeed.map(line => html`<div>${line}</div>`)}
                </div>
                ` : ''}

                <!-- Results -->
                ${this.runResult && !this.running ? html`
                <div style="border-top:1px solid var(--saas-border);padding-top:16px">
                    <h4 style="font-size:11px;font-weight:700;color:var(--saas-text-muted);text-transform:uppercase;letter-spacing:0.05em;margin-bottom:8px">Results</h4>
                    <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:12px">
                        <div style="padding:8px 12px;border-radius:8px;background:var(--saas-bg-hover);font-size:12px">
                            <span style="color:var(--saas-text-muted)">Status:</span>
                            <span style="font-weight:700;color:${this._statusColor(String(this.runResult.status || ''))};margin-left:4px">${String(this.runResult.status || 'unknown')}</span>
                        </div>
                        <div style="padding:8px 12px;border-radius:8px;background:var(--saas-bg-hover);font-size:12px">
                            <span style="color:var(--saas-text-muted)">Pages:</span>
                            <span style="font-weight:700;margin-left:4px">${String(this.runResult.pages_fetched || 0)}</span>
                        </div>
                        <div style="padding:8px 12px;border-radius:8px;background:var(--saas-bg-hover);font-size:12px">
                            <span style="color:var(--saas-text-muted)">Size:</span>
                            <span style="font-weight:700;margin-left:4px">${this.runResult.bytes_processed ? `${(Number(this.runResult.bytes_processed) / 1024).toFixed(1)} KB` : '—'}</span>
                        </div>
                        <div style="padding:8px 12px;border-radius:8px;background:var(--saas-bg-hover);font-size:12px">
                            <span style="color:var(--saas-text-muted)">Job:</span>
                            <span style="font-weight:500;font-family:JetBrains Mono,monospace;font-size:11px;margin-left:4px">${this.jobId.slice(0, 8)}</span>
                        </div>
                    </div>

                    ${this.auditSteps.length > 0 ? html`
                    <h4 style="font-size:11px;font-weight:700;color:var(--saas-text-muted);text-transform:uppercase;letter-spacing:0.05em;margin-bottom:8px">Execution Steps</h4>
                    <div style="display:flex;flex-direction:column;gap:4px;margin-bottom:12px">
                        ${this.auditSteps.map(s => html`
                        <div style="display:flex;align-items:center;gap:8px;padding:6px 10px;border-radius:6px;font-size:11px;background:var(--saas-bg-hover)">
                            <span style="font-size:14px">${this._actionIcon(s.action)}</span>
                            <span style="font-weight:600;flex:1">${s.action}</span>
                            <span style="color:var(--saas-text-muted)">${s.duration_ms ? `${s.duration_ms.toFixed(0)}ms` : ''}</span>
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
                        }}>📊 View Full Results</button>
                </div>
                ` : ''}
            </div>
            ` : ''}
        </voyant-detail-panel>`;
    }
}
