// Structural split (650-line rule): declarations moved verbatim from voyant-graph-view.ts.

/* ──────────────────────────────────────────────
   Types
   ────────────────────────────────────────────── */

export interface GraphNode {
    id: string;
    label: string;
    type: string;
    size?: number;
    color?: string;
    data?: Record<string, unknown>;
}

export interface GraphEdge {
    id: string;
    source: string;
    target: string;
    label?: string;
}

interface SimNode extends GraphNode {
    x: number;
    y: number;
    vx: number;
    vy: number;
    expanded?: boolean;
}

type LayoutMode = 'force' | 'hierarchical';

const TYPE_COLORS: Record<string, string> = {
    object_type: 'var(--vy-viz-1)',
    Cliente: 'var(--vy-viz-1)',
    Plan: 'var(--vy-viz-2)',
    Servicio: 'var(--vy-viz-3)',
    Factura: 'var(--vy-viz-4)',
    TicketSoporte: 'var(--vy-viz-5)',
    NodoRed: 'var(--vy-viz-6)',
    ZonaCobertura: 'var(--vy-viz-7)',
    default: 'var(--vy-viz-1)',
};

/* ──────────────────────────────────────────────
   Physics constants
   ────────────────────────────────────────────── */

const REPULSION_K = 100;
const ATTRACTION_K = 0.01;
const GRAVITY_K = 0.02;
const DAMPING = 0.95;
const MIN_DISTANCE = 60;
const MIN_ZOOM = 0.1;
const MAX_ZOOM = 10;
const MINIMAP_W = 160;
const MINIMAP_H = 120;
const TARGET_FRAME_MS = 16; // ~60 fps


export type {
    SimNode,
    LayoutMode,
};

export {
    TYPE_COLORS,
    REPULSION_K,
    ATTRACTION_K,
    GRAVITY_K,
    DAMPING,
    MIN_DISTANCE,
    MIN_ZOOM,
    MAX_ZOOM,
    MINIMAP_W,
    MINIMAP_H,
    TARGET_FRAME_MS,
};
