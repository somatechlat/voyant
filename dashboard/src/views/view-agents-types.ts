// Structural split (650-line rule): declarations moved verbatim from view-agents.ts.

/* ── Types ─────────────────────────────────────────────────────────────────── */

interface AgentDef {
    id: string;
    name: string;
    description?: string;
    status: string;
    model_provider: string;
    model_name: string;
    temperature: number;
    max_tokens: number;
    system_prompt: string;
    tools: string[];
    guardrails: Record<string, unknown>;
    tools_count?: number;
    created_at: string;
    evaluations?: AgentEvalSummary[];
}

interface AgentEvalSummary {
    id: string;
    name: string;
    status: string;
    overall_score: number;
    run_count: number;
    passed_count?: number;
}

interface AgentEvalDetail extends AgentEvalSummary {
    test_cases: Array<Record<string, unknown>>;
    results: Array<Record<string, unknown>>;
    judge_model: string;
}

interface LiveSession {
    id: string;
    agent_id: string;
    agent_name: string;
    user: string;
    started_at: string;
    messages: number;
    status: string;
}

/* ── Tool-picker source of truth (the REAL gateway) ───────────────────────── */

/**
 * One `GET /mcp-gateway/tools/list` entry (`to_mcp_tool` payload shape). The
 * picker renders EXACTLY this permission-filtered payload (AC-07-001) — the
 * static `MCP_TOOLS` catalog was deleted here (07 §10 REQUIRED re-point):
 * a tool the gateway denies never appears (not greyed, not counted), and an
 * unreachable/5xx catalog fails CLOSED — never a guessed tool list.
 */
interface GatewayToolEntry {
    name: string;
    description?: string;
    inputSchema?: Record<string, unknown>;
}

/** A picker row derived from the payload — category is DISPLAY grouping only. */
interface ToolPickerRow {
    name: string;
    category: string;
    description: string;
}

/**
 * Display grouping derived from the tool-name family — presentation only,
 * never a tool fact (mirrors `view-mcp.ts`'s local `categoryFor`; a future
 * dedupe belongs in `lib/tool-map.ts`). Rows themselves come from the live
 * gateway payload.
 */
const TOOL_CATEGORIES = ['Data Ops', 'Catalog', 'Scraper', 'Ontology', 'Governance', 'ML', 'Streaming'];

function categoryForTool(name: string): string {
    if (name.startsWith('voyant.kpi_templates') || name.startsWith('voyant.jobs')) return 'Streaming';
    if (name.startsWith('voyant.ontology')) return 'Ontology';
    if (name.startsWith('scrape.') || name.startsWith('voyant.scraper') || name.startsWith('voyant.templates')) return 'Scraper';
    if (name.startsWith('voyant.quotas') || name.startsWith('voyant.preset') || name.startsWith('voyant.governance')) return 'Governance';
    if (name.startsWith('voyant.sql') || name.startsWith('voyant.tables') || name.startsWith('voyant.search') || name.startsWith('voyant.kpi')) return 'Data Ops';
    if (name.startsWith('voyant.sources') || name.startsWith('voyant.discover') || name.startsWith('voyant.connect') || name.startsWith('voyant.lineage')) return 'Catalog';
    if (name.startsWith('voyant.ingest') || name.startsWith('voyant.profile') || name.startsWith('voyant.quality') || name.startsWith('voyant.analyze') || name.startsWith('voyant.status') || name.startsWith('voyant.artifact') || name.startsWith('voyant.vector')) return 'ML';
    return 'Other';
}

/* No model catalog exists here on purpose (VOY-UIUX-D-02 · RFP-NF-005): zero
 * model-brand strings on product surfaces. The agent's Model field renders the
 * GOVERNED CONFIG ID only (opaque `model_name`, ID display law) — provider /
 * model-id editing is screen 18's config write surface (O-18), never 07. */


export type {
    AgentDef,
    AgentEvalSummary,
    AgentEvalDetail,
    LiveSession,
    GatewayToolEntry,
    ToolPickerRow,
};

export {
    TOOL_CATEGORIES,
    categoryForTool,
};
