/**
 * Tool-map strings — Spanish-canonical UI copy keyed by English i18n keys.
 *
 * House law (annex SR-01): UI copy is Spanish-canonical and every string is
 * addressed by an English key so the i18n package can swap lookups later
 * without touching component templates. Adopted into the ONE locale engine
 * (`lib/i18n`) via `registerStringTable` — the `shell-strings.ts` /
 * `approvals-strings.ts` pattern. The table is es-EC-only: an `en`
 * translation pass over these keys is a documented gap and locale switching
 * falls back to this canonical copy.
 *
 * Honesty law: the gap/simulated copy here is PERMANENT — it quotes the annex
 * markers verbatim (RFP-S07 §4 markers 1–4 · RFP-S08 §4 markers 1–3 ·
 * RFP-S24 §4). Nothing in this table ever claims a tool exists, ran, or is
 * billed when the gateway catalog or the backend says otherwise. The chip
 * vocabulary itself (`spec-only · gap` · `simulated` · `deterministic ·
 * zero-LLM` · `unavailable`) comes from `lib/tool-map.ts` CHIP_TEXT — one
 * source, never restated.
 *
 * Affordance labels are the mockup tool-sheet chip copy VERBATIM (the mockup
 * is the visual contract — 07/08/24 `.html`); their Spanish context lives in
 * the `toolmap.note.*` rows.
 */

import { registerStringTable, t as localeT } from '../../lib/i18n';
import { SCHEDULER_CLAUSE, SCHEDULER_GAP } from '../../lib/dataops-api';
import { CHIP_TEXT } from '../../lib/tool-map';

export const toolMapText: Record<string, string> = {
    // Block chrome
    'toolmap.title': 'Herramientas de la pantalla',
    'toolmap.subtitle': 'cada control se mapea 1:1 a una herramienta MCP registrada · sin registro = spec-only · gap · YACHAQ.AI impulsa las mismas herramientas vía J4',
    'toolmap.screenName.07': 'Agents · MCP · Capsules',
    'toolmap.screenName.08': 'CRUCIBLE Evals',
    'toolmap.screenName.24': 'Agent Ops',
    'toolmap.toolName': 'herramienta MCP (nombre real)',

    // Section headers (screen sections)
    'toolmap.section.sheet': 'controles de la pantalla',
    'toolmap.section.agentLane': 'carril del agente (YACHAQ.AI · J4)',
    'toolmap.section.07.lattice': 'Permission lattice · Grant Studio (grants tipados)',
    'toolmap.section.07.catalog': 'Tool catalog · /mcp-gateway',
    'toolmap.section.08.tune': 'Eval → tune + feedback humano (wave-2)',
    'toolmap.section.24.spend': 'Spend ledger · LLM · agent · MCP tool',

    // Chips — the verbatim marker vocabulary (CHIP_TEXT is the one source)
    'toolmap.chip.registered': CHIP_TEXT.registered,
    'toolmap.chip.simulated': CHIP_TEXT.simulated,
    'toolmap.chip.deterministic': CHIP_TEXT.deterministic,
    'toolmap.chip.gap': CHIP_TEXT['spec-only · gap'],
    'toolmap.chip.humanOnly': CHIP_TEXT['solo humano'],
    'toolmap.chip.unavailable': CHIP_TEXT.unavailable,
    'toolmap.registeredNote': 'registrado en GET /mcp-gateway/tools/list — invocable solo por POST /mcp-gateway/tools/call con permiso execute:tool:<name>',
    'toolmap.catalogCount': '{count} tools verificados · GET /mcp-gateway/tools/list',
    'toolmap.catalog82': 'la cifra "82 tools" del registro benchmark queda [unverified] — el marcador 80-vs-82 se mantiene (S21/S24)',
    'toolmap.catalogMismatch': 'spec-only · gap: el payload devuelve {count} nombres ≠ {pin} registrados (07 §9) — el conteo real es el del payload; nunca se ajusta',
    'toolmap.catalogUnavailable': 'spec-only · gap: catálogo del gateway no disponible (GET /mcp-gateway/tools/list) — sin verificación no se afirma registro (AC-07-001: unavailable, nunca un permiso adivinado)',
    'toolmap.invisibles': 'herramientas sin permiso: INVISIBLES — nunca atenuadas ni contadas (AC-07-001) · solo las visibles para este caller',

    // Affordance labels — mockup tool-sheet chips (visual contract, verbatim)
    'toolmap.07.newAgent': 'Nuevo agente',
    'toolmap.07.grantRequest': 'Grant request',
    'toolmap.07.simulate': 'Simular permisos',
    'toolmap.07.breakGlass': 'Break-glass',
    'toolmap.07.revoke': 'Revocar',
    'toolmap.08.runSuite': 'Ejecutar suite',
    'toolmap.08.compareRuns': 'Comparar runs',
    'toolmap.08.newEvaluator': 'Nuevo evaluador',
    'toolmap.08.promoteModel': 'Promover modelo',
    'toolmap.08.exportScorecard': 'Exportar scorecard',
    'toolmap.08.generateSynthetic': 'Generar datos sintéticos',
    'toolmap.08.runTuning': 'Ejecutar tuning',
    'toolmap.24.freezeAgent': 'Freeze agent',
    'toolmap.24.setRateLimit': 'Set rate limit',
    'toolmap.24.editGuardrails': 'Edit guardrails',
    'toolmap.24.openTrace': 'Open trace',
    'toolmap.24.closeAnomaly': 'Close anomaly',
    'toolmap.24.perToolCost': 'costo por tool (línea per-tool del ledger)',

    // Honest gap chips — annex markers (permanent; never softened)
    'toolmap.gap.unregistered': 'spec-only · gap: {name} no aparece en GET /mcp-gateway/tools/list para este caller — sin registro o sin permiso (INVISIBLE) — nunca se finge',
    'toolmap.gap.grantDraft': 'spec-only · gap: voyant.agent.grant.draft sin registrar — el agente redacta el grant request, la decisión es humana (REJECT-SELF · AC-07-003 · AC-AG-003)',
    'toolmap.gap.agentsList': 'spec-only · gap: la lectura de estado de agentes/grants del agente (`agents.list`, RFP-S07 §4) no tiene herramienta MCP registrada — nunca se finge',
    'toolmap.gap.inboxList': 'spec-only · gap: voyant.inbox.list sin registrar — el inbox se lee por la API viva, no por herramienta MCP',
    'toolmap.gap.runSuite': 'spec-only · gap: sin herramienta MCP registrada para ejecutar suites — ejecución platform-side (SuiteRunner · 08 §9); el agente dispara runs solo con write:evals · el gating por schedule es evidencia y el disparo es de 19/22 — ' + SCHEDULER_GAP + ' · ' + SCHEDULER_CLAUSE,
    'toolmap.gap.evalCompare': 'spec-only · gap: voyant.eval.compare sin registrar · compare = composición de UI desde los feeds de métricas de ambos runs, sin endpoint de diff (RFP-S08 §4 marker 2)',
    'toolmap.gap.scorecard': 'spec-only · gap: scorecards/drift/trust sin API viva (RFP-S08 §4 marker 3 · AC-08-007) — donde se computan en cliente van marcados [inferred], nunca series inventadas',
    'toolmap.gap.opsFamily': 'spec-only · gap: familia voyant.ops.* sin registrar — el módulo Agent Ops no tiene backend API (24 §9)',
    'toolmap.gap.opsSpend': 'spec-only · gap: voyant.ops.spend sin registrar · plano spend/rate/guardrail/anomaly sin backend (24 §9) · gasto por tool aún no facturable',
    'toolmap.gap.perToolCost': 'spec-only · gap: gasto por tool aún no facturable',
    // 2026-12-16 RESOLVED (picker half) — the pre-fix record stays on the books:
    // the picker bound the static MCP_TOOLS catalog (07 §10 REQUIRED wiring
    // fix). Now rows = exactly the GET /mcp-gateway/tools/list payload (AC-07-001).
    'toolmap.gap.staticCatalog': '2026-12-16 RESUELTO · picker: las filas salen de GET /mcp-gateway/tools/list (AC-07-001) · [pre-fix] spec-only · gap: el picker usaba la lista estática MCP_TOOLS (07 §10 REQUIRED wiring fix)',
    'toolmap.gap.tune': 'spec-only · gap: tune/feedback/datos sintéticos sin backend (RFP-S08 §4 marker 1 · AC-08-901) — los controles son la UI especificada, nunca funcional',

    // AC-07-001 — Playground bound to the REAL gateway (REQUIRED re-point,
    // RFP-S07-006 · 07 §4 marker 1): discovery = GET /mcp-gateway/tools/list,
    // invocation = POST /mcp-gateway/tools/call. Fail-closed on deny/timeout —
    // never a guessed tool result. (AC-07-001 = "renders exactly
    // GET /mcp-gateway/tools/list" — the fail-closed criterion; the pre-fix
    // text attributed it to AC-07-003 (REJECT-SELF) — 07 §5 traceability.)
    'toolmap.playground.bound': 'bound al gateway real · GET /mcp-gateway/tools/list · POST /mcp-gateway/tools/call (RFP-S07-006 · AC-07-001)',
    'toolmap.playground.failClosed': 'sin resultado de herramienta — el gateway denegó o no respondió; nunca un resultado adivinado (AC-07-001 · fail-closed card con motivo + retry)',
    'toolmap.playground.retry': 'reintentar',
    'toolmap.playground.denied': 'denegado por el gateway',
    'toolmap.playground.unreachable': 'gateway no disponible',
    'toolmap.playground.requiredPermission': 'permiso requerido',
    'toolmap.playground.receipt': 'recibo',

    // D-02 / O-18 — the agent's Model field = governed config id only
    // (VOY-UIUX-D-02 · RFP-NF-005 · CR4-web-data-suite:142). The label is the
    // verbatim law string (RFP-S18-013): every LLM-dependent label reads
    // `LLM (configurable, System Settings)`. Provider/model-id editing is
    // screen 18's config write surface (O-18 — `/v1/llm`, role = System);
    // screen 07 never picks a default and never hosts a provider write surface.
    'toolmap.configHome.llmLabel': 'LLM (configurable, System Settings)',
    'toolmap.configHome.noConfig': 'no configurado',
    'toolmap.configHome.homeChip': 'config home: System Settings (18)',
    'toolmap.configHome.note': 'config id opaco persistido tal cual (model_name) · editar provider/model es config de System Settings (18 · O-18) — superficie de escritura /v1/llm (role = System · receipts); screen 07 nunca elige un default',

    // Permanent simulated / zero-LLM badges (RFP-S07 §4 marker 2, verbatim)
    'toolmap.sim.skillExecute': 'simulated · skill.execute hace eco de la configuración (echo of config · 07 §4 marker 2)',
    'toolmap.sim.aiDeterministic': 'deterministic keyword scoring · zero LLM (07 §4 marker 2) — nunca IA en vivo',

    // Human-only affordance notes (Spanish context under the mockup label)
    'toolmap.note.agentDrafts': 'control humano — el agente redacta propuestas por el rail, nunca crea ni se auto-aprueba (REJECT-SELF · AC-07-003 · AC-AG-003)',
    'toolmap.note.dualApproval': 'solo humano · doble aprobación (segundo humano distinto) · expiración forzada (AC-07-003 · AC-07-007)',
    'toolmap.note.revokeTyped': 'solo humano · confirmación tipada + recibo antes/después (AC-07-002 · O-13 → ledger 15)',
    'toolmap.note.grantTyped': 'grant explícito, tipado, con scope y expiración — el toggle es humano (AC-07-011); jamás implícito',
    'toolmap.note.registerEvaluator': 'solo humano · autoría de scorers — register_evaluator es una API de registro Python, no una herramienta MCP; sin claves de scorer inventadas (AC-08-906)',
    'toolmap.note.rejectSelfPromote': 'solo humano · REJECT-SELF — la promoción de etapa la decide un humano (AC-08-903)',
    'toolmap.note.agentProposesOnly': 'solo humano · el agente lee y propone (vía 14 `policy_change`), jamás aplica (AC-24-008)',
    'toolmap.note.ownGuardrails': 'solo humano · el agente jamás edita sus propias guardrails (REJECT-SELF ×2 · AC-24-008)',
    'toolmap.note.closeAnomaly': 'solo humano · cierre con confirmación tipada; el agente que la detectó jamás la cierra (G-13 · AC-24-005/008)',
};

// Adopt into the locale engine at module load (single strings mechanism).
registerStringTable(toolMapText);

/** Resolve a string key through the locale engine (falls back to the key). */
export function t(key: string): string {
    return localeT(key);
}

/** Resolve with ICU `{token}` interpolation via the locale engine. */
export function tWith(key: string, tokens: Record<string, string>): string {
    return localeT(key, tokens);
}
