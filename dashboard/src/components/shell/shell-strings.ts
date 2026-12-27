/**
 * Shell chrome strings — Spanish-canonical UI copy keyed by English i18n keys.
 *
 * House law: UI copy is Spanish-canonical (annex SR-01) and every string is
 * addressed by an English key so the i18n package can swap lookups later
 * without touching component templates. Chord glyphs (⌘ ⇧ ⌥ ⌃ Esc) are never
 * translated (SR-14).
 *
 * Reconciliation (M0): this table is now ADOPTED into the ONE locale engine
 * (`lib/i18n`) via `registerStringTable` — lookups, ICU `{token}` interpolation
 * and locale switching all run through it, so there is a single strings
 * mechanism. The table itself is es-EC-only: an `en` translation pass over
 * these keys is a documented gap, and locale switching falls back to this
 * canonical copy for shell surfaces until it lands.
 */

import { registerStringTable, t as localeT } from '../../lib/i18n';

export const shellText: Record<string, string> = {
    // Skip link + topbar
    'shell.skip.toCanvas': 'Saltar al lienzo del objeto',
    'shell.topbar.title': 'Consola de operaciones',
    'shell.topbar.menu': 'Menú',
    'shell.topbar.inspector': 'Inspector',
    'shell.topbar.agent': 'YACHAQ.AI',
    'shell.topbar.inbox': 'Inbox',
    'shell.topbar.palette': 'Buscar o comando…',
    'shell.topbar.paletteLabel': 'Abrir la paleta de comandos (⌘K)',

    // Pane state
    'shell.pane.show': 'Mostrar',
    'shell.pane.hide': 'Ocultar',

    // Detail pane (inspector)
    'shell.detail.title': 'Estado del sistema',
    'shell.detail.system': 'Servicios',
    'shell.detail.readiness': 'Sonda de preparación (/ready)',
    'shell.detail.session': 'Sesión',
    'shell.detail.env': 'Entorno',
    'shell.detail.keymap': 'Mapa de teclado',
    'shell.detail.keymapNote': 'pistas traducibles · glifos de acordes nunca se traducen (SR-14)',
    'shell.detail.tenant': 'tenant',
    'shell.detail.user': 'usuario',
    'shell.detail.roles': 'roles',
    'shell.detail.theme': 'tema (data-theme)',
    'shell.detail.locale': 'idioma (lang)',
    'shell.detail.routes': 'rutas',
    'shell.detail.routesValue': '26 · deep-linkables',
    'shell.detail.unavailable': 'unavailable',
    'shell.detail.readinessGap': 'spec-only · gap: sonda /ready expuesta solo en el servidor — sin exposición en el proxy del panel',
    'shell.detail.singleMap': 'un solo mapa activo (registrado en dashboard/src/lib/keyboard.ts)',
    'shell.detail.forwardIAGap': 'spec-only · gap: reasignación ⌘1…⌘5 a la IA curada hasta M-2 — se lista solo el mapa activo',

    // Inbox pane
    'shell.inbox.title': 'Inbox',
    'shell.inbox.subtitle': 'necesita tu decisión · actualizaciones y recibos · el agente lee el mismo inbox',
    'shell.inbox.needsYou': 'Necesita tu decisión',
    'shell.inbox.updates': 'Actualizaciones y recibos',
    'shell.inbox.approve': 'Aprobar',
    'shell.inbox.reject': 'Rechazar',
    'shell.inbox.open': 'Abrir',
    'shell.inbox.openApprovals': 'Abrir en Aprobaciones',
    'shell.inbox.rejectReason': 'Motivo del rechazo (opcional)',
    'shell.inbox.confirmReject': 'Confirmar rechazo',
    'shell.inbox.cancel': 'Cancelar',
    'shell.inbox.emptyNeedsYou': 'Sin decisiones pendientes',
    'shell.inbox.emptyUpdates': 'Sin actualizaciones',
    'shell.inbox.rejectSelfNote': 'REJECT-SELF: «Aprobar» oculto para quien solicita (veredicto del servidor can_decide) · el servicio rechaza la autoaprobación con recibo de negación (T-05)',
    'shell.inbox.tipoPendiente': 'tipo pendiente',
    'shell.inbox.blocked.self_request': 'REJECT-SELF · quien solicita no decide su propia solicitud — controles ocultos (veredicto del servidor)',
    'shell.inbox.blocked.no_write_approvals': 'sin permiso write:approvals — controles ocultos (veredicto del servidor)',
    'shell.inbox.blocked.not_pending': 'la solicitud ya está resuelta — sin controles (veredicto del servidor)',
    'shell.inbox.blocked.identity_unverified': 'identidad no verificada — controles ocultos (veredicto del servidor)',
    'shell.inbox.blocked.verdict-missing': 'spec-only · gap: falta el campo esperado `can_decide` — la consola nunca re-deriva el veredicto',
    'shell.inbox.blocked.blocked-unspecified': 'el servidor bloqueó la decisión sin un motivo reconocible — controles ocultos',
    'shell.inbox.refresh': 'Actualizar',
    'shell.inbox.unread': 'sin leer',

    // Tool sheet
    'shell.sheet.title': 'Herramientas',
    'shell.sheet.screen': 'controles de esta pantalla · el agente conduce las mismas herramientas',
    'shell.sheet.openInbox': 'Abrir inbox',
    'shell.sheet.systemStatus': 'Estado del sistema',
    'shell.sheet.copyTenant': 'Copiar X-Tenant-ID',
    'shell.sheet.copyTenantDone': 'X-Tenant-ID copiado',
    'shell.sheet.keymap': 'Mapa de teclado',
    'shell.sheet.focusAgent': 'Enfocar agente',
    'shell.sheet.themeGap': 'Cambiar tema · spec-only · gap: plano de tema/idioma aún no instalado',
    'shell.sheet.localeGap': 'Cambiar idioma · spec-only · gap: plano de tema/idioma aún no instalado',

    // Agent window / fab
    'shell.agent.subtitle': 'planifica aquí · la ejecución gobernada pasa por Aprobaciones · LLM (configurable, System Settings)',
    'shell.agent.tools': 'Herramientas (MCP)',
    'shell.agent.toolsNote': 'el conjunto exacto de GET /mcp-gateway/tools/list · sin permiso = invisible (fail-closed)',
    'shell.agent.composer': 'Pide, propón o corrige — el agente opera con gobernanza…',
    'shell.agent.send': 'Enviar',
    'shell.agent.minimize': 'Minimizar',
    'shell.agent.maximize': 'Maximizar',
    'shell.agent.close': 'Cerrar',
    'shell.agent.you': 'TÚ',
    'shell.agent.agentMark': 'agente · propuesta',
    'shell.agent.planUnavailable': 'Plan no disponible',
    'shell.agent.intentDown': 'el motor de intención no está disponible',
    'shell.agent.empty': 'Sin misión en curso — pregunta o abre el panel operativo',
    'shell.agent.confidence': 'confianza',
    'shell.agent.assumptions': 'supuestos',
    // AC-00-012 lane exclusions — visible fail-closed marking
    'shell.agent.excludedTitle': 'Acciones excluidas del agente',
    'shell.agent.excludedMark': 'Excluido · No disponible para el agente — solo solicitud → aprobación',
    'shell.agent.approvalRoute': 'Acción propuesta por el agente — enrutada a aprobación (nunca auto-ejecutada)',

    // Help overlay (the ONE active map)
    'shell.help.title': 'Atajos de teclado',
    'shell.help.note': 'un solo mapa activo · glifos de acordes nunca se traducen (SR-14)',
    'shell.help.close': 'Cerrar',

    // Palette
    'palette.title': 'Paleta de comandos',
    'palette.placeholder': 'Buscar o comando…',
    'palette.group.navigate': 'Navegar',
    'palette.group.objects': 'Objetos',
    'palette.group.commands': 'Comandos',
    'palette.cmd.approvals': 'Abrir Aprobaciones',
    'palette.cmd.missionControl': 'Abrir el panel operativo (Mission Control)',
    'palette.cmd.missionControlHint': 'spec-only · gap · pantalla 01 sin ruta propia → /admin',
    'palette.objects.note': 'búsqueda semántica · POST /v1/search/query (la tabla de anexos cita GET — el servicio real es POST)',
    'palette.objects.unavailable': 'objetos: búsqueda no disponible',
    'palette.empty': 'Sin coincidencias',
    'palette.close': 'Cerrar',
    'palette.hint': '↑ ↓ para moverte · Enter para ejecutar · Esc para cerrar',

    // Freeze typed confirmation
    'freeze.title': 'Congelar todos los agentes',
    'freeze.ownership': 'Lanzador del ÚNICO comando de congelación (pantalla 01 · O-01) — esta pantalla no contiene la máquina de estados de congelación',
    'freeze.phraseLabel': 'Confirmación escrita — nunca un solo golpe',
    'freeze.placeholder': 'FREEZE <tenant-id>',
    'freeze.confirm': 'Confirmar congelación',
    'freeze.cancel': 'Cancelar',
    'freeze.tenantGap': 'spec-only · gap: tenant id no disponible en la sesión',
    'freeze.issued': 'Comando emitido',
    'freeze.transactionGap': 'spec-only · gap: la transacción global de congelación (G4) no está implementada — sin ejecución; los recibos frozen-before/frozen-after viven en la pantalla 01',
    'freeze.agentNote': 'el carril del agente nunca presenta congelación como acción propia (AC-00-012)',
};

// Adopt into the locale engine at module load (single strings mechanism).
registerStringTable(shellText);

/** Resolve a string key through the locale engine (falls back to the key). */
export function t(key: string): string {
    return localeT(key);
}

/** Resolve with ICU `{token}` interpolation via the locale engine. */
export function tWith(key: string, tokens: Record<string, string>): string {
    return localeT(key, tokens);
}
