// Structural split (650-line rule): members moved verbatim from view-dashboards.ts.

import { LitElement } from 'lit';
import { state } from 'lit/decorators.js';
import { api, ApiError, reportUnavailable } from '../lib/api';
import type { Dashboard, Widget, WidgetPaletteItem, WidgetType } from './view-dashboards-types';
import { GRID_COLUMNS, WIDGET_PALETTE } from './view-dashboards-types';

export class ViewDashboardsBase extends LitElement {
    @state() dashboards: Dashboard[] = [];
    @state() loading = true;

    // Create modal
    @state() showCreate = false;
    @state() createName = '';
    @state() createDescription = '';
    @state() creating = false;

    // Detail / Editor view
    @state() selectedDashboard: Dashboard | null = null;
    @state() detailLoading = false;
    @state() editMode = false;

    // Widget editor state
    @state() showWidgetPalette = false;
    @state() editingWidget: Widget | null = null;
    @state() widgetFormTitle = '';
    @state() widgetFormConfig = '{}';
    @state() dragSource: { type: WidgetType; w: number; h: number } | null = null;

    // WebSocket auto-refresh
    @state() wsConnected = false;
    @state() lastRefresh = '';
    private ws: WebSocket | null = null;
    private wsRetryTimer: ReturnType<typeof setTimeout> | null = null;

    // Export state
    @state() exporting = false;

    createRenderRoot() { return this; }

    // ── Lifecycle ────────────────────────────────────────────────────────

    async connectedCallback() {
        super.connectedCallback();
        await this.load();
        this.connectWebSocket();
    }

    disconnectedCallback() {
        super.disconnectedCallback();
        this.disconnectWebSocket();
    }

    // ── Data Loading ─────────────────────────────────────────────────────

    async load() {
        this.loading = true;
        try {
            this.dashboards = await api.get<Dashboard[]>('/dashboards');
        } catch (err) {
            this.dashboards = [];
            if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /dashboards', err);
        } finally {
            this.loading = false;
        }
    }

    async createDashboard() {
        if (!this.createName.trim()) return;
        this.creating = true;
        try {
            await api.post('/dashboards', {
                name: this.createName,
                description: this.createDescription,
            });
            this.showCreate = false;
            this.createName = '';
            this.createDescription = '';
            await this.load();
        } catch (e: unknown) {
            console.error('Failed to create dashboard:', e);
        } finally {
            this.creating = false;
        }
    }

    async viewDetail(dashboard: Dashboard) {
        this.detailLoading = true;
        this.editMode = false;
        this.selectedDashboard = dashboard;
        try {
            const detail = await api.get<Dashboard>(`/dashboards/${dashboard.id}`);
            this.selectedDashboard = detail;
        } catch {
            // Use the list item data as fallback
        } finally {
            this.detailLoading = false;
        }
    }

    async deleteDashboard(id: string) {
        if (!confirm('Delete this dashboard? This cannot be undone.')) return;
        try {
            await api.del(`/dashboards/${id}`);
            this.selectedDashboard = null;
            await this.load();
        } catch (e: unknown) {
            console.error('Failed to delete dashboard:', e);
        }
    }

    // ── WebSocket Auto-Refresh ───────────────────────────────────────────

    private connectWebSocket() {
        try {
            const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
            const wsUrl = `${protocol}//${window.location.host}/ws/dashboards`;
            this.ws = new WebSocket(wsUrl);

            this.ws.onopen = () => {
                this.wsConnected = true;
            };

            this.ws.onmessage = (event: MessageEvent) => {
                try {
                    const data = JSON.parse(event.data);
                    if (data.type === 'dashboard_update' || data.type === 'widget_update') {
                        this.lastRefresh = new Date().toLocaleTimeString();
                        this.load();
                        if (this.selectedDashboard && data.dashboard_id === this.selectedDashboard.id) {
                            this.viewDetail(this.selectedDashboard);
                        }
                    }
                } catch { /* ignore parse errors */ }
            };

            this.ws.onclose = () => {
                this.wsConnected = false;
                // Auto-reconnect after 5s
                this.wsRetryTimer = setTimeout(() => this.connectWebSocket(), 5000);
            };

            this.ws.onerror = () => {
                this.wsConnected = false;
            };
        } catch {
            // WebSocket not available — degrade gracefully
            this.wsConnected = false;
        }
    }

    private disconnectWebSocket() {
        if (this.wsRetryTimer) {
            clearTimeout(this.wsRetryTimer);
            this.wsRetryTimer = null;
        }
        if (this.ws) {
            this.ws.close();
            this.ws = null;
        }
        this.wsConnected = false;
    }

    // ── Widget Grid: Drag & Drop ─────────────────────────────────────────

    protected handlePaletteDragStart(e: DragEvent, item: WidgetPaletteItem) {
        if (!e.dataTransfer) return;
        this.dragSource = { type: item.type, w: item.defaultW, h: item.defaultH };
        e.dataTransfer.effectAllowed = 'copy';
        e.dataTransfer.setData('text/plain', item.type);
    }

    protected handleGridDragOver(e: DragEvent) {
        e.preventDefault();
        if (e.dataTransfer) e.dataTransfer.dropEffect = 'copy';
    }

    protected handleGridDrop(e: DragEvent) {
        e.preventDefault();
        if (!this.dragSource || !this.selectedDashboard) return;

        const target = e.currentTarget as HTMLElement;
        const rect = target.getBoundingClientRect();
        const x = Math.floor(((e.clientX - rect.left) / rect.width) * GRID_COLUMNS);
        const clampedX = Math.max(0, Math.min(x, GRID_COLUMNS - this.dragSource.w));

        const newWidget: Widget = {
            id: `w_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`,
            type: this.dragSource.type,
            title: WIDGET_PALETTE.find(p => p.type === this.dragSource!.type)?.label || 'Widget',
            config: {},
            position: { x: clampedX, y: 0, w: this.dragSource.w, h: this.dragSource.h },
        };

        this.selectedDashboard.widgets = [...(this.selectedDashboard.widgets || []), newWidget];
        this.selectedDashboard.widget_count = this.selectedDashboard.widgets.length;
        this.saveWidgetLayout();
        this.dragSource = null;
    }

    protected handleWidgetDragStart(e: DragEvent, widget: Widget, index: number) {
        if (!e.dataTransfer) return;
        e.dataTransfer.effectAllowed = 'move';
        e.dataTransfer.setData('application/widget-index', String(index));
    }

    protected handleWidgetDragOver(e: DragEvent) {
        e.preventDefault();
        if (e.dataTransfer) e.dataTransfer.dropEffect = 'move';
    }

    protected handleWidgetDrop(e: DragEvent, targetIndex: number) {
        e.preventDefault();
        e.stopPropagation();
        if (!this.selectedDashboard) return;

        const srcIndexStr = e.dataTransfer?.getData('application/widget-index');
        if (srcIndexStr === undefined || srcIndexStr === null) return;
        const srcIndex = parseInt(srcIndexStr, 10);
        if (isNaN(srcIndex) || srcIndex === targetIndex) return;

        const widgets = [...(this.selectedDashboard.widgets || [])];
        const [moved] = widgets.splice(srcIndex, 1);
        if (!moved) return;
        widgets.splice(targetIndex, 0, moved);
        this.selectedDashboard.widgets = widgets;
        this.saveWidgetLayout();
    }

    protected removeWidget(widgetId: string) {
        if (!this.selectedDashboard) return;
        this.selectedDashboard.widgets = (this.selectedDashboard.widgets || []).filter(w => w.id !== widgetId);
        this.selectedDashboard.widget_count = this.selectedDashboard.widgets.length;
        this.saveWidgetLayout();
    }

    protected resizeWidget(widgetId: string, dw: number, dh: number) {
        if (!this.selectedDashboard) return;
        const widgets = this.selectedDashboard.widgets || [];
        const widget = widgets.find(w => w.id === widgetId);
        if (!widget) return;
        widget.position.w = Math.max(1, Math.min(GRID_COLUMNS, widget.position.w + dw));
        widget.position.h = Math.max(1, widget.position.h + dh);
        this.selectedDashboard.widgets = [...widgets];
        this.saveWidgetLayout();
    }

    private async saveWidgetLayout() {
        if (!this.selectedDashboard) return;
        try {
            await api.put(`/dashboards/${this.selectedDashboard.id}`, {
                widgets: this.selectedDashboard.widgets,
            });
        } catch (e) {
            console.error('Failed to save widget layout:', e);
        }
    }

    // ── Widget Configuration ─────────────────────────────────────────────

    protected openWidgetConfig(widget: Widget) {
        this.editingWidget = widget;
        this.widgetFormTitle = widget.title;
        this.widgetFormConfig = JSON.stringify(widget.config, null, 2);
    }

    protected closeWidgetConfig() {
        this.editingWidget = null;
        this.widgetFormTitle = '';
        this.widgetFormConfig = '{}';
    }

    protected saveWidgetConfig() {
        if (!this.editingWidget || !this.selectedDashboard) return;
        let parsedConfig: Record<string, unknown> = {};
        try {
            parsedConfig = JSON.parse(this.widgetFormConfig);
        } catch {
            alert('Invalid JSON in config');
            return;
        }

        const widgets = this.selectedDashboard.widgets || [];
        const idx = widgets.findIndex(w => w.id === this.editingWidget!.id);
        const current = idx >= 0 ? widgets[idx] : undefined;
        if (current) {
            widgets[idx] = { ...current, title: this.widgetFormTitle, config: parsedConfig };
            this.selectedDashboard.widgets = [...widgets];
            this.saveWidgetLayout();
        }
        this.closeWidgetConfig();
    }

    // ── Export ───────────────────────────────────────────────────────────

    protected async exportDashboard(format: 'pdf' | 'png') {
        if (!this.selectedDashboard) return;
        this.exporting = true;
        try {
            const result = await api.post<{ download_url: string }>(
                `/dashboards/${this.selectedDashboard.id}/export`,
                { format },
            );
            if (result.download_url) {
                window.open(result.download_url, '_blank');
            }
        } catch (e) {
            console.error(`Export to ${format.toUpperCase()} failed:`, e);
            alert(`Export to ${format.toUpperCase()} failed. Please try again.`);
        } finally {
            this.exporting = false;
        }
    }

    // ── Icons ────────────────────────────────────────────────────────────

    protected widgetIcon(type: string): string {
        const item = WIDGET_PALETTE.find(p => p.type === type);
        return item?.icon || WIDGET_PALETTE[0]?.icon || '';
    }

}
