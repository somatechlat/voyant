// Structural split (650-line rule): declarations moved verbatim from view-pipelines.ts.

/* ──────────────────────────────────────────────────────────────────────
   Interfaces
   ────────────────────────────────────────────────────────────────────── */

interface PipelineStep {
    id: string;
    step_type: string;
    name: string;
    order: number;
    config: Record<string, unknown>;
    retry_count: number;
    timeout_seconds: number;
}

interface Pipeline {
    id: string;
    name: string;
    description: string;
    status: string;
    schedule: string;
    schedule_timezone: string;
    config: Record<string, unknown>;
    version: number;
    step_count: number;
    tenant_id: string;
    created_at: string;
    updated_at: string;
}

interface DAGNode {
    id: string;
    step_type: string;
    name: string;
    x: number;
    y: number;
    config: Record<string, unknown>;
}

interface DAGEdge {
    source: string;
    target: string;
}

interface DAGValidationError {
    message: string;
    severity: string;
    step_id?: string;
    edge?: { source: string; target: string };
}

interface DAGValidationResult {
    valid: boolean;
    errors: DAGValidationError[];
    warnings: DAGValidationError[];
    execution_order: string[];
}

interface TransformInfo {
    type: string;
    label: string;
    input_schema: Record<string, unknown> | null;
    output_schema: Record<string, unknown> | null;
}

/* ──────────────────────────────────────────────────────────────────────
   Constants
   ────────────────────────────────────────────────────────────────────── */

const NODE_W = 180;
const NODE_H = 64;
const PORT_R = 7;

const NODE_COLORS: Record<string, string> = {
    source: 'var(--vy-viz-1)',
    ingest: 'var(--vy-viz-1)',
    transform: 'var(--vy-viz-2)',
    filter: 'var(--vy-viz-3)',
    aggregate: 'var(--vy-viz-4)',
    join: 'var(--vy-viz-5)',
    sort: 'var(--vy-viz-6)',
    dedup: 'var(--vy-viz-7)',
    flatten: 'var(--vy-viz-8)',
    map: 'var(--vy-viz-9)',
    export: 'var(--vy-viz-10)',
    quality_check: 'var(--vy-viz-11)',
    profile: 'var(--vy-viz-12)',
    custom: 'var(--vy-viz-1)',
    scrape: 'var(--vy-viz-2)',
    sql_query: 'var(--vy-viz-3)',
};

const PALETTE_ITEMS = [
    { type: 'ingest', label: 'Source', icon: '📥' },
    { type: 'transform', label: 'Transform', icon: '⚙️' },
    { type: 'filter', label: 'Filter', icon: '🔍' },
    { type: 'aggregate', label: 'Aggregate', icon: '📊' },
    { type: 'join', label: 'Join', icon: '🔗' },
    { type: 'sort', label: 'Sort', icon: '↕️' },
    { type: 'dedup', label: 'Dedup', icon: '🧹' },
    { type: 'flatten', label: 'Flatten', icon: '📐' },
    { type: 'map', label: 'Map', icon: '🗺️' },
    { type: 'export', label: 'Export', icon: '📤' },
    { type: 'quality_check', label: 'Quality', icon: '✅' },
    { type: 'custom', label: 'Custom', icon: '🔧' },
];

/* ──────────────────────────────────────────────────────────────────────
   Config schema per transform type
   ────────────────────────────────────────────────────────────────────── */

const CONFIG_FIELDS: Record<string, Array<{ key: string; label: string; type: string; placeholder?: string }>> = {
    filter: [
        { key: 'field', label: 'Field', type: 'text', placeholder: 'column name' },
        { key: 'operator', label: 'Operator', type: 'select', placeholder: '==' },
        { key: 'value', label: 'Value', type: 'text', placeholder: 'value to match' },
    ],
    map: [
        { key: 'expression', label: 'Expression', type: 'text', placeholder: "row['price'] * 1.1" },
        { key: 'output_field', label: 'Output Field', type: 'text', placeholder: 'result_column' },
    ],
    join: [
        { key: 'left_key', label: 'Left Key', type: 'text', placeholder: 'left column' },
        { key: 'right_key', label: 'Right Key', type: 'text', placeholder: 'right column' },
        { key: 'join_type', label: 'Join Type', type: 'select', placeholder: 'inner' },
        { key: 'right_data_field', label: 'Right Data Source', type: 'text', placeholder: 'step id or context key' },
    ],
    aggregate: [
        { key: 'group_by', label: 'Group By (comma-sep)', type: 'text', placeholder: 'category, region' },
    ],
    sort: [
        { key: 'sort_by', label: 'Sort Column', type: 'text', placeholder: 'column name' },
        { key: 'sort_direction', label: 'Direction', type: 'select', placeholder: 'asc' },
    ],
    dedup: [
        { key: 'fields', label: 'Fields (comma-sep)', type: 'text', placeholder: 'email, name (empty = all)' },
        { key: 'keep', label: 'Keep', type: 'select', placeholder: 'first' },
    ],
    flatten: [
        { key: 'field', label: 'Field', type: 'text', placeholder: 'nested field name' },
        { key: 'flatten_type', label: 'Type', type: 'select', placeholder: 'list' },
    ],
};


export type {
    PipelineStep,
    Pipeline,
    DAGNode,
    DAGEdge,
    DAGValidationError,
    DAGValidationResult,
    TransformInfo,
};

export {
    NODE_W,
    NODE_H,
    PORT_R,
    NODE_COLORS,
    PALETTE_ITEMS,
    CONFIG_FIELDS,
};
