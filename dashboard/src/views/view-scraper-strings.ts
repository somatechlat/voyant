/**
 * `view-scraper` M4 strings — Spanish-canonical UI copy keyed by English i18n keys.
 *
 * House law (annex SR-01): every user-visible string resolves through the ONE
 * locale engine (`lib/i18n`) — this table is adopted via `registerStringTable`
 * exactly like `view-scraper-tabs-strings.ts` (the `shell-strings.ts` /
 * `tool-map-strings.ts` / `approvals-strings.ts` pattern). The table is
 * es-EC-only: an `en` translation pass over these keys is a documented gap and
 * locale switching falls back to this canonical copy.
 *
 * Honesty vocabulary is PERMANENT and rendered verbatim (RFP-00 law 7):
 *   `spec-only · gap` · `no configurado` · fail-closed reasons ·
 *   the scheduler FLIP line `implementado · runner en repo (SchedulerRunner.tick ·
 *   exactamente-una vez vía ScheduleFiring)` + its clause
 *   `target: Kestra via PKG-W1 adapter (not shipped)` (PLAN-M4-01 lead ruling —
 *   this replaces the old `spec-only · gap: scheduler not implemented
 *   (storage-only)` line, which must NOT be softened or re-worded).
 *
 * Untranslated on purpose (technical identifiers): the `Cron` token, `URL`,
 * `JSON`/`CSV`, cron examples (`0 3 * * *`), provenance lane ids
 * (`intent engine (LLM-planned)` / `deterministic generator (zero LLM)`), the
 * `enable_approval` enum values, the `—` glyph, and the verbatim clause lines.
 */

import { registerStringTable, t as localeT } from '../lib/i18n';

export const viewScraperText: Record<string, string> = {
    // ── Console shell (06 header + tab strip) ──────────────────────────────
    'scraper.title': 'Motor de extracción web',
    'scraper.subtitle': '{templates} plantillas · {categories} categorías · extracción visual web',
    'scraper.tabs.aria': 'Secciones del scraper',
    'scraper.tab.hub': 'Hub',
    'scraper.tab.templates': 'Plantillas',
    'scraper.tab.builder': 'Constructor',
    'scraper.tab.jobs': 'Trabajos',
    'scraper.tab.runs': 'Ejecuciones',
    'scraper.tab.schedules': 'Programaciones',
    'scraper.tab.results': 'Resultados',
    'scraper.loading': 'Cargando…',

    // ── Hub (06 + 06a) ─────────────────────────────────────────────────────
    'scraper.hub.hero.pill': 'plantillas en un clic · ejecuciones de agente aprobadas por humanos',
    'scraper.hub.hero.title': 'DATOS WEB PARA HUMANOS Y AGENTES',
    'scraper.hub.hero.lede': 'Datos web limpios y estructurados para tus equipos y tus agentes — plantillas validadas en un clic, o un flujo redactado por agente que un humano aprueba antes de ejecutarse.',
    'scraper.hub.chip.prices': 'Recopilar precios de productos',
    'scraper.hub.chip.leads': 'Recopilar contactos comerciales',
    'scraper.hub.chip.serp': 'Monitorear posiciones SERP',
    'scraper.hub.chip.docs': 'Extraer documentos y PDF',
    'scraper.hub.chip.browse': '¿No estás seguro? Explora plantillas',
    'scraper.hub.kpi.rowsToday': 'Filas extraídas hoy',
    'scraper.hub.kpi.running': 'Trabajos en ejecución',
    'scraper.hub.kpi.successRate': 'Tasa de éxito',
    'scraper.hub.kpi.templates': 'Plantillas',
    'scraper.hub.kpi.noFeed': 'no configurado',
    'scraper.hub.kpi.fromFeed': 'del feed en vivo · sin derivación en cliente',
    'scraper.hub.kpi.drill': 'Ver detalle en Ejecuciones',
    'scraper.hub.pillar.agent': 'AGENTE WEB',
    'scraper.hub.pillar.agentBody': 'Describe lo que necesitas en lenguaje natural, o construye visualmente — un solo arnés para ambos.',
    'scraper.hub.pillar.agentCta': 'Ver agente',
    'scraper.hub.pillar.stealth': 'NAVEGADORES STEALTH',
    'scraper.hub.pillar.stealthBody': 'Proxies, fingerprints y evasión: superficies solo humanas (PLAN-M4-03) — sin conexión a backend.',
    'scraper.hub.pillar.stealthCta': 'Postura stealth',
    'scraper.hub.pillar.cloud': 'ESCALADO EN LA NUBE',
    'scraper.hub.pillar.cloudBody': 'Ejecuciones paralelas 24/7 y programaciones recurrentes — las ejecuciones no asistidas pasan por la puerta de aprobación (J4).',
    'scraper.hub.pillar.cloudCta': 'Programaciones',
    'scraper.hub.assets.eyebrow': 'Comienza con activos gobernados',
    'scraper.hub.assets.templates': 'Galería de plantillas',
    'scraper.hub.assets.templatesSub': '{n} plantillas validadas · categorías del feed en vivo',
    'scraper.hub.assets.builder': 'Constructor visual de flujos',
    'scraper.hub.assets.builderSub': 'Pasos tipados con alcance de ejecución honesto · autoridad de guardado (O-37)',
    'scraper.hub.assets.runs': 'Evidencia de ejecuciones',
    'scraper.hub.assets.runsSub': 'Estado ScrapeRun real · auditoría en vivo · recibos',
    'scraper.hub.assets.schedules': 'Programaciones y disparos',
    'scraper.hub.assets.schedulesSub': 'Cron real · ledger de disparos exactamente-una vez',
    'scraper.hub.stealth.label': 'Superficies stealth',
    'scraper.hub.captcha.absent': 'ausente por diseño',
    'scraper.hub.agent.autonomous': 'spec-only · [unverified]',

    // ── Scheduler honesty (FLIP — PLAN-M4-01) ──────────────────────────────
    'scraper.scheduler.implemented': 'implementado · runner en repo (SchedulerRunner.tick · exactamente-una vez vía ScheduleFiring)',
    'scraper.scheduler.kestraClause': 'target: Kestra via PKG-W1 adapter (not shipped)',
    'scraper.scheduler.disabledOnCreate': 'flows created disabled: true · trigger-enable = approval item',
    'scraper.scheduler.nextRun': 'Próxima ejecución',
    'scraper.scheduler.noNextRun': '—',

    // ── Honesty vocabulary (verbatim, permanent) ───────────────────────────
    'scraper.gap.specOnly': 'spec-only · gap',
    'scraper.gap.notConfigured': 'no configurado',
    'scraper.gap.humanOnly': 'solo humano',

    // ── Runs (06 + 06e) ────────────────────────────────────────────────────
    'scraper.runs.title': 'Ejecuciones',
    'scraper.runs.subtitle': 'Registros ScrapeRun reales de /scraper/v2/runs · sin datos fabricados',
    'scraper.runs.col.run': 'Ejecución',
    'scraper.runs.col.task': 'Tarea',
    'scraper.runs.col.status': 'Estado',
    'scraper.runs.col.rows': 'Filas',
    'scraper.runs.col.duration': 'Duración',
    'scraper.runs.col.trace': 'Trazabilidad',
    'scraper.runs.col.started': 'Inicio',
    'scraper.runs.inspect': 'Inspeccionar',
    'scraper.runs.retry': 'Reintentar como nueva ejecución',
    'scraper.runs.retryNote': 'nuevo recibo · nunca un reintento silencioso',
    'scraper.runs.receipt': 'Recibo',
    'scraper.runs.exportEvidence': 'Exportar evidencia',
    'scraper.runs.empty': 'Aún no hay ejecuciones registradas.',
    'scraper.runs.state.queued': 'en cola',
    'scraper.runs.state.running': 'ejecutándose',
    'scraper.runs.state.succeeded': 'completado',
    'scraper.runs.state.failed': 'fallido',
    'scraper.runs.state.cancelled': 'cancelado',
    'scraper.runs.state.timeout': 'tiempo agotado',
    'scraper.runs.audit': 'Auditoría en vivo',
    'scraper.runs.auditEmpty': 'Sin pasos de auditoría para esta ejecución.',

    // ── Schedules (06 + 06e) ───────────────────────────────────────────────
    'scraper.schedules.title': 'Programaciones',
    'scraper.schedules.subtitle': 'CRUD en vivo de /scraper/v2/schedules · el disparo real está en el runner',
    'scraper.schedules.new': 'Nueva programación',
    'scraper.schedules.edit': 'Editar',
    'scraper.schedules.delete': 'Eliminar',
    'scraper.schedules.pauseAll': 'Pausar todas las programaciones',
    'scraper.schedules.col.schedule': 'Programación',
    'scraper.schedules.col.cron': 'Cron',
    'scraper.schedules.col.tz': 'Zona horaria',
    'scraper.schedules.col.enabled': 'Habilitada',
    'scraper.schedules.col.nextRun': 'Próxima ejecución',
    'scraper.schedules.col.approval': 'Habilitación',
    'scraper.schedules.empty': 'Aún no hay programaciones registradas.',
    'scraper.schedules.form.title': 'Formulario de programación',
    'scraper.schedules.form.target': 'Destino (tarea / trabajo)',
    'scraper.schedules.form.targetHelp': 'La programación se ata a un ScrapeRun/ScrapeJob existente — nunca a un destino inventado.',
    'scraper.schedules.form.cron': 'Cron',
    'scraper.schedules.form.cronPlaceholder': '0 3 * * *',
    'scraper.schedules.form.timezone': 'Zona horaria',
    'scraper.schedules.form.export': 'Destino de exportación',
    'scraper.schedules.form.exportHelp': 'registros de configuración de /scraper/v2/exports · la ejecución es el contrato de 21 (O-31)',
    'scraper.schedules.form.enable': 'Habilitar disparo',
    'scraper.schedules.form.enableHelp': 'trigger-enable = approval item (14) — nunca habilitación instantánea',
    'scraper.schedules.form.submit': 'Guardar programación',
    'scraper.schedules.form.save': 'Guardar cambios',
    'scraper.schedules.enableRequest': 'Solicitar habilitación (aprobación humana)',
    'scraper.schedules.disable': 'Deshabilitar',
    'scraper.schedules.approval.none': 'sin solicitud de habilitación',
    'scraper.schedules.approval.pending': 'aprobación pendiente (14)',
    'scraper.schedules.approval.approved': 'habilitado por aprobación humana',
    'scraper.schedules.approval.rejected': 'rechazado · nunca habilitado',
    'scraper.schedules.firings': 'Disparos',
    'scraper.schedules.firings.title': 'Ledger de disparos',
    'scraper.schedules.firings.col.slot': 'Slot (UTC)',
    'scraper.schedules.firings.col.status': 'Estado',
    'scraper.schedules.firings.col.firedAt': 'Ejecutado en',
    'scraper.schedules.firings.col.run': 'Ejecución',
    'scraper.schedules.firings.col.job': 'Trabajo',
    'scraper.schedules.firings.empty': 'Sin disparos registrados para esta programación.',
    'scraper.schedules.created': 'Programación guardada · {id}',
    'scraper.schedules.enableRefused': 'La habilitación requiere aprobación humana (14) — la programación permanece deshabilitada hasta el grant.',

    // ── Templates / builder honesty (06/06b/06d §4) ────────────────────────
    'scraper.templates.validateNow': 'Validar ahora',
    'scraper.templates.preview': 'Vista previa',
    'scraper.templates.editWorkflow': 'Editar workflow → 06d',
    'scraper.templates.publish': 'Publicar',
    'scraper.templates.publishPending': 'pending-approval · cola 14',
    'scraper.templates.publishQueue': 'Abrir cola de aprobaciones',
    'scraper.templates.emptyTitle': 'El catálogo está vacío en esta instalación',
    'scraper.templates.emptyBody': 'La galería nunca fabrica plantillas: las 52 definiciones preconstruidas existen como código, no hay comando de siembra y la tabla está vacía hasta poblarla.',
    'scraper.templates.crudGap': 'crear / editar / eliminar plantilla no tienen superficie REST — el camino documentado es la herramienta MCP',
    'scraper.builder.save': 'Guardar workflow',
    'scraper.builder.saved': 'Workflow guardado · {id}',
    'scraper.builder.saveFailed': 'No se pudo guardar el workflow — {reason}',
    'scraper.builder.validate': 'Validar workflow',
    'scraper.builder.validateOk': 'validate OK',
    'scraper.builder.validateFail': 'validate falló',
    'scraper.builder.runDraft': 'Ejecutar borrador',
    'scraper.builder.runGate': 'Run draft exige aprobación humana (J4)',
    'scraper.builder.scopeStored': 'guardado (no se ejecuta hoy)',
    'scraper.builder.scopeExecutes': 'ejecuta hoy',
    'scraper.builder.exportClipboard': 'Export JSON es clipboard-only hoy',
    'scraper.builder.importTitle': 'Importar JSON',
    'scraper.jobs.cancel': 'Cancelar trabajo',
    'scraper.jobs.cancelled': 'Trabajo cancelado · {id}',

    // ── Web Agent workspace (06c) ──────────────────────────────────────────
    'scraper.agent.title': 'Agente web',
    'scraper.agent.tabs.aria': 'Secciones del agente web',
    'scraper.agent.statement': '¿Qué resultado necesitas?',
    'scraper.agent.statementPlaceholder': 'Rastrea los precios de la competencia en estas 3 páginas cada semana y avísame si cambian más del 5%',
    'scraper.agent.newTask': '+ Nueva tarea',
    'scraper.agent.generatePlan': 'Generar plan',
    'scraper.agent.plan': 'Plan del agente',
    'scraper.agent.workflow': 'Flujo propuesto (pasos tipados)',
    'scraper.agent.checks': 'CHECKS',
    'scraper.agent.evidence': 'Evidencia',
    'scraper.agent.decision.approve': 'Aprobar y ejecutar',
    'scraper.agent.decision.amend': 'Enmendar',
    'scraper.agent.decision.reject': 'Rechazar',
    'scraper.agent.rejectSelf': 'REJECT-SELF: quien solicita nunca aprueba su propia solicitud (AC-AG-003)',
    'scraper.agent.laneChip': 'carril de procedencia',
    'scraper.agent.lane.intent': 'intent engine (LLM-planned)',
    'scraper.agent.lane.deterministic': 'deterministic generator (zero LLM)',
    'scraper.agent.lane.modelNote': 'LLM (configurable, System Settings)',
    'scraper.agent.planEmpty': 'Describe el resultado — el plan regresa auditable.',
    'scraper.agent.planLoading': 'redactando plan…',
    'scraper.agent.planFailed': 'El motor de intención falló — nunca un borrador vacío presentado como éxito.',
    'scraper.agent.retry': 'Reintentar (nuevo intento = nuevo recibo)',
    'scraper.agent.check.validate': 'validación',
    'scraper.agent.check.robots': 'robots.txt respetado',
    'scraper.agent.check.cost': 'estimación de costo',
    'scraper.agent.check.costNoHistory': 'no history',
    'scraper.agent.check.blast': 'radio de impacto',
    'scraper.agent.check.unattended': 'agenda no asistida → aprobación requerida (J4)',
    'scraper.agent.check.schedule': 'programación',
    'scraper.agent.credentials': 'Vincular credenciales',
    'scraper.agent.credentialsHuman': 'Vinculación de credenciales: solo humano (09 §6) — los valores nunca se muestran ni se delegan al agente.',
    'scraper.agent.registerSchedule': 'Registrar programación',
    'scraper.agent.exportDraft': 'Export JSON',
    'scraper.agent.editWorkflow': 'Editar workflow → 06d',
    'scraper.agent.useTemplate': 'Usar plantilla → 06b',
    'scraper.agent.cancelRun': 'Cancelar ejecución',
    'scraper.agent.draftLabel': 'borrador tipado',
    'scraper.agent.stepScopeHint': 'cada fila muestra su alcance de ejecución: ejecuta hoy vs guardado (no se ejecuta hoy)',

    // ── Detail panel (template run surface — 06 §4 `+ New Run`) ────────────
    'scraper.detail.noDescription': 'Sin descripción',
    'scraper.detail.runs': 'Ejecuciones',
    'scraper.detail.success': 'Éxito',
    'scraper.detail.fields': 'Campos',
    'scraper.detail.workflow': 'Flujo',
    'scraper.detail.parameters': 'Parámetros',
    'scraper.detail.run': '▶ Ejecutar',
    'scraper.detail.running': 'Extrayendo…',
    'scraper.detail.results': 'Resultados',
    'scraper.detail.status': 'Estado',
    'scraper.detail.pages': 'Páginas',
    'scraper.detail.size': 'Tamaño',
    'scraper.detail.job': 'Trabajo',
    'scraper.detail.steps': 'Pasos de ejecución',
    'scraper.detail.viewFull': 'Ver resultados completos',
    'scraper.detail.placeholder': 'Ingresa un valor…',
    'scraper.detail.liveProgress': 'Progreso en vivo',
    'scraper.detail.preview': 'Vista previa (solo lectura)',
    'scraper.detail.previewFailed': 'Vista previa no disponible — {reason}',
    'scraper.detail.title': 'Ejecutar plantilla',
};

// Adopt into the locale engine at module load (single strings mechanism).
registerStringTable(viewScraperText);

/** Resolve a string key through the locale engine (falls back to the key). */
export function t(key: string): string {
    return localeT(key);
}

/** Resolve with ICU `{token}` interpolation via the locale engine. */
export function tWith(key: string, tokens: Record<string, string | number>): string {
    return localeT(key, tokens);
}

/** The verbatim scheduler FLIP line (PLAN-M4-01) — never re-worded. */
export function schedulerFlipLine(): string {
    return t('scraper.scheduler.implemented');
}

/** The verbatim Kestra clause that travels with the flip. */
export function schedulerClauseLine(): string {
    return t('scraper.scheduler.kestraClause');
}
