// Structural split (650-line rule): declarations moved verbatim from view-dashboards.ts.

/* ──────────────────────────────────────────────────────────────────────
   Interfaces
   ────────────────────────────────────────────────────────────────────── */

type WidgetType = 'chart' | 'table' | 'kpi' | 'text' | 'iframe';

interface Widget {
    id: string;
    type: WidgetType;
    title: string;
    config: Record<string, unknown>;
    position: { x: number; y: number; w: number; h: number };
}

interface Dashboard {
    id: string;
    name: string;
    description: string;
    widget_count: number;
    widgets: Widget[];
    created_at: string;
    updated_at: string;
}

interface WidgetPaletteItem {
    type: WidgetType;
    label: string;
    icon: string;
    defaultW: number;
    defaultH: number;
}

/* ──────────────────────────────────────────────────────────────────────
   Constants
   ────────────────────────────────────────────────────────────────────── */

const GRID_COLUMNS = 12;
const CELL_HEIGHT = 80; // px per grid row
const WIDGET_PALETTE: WidgetPaletteItem[] = [
    { type: 'chart',  label: 'Chart',  icon: 'M3 3v18h18M7 16l4-4 4 4 5-6', defaultW: 6, defaultH: 3 },
    { type: 'table',  label: 'Table',  icon: 'M3 3h18v18H3V3zm0 6h18M3 12h18M3 17h18M9 3v18M15 3v18', defaultW: 6, defaultH: 4 },
    { type: 'kpi',    label: 'KPI',    icon: 'M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5', defaultW: 3, defaultH: 2 },
    { type: 'text',   label: 'Text',   icon: 'M4 7V4h16v3M9 20h6M12 4v16', defaultW: 4, defaultH: 2 },
    { type: 'iframe', label: 'Iframe', icon: 'M2 3h20v18H2V3zm5 3v12M17 6v12M7 9h10M7 15h10', defaultW: 6, defaultH: 4 },
];


export type {
    WidgetType,
    Widget,
    Dashboard,
    WidgetPaletteItem,
};

export {
    GRID_COLUMNS,
    CELL_HEIGHT,
    WIDGET_PALETTE,
};
