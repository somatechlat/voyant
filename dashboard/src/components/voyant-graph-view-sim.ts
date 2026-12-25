// Structural split (650-line rule): members moved verbatim from voyant-graph-view.ts.

import { LitElement } from 'lit';
import { state, property } from 'lit/decorators.js';
import type { GraphEdge, GraphNode, LayoutMode, SimNode } from './voyant-graph-view-types';
import { ATTRACTION_K, DAMPING, GRAVITY_K, MAX_ZOOM, MIN_DISTANCE, MIN_ZOOM, REPULSION_K, TARGET_FRAME_MS } from './voyant-graph-view-types';

export class VoyantGraphViewSim extends LitElement {
    /* ---- public properties ---- */
    @property({ type: Array }) nodes: GraphNode[] = [];
    @property({ type: Array }) edges: GraphEdge[] = [];
    @property({ type: String }) apiUrl = '/api';

    /* ---- internal state ---- */
    @state() protected _selectedNode: SimNode | null = null;
    @state() protected _selectedNodeIds: Set<string> = new Set();
    @state() protected _layoutMode: LayoutMode = 'force';
    @state() protected _searchQuery = '';
    @state() protected _zoom = 1;
    @state() protected _panX = 0;
    @state() protected _panY = 0;
    @state() protected _tick = 0; // bumped each frame to trigger re-render

    /* ---- simulation bookkeeping (non-reactive) ---- */
    protected _simNodes: SimNode[] = [];
    protected _simNodeMap = new Map<string, SimNode>();
    private _rafId = 0;
    private _lastFrame = 0;
    private _paused = false;
    protected _canvasW = 1120;
    protected _canvasH = 520;
    protected _draggingNode: SimNode | null = null;
    protected _panning = false;
    protected _panStartX = 0;
    protected _panStartY = 0;
    protected _panStartPanX = 0;
    protected _panStartPanY = 0;
    protected _containerRef: HTMLElement | null = null;

    /* ---- lasso selection ---- */
    protected _lassoActive = false;
    protected _lassoStartX = 0;
    protected _lassoStartY = 0;
    @state() protected _lassoEndX = 0;
    @state() protected _lassoEndY = 0;

    /* ---- edge creation drag ---- */
    protected _edgeDragActive = false;
    protected _edgeDragSourceId = '';
    @state() protected _edgeDragX = 0;
    @state() protected _edgeDragY = 0;
    protected _edgeDragHoverTarget = '';

    /* ── Shadow DOM disabled (spec) ── */
    createRenderRoot() { return this; }

    /* ────────────────────────────────────────────
       Lifecycle
       ──────────────────────────────────────────── */

    connectedCallback() {
        super.connectedCallback();
        this._initSimulation();
        this._startLoop();
        document.addEventListener('visibilitychange', this._onVisibility);
        this.addEventListener('wheel', this._onWheel, { passive: false });
    }

    disconnectedCallback() {
        super.disconnectedCallback();
        cancelAnimationFrame(this._rafId);
        document.removeEventListener('visibilitychange', this._onVisibility);
        this.removeEventListener('wheel', this._onWheel);
    }

    updated(changed: Map<string, unknown>) {
        if (changed.has('nodes') || changed.has('edges')) {
            this._initSimulation();
        }
        if (!this._containerRef) {
            this._containerRef = this.renderRoot.querySelector('#graph-container') as HTMLElement;
        }
    }

    /* ────────────────────────────────────────────
       Simulation
       ──────────────────────────────────────────── */

    private _initSimulation() {
        // Preserve positions for existing nodes
        const oldMap = new Map(this._simNodes.map(n => [n.id, n]));
        this._simNodes = this.nodes.map(n => {
            const old = oldMap.get(n.id);
            if (old) {
                // carry over position + velocity
                old.label = n.label;
                old.type = n.type;
                old.size = n.size;
                old.color = n.color;
                old.data = n.data;
                return old;
            }
            // New node: random position near center
            return {
                ...n,
                x: this._canvasW / 2 + (Math.random() - 0.5) * 200,
                y: this._canvasH / 2 + (Math.random() - 0.5) * 200,
                vx: 0,
                vy: 0,
                expanded: false,
            };
        });
        this._simNodeMap = new Map(this._simNodes.map(n => [n.id, n]));

        if (this._layoutMode === 'hierarchical') {
            this._applyHierarchicalLayout();
        }
    }

    /** Force-directed step (Velocity Verlet-lite) */
    private _stepForce() {
        const nodes = this._simNodes;
        const n = nodes.length;
        if (n === 0) return;

        const cx = this._canvasW / 2;
        const cy = this._canvasH / 2;

        // Reset forces → apply as acceleration into vx/vy directly
        for (let i = 0; i < n; i++) {
            const a = nodes[i];
            if (!a || a === this._draggingNode) continue;

            let fx = 0;
            let fy = 0;

            // Repulsion (Coulomb) — O(n^2), fine for <500 nodes
            for (let j = 0; j < n; j++) {
                if (i === j) continue;
                const b = nodes[j];
                if (!b) continue;
                let dx = a.x - b.x;
                let dy = a.y - b.y;
                let dist = Math.sqrt(dx * dx + dy * dy);
                if (dist < 1) { dx = Math.random() - 0.5; dy = Math.random() - 0.5; dist = 1; }
                const force = REPULSION_K / (dist * dist);
                fx += (dx / dist) * force;
                fy += (dy / dist) * force;
            }

            // Attraction (Hooke) along edges
            for (const edge of this.edges) {
                let other: SimNode | undefined;
                if (edge.source === a.id) other = this._simNodeMap.get(edge.target);
                else if (edge.target === a.id) other = this._simNodeMap.get(edge.source);
                if (!other) continue;
                const dx = other.x - a.x;
                const dy = other.y - a.y;
                const dist = Math.sqrt(dx * dx + dy * dy) || 1;
                fx += ATTRACTION_K * dx;
                fy += ATTRACTION_K * dy;
            }

            // Center gravity
            fx += (cx - a.x) * GRAVITY_K;
            fy += (cy - a.y) * GRAVITY_K;

            // Integrate
            a.vx = (a.vx + fx) * DAMPING;
            a.vy = (a.vy + fy) * DAMPING;
        }

        // Collision detection — enforce minimum distance
        for (let i = 0; i < n; i++) {
            for (let j = i + 1; j < n; j++) {
                const a = nodes[i];
                const b = nodes[j];
                if (!a || !b) continue;
                let dx = b.x - a.x;
                let dy = b.y - a.y;
                let dist = Math.sqrt(dx * dx + dy * dy);
                if (dist < MIN_DISTANCE && dist > 0.01) {
                    const overlap = (MIN_DISTANCE - dist) / 2;
                    const nx = dx / dist;
                    const ny = dy / dist;
                    if (a !== this._draggingNode) { a.x -= nx * overlap; a.y -= ny * overlap; }
                    if (b !== this._draggingNode) { b.x += nx * overlap; b.y += ny * overlap; }
                }
            }
        }

        // Apply velocity
        for (const node of nodes) {
            if (node === this._draggingNode) continue;
            node.x += node.vx;
            node.y += node.vy;
        }
    }

    /** Hierarchical (top-down tree) layout — computed once */
    protected _applyHierarchicalLayout() {
        // Build adjacency from edges (source → targets)
        const children = new Map<string, string[]>();
        const hasParent = new Set<string>();
        for (const e of this.edges) {
            if (!children.has(e.source)) children.set(e.source, []);
            children.get(e.source)!.push(e.target);
            hasParent.add(e.target);
        }
        // Roots = nodes with no incoming edge
        const roots = this._simNodes.filter(n => !hasParent.has(n.id)).map(n => n.id);
        const firstNode = this._simNodes[0];
        if (roots.length === 0 && firstNode) {
            roots.push(firstNode.id);
        }

        // BFS level assignment
        const level = new Map<string, number>();
        const queue: string[] = [...roots];
        for (const r of roots) level.set(r, 0);
        while (queue.length) {
            const id = queue.shift()!;
            const lvl = level.get(id)!;
            for (const child of children.get(id) || []) {
                if (!level.has(child)) {
                    level.set(child, lvl + 1);
                    queue.push(child);
                }
            }
        }
        // Orphans
        for (const node of this._simNodes) {
            if (!level.has(node.id)) level.set(node.id, 0);
        }

        // Group by level
        const maxLvl = Math.max(...level.values(), 0);
        const groups: string[][] = Array.from({ length: maxLvl + 1 }, () => []);
        for (const [id, lvl] of level) {
            const group = groups[lvl];
            if (group) group.push(id);
        }

        const yStep = this._canvasH / (maxLvl + 2);
        for (let lvl = 0; lvl <= maxLvl; lvl++) {
            const ids = groups[lvl];
            if (!ids) continue;
            const xStep = this._canvasW / (ids.length + 1);
            for (let i = 0; i < ids.length; i++) {
                const nodeId = ids[i];
                if (!nodeId) continue;
                const node = this._simNodeMap.get(nodeId);
                if (node) {
                    node.x = xStep * (i + 1);
                    node.y = yStep * (lvl + 1);
                    node.vx = 0;
                    node.vy = 0;
                }
            }
        }
    }

    /* ────────────────────────────────────────────
       Render loop (rAF, 60fps throttle)
       ──────────────────────────────────────────── */

    private _startLoop() {
        const loop = (now: number) => {
            this._rafId = requestAnimationFrame(loop);
            if (this._paused) return;
            if (now - this._lastFrame < TARGET_FRAME_MS) return;
            this._lastFrame = now;

            if (this._layoutMode === 'force') {
                this._stepForce();
            }
            this._tick++;
            this.requestUpdate();
        };
        this._rafId = requestAnimationFrame(loop);
    }

    private _onVisibility = () => {
        this._paused = document.hidden;
    };

    /* ────────────────────────────────────────────
       Zoom / Pan
       ──────────────────────────────────────────── */

    private _onWheel = (e: WheelEvent) => {
        e.preventDefault();
        const delta = e.deltaY > 0 ? 0.9 : 1.1;
        this._zoom = Math.max(MIN_ZOOM, Math.min(MAX_ZOOM, this._zoom * delta));
    };

}
