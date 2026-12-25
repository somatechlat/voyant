// Structural split (650-line rule): members moved verbatim from view-pipelines.ts.

import { LitElement, html } from 'lit';
import { state } from 'lit/decorators.js';
import { api, ApiError, reportUnavailable } from '../lib/api';
import type { DAGEdge, DAGNode, DAGValidationResult, Pipeline, PipelineStep, TransformInfo } from './view-pipelines-types';
import { NODE_COLORS, NODE_H, NODE_W, PALETTE_ITEMS } from './view-pipelines-types';

export class ViewPipelinesBase extends LitElement {
    @state() pipelines: Pipeline[] = [];
    @state() loading = true;

    // Editor mode
    @state() editorMode: 'list' | 'editor' = 'list';
    @state() editorPipeline: Pipeline | null = null;
    @state() dagNodes: DAGNode[] = [];
    @state() dagEdges: DAGEdge[] = [];
    @state() selectedNode: DAGNode | null = null;
    @state() connecting: { fromId: string } | null = null;
    @state() dagValidation: DAGValidationResult | null = null;
    @state() transforms: TransformInfo[] = [];
    @state() saving = false;

    // Canvas pan
    @state() canvasPanX = 0;
    @state() canvasPanY = 0;
    @state() canvasZoom = 1;

    // Create modal
    @state() showCreate = false;
    @state() createName = '';
    @state() createDescription = '';
    @state() createSchedule = '';

    // Drag state (non-reactive)
    private _dragNode: DAGNode | null = null;
    private _dragOffX = 0;
    private _dragOffY = 0;
    protected _panning = false;
    private _panStartX = 0;
    private _panStartY = 0;
    private _panStartPX = 0;
    private _panStartPY = 0;

    createRenderRoot() { return this; }

    async connectedCallback() {
        super.connectedCallback();
        await this.load();
        await this.loadTransforms();
    }

    /* ── Data Loading ─────────────────────────────────────────────────── */

    async load() {
        this.loading = true;
        try {
            this.pipelines = await api.get<Pipeline[]>('/pipelines');
        } catch (err) {
            // AC-13-002/005: a fetch failure renders `unavailable`, never a silent empty list.
            this.pipelines = [];
            if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /pipelines', err);
        } finally {
            this.loading = false;
        }
    }

    async loadTransforms() {
        try {
            this.transforms = await api.get<TransformInfo[]>('/pipelines/transforms/catalog');
        } catch (err) {
            // AC-13-002/005: a fetch failure renders `unavailable`, never a silent empty list.
            this.transforms = [];
            if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /pipelines/transforms/catalog', err);
        }
    }

    /* ── Pipeline CRUD ────────────────────────────────────────────────── */

    async createPipeline() {
        if (!this.createName.trim()) return;
        try {
            await api.post('/pipelines', {
                name: this.createName,
                description: this.createDescription,
                schedule: this.createSchedule,
            });
            this.showCreate = false;
            this.createName = '';
            this.createDescription = '';
            this.createSchedule = '';
            await this.load();
        } catch (e: unknown) {
            console.error('Failed to create pipeline:', e);
        }
    }

    async deletePipeline(id: string) {
        if (!confirm('Delete this pipeline?')) return;
        try {
            await api.del(`/pipelines/${id}`);
            if (this.editorPipeline?.id === id) this.closeEditor();
            await this.load();
        } catch (e: unknown) {
            console.error('Failed to delete pipeline:', e);
        }
    }

    /* ── DAG Editor ───────────────────────────────────────────────────── */

    async openEditor(pipeline: Pipeline) {
        this.editorPipeline = pipeline;
        this.editorMode = 'editor';
        this.selectedNode = null;
        this.connecting = null;
        this.dagValidation = null;
        this.canvasPanX = 0;
        this.canvasPanY = 0;
        this.canvasZoom = 1;

        // Load steps
        try {
            const steps = await api.get<PipelineStep[]>(`/pipelines/${pipeline.id}/steps`);
            this.dagNodes = steps.map((s, i) => ({
                id: s.id,
                step_type: s.step_type,
                name: s.name || s.step_type,
                x: 40 + (i % 4) * 220,
                y: 40 + Math.floor(i / 4) * 120,
                config: s.config || {},
            }));
            // Build edges from depends_on in config
            this.dagEdges = [];
            for (const s of steps) {
                const deps = (s.config as Record<string, unknown>)?.depends_on as string[] | undefined;
                if (Array.isArray(deps)) {
                    for (const depId of deps) {
                        this.dagEdges.push({ source: depId, target: s.id });
                    }
                }
            }
        } catch (err) {
            // AC-13-002/005: a fetch failure renders `unavailable`, never a silent empty list.
            this.dagNodes = [];
            this.dagEdges = [];
            if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /pipelines/{id}/steps', err);
        }
    }

    closeEditor() {
        this.editorMode = 'list';
        this.editorPipeline = null;
        this.dagNodes = [];
        this.dagEdges = [];
        this.selectedNode = null;
        this.connecting = null;
    }

    /* ── DAG Node Operations ──────────────────────────────────────────── */

    addNodeFromPalette(stepType: string, e: DragEvent) {
        const rect = (e.target as HTMLElement).closest('.dag-canvas')?.getBoundingClientRect();
        const dropX = e.clientX - (rect?.left || 0);
        const dropY = e.clientY - (rect?.top || 0);

        const id = `node-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
        const label = PALETTE_ITEMS.find(p => p.type === stepType)?.label || stepType;
        const node: DAGNode = {
            id,
            step_type: stepType,
            name: label,
            x: (dropX - this.canvasPanX) / this.canvasZoom - NODE_W / 2,
            y: (dropY - this.canvasPanY) / this.canvasZoom - NODE_H / 2,
            config: {},
        };
        this.dagNodes = [...this.dagNodes, node];
        this.selectedNode = node;
    }

    addNodeAtCenter(stepType: string) {
        const id = `node-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
        const label = PALETTE_ITEMS.find(p => p.type === stepType)?.label || stepType;
        const node: DAGNode = {
            id,
            step_type: stepType,
            name: label,
            x: 100 + Math.random() * 300,
            y: 80 + Math.random() * 200,
            config: {},
        };
        this.dagNodes = [...this.dagNodes, node];
        this.selectedNode = node;
    }

    removeNode(id: string) {
        this.dagNodes = this.dagNodes.filter(n => n.id !== id);
        this.dagEdges = this.dagEdges.filter(e => e.source !== id && e.target !== id);
        if (this.selectedNode?.id === id) this.selectedNode = null;
    }

    selectNode(node: DAGNode) {
        if (this.connecting) {
            // Complete connection
            if (this.connecting.fromId !== node.id) {
                const exists = this.dagEdges.some(
                    e => e.source === this.connecting!.fromId && e.target === node.id
                );
                if (!exists) {
                    this.dagEdges = [...this.dagEdges, { source: this.connecting.fromId, target: node.id }];
                }
            }
            this.connecting = null;
        } else {
            this.selectedNode = node;
        }
    }

    startConnect(nodeId: string) {
        this.connecting = { fromId: nodeId };
    }

    removeEdge(source: string, target: string) {
        this.dagEdges = this.dagEdges.filter(e => !(e.source === source && e.target === target));
    }

    updateNodeName(name: string) {
        if (!this.selectedNode) return;
        this.selectedNode = { ...this.selectedNode, name };
        this.dagNodes = this.dagNodes.map(n => n.id === this.selectedNode!.id ? this.selectedNode! : n);
    }

    updateNodeConfig(key: string, value: string) {
        if (!this.selectedNode) return;
        const config = { ...this.selectedNode.config, [key]: value };
        this.selectedNode = { ...this.selectedNode, config };
        this.dagNodes = this.dagNodes.map(n => n.id === this.selectedNode!.id ? this.selectedNode! : n);
    }

    /* ── Canvas Drag ──────────────────────────────────────────────────── */

    onNodeMouseDown(node: DAGNode, e: MouseEvent) {
        e.stopPropagation();
        if (this.connecting) {
            this.selectNode(node);
            return;
        }
        this._dragNode = node;
        this._dragOffX = e.clientX - node.x * this.canvasZoom - this.canvasPanX;
        this._dragOffY = e.clientY - node.y * this.canvasZoom - this.canvasPanY;

        const onMove = (ev: MouseEvent) => {
            if (!this._dragNode) return;
            const nx = (ev.clientX - this._dragOffX - this.canvasPanX) / this.canvasZoom;
            const ny = (ev.clientY - this._dragOffY - this.canvasPanY) / this.canvasZoom;
            this._dragNode.x = nx;
            this._dragNode.y = ny;
            this.dagNodes = [...this.dagNodes]; // trigger re-render
        };
        const onUp = () => {
            this._dragNode = null;
            window.removeEventListener('mousemove', onMove);
            window.removeEventListener('mouseup', onUp);
        };
        window.addEventListener('mousemove', onMove);
        window.addEventListener('mouseup', onUp);
    }

    onCanvasMouseDown(e: MouseEvent) {
        if ((e.target as HTMLElement).closest('.dag-node')) return;
        this.selectedNode = null;
        this.connecting = null;
        this._panning = true;
        this._panStartX = e.clientX;
        this._panStartY = e.clientY;
        this._panStartPX = this.canvasPanX;
        this._panStartPY = this.canvasPanY;

        const onMove = (ev: MouseEvent) => {
            if (!this._panning) return;
            this.canvasPanX = this._panStartPX + (ev.clientX - this._panStartX);
            this.canvasPanY = this._panStartPY + (ev.clientY - this._panStartY);
        };
        const onUp = () => {
            this._panning = false;
            window.removeEventListener('mousemove', onMove);
            window.removeEventListener('mouseup', onUp);
        };
        window.addEventListener('mousemove', onMove);
        window.addEventListener('mouseup', onUp);
    }

    onCanvasWheel(e: WheelEvent) {
        e.preventDefault();
        const delta = e.deltaY > 0 ? 0.92 : 1.08;
        this.canvasZoom = Math.max(0.2, Math.min(3, this.canvasZoom * delta));
    }

    /* ── Validation / Save ─────────────────────────────────────────────── */

    async validateDag() {
        if (!this.editorPipeline) return;
        try {
            const result = await api.post<DAGValidationResult>(
                `/pipelines/${this.editorPipeline.id}/validate`,
                {
                    steps: this.dagNodes.map(n => ({
                        id: n.id,
                        step_type: n.step_type,
                        name: n.name,
                        config: { ...n.config, transform_type: n.step_type },
                    })),
                    edges: this.dagEdges,
                },
            );
            this.dagValidation = result;
        } catch (e: unknown) {
            console.error('Validation failed:', e);
        }
    }

    async saveDag() {
        if (!this.editorPipeline) return;
        this.saving = true;
        try {
            // Delete existing steps then recreate
            const existing = await api.get<PipelineStep[]>(`/pipelines/${this.editorPipeline.id}/steps`);
            for (const s of existing) {
                await api.del(`/pipelines/steps/${s.id}`);
            }

            // Create steps
            const idMap: Record<string, string> = {};
            for (let i = 0; i < this.dagNodes.length; i++) {
                const n = this.dagNodes[i];
                if (!n) continue;
                const edgeTargets = this.dagEdges.filter(e => e.target === n.id);
                const dependsOn: string[] = [];
                for (const e of edgeTargets) {
                    const srcId = idMap[e.source];
                    if (srcId) dependsOn.push(srcId);
                }

                const step = await api.post<PipelineStep>(
                    `/pipelines/${this.editorPipeline.id}/steps`,
                    {
                        step_type: n.step_type,
                        name: n.name,
                        order: i,
                        config: { ...n.config, transform_type: n.step_type, depends_on: dependsOn },
                    },
                );
                idMap[n.id] = step.id;
                // Update local node to server id
                this.dagNodes[i] = { ...n, id: step.id };
            }
            this.dagNodes = [...this.dagNodes];

            // Update edge references to server IDs
            this.dagEdges = this.dagEdges.map(e => ({
                source: idMap[e.source] || e.source,
                target: idMap[e.target] || e.target,
            }));

            await this.load();
        } catch (e: unknown) {
            console.error('Save failed:', e);
        } finally {
            this.saving = false;
        }
    }

    /* ── Import / Export ──────────────────────────────────────────────── */

    exportPipeline() {
        const data = {
            name: this.editorPipeline?.name || '',
            description: this.editorPipeline?.description || '',
            schedule: this.editorPipeline?.schedule || '',
            steps: this.dagNodes.map(n => ({
                id: n.id,
                step_type: n.step_type,
                name: n.name,
                config: n.config,
                x: n.x,
                y: n.y,
            })),
            edges: this.dagEdges,
        };
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `pipeline-${this.editorPipeline?.name || 'export'}.json`;
        a.click();
        URL.revokeObjectURL(url);
    }

    importPipeline() {
        const input = document.createElement('input');
        input.type = 'file';
        input.accept = '.json';
        input.onchange = async () => {
            const file = input.files?.[0];
            if (!file) return;
            try {
                const text = await file.text();
                const data = JSON.parse(text);
                // Create pipeline then populate
                const pipeline = await api.post<Pipeline>('/pipelines/import', {
                    name: data.name || 'Imported Pipeline',
                    description: data.description || '',
                    schedule: data.schedule || '',
                    steps: (data.steps || []).map((s: Record<string, unknown>) => ({
                        id: s.id,
                        step_type: s.step_type,
                        name: s.name,
                        config: s.config || {},
                    })),
                    edges: data.edges || [],
                });
                await this.load();
                await this.openEditor(pipeline);
            } catch (e: unknown) {
                console.error('Import failed:', e);
                alert('Failed to import pipeline. Check JSON format.');
            }
        };
        input.click();
    }

    /* ── Helpers ──────────────────────────────────────────────────────── */

    protected statusBadge(s: string) {
        const colors: Record<string, string> = {
            active: 'bg-success-bg text-success border-success/30',
            draft: 'bg-surface text-ink-2 border-line',
            running: 'bg-info-bg text-info border-info/30',
            queued: 'bg-info-bg text-info border-info/30',
            succeeded: 'bg-success-bg text-success border-success/30',
            paused: 'bg-warning-bg text-warning border-warning/30',
            failed: 'bg-danger-bg text-danger border-danger/30',
            cancelled: 'bg-surface text-ink-2 border-line',
            inactive: 'bg-surface text-ink-2 border-line',
        };
        return html`<span class="px-2 py-0.5 text-xs font-medium rounded border ${colors[s] || colors['inactive'] || ''}">${s}</span>`;
    }

    protected nodeColor(type: string): string {
        return NODE_COLORS[type] || NODE_COLORS['custom'] || 'var(--vy-viz-1)';
    }

}
