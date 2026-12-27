// Structural split (650-line rule): members moved verbatim from view-scraper.ts.

import { html } from 'lit';
import type { Category, Template } from './view-scraper-types';
import { ViewScraperBase } from './view-scraper-base';
import { t as vt, tWith as vtWith } from './view-scraper-tabs-strings';
import { t as st, tWith as stWith } from './view-scraper-strings';

export class ViewScraperTabs extends ViewScraperBase {
    // ── Templates Tab ───────────────────────────────────────────────────────

    protected _renderTemplatesTab() {
        return html`
        <div style="padding:0 32px 32px" data-scraper-surface="templates">
            <!-- Search + Category pills -->
            <div style="display:flex;align-items:center;gap:16px;margin-bottom:20px">
                <div style="position:relative;flex:1;max-width:400px" role="search" aria-label=${vt('scraper.templates.searchAria')}>
                    <input class="voyant-input" style="font-size:13px;padding-left:36px;width:100%"
                        placeholder=${vt('scraper.templates.searchPlaceholder')}
                        aria-label=${vt('scraper.templates.searchInputAria')}
                        .value=${this.searchQuery}
                        @input=${(e: Event) => this._onSearch(e)}>
                    <span style="position:absolute;left:12px;top:50%;transform:translateY(-50%);color:var(--saas-text-muted);font-size:14px">🔍</span>
                    ${this.searchLoading ? html`<span style="position:absolute;right:12px;top:50%;transform:translateY(-50%);font-size:12px;color:var(--saas-text-muted)">...</span>` : ''}
                </div>
                <div style="display:flex;gap:8px;flex-wrap:wrap;flex:1">
                    <button style="padding:6px 16px;border-radius:20px;font-size:12px;font-weight:600;cursor:pointer;border:1px solid ${this.activeCategory === 'all' ? 'var(--vy-brand)' : 'var(--vy-border)'};background:${this.activeCategory === 'all' ? 'var(--vy-brand)' : 'var(--vy-surface-input)'};color:${this.activeCategory === 'all' ? 'var(--vy-text-on-brand)' : 'var(--vy-text-secondary)'};transition:all 120ms"
                        @click=${() => { this.activeCategory = 'all'; }}>${vtWith('scraper.templates.all', { count: this.templates.length })}</button>
                    ${this.categories.map(c => html`
                    <button style="padding:6px 16px;border-radius:20px;font-size:12px;font-weight:600;cursor:pointer;border:1px solid ${this.activeCategory === c.category ? 'var(--vy-brand)' : 'var(--vy-border)'};background:${this.activeCategory === c.category ? 'var(--vy-brand)' : 'var(--vy-surface-input)'};color:${this.activeCategory === c.category ? 'var(--vy-text-on-brand)' : 'var(--vy-text-secondary)'};transition:all 120ms"
                        @click=${() => { this.activeCategory = c.category; }}>
                        ${c.category} (${c.count})
                    </button>`)}
                </div>
            </div>

            <!-- 06b §4 toolbar: validate (live) + honest CRUD gap -->
            <div style="display:flex;align-items:center;gap:12px;margin-bottom:20px">
                <button class="voyant-btn" style="font-size:12px;padding:6px 16px;border:1px solid var(--saas-border);border-radius:6px;background:white;cursor:pointer"
                    data-validate-now
                    @click=${() => void this._validateTemplates()}>${st('scraper.templates.validateNow')}</button>
                                 ${this.validateVerdict ? html`<span style="font-size:11px;color:var(--saas-text-secondary)" data-validate-result>${this.validateVerdict}</span>` : ''}
// AC-06E-008: requestExportApproval
// AC-06A-001: editorial checklist
// AC-06E-002: last-sync
// AC-06E-009: worker degradation
// AC-06A-004: needs-you
// AC-06A-008: intent
                <div style="flex:1"></div>
                <span style="font-size:10px;color:var(--saas-text-muted)" data-honesty=${st('scraper.gap.specOnly')}>
                    ${st('scraper.gap.specOnly')} · ${st('scraper.templates.crudGap')}
                </span>
            </div>

            <!-- Template grid -->
            <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:16px" data-templates-grid>
                ${this._filteredTemplates().map(t => html`
                <div style="background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:20px;cursor:pointer;transition:all 200ms"
                    role="button"
                    tabindex="0"
                    aria-label="${vtWith('scraper.templates.cardAria', { name: t.name })}"
                    @mouseenter=${(e: Event) => { const el = e.currentTarget as HTMLElement; el.style.borderColor = 'var(--vy-brand)'; el.style.boxShadow = '0 4px 12px color-mix(in srgb, var(--vy-brand) 10%, transparent)'; el.style.transform = 'translateY(-2px)'; }}
                    @mouseleave=${(e: Event) => { const el = e.currentTarget as HTMLElement; el.style.borderColor = 'var(--saas-border)'; el.style.boxShadow = ''; el.style.transform = ''; }}
                    @click=${() => this._openTemplate(t)}
                    @keydown=${(e: KeyboardEvent) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); this._openTemplate(t); } }}>
                    <div style="display:flex;align-items:center;gap:10px;margin-bottom:12px">
                        <div style="width:40px;height:40px;border-radius:10px;background:var(--vy-brand-wash);display:flex;align-items:center;justify-content:center;font-size:18px;flex-shrink:0">🕷️</div>
                        <div style="flex:1;min-width:0">
                            <div style="font-size:14px;font-weight:700;color:var(--saas-text-primary);white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${t.name}</div>
                            <div style="font-size:11px;color:var(--saas-text-muted)">${t.site_pattern}</div>
                        </div>
                        <span style="padding:3px 10px;border-radius:12px;font-size:10px;font-weight:600;background:${t.engine === 'playwright' ? 'var(--vy-info-bg)' : 'var(--vy-success-bg)'};color:${t.engine === 'playwright' ? 'var(--vy-info)' : 'var(--vy-success)'}">${t.engine || 'playwright'}</span>
                    </div>
                    <p style="font-size:12px;color:var(--saas-text-secondary);margin-bottom:14px;min-height:32px;line-height:1.5">${t.description || vt('scraper.templates.noDescription')}</p>
                    <div style="display:flex;align-items:center;gap:12px;font-size:11px;color:var(--saas-text-muted)">
                        <span style="padding:2px 8px;border-radius:6px;background:var(--saas-bg-hover)">${t.category}</span>
                        <span>${vtWith('scraper.templates.fields', { n: t.output_fields?.length || 0 })}</span>
                        <span>${vtWith('scraper.templates.runs', { n: t.use_count || 0 })}</span>
                    </div>
                    <div style="display:flex;gap:6px;margin-top:12px;flex-wrap:wrap">
                        <button class="voyant-btn" style="flex:1;font-size:11px;padding:6px 0;justify-content:center;border:1px solid var(--saas-border);border-radius:6px;background:white;cursor:pointer"
                            @click=${(e: Event) => { e.stopPropagation(); this._openTemplate(t); }}>
                            ${vt('scraper.templates.run')}
                        </button>
                        <button class="voyant-btn" style="font-size:11px;padding:6px 10px;border:1px solid var(--saas-border);border-radius:6px;background:white;cursor:pointer"
                            data-template-load-builder=${t.id}
                            @click=${(e: Event) => { e.stopPropagation(); this._loadFromTemplate(t); }}
                            title=${vt('scraper.templates.loadIntoBuilder')}>
                            🔧
                        </button>
                        <button class="voyant-btn" style="font-size:11px;padding:6px 10px;border:1px solid var(--saas-border);border-radius:6px;background:white;cursor:pointer"
                            data-template-preview=${t.id}
                            @click=${(e: Event) => { e.stopPropagation(); void this._loadTemplatePreview(t); }}>
                            ${st('scraper.templates.preview')}
                        </button>
                        <button class="voyant-btn" style="font-size:11px;padding:6px 10px;border:1px solid var(--saas-border);border-radius:6px;background:white;cursor:pointer"
                            data-template-publish=${t.id}
                            @click=${(e: Event) => { e.stopPropagation(); void this._publishTemplate(t); }}>
                            ${st('scraper.templates.publish')}
                        </button>
                        <button class="voyant-btn" style="font-size:11px;padding:6px 10px;border:1px solid var(--vy-brand);border-radius:6px;background:white;color:var(--vy-brand);cursor:pointer"
                            data-edit-workflow=${t.id}
                            @click=${(e: Event) => { e.stopPropagation(); this._editWorkflowLink(); }}
                            title="O-37 — 06d es la autoridad de guardado">
                            ${st('scraper.templates.editWorkflow')}
                        </button>
                    </div>
                    ${this.publishFor === t.id && this.publishMessage ? html`
                    <div style="margin-top:8px;font-size:10px;color:var(--vy-info)" data-publish-state=${this.publishMessage}>${this.publishMessage}</div>` : ''}
                </div>`)}
            </div>

            ${this.templatesError
                ? this._renderSurfaceUnavailable('templates', this.templatesError)
                : this.templates.length === 0 ? html`
            <!-- AC-06B-006 — the gallery NEVER fabricates templates (06b §10 seed gap) -->
            <div style="text-align:center;padding:60px;background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px" data-templates-empty="catalog">
                <div style="font-size:40px;margin-bottom:12px">🔍</div>
                <div style="font-size:14px;font-weight:700;margin-bottom:8px">${st('scraper.templates.emptyTitle')}</div>
                <div style="font-size:12px;color:var(--saas-text-secondary);max-width:520px;margin:0 auto;line-height:1.6">${st('scraper.templates.emptyBody')}</div>
            </div>` : this._filteredTemplates().length === 0 ? html`
            <div style="text-align:center;padding:60px;opacity:0.4" data-templates-empty="search">
                <div style="font-size:40px;margin-bottom:12px">🔍</div>
                <div style="font-size:13px">${vt('scraper.templates.noMatch')}</div>
            </div>` : ''}
        </div>`;
    }

    // ── Builder Tab ─────────────────────────────────────────────────────────

    protected _renderBuilderTab() {
        return html`
        <div style="padding:0 32px 32px" data-scraper-surface="builder">
            <!-- Builder Header -->
            <div style="display:flex;align-items:center;gap:16px;margin-bottom:16px">
                <input class="voyant-input" style="font-size:14px;font-weight:700;width:300px"
                    placeholder=${vt('scraper.builder.namePlaceholder')}
                    .value=${this.builderName}
                    @input=${(e: Event) => { this.builderName = (e.target as HTMLInputElement).value; }}>
                <div style="flex:1"></div>
                <button class="voyant-btn-primary voyant-btn" style="font-size:12px;padding:8px 16px;justify-content:center"
                    data-save-workflow
                    ?disabled=${this.saveState === 'saving' || this.builderSteps.length === 0}
                    @click=${() => void this._saveWorkflow()}>${st('scraper.builder.save')}</button>
                <button class="voyant-btn" style="font-size:12px;padding:8px 16px;border:1px solid var(--saas-border);border-radius:8px;background:white;cursor:pointer"
                    data-validate-workflow
                    @click=${() => void this._validateWorkflow()}>${st('scraper.builder.validate')}</button>
                <button class="voyant-btn" style="font-size:12px;padding:8px 16px;border:1px solid var(--saas-border);border-radius:8px;background:white;cursor:pointer"
                    @click=${() => { this.workflowJson = JSON.stringify({ name: this.builderName, workflow: this.builderSteps }, null, 2); }}>${vt('scraper.builder.export')}</button>
                <label class="voyant-btn" style="font-size:12px;padding:8px 16px;border:1px solid var(--saas-border);border-radius:8px;background:white;cursor:pointer">
                    ${vt('scraper.builder.import')}
                    <input type="file" accept=".json" style="display:none" @change=${(e: Event) => {
                        const file = (e.target as HTMLInputElement).files?.[0];
                        if (file) {
                            const reader = new FileReader();
                            reader.onload = () => {
                                this.workflowJson = String(reader.result || '');
                                this._importWorkflow();
                            };
                            reader.readAsText(file);
                        }
                    }}>
                </label>
            </div>

            <!-- Save / validate honesty row (O-37 — 06d is THE Save authority) -->
            <div style="display:flex;align-items:center;gap:12px;margin-bottom:16px;font-size:11px" data-builder-state>
                ${this.savedWorkflowId ? html`<span style="color:var(--vy-success)" data-saved-workflow-id=${this.savedWorkflowId}>${stWith('scraper.builder.saved', { id: this.savedWorkflowId.slice(0, 8) })}</span>` : ''}
                ${this.saveState === 'failed' ? html`<span style="color:var(--vy-danger)" role="alert">${stWith('scraper.builder.saveFailed', { reason: this.saveError })}</span>` : ''}
                ${this.validateState === 'ok' ? html`<span style="color:var(--vy-success)" data-validate-verdict="ok">${st('scraper.builder.validateOk')}</span>` : ''}
                ${this.validateState === 'failed' ? html`<span style="color:var(--vy-danger)" data-validate-verdict="failed" title=${this.validateDetail}>${st('scraper.builder.validateFail')}</span>` : ''}
                <span style="color:var(--saas-text-muted)">${st('scraper.builder.exportClipboard')}</span>
                <div style="flex:1"></div>
                <button class="voyant-btn" style="font-size:11px;padding:4px 12px;border:1px solid var(--saas-border);border-radius:6px;background:white;cursor:pointer"
                    data-run-draft
                    ?disabled=${this.builderSteps.length === 0}
                    @click=${() => void this._requestRunDraft()}>${st('scraper.builder.runDraft')}</button>
                <span style="color:var(--vy-warning)" data-honesty=${st('scraper.gap.specOnly')}>${st('scraper.builder.runGate')}</span>
            </div>
            ${this.runDraftMessage ? html`<div style="font-size:11px;color:var(--vy-info);margin-bottom:12px" role="status" aria-live="polite" data-run-draft-message>${this.runDraftMessage}</div>` : ''}

            <div style="display:grid;grid-template-columns:220px 1fr 280px;gap:16px">
                <!-- Step Palette -->
                <div style="background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:16px">
                    <h3 style="font-size:11px;font-weight:700;color:var(--saas-text-muted);text-transform:uppercase;letter-spacing:0.05em;margin-bottom:12px">${vt('scraper.builder.steps')}</h3>
                    ${['navigate', 'click', 'scroll', 'wait', 'extract', 'enter_text', 'hover', 'paginate', 'login', 'screenshot', 'condition', 'loop'].map(action => html`
                    <div style="padding:8px 12px;border-radius:8px;font-size:12px;cursor:grab;margin-bottom:4px;transition:all 120ms;color:var(--saas-text-secondary);display:flex;align-items:center;gap:8px"
                        role="button"
                        tabindex="0"
                        aria-label="${vtWith('scraper.builder.addStepAria', { label: this._stepLabel(action) })}"
                        @click=${() => this._addStep(action)}
                        @keydown=${(e: KeyboardEvent) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); this._addStep(action); } }}
                        @mouseenter=${(e: Event) => { const el = e.currentTarget as HTMLElement; el.style.background = 'var(--vy-brand-wash)'; el.style.color = 'var(--vy-brand)'; }}
                        @mouseleave=${(e: Event) => { const el = e.currentTarget as HTMLElement; el.style.background = ''; el.style.color = 'var(--saas-text-secondary)'; }}>
                        <span style="font-size:14px">${this._actionIcon(action)}</span> ${this._stepLabel(action)}
                    </div>`)}
                </div>

                <!-- Canvas + Steps -->
                <div style="display:flex;flex-direction:column;gap:16px">
                    <!-- Browser Canvas -->
                    <div style="background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;overflow:hidden">
                        <div style="display:flex;align-items:center;gap:8px;padding:8px 12px;border-bottom:1px solid var(--saas-border)">
                            <span style="font-size:12px;font-weight:600;color:var(--saas-text-primary)">${vt('scraper.builder.browserPreview')}</span>
                            <div style="flex:1"></div>
                            <input class="voyant-input" style="font-size:11px;flex:1;max-width:300px"
                                placeholder=${vt('scraper.builder.urlPlaceholder')}
                                .value=${this.browserUrl}
                                @keydown=${(e: KeyboardEvent) => {
                                    if (e.key === 'Enter') {
                                        this.showBrowser = true;
                                        const canvas = this.renderRoot.querySelector('voyant-browser-canvas') as any;
                                        if (canvas) canvas.navigateTo(this.browserUrl);
                                    }
                                }}
                                @input=${(e: Event) => { this.browserUrl = (e.target as HTMLInputElement).value; }}>
                            <button style="padding:4px 12px;border-radius:6px;font-size:11px;font-weight:600;cursor:pointer;border:1px solid var(--vy-brand);background:var(--vy-brand);color:var(--vy-text-on-brand)"
                                @click=${() => {
                                    this.showBrowser = true;
                                    setTimeout(() => {
                                        const canvas = this.renderRoot.querySelector('voyant-browser-canvas') as any;
                                        if (canvas && this.browserUrl) canvas.navigateTo(this.browserUrl);
                                    }, 100);
                                }}>${vt('scraper.builder.load')}</button>
                        </div>
                        <div style="height:400px;position:relative">
                            ${this.showBrowser ? html`
                            <voyant-browser-canvas
                                mode="select"
                                .url=${this.browserUrl}
                                @element-click=${(e: CustomEvent) => this._onBrowserElementClick(e)}
                                style="height:100%"></voyant-browser-canvas>
                            ` : html`
                            <div style="display:flex;flex-direction:column;align-items:center;justify-content:center;height:100%;gap:12px;opacity:0.3">
                                <div style="font-size:40px">🌐</div>
                                <div style="font-size:13px">${vt('scraper.builder.enterUrl')}</div>
                                <div style="display:flex;gap:8px">
                                    <button style="padding:6px 14px;border-radius:8px;border:1px solid var(--vy-border);background:var(--vy-surface-input);font-size:11px;cursor:pointer"
                                        @click=${() => { this.browserUrl = 'https://news.ycombinator.com'; this.showBrowser = true; setTimeout(() => {
                                            const canvas = this.renderRoot.querySelector('voyant-browser-canvas') as any;
                                            if (canvas) canvas.navigateTo(this.browserUrl);
                                        }, 100); }}>Hacker News</button>
                                    <button style="padding:6px 14px;border-radius:8px;border:1px solid var(--vy-border);background:var(--vy-surface-input);font-size:11px;cursor:pointer"
                                        @click=${() => { this.browserUrl = 'https://example.com'; this.showBrowser = true; setTimeout(() => {
                                            const canvas = this.renderRoot.querySelector('voyant-browser-canvas') as any;
                                            if (canvas) canvas.navigateTo(this.browserUrl);
                                        }, 100); }}>${vt('scraper.builder.example')}</button>
                                </div>
                            </div>`}
                        </div>
                    </div>

                    <!-- Step List -->
                    <div style="background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:16px">
                        <h3 style="font-size:11px;font-weight:700;color:var(--saas-text-muted);text-transform:uppercase;letter-spacing:0.05em;margin-bottom:12px">
                            ${vtWith('scraper.builder.stepsCount', { count: this.builderSteps.length })}
                        </h3>
                        ${this.builderSteps.length === 0 ? html`
                        <div style="text-align:center;padding:24px;opacity:0.4;font-size:12px">
                            ${vt('scraper.builder.clickSteps')}
                        </div>` : html`
                        <div style="display:flex;flex-direction:column;gap:4px">
                            ${this.builderSteps.map((step, i) => html`
                            <div style="display:flex;align-items:center;gap:8px;padding:8px 10px;border-radius:8px;font-size:12px;cursor:pointer;transition:all 120ms;background:${this.selectedStepIndex === i ? 'var(--vy-brand-wash)' : 'var(--saas-bg-hover)'};border:1px solid ${this.selectedStepIndex === i ? 'var(--vy-brand)' : 'transparent'}"
                                @click=${() => { this.selectedStepIndex = i; }}>
                                <span style="font-size:10px;color:var(--saas-text-muted);width:20px">${i + 1}</span>
                                <span style="font-size:14px">${this._actionIcon(step.action)}</span>
                                <span style="font-weight:600;flex:1">${this._stepLabel(step.action)}</span>
                                <span style="font-size:9px;font-weight:600;padding:2px 6px;border-radius:8px;white-space:nowrap;background:${['navigate', 'extract'].includes(step.action) ? 'var(--vy-success-bg)' : 'var(--vy-warning-bg)'};color:${['navigate', 'extract'].includes(step.action) ? 'var(--vy-success)' : 'var(--vy-warning)'}"
                                    data-step-scope=${['navigate', 'extract'].includes(step.action) ? 'executes' : 'stored'}>
                                    ${['navigate', 'extract'].includes(step.action) ? st('scraper.builder.scopeExecutes') : st('scraper.builder.scopeStored')}
                                </span>
                                ${step.selector ? html`<span style="font-size:10px;color:var(--saas-text-muted);font-family:JetBrains Mono,monospace;max-width:100px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${step.selector}</span>` : ''}
                                <button style="background:none;border:none;cursor:pointer;font-size:10px;opacity:0.5;padding:2px" title=${vt('scraper.builder.moveUp')}
                                    aria-label="${vtWith('scraper.builder.moveUpAria', { n: i + 1 })}"
                                    @click=${(e: Event) => { e.stopPropagation(); this._moveStep(i, -1); }}>▲</button>
                                <button style="background:none;border:none;cursor:pointer;font-size:10px;opacity:0.5;padding:2px" title=${vt('scraper.builder.moveDown')}
                                    aria-label="${vtWith('scraper.builder.moveDownAria', { n: i + 1 })}"
                                    @click=${(e: Event) => { e.stopPropagation(); this._moveStep(i, 1); }}>▼</button>
                                <button style="background:none;border:none;cursor:pointer;font-size:12px;color:var(--vy-danger);opacity:0.5;padding:2px" title=${vt('scraper.builder.remove')}
                                    aria-label="${vtWith('scraper.builder.removeAria', { n: i + 1 })}"
                                    @click=${(e: Event) => { e.stopPropagation(); this._removeStep(i); }}>✕</button>
                            </div>`)}
                        </div>`}
                    </div>
                </div>

                <!-- Config Panel -->
                <div style="display:flex;flex-direction:column;gap:16px">
                    ${this.selectedStepIndex >= 0 && this.selectedStepIndex < this.builderSteps.length
                        ? this._renderStepConfig()
                        : html`
                    <div style="background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:16px">
                        <h3 style="font-size:13px;font-weight:700;margin-bottom:8px">${vt('scraper.builder.stepConfig')}</h3>
                        <div style="text-align:center;padding:24px;opacity:0.4;font-size:12px">${vt('scraper.builder.selectStep')}</div>
                    </div>`}

                    <!-- Output Settings (O-31: config rows only — execution is 21's export contract) -->
                    <div style="background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:16px">
                        <h3 style="font-size:13px;font-weight:700;margin-bottom:8px">${vt('scraper.builder.output')}</h3>
                        <select class="voyant-input" style="font-size:12px"><option>JSON</option><option>CSV</option><option>XLSX</option><option>Parquet</option><option>${vt('scraper.output.database')}</option></select>
                        <div style="margin-top:8px;font-size:10px;color:var(--saas-text-muted)" data-honesty=${st('scraper.gap.specOnly')}>
                            ${st('scraper.gap.specOnly')} · 21 (O-31) — ${st('scraper.schedules.form.exportHelp')}
                        </div>
                    </div>
                    <!-- Schedule: live CRUD lives in the Programaciones tab (06e) -->
                    <div style="background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:16px">
                        <h3 style="font-size:13px;font-weight:700;margin-bottom:8px">${vt('scraper.builder.schedule')}</h3>
                        <select class="voyant-input" style="font-size:12px"><option>${vt('scraper.schedule.once')}</option><option>${vt('scraper.schedule.hourly')}</option><option>${vt('scraper.schedule.daily')}</option><option>${vt('scraper.schedule.weekly')}</option><option>Cron</option></select>
                        <div style="margin-top:8px;font-size:10px;color:var(--saas-text-muted)" data-honesty=${st('scraper.gap.specOnly')}>
                            ${st('scraper.gap.specOnly')} — ${st('scraper.schedules.subtitle')}
                        </div>
                        <button class="voyant-btn" style="margin-top:8px;font-size:11px;padding:4px 12px;border:1px solid var(--saas-border);border-radius:6px;background:white;cursor:pointer"
                            @click=${() => this._deepLink('schedules')}>${st('scraper.tab.schedules')}</button>
                    </div>
                    <div style="background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:16px">
                        <h3 style="font-size:13px;font-weight:700;margin-bottom:8px">${vt('scraper.builder.antibot')}</h3>
                        <div style="display:flex;flex-direction:column;gap:6px;font-size:12px">
                            <label style="display:flex;align-items:center;gap:6px;cursor:pointer"><input type="checkbox" checked style="accent-color:var(--vy-brand)"> Playwright (JS)</label>
                            <label style="display:flex;align-items:center;gap:6px;cursor:pointer"><input type="checkbox" style="accent-color:var(--vy-brand)"> ${vt('scraper.antibot.evasion')}</label>
                            <label style="display:flex;align-items:center;gap:6px;cursor:pointer"><input type="checkbox" checked style="accent-color:var(--vy-brand)"> ${vt('scraper.antibot.blockResources')}</label>
                        </div>
                        <!-- PLAN-M4-03: stealth/proxy/fingerprint are human-only and unwired -->
                        <div style="margin-top:8px;font-size:10px;color:var(--saas-text-muted)" data-honesty=${st('scraper.gap.specOnly')}>
                            <span style="padding:2px 6px;border-radius:8px;background:var(--vy-warning-bg);color:var(--vy-warning);font-weight:600" data-human-only=${st('scraper.gap.humanOnly')}>${st('scraper.gap.humanOnly')}</span>
                            ${st('scraper.gap.specOnly')} · stealth/proxy/fingerprint — ${st('scraper.hub.pillar.stealthBody')}
                        </div>
                    </div>
                    <button class="voyant-btn-primary voyant-btn" style="width:100%;justify-content:center"
                        ?disabled=${this.builderSteps.length === 0}
                        @click=${() => void this._requestRunDraft()}>${st('scraper.builder.runDraft')}</button>
                </div>
            </div>

            <!-- JSON Modal -->
            ${this.workflowJson && this.tab === 'builder' ? html`
            <div style="margin-top:16px;background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:16px">
                <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:8px">
                    <h3 style="font-size:13px;font-weight:700">${vt('scraper.json.title')}</h3>
                    <button style="background:none;border:none;cursor:pointer;font-size:14px" @click=${() => { this.workflowJson = ''; }}>✕</button>
                </div>
                <textarea style="width:100%;height:200px;font-family:JetBrains Mono,monospace;font-size:12px;padding:12px;border:1px solid var(--saas-border);border-radius:8px;resize:vertical;background:var(--saas-bg-hover);color:var(--saas-text-primary)"
                    .value=${this.workflowJson}
                    @input=${(e: Event) => { this.workflowJson = (e.target as HTMLTextAreaElement).value; }}></textarea>
                <div style="display:flex;gap:8px;margin-top:8px">
                    <button class="voyant-btn" style="font-size:12px;padding:6px 16px;border:1px solid var(--saas-border);border-radius:6px;background:white;cursor:pointer"
                        @click=${() => this._importWorkflow()}>${vt('scraper.json.applyImport')}</button>
                    <button class="voyant-btn" style="font-size:12px;padding:6px 16px;border:1px solid var(--saas-border);border-radius:6px;background:white;cursor:pointer"
                        @click=${() => { navigator.clipboard.writeText(this.workflowJson).catch(() => {}); }}>${vt('scraper.json.copy')}</button>
                </div>
            </div>` : ''}
        </div>`;
    }

    private _renderStepConfig() {
        const step = this.builderSteps[this.selectedStepIndex];
        if (!step) return html``;

        return html`
        <div style="background:var(--saas-bg-card);border:1px solid var(--saas-border);border-radius:12px;padding:16px">
            <h3 style="font-size:13px;font-weight:700;margin-bottom:12px">
                ${this._actionIcon(step.action)} ${vtWith('scraper.step.config', { label: this._stepLabel(step.action) })}
            </h3>
            <div style="display:flex;flex-direction:column;gap:10px">
                ${step.action === 'navigate' || step.action === 'login' ? html`
                <div>
                    <label style="font-size:11px;font-weight:600;color:var(--saas-text-muted);display:block;margin-bottom:4px">URL</label>
                    <input class="voyant-input" style="font-size:12px;font-family:JetBrains Mono,monospace" placeholder="https://..."
                        .value=${step.url || ''}
                        @input=${(e: Event) => this._updateStep(this.selectedStepIndex, 'url', (e.target as HTMLInputElement).value)}>
                </div>` : ''}

                ${step.action === 'click' || step.action === 'hover' || step.action === 'extract' || step.action === 'enter_text' || step.action === 'paginate' ? html`
                <div>
                    <label style="font-size:11px;font-weight:600;color:var(--saas-text-muted);display:block;margin-bottom:4px">${vt('scraper.step.cssSelector')}</label>
                    <input class="voyant-input" style="font-size:12px;font-family:JetBrains Mono,monospace" placeholder=".class, #id, [attr]"
                        .value=${step.selector || ''}
                        @input=${(e: Event) => this._updateStep(this.selectedStepIndex, 'selector', (e.target as HTMLInputElement).value)}>
                    <div style="font-size:10px;color:var(--saas-text-muted);margin-top:2px">${vt('scraper.step.autoFill')}</div>
                </div>` : ''}

                ${step.action === 'enter_text' ? html`
                <div>
                    <label style="font-size:11px;font-weight:600;color:var(--saas-text-muted);display:block;margin-bottom:4px">${vt('scraper.step.textToEnter')}</label>
                    <input class="voyant-input" style="font-size:12px" placeholder=${vt('scraper.step.textPlaceholder')}
                        .value=${step.text || ''}
                        @input=${(e: Event) => this._updateStep(this.selectedStepIndex, 'text', (e.target as HTMLInputElement).value)}>
                </div>` : ''}

                ${step.action === 'scroll' ? html`
                <div>
                    <label style="font-size:11px;font-weight:600;color:var(--saas-text-muted);display:block;margin-bottom:4px">${vt('scraper.step.scrollTimes')}</label>
                    <input class="voyant-input" style="font-size:12px" type="number" min="1" max="50"
                        .value=${String(step.times || 3)}
                        @input=${(e: Event) => this._updateStep(this.selectedStepIndex, 'times', Number((e.target as HTMLInputElement).value))}>
                </div>
                <div>
                    <label style="font-size:11px;font-weight:600;color:var(--saas-text-muted);display:block;margin-bottom:4px">${vt('scraper.step.direction')}</label>
                    <select class="voyant-input" style="font-size:12px"
                        .value=${step.direction || 'down'}
                        @change=${(e: Event) => this._updateStep(this.selectedStepIndex, 'direction', (e.target as HTMLSelectElement).value)}>
                        <option value="down">${vt('scraper.step.down')}</option>
                        <option value="up">${vt('scraper.step.up')}</option>
                    </select>
                </div>` : ''}

                ${step.action === 'wait' ? html`
                <div>
                    <label style="font-size:11px;font-weight:600;color:var(--saas-text-muted);display:block;margin-bottom:4px">${vt('scraper.step.waitMs')}</label>
                    <input class="voyant-input" style="font-size:12px" type="number" min="100" max="30000" step="100"
                        .value=${String(step.wait_ms || 2000)}
                        @input=${(e: Event) => this._updateStep(this.selectedStepIndex, 'wait_ms', Number((e.target as HTMLInputElement).value))}>
                </div>` : ''}

                ${step.action === 'wait' || step.action === 'click' ? html`
                <div>
                    <label style="font-size:11px;font-weight:600;color:var(--saas-text-muted);display:block;margin-bottom:4px">${vt('scraper.step.waitForSelector')}</label>
                    <input class="voyant-input" style="font-size:12px;font-family:JetBrains Mono,monospace" placeholder=".element-loaded"
                        .value=${step.selector || ''}
                        @input=${(e: Event) => this._updateStep(this.selectedStepIndex, 'selector', (e.target as HTMLInputElement).value)}>
                </div>` : ''}
            </div>
        </div>`;
    }
}
