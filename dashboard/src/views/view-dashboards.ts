import { LitElement, html, nothing, css, type PropertyValues } from 'lit';
import { customElement, state, property } from 'lit/decorators.js';
import { api } from '../lib/api';
import '../components/saas-sidebar';

import type { Widget } from './view-dashboards-types';
import { CELL_HEIGHT, GRID_COLUMNS, WIDGET_PALETTE } from './view-dashboards-types';
import { ViewDashboardsList } from './view-dashboards-list';
/* ──────────────────────────────────────────────────────────────────────
   View Component
   ────────────────────────────────────────────────────────────────────── */

@customElement('view-dashboards')
export class ViewDashboards extends ViewDashboardsList {
    /**
     * Per-surface error state for the widget config panel (VOY-ARCH-LAW-00):
     * a structured field edit whose Config JSON merge fails is SURFACED here
     * and rendered as an error banner — never swallowed by an empty catch.
     */
    @state() private configMergeError: string | null = null;

    /** A new widget/panel session starts honest (no stale error banner). */
    willUpdate(changed: PropertyValues) {
        if (changed.has('editingWidget')) this.configMergeError = null;
    }

    /**
     * Merge one structured field into the Config JSON — fail-closed and loud:
     * when the Config JSON is not valid JSON the edit is NOT applied and the
     * panel's error state names the failure and what to do next (error
     * grammar §5). On success the error state clears.
     */
    private mergeWidgetConfigField(key: string, value: string) {
        try {
            this.widgetFormConfig = JSON.stringify({ ...JSON.parse(this.widgetFormConfig), [key]: value });
            this.configMergeError = null;
        } catch {
            this.configMergeError =
                'Config JSON is invalid — this field change was not applied. Fix the Config JSON, then edit the field again.';
        }
    }

    // ── Render ───────────────────────────────────────────────────────────

    render() {
        return html`
        <saas-sidebar currentPath="/admin/dashboards"></saas-sidebar>
        <main class="ml-60 min-h-screen bg-surface p-8" role="main" aria-label="Dashboards management">
            ${this.selectedDashboard && this.editMode
                ? this.renderEditor()
                : this.renderList()}
        </main>`;
    }
    // ── Editor View (12-column grid + palette + config panel) ────────────

    private renderEditor() {
        const d = this.selectedDashboard!;
        return html`
            <!-- Editor Header -->
            <div class="flex items-center justify-between mb-4">
                <div class="flex items-center gap-3">
                    <button class="px-3 py-1.5 text-sm border border-line rounded-lg bg-card hover:bg-card-hover"
                        @click=${() => { this.editMode = false; }}>
                        &larr; Back
                    </button>
                    <h1 class="text-xl font-black font-display tracking-tight">${d.name}</h1>
                    ${this.wsConnected
                        ? html`<span class="inline-flex items-center gap-1 text-xs text-success bg-success-bg px-2 py-0.5 rounded-full">
                            <span class="w-1.5 h-1.5 rounded-full bg-success animate-pulse"></span>Live</span>`
                        : nothing}
                </div>
                <div class="flex gap-2">
                    <button class="px-3 py-1.5 text-sm border border-line rounded-lg bg-card hover:bg-card-hover flex items-center gap-1.5"
                        @click=${() => { this.showWidgetPalette = !this.showWidgetPalette; }}>
                        <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 5v14M5 12h14"/></svg>
                        Widget Palette
                    </button>
                    <button class="px-3 py-1.5 text-sm border border-line rounded-lg bg-card hover:bg-card-hover flex items-center gap-1.5 ${this.exporting ? 'opacity-50' : ''}"
                        ?disabled=${this.exporting}
                        @click=${() => this.exportDashboard('pdf')}>PDF</button>
                    <button class="px-3 py-1.5 text-sm border border-line rounded-lg bg-card hover:bg-card-hover flex items-center gap-1.5 ${this.exporting ? 'opacity-50' : ''}"
                        ?disabled=${this.exporting}
                        @click=${() => this.exportDashboard('png')}>PNG</button>
                </div>
            </div>

            <div class="flex gap-4">
                <!-- Widget Palette Sidebar -->
                ${this.showWidgetPalette ? html`
                <div class="w-56 flex-shrink-0">
                    <div class="bg-card rounded-xl border border-line p-4 sticky top-4">
                        <h3 class="text-xs font-semibold text-ink-2 uppercase tracking-wider mb-3">Widgets</h3>
                        <p class="text-xs text-ink-2 mb-3">Drag a widget onto the grid</p>
                        <div class="space-y-2">
                            ${WIDGET_PALETTE.map(item => html`
                            <div class="flex items-center gap-3 p-3 rounded-lg border border-line bg-surface cursor-grab hover:border-brand hover:bg-brand/5 transition-colors"
                                draggable="true"
                                @dragstart=${(e: DragEvent) => this.handlePaletteDragStart(e, item)}>
                                <div class="h-8 w-8 rounded bg-card border border-line flex items-center justify-center flex-shrink-0">
                                    <svg class="h-4 w-4 text-ink-2" viewBox="0 0 24 24" fill="none"
                                        stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                                        <path d="${item.icon}"/>
                                    </svg>
                                </div>
                                <div>
                                    <div class="text-sm font-semibold text-ink">${item.label}</div>
                                    <div class="text-xs text-ink-2">${item.defaultW}x${item.defaultH} default</div>
                                </div>
                            </div>`)}
                        </div>
                    </div>
                </div>` : nothing}

                <!-- 12-Column Grid -->
                <div class="flex-1 min-w-0">
                    <div class="bg-card rounded-xl border border-line p-4"
                        @dragover=${(e: DragEvent) => this.handleGridDragOver(e)}
                        @drop=${(e: DragEvent) => this.handleGridDrop(e)}>
                        <!-- Grid Header -->
                        <div class="flex items-center justify-between mb-3">
                            <div class="flex items-center gap-2">
                                <h3 class="text-xs font-semibold text-ink-2 uppercase tracking-wider">
                                    Grid Layout
                                </h3>
                                <span class="text-xs text-ink-2">${GRID_COLUMNS}-column</span>
                            </div>
                            <span class="text-xs text-ink-2">${(d.widgets || []).length} widgets</span>
                        </div>

                        <!-- Column Guide -->
                        <div class="grid gap-1 mb-4" style="grid-template-columns: repeat(${GRID_COLUMNS}, 1fr);">
                            ${Array.from({ length: GRID_COLUMNS }, (_, i) => html`
                            <div class="h-4 bg-surface rounded text-center text-[9px] text-ink-2 leading-4">${i + 1}</div>`)}
                        </div>

                        <!-- Widget Grid -->
                        ${(d.widgets || []).length === 0
                            ? html`
                            <div class="text-center py-16 border-2 border-dashed border-line rounded-lg">
                                <svg class="h-8 w-8 text-ink-2 mx-auto mb-2" viewBox="0 0 24 24" fill="none"
                                    stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                                    <path d="M12 5v14M5 12h14"/>
                                </svg>
                                <p class="text-sm text-ink-2">Drag widgets from the palette to build your dashboard</p>
                                <p class="text-xs text-ink-2 mt-1">Or click "Widget Palette" to get started</p>
                            </div>`
                            : html`
                            <div class="space-y-2">
                                ${(d.widgets || []).map((w, idx) => html`
                                <div class="relative group rounded-lg border border-line bg-surface overflow-hidden"
                                    style="min-height: ${w.position.h * CELL_HEIGHT}px;"
                                    draggable="true"
                                    @dragstart=${(e: DragEvent) => this.handleWidgetDragStart(e, w, idx)}
                                    @dragover=${(e: DragEvent) => this.handleWidgetDragOver(e)}
                                    @drop=${(e: DragEvent) => this.handleWidgetDrop(e, idx)}>
                                    <!-- Widget Header -->
                                    <div class="flex items-center justify-between px-4 py-2 bg-card border-b border-line">
                                        <div class="flex items-center gap-2">
                                            <svg class="h-4 w-4 text-ink-2 cursor-grab" viewBox="0 0 24 24" fill="none"
                                                stroke="currentColor" stroke-width="2">
                                                <circle cx="9" cy="6" r="1"/><circle cx="15" cy="6" r="1"/>
                                                <circle cx="9" cy="12" r="1"/><circle cx="15" cy="12" r="1"/>
                                                <circle cx="9" cy="18" r="1"/><circle cx="15" cy="18" r="1"/>
                                            </svg>
                                            <svg class="h-4 w-4 text-ink-2" viewBox="0 0 24 24" fill="none"
                                                stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                                                <path d="${this.widgetIcon(w.type)}"/>
                                            </svg>
                                            <span class="text-sm font-semibold text-ink">${w.title}</span>
                                            <span class="text-[10px] text-ink-2 px-1.5 py-0.5 bg-surface rounded">${w.type}</span>
                                            <span class="text-[10px] text-ink-2">${w.position.w}x${w.position.h}</span>
                                        </div>
                                        <div class="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                                            <button class="p-1 rounded hover:bg-card-hover text-ink-2 hover:text-ink-2"
                                                title="Shrink width" @click=${() => this.resizeWidget(w.id, -1, 0)}>
                                                <svg class="h-3.5 w-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M8 12h8"/></svg>
                                            </button>
                                            <button class="p-1 rounded hover:bg-card-hover text-ink-2 hover:text-ink-2"
                                                title="Grow width" @click=${() => this.resizeWidget(w.id, 1, 0)}>
                                                <svg class="h-3.5 w-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 5v14M5 12h14"/></svg>
                                            </button>
                                            <button class="p-1 rounded hover:bg-card-hover text-ink-2 hover:text-ink-2"
                                                title="Shrink height" @click=${() => this.resizeWidget(w.id, 0, -1)}>
                                                <svg class="h-3.5 w-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M5 8v8"/></svg>
                                            </button>
                                            <button class="p-1 rounded hover:bg-card-hover text-ink-2 hover:text-ink-2"
                                                title="Grow height" @click=${() => this.resizeWidget(w.id, 0, 1)}>
                                                <svg class="h-3.5 w-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 5v14"/></svg>
                                            </button>
                                            <button class="p-1 rounded hover:bg-info-bg text-ink-2 hover:text-info"
                                                title="Configure" @click=${() => this.openWidgetConfig(w)}>
                                                <svg class="h-3.5 w-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 00.33 1.82l.06.06a2 2 0 01-2.83 2.83l-.06-.06a1.65 1.65 0 00-1.82-.33 1.65 1.65 0 00-1 1.51V21a2 2 0 01-4 0v-.09A1.65 1.65 0 009 19.4a1.65 1.65 0 00-1.82.33l-.06.06a2 2 0 01-2.83-2.83l.06-.06A1.65 1.65 0 004.68 15a1.65 1.65 0 00-1.51-1H3a2 2 0 010-4h.09A1.65 1.65 0 004.6 9a1.65 1.65 0 00-.33-1.82l-.06-.06a2 2 0 012.83-2.83l.06.06A1.65 1.65 0 009 4.68a1.65 1.65 0 001-1.51V3a2 2 0 014 0v.09a1.65 1.65 0 001 1.51 1.65 1.65 0 001.82-.33l.06-.06a2 2 0 012.83 2.83l-.06.06A1.65 1.65 0 0019.4 9a1.65 1.65 0 001.51 1H21a2 2 0 010 4h-.09a1.65 1.65 0 00-1.51 1z"/></svg>
                                            </button>
                                            <button class="p-1 rounded hover:bg-danger-bg text-ink-2 hover:text-danger"
                                                title="Remove" @click=${() => this.removeWidget(w.id)}>
                                                <svg class="h-3.5 w-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 6L6 18M6 6l12 12"/></svg>
                                            </button>
                                        </div>
                                    </div>
                                    <!-- Widget Body -->
                                    <div class="p-4 flex items-center justify-center" style="min-height: ${(w.position.h - 1) * CELL_HEIGHT}px;">
                                        ${this.renderWidgetBody(w)}
                                    </div>
                                </div>`)}
                            </div>`}
                    </div>
                </div>
            </div>

            <!-- Widget Configuration Panel (slide-over) -->
            ${this.editingWidget ? this.renderWidgetConfigPanel() : nothing}
        `;
    }

    // ── Widget Bodies ─────────────────────────────────────────────────────

    /**
     * Render the widget body honestly: the backend exposes only widget CRUD
     * (no widget data endpoint), so there is never real data to show here.
     * Widgets with a configured source say so; everything else shows an
     * explicit empty state instead of fabricated placeholder content.
     */
    private renderWidgetBody(w: Widget) {
        const config = (w.config || {}) as Record<string, string>;
        const source = config.dataSource || config.endpoint || config.url || '';
        return html`
        <div class="text-center">
            <svg class="h-6 w-6 text-ink-2 mx-auto mb-1" viewBox="0 0 24 24" fill="none"
                stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18"/></svg>
            <div class="text-xs text-ink-2">No data yet</div>
            ${source ? html`<div class="text-[10px] text-ink-2 mt-1">Source: ${source}</div>` : nothing}
        </div>`;
    }

    // ── Widget Config Panel ──────────────────────────────────────────────

    private renderWidgetConfigPanel() {
        const w = this.editingWidget!;
        return html`
        <div class="fixed inset-0 flex justify-end" style="z-index:var(--vy-zindex-overlay)" role="dialog" aria-modal="true" aria-label="Configure widget">
            <div class="absolute inset-0 bg-ink-default/20" @click=${() => this.closeWidgetConfig()}></div>
            <div class="relative w-96 bg-card h-full overflow-y-auto shadow-2xl border-l border-line" tabindex="-1">
                <div class="sticky top-0 bg-card border-b border-line px-5 py-4 flex items-center justify-between" style="z-index:var(--vy-zindex-sticky)">
                    <h3 class="font-bold text-sm">Configure Widget</h3>
                    <button class="text-ink-2 hover:text-ink" @click=${() => this.closeWidgetConfig()}>&#10005;</button>
                </div>
                <div class="p-5 space-y-5">
                    <!-- Per-surface error state (VOY-ARCH-LAW-00): the merge
                         failure is rendered, never swallowed -->
                    ${this.configMergeError ? html`
                    <div class="rounded-lg border border-danger/30 bg-danger-bg px-3 py-2 text-xs text-danger" role="alert">
                        ${this.configMergeError}
                    </div>` : nothing}
                    <!-- Widget Type Badge -->
                    <div class="flex items-center gap-2">
                        <svg class="h-5 w-5 text-ink-2" viewBox="0 0 24 24" fill="none"
                            stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                            <path d="${this.widgetIcon(w.type)}"/>
                        </svg>
                        <span class="text-sm font-semibold text-ink">${w.type}</span>
                        <span class="text-xs text-ink-2">${w.position.w}x${w.position.h}</span>
                    </div>

                    <!-- Title -->
                    <div>
                        <label class="block text-xs font-medium text-ink-2 mb-1">Title</label>
                        <input type="text" class="w-full px-3 py-2 text-sm border border-line rounded-lg"
                            .value=${this.widgetFormTitle}
                            @input=${(e: Event) => { this.widgetFormTitle = (e.target as HTMLInputElement).value; }} />
                    </div>

                    <!-- Type-specific config fields -->
                    ${w.type === 'chart' ? html`
                    <div>
                        <label class="block text-xs font-medium text-ink-2 mb-1">Data Source</label>
                        <input type="text" class="w-full px-3 py-2 text-sm border border-line rounded-lg"
                            placeholder="SQL query or endpoint URL"
                            .value=${(w.config as Record<string, string>)?.dataSource || ''}
                            @input=${(e: Event) => {
                                this.mergeWidgetConfigField('dataSource', (e.target as HTMLInputElement).value);
                            }} />
                    </div>
                    <div>
                        <label class="block text-xs font-medium text-ink-2 mb-1">Chart Type</label>
                        <select class="w-full px-3 py-2 text-sm border border-line rounded-lg"
                            @change=${(e: Event) => {
                                this.mergeWidgetConfigField('chartType', (e.target as HTMLSelectElement).value);
                            }}>
                            <option value="bar">Bar</option>
                            <option value="line">Line</option>
                            <option value="area">Area</option>
                            <option value="pie">Pie</option>
                            <option value="scatter">Scatter</option>
                        </select>
                    </div>` : nothing}

                    ${w.type === 'iframe' ? html`
                    <div>
                        <label class="block text-xs font-medium text-ink-2 mb-1">Embed URL</label>
                        <input type="url" class="w-full px-3 py-2 text-sm border border-line rounded-lg"
                            placeholder="https://example.com/embed"
                            .value=${(w.config as Record<string, string>)?.url || ''}
                            @input=${(e: Event) => {
                                this.mergeWidgetConfigField('url', (e.target as HTMLInputElement).value);
                            }} />
                    </div>` : nothing}

                    ${w.type === 'kpi' ? html`
                    <div>
                        <label class="block text-xs font-medium text-ink-2 mb-1">Metric Endpoint</label>
                        <input type="text" class="w-full px-3 py-2 text-sm border border-line rounded-lg"
                            placeholder="/metrics/my-kpi"
                            .value=${(w.config as Record<string, string>)?.endpoint || ''}
                            @input=${(e: Event) => {
                                this.mergeWidgetConfigField('endpoint', (e.target as HTMLInputElement).value);
                            }} />
                    </div>
                    <div>
                        <label class="block text-xs font-medium text-ink-2 mb-1">Format</label>
                        <select class="w-full px-3 py-2 text-sm border border-line rounded-lg"
                            @change=${(e: Event) => {
                                this.mergeWidgetConfigField('format', (e.target as HTMLSelectElement).value);
                            }}>
                            <option value="number">Number</option>
                            <option value="currency">Currency</option>
                            <option value="percent">Percentage</option>
                        </select>
                    </div>` : nothing}

                    <!-- Raw JSON config (advanced) -->
                    <div>
                        <label class="block text-xs font-medium text-ink-2 mb-1">
                            Config JSON
                            <span class="text-ink-2 font-normal">(advanced)</span>
                        </label>
                        <textarea class="w-full px-3 py-2 text-xs font-mono border border-line rounded-lg h-32 resize-y"
                            .value=${this.widgetFormConfig}
                            @input=${(e: Event) => { this.widgetFormConfig = (e.target as HTMLTextAreaElement).value; }}></textarea>
                    </div>

                    <div class="flex justify-end gap-2 pt-2">
                        <button class="px-4 py-2 text-sm border border-line rounded-lg bg-card hover:bg-card-hover"
                            @click=${() => this.closeWidgetConfig()}>Cancel</button>
                        <button class="px-4 py-2 text-sm font-bold bg-brand text-on-brand rounded-lg hover:bg-brand-hover transition-colors"
                            @click=${() => this.saveWidgetConfig()}>Save</button>
                    </div>
                </div>
            </div>
        </div>`;
    }
}
