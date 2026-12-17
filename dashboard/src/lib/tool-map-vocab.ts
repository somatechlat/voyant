/**
 * Tool-map vocabulary — PLAN-M3-01 (extracted from `tool-map.ts` to honour the
 * ≤650-line rule; `tool-map.ts` re-exports this module, so the public surface
 * is unchanged). Pure constants and types: the honest chip vocabulary, the
 * simulated/zero-LLM behaviour table, the pinned catalog size and the
 * affordance row shape. No DOM, no fetch, no lit, no imports.
 */

/** Pinned catalog size — `80 tools verificados` (`live`, 07 §9). */
export const REGISTERED_TOOL_COUNT_PIN = 80;

/** The benchmark-register figure kept visible as `[unverified]` (RFP-S24 §4). */
export const BENCHMARK_TOOL_COUNT_UNVERIFIED = 82;

/** Screens in this milestone's frontend half. */
export type ToolScreenId = '07' | '08' | '24';

/** Which lane drives the affordance (VOY-UIUX-D-01 dual-drive). */
export type ToolLane = 'agent-tool' | 'human-only';

/**
 * Sheet = mockup tool-sheet chip; panel = a screen panel's tool rows
 * (grant lattice · tool catalog · spend ledger · tune); agent-lane = the
 * agent chat tool card / DUAL-DRIVE band.
 */
export type ToolGroup = 'sheet' | 'panel' | 'agent-lane';

/**
 * The honest chip STATE vocabulary — this is what `data-tool-state` /
 * `data-tool-name-state` carry and what tests assert. `spec-only · gap`,
 * `simulated`, `deterministic`, `unavailable` resolve to the verbatim annex
 * markers (RFP-S07 §4 markers 1/2/4 · RFP-S08 §4 · RFP-S24 §4) and must never
 * soften; `registered` / `solo humano` are the Spanish-canonical states.
 */
export type ToolChipKind =
    | 'registered'
    | 'simulated'
    | 'deterministic'
    | 'spec-only · gap'
    | 'solo humano'
    | 'unavailable';

/** The rendered chip text per state (markers verbatim, never softened). */
export const CHIP_TEXT: Record<ToolChipKind, string> = {
    registered: 'registrado',
    simulated: 'simulated',
    deterministic: 'deterministic · zero-LLM',
    'spec-only · gap': 'spec-only · gap',
    'solo humano': 'solo humano',
    unavailable: 'unavailable',
};

/**
 * Registered-but-NOT-live behaviours — the permanent 07 §4 marker-2 badges:
 * `skill.execute` = `simulated` (`echo` of config); `ai.generate|match` =
 * deterministic keyword scoring · zero LLM — never rendered as live AI.
 */
export const SIMULATED_TOOL_BEHAVIOUR: Record<string, 'simulated' | 'deterministic'> = {
    'voyant.scraper.skill.execute': 'simulated',
    'voyant.scraper.ai.generate': 'deterministic',
    'voyant.scraper.ai.match': 'deterministic',
};

export interface ToolAffordance {
    /** Stable id for tests and `data-tool-affordance`. */
    id: string;
    screen: ToolScreenId;
    group: ToolGroup;
    /** i18n key for the section header (screen section). */
    sectionKey: string;
    /** i18n key for the canonical label (mockup copy, verbatim). */
    labelKey: string;
    /** Render the mapped tool name itself as the row label. */
    labelFromTool?: boolean;
    /**
     * The MCP tool name this affordance maps to — exactly as named by the
     * mockup or the annex. `null` means NO registered tool exists for it.
     */
    tool: string | null;
    lane: ToolLane;
    /** Binding acceptance criteria (annex registers). Empty ⇒ no annex AC text
     * covers this affordance (the register is closed) — see `source`/`noteKey`. */
    ac: string;
    /**
     * Permanent gap: the chip is `spec-only · gap` regardless of registration
     * (the annex says the capability has no tool / no backend / no endpoint —
     * registering a name would not make the gap close).
     */
    permanentGap?: boolean;
    /** Strings-table key carrying the canonical gap / honesty copy for this row. */
    gapKey?: string;
    /** Strings-table key for the human-facing note (rendered under the row). */
    noteKey?: string;
    /** Where the mapping comes from (annex/mockup quote anchor). */
    source: string;
}
