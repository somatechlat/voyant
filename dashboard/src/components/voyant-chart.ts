import { LitElement, html } from 'lit';
import { customElement, property, state } from 'lit/decorators.js';

export type ChartType = 'line' | 'bar' | 'pie' | 'scatter' | 'gauge' | 'area' | 'radar';

export interface ChartClickDetail {
    chartType: ChartType;
    seriesName: string;
    dataIndex: number;
    name: string;
    value: unknown;
    field: string;
}

let echartsPromise: Promise<typeof import('echarts')> | null = null;
function loadEcharts() {
    if (!echartsPromise) {
        echartsPromise = import('echarts');
    }
    return echartsPromise;
}

@customElement('voyant-chart')
export class VoyantChart extends LitElement {
    @property({ type: String }) type: ChartType = 'line';
    @property({ type: Object }) data: Record<string, unknown> = {};
    @property({ type: Object }) options: Record<string, unknown> = {};
    @property({ type: String }) height = '300px';

    @state() private _ready = false;
    private chart: import('echarts').ECharts | null = null;
    private container: HTMLElement | null = null;

    createRenderRoot() { return this; }

    async firstUpdated() {
        this.container = this.renderRoot.querySelector('.chart-container') as HTMLElement;
        if (!this.container) return;
        const echarts = await loadEcharts();
        // Default (light) theme — the app is a light-themed design system
        this.chart = echarts.init(this.container);
        this._bindClickHandler();
        this._ready = true;
        this._updateChart();
        const ro = new ResizeObserver(() => this.chart?.resize());
        ro.observe(this.container);
    }

    updated() { if (this._ready) this._updateChart(); }

    disconnectedCallback() {
        this.chart?.dispose();
        super.disconnectedCallback();
    }

    private _bindClickHandler() {
        if (!this.chart) return;
        this.chart.on('click', (params: Record<string, unknown>) => {
            const detail: ChartClickDetail = {
                chartType: this.type,
                seriesName: String(params.seriesName || ''),
                dataIndex: Number(params.dataIndex ?? 0),
                name: String(params.name ?? ''),
                value: params.value,
                field: this.type === 'pie' ? 'name' : String(params.name ?? ''),
            };
            this.dispatchEvent(new CustomEvent<ChartClickDetail>('chart:click', {
                detail,
                bubbles: true,
                composed: true,
            }));
        });
    }

    private _getThemeColors() {
        return ['#FF4D00', '#3B82F6', '#10B981', '#F59E0B', '#8B5CF6', '#EC4899', '#06B6D4', '#EF4444'];
    }

    private _updateChart() {
        if (!this.chart) return;
        const colors = this._getThemeColors();

        const base: Record<string, unknown> = {
            backgroundColor: 'transparent',
            color: colors,
            textStyle: { fontFamily: 'Inter, system-ui, sans-serif', color: '#4B5563' },
            grid: { left: 48, right: 24, top: 40, bottom: 40, containLabel: true },
            tooltip: {
                trigger: this.type === 'pie' ? 'item' : 'axis',
                backgroundColor: '#FFFFFF',
                borderColor: '#E5E7EB',
                textStyle: { color: '#050505', fontSize: 12 },
            },
            legend: {
                textStyle: { color: '#4B5563', fontSize: 11 },
                top: 4,
                right: 4,
            },
        };

        let typeConfig: Record<string, unknown> = {};
        if (this.type === 'line' || this.type === 'area') {
            typeConfig = {
                xAxis: { type: 'category', data: this.data.labels as string[], axisLine: { lineStyle: { color: '#E5E7EB' } }, axisLabel: { color: '#4B5563' } },
                yAxis: { type: 'value', splitLine: { lineStyle: { color: '#E5E7EB' } }, axisLabel: { color: '#4B5563' } },
                series: (this.data.datasets as Array<Record<string, unknown>> || []).map(ds => ({
                    type: 'line',
                    name: ds.name,
                    data: ds.values,
                    smooth: true,
                    areaStyle: this.type === 'area' ? { opacity: 0.15 } : undefined,
                    lineStyle: { width: 2 },
                    symbolSize: 4,
                })),
            };
        } else if (this.type === 'bar') {
            typeConfig = {
                xAxis: { type: 'category', data: this.data.labels as string[], axisLine: { lineStyle: { color: '#E5E7EB' } }, axisLabel: { color: '#4B5563' } },
                yAxis: { type: 'value', splitLine: { lineStyle: { color: '#E5E7EB' } }, axisLabel: { color: '#4B5563' } },
                series: (this.data.datasets as Array<Record<string, unknown>> || []).map(ds => ({
                    type: 'bar',
                    name: ds.name,
                    data: ds.values,
                    barMaxWidth: 32,
                    itemStyle: { borderRadius: [4, 4, 0, 0] },
                })),
            };
        } else if (this.type === 'pie') {
            typeConfig = {
                series: [{
                    type: 'pie',
                    radius: ['40%', '70%'],
                    data: (this.data.items as Array<{ name: string; value: number }> || []).map((item, i) => ({
                        ...item, itemStyle: { color: colors[i % colors.length] },
                    })),
                    label: { color: '#4B5563', fontSize: 11 },
                    emphasis: { itemStyle: { shadowBlur: 10, shadowColor: 'rgba(0,0,0,0.3)' } },
                }],
            };
        } else if (this.type === 'gauge') {
            typeConfig = {
                series: [{
                    type: 'gauge',
                    progress: { show: true, width: 12, itemStyle: { color: '#FF4D00' } },
                    axisLine: { lineStyle: { width: 12, color: [[1, '#E5E7EB']] } },
                    axisTick: { show: false },
                    splitLine: { show: false },
                    axisLabel: { show: false },
                    pointer: { show: false },
                    anchor: { show: false },
                    title: { fontSize: 12, color: '#4B5563', offsetCenter: [0, '70%'] },
                    detail: { fontSize: 28, fontWeight: 'bold', color: '#050505', offsetCenter: [0, '0%'] },
                    data: [{ value: (this.data.value as number) || 0, name: (this.data.name as string) || '' }],
                }],
            };
        } else if (this.type === 'scatter') {
            typeConfig = {
                xAxis: { type: 'value', splitLine: { lineStyle: { color: '#E5E7EB' } }, axisLabel: { color: '#4B5563' } },
                yAxis: { type: 'value', splitLine: { lineStyle: { color: '#E5E7EB' } }, axisLabel: { color: '#4B5563' } },
                series: (this.data.datasets as Array<Record<string, unknown>> || []).map(ds => ({
                    type: 'scatter',
                    name: ds.name,
                    data: ds.values,
                    symbolSize: 8,
                })),
            };
        }

        this.chart.setOption({ ...base, ...typeConfig, ...this.options }, true);
    }

    render() {
        return html`<div class="chart-container" style="width:100%;height:${this.height}"></div>`;
    }
}
