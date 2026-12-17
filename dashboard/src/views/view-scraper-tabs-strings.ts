/**
 * `view-scraper-tabs` strings — Spanish-canonical UI copy keyed by English i18n keys.
 *
 * House law (annex SR-01): UI copy is Spanish-canonical and every string is
 * addressed by an English key so the i18n package can swap lookups later
 * without touching component templates. Adopted into the ONE locale engine
 * (`lib/i18n`) via `registerStringTable` — the `shell-strings.ts` /
 * `tool-map-strings.ts` / `approvals-strings.ts` pattern. The table is
 * es-EC-only: an `en` translation pass over these keys is a documented gap and
 * locale switching falls back to this canonical copy.
 *
 * NOTE: the local helper is imported as `vt`/`vtWith` because this class
 * shadows `t` (template loop variable) in `_renderTemplatesTab`.
 *
 * Untranslated on purpose (technical identifiers): the output FORMAT names
 * (`JSON`/`CSV`/`XLSX`/`Parquet`), the `Cron` schedule token, the `URL` field
 * label, the `Hacker News` site name, `Playwright (JS)`, and the code-sample
 * placeholders (`https://...`, `.class, #id, [attr]`, `.element-loaded`).
 * Emoji glyphs (`🔍`/`🕷️`/`▶`/`🔧`/`📋`/`📥`/`🌐`/`🔄`/`📊`/`📄`/`📗`/`⚡`/`▲`/`▼`/`✕`)
 * and the `—` glyph are kept. The step labels from `_stepLabel(...)` and the
 * action/category/engine ENUM values are data/helpers, not this file's copy.
 */

import { registerStringTable, t as localeT } from '../lib/i18n';

export const viewScraperTabsText: Record<string, string> = {
    // Templates tab
    'scraper.templates.searchAria': 'Buscar plantillas de scraper',
    'scraper.templates.searchPlaceholder': 'Buscar plantillas…',
    'scraper.templates.searchInputAria': 'Buscar plantillas',
    'scraper.templates.all': 'Todo ({count})',
    'scraper.templates.cardAria': 'Plantilla de scraper: {name}',
    'scraper.templates.noDescription': 'Sin descripción',
    'scraper.templates.fields': '{n} campos',
    'scraper.templates.runs': '{n} ejecuciones',
    'scraper.templates.run': '▶ Ejecutar',
    'scraper.templates.loadIntoBuilder': 'Cargar en el constructor',
    'scraper.templates.noMatch': 'Ninguna plantilla coincide con tu búsqueda',

    // Builder tab
    'scraper.builder.namePlaceholder': 'Nombre del flujo…',
    'scraper.builder.export': '📋 Exportar JSON',
    'scraper.builder.import': '📥 Importar JSON',
    'scraper.builder.steps': 'Pasos del flujo',
    'scraper.builder.addStepAria': 'Agregar paso {label}',
    'scraper.builder.browserPreview': 'Vista previa del navegador',
    'scraper.builder.urlPlaceholder': 'Ingresa una URL para la vista previa…',
    'scraper.builder.load': 'Cargar',
    'scraper.builder.enterUrl': 'Ingresa una URL arriba para cargar la vista previa del navegador',
    'scraper.builder.example': 'Ejemplo',
    'scraper.builder.stepsCount': 'Pasos ({count})',
    'scraper.builder.clickSteps': 'Haz clic en los pasos del panel para agregarlos',
    'scraper.builder.moveUp': 'Mover arriba',
    'scraper.builder.moveUpAria': 'Mover paso {n} arriba',
    'scraper.builder.moveDown': 'Mover abajo',
    'scraper.builder.moveDownAria': 'Mover paso {n} abajo',
    'scraper.builder.remove': 'Quitar',
    'scraper.builder.removeAria': 'Quitar paso {n}',
    'scraper.builder.stepConfig': 'Configuración del paso',
    'scraper.builder.selectStep': 'Selecciona un paso para configurar',
    'scraper.builder.output': 'Salida',
    'scraper.output.database': 'Base de datos',
    'scraper.builder.schedule': 'Programación',
    'scraper.schedule.once': 'Una vez',
    'scraper.schedule.hourly': 'Cada hora',
    'scraper.schedule.daily': 'Diario',
    'scraper.schedule.weekly': 'Semanal',
    'scraper.builder.antibot': 'Anti-bot',
    'scraper.antibot.evasion': 'Modo de evasión',
    'scraper.antibot.blockResources': 'Bloquear recursos',
    'scraper.builder.runWorkflow': '▶ Ejecutar flujo',
    'scraper.json.title': 'JSON del flujo',
    'scraper.json.applyImport': 'Aplicar importación',
    'scraper.json.copy': 'Copiar al portapapeles',

    // Step config
    'scraper.step.config': 'Configuración de {label}',
    'scraper.step.cssSelector': 'Selector CSS',
    'scraper.step.autoFill': 'Haz clic en un elemento del navegador para autocompletar',
    'scraper.step.textToEnter': 'Texto a ingresar',
    'scraper.step.textPlaceholder': 'Texto…',
    'scraper.step.scrollTimes': 'Veces a desplazar',
    'scraper.step.direction': 'Dirección',
    'scraper.step.down': 'Abajo',
    'scraper.step.up': 'Arriba',
    'scraper.step.waitMs': 'Espera (ms)',
    'scraper.step.waitForSelector': 'Esperar selector (opcional)',

    // Jobs tab
    'scraper.jobs.allStatuses': 'Todos los estados',
    'scraper.jobs.queued': 'En cola',
    'scraper.jobs.running': 'Ejecutándose',
    'scraper.jobs.succeeded': 'Completado',
    'scraper.jobs.failed': 'Fallido',
    'scraper.jobs.refresh': '🔄 Actualizar',
    'scraper.jobs.loading': 'Cargando trabajos…',
    'scraper.jobs.empty': 'Aún no hay trabajos de scraping. Ejecuta una plantilla para ver trabajos aquí.',
    'scraper.jobs.aria': 'Trabajos de scraper',
    'scraper.col.jobId': 'ID de trabajo',
    'scraper.col.status': 'Estado',
    'scraper.col.pages': 'Páginas',
    'scraper.col.size': 'Tamaño',
    'scraper.col.created': 'Creado',
    'scraper.col.actions': 'Acciones',
    'scraper.jobs.results': '📊 Resultados',

    // Results tab
    'scraper.results.selectJob': 'Seleccionar un trabajo',
    'scraper.results.chooseJob': 'Elige un trabajo para ver resultados…',
    'scraper.results.noUrl': 'sin url',
    'scraper.results.loadJobs': '🔄 Cargar trabajos',
    'scraper.results.selectPrompt': 'Selecciona un trabajo arriba o ejecuta una plantilla para ver los datos extraídos aquí',
    'scraper.results.extracted': 'Datos extraídos',
    'scraper.results.job': 'Trabajo: {id}',
    'scraper.results.switchJob': 'Cambiar trabajo…',
    'scraper.summary.status': 'Estado',
    'scraper.summary.pages': 'Páginas',
    'scraper.summary.size': 'Tamaño',
    'scraper.summary.artifacts': 'Artefactos',
    'scraper.results.exportJson': '📄 Exportar JSON',
    'scraper.results.exportCsv': '📊 Exportar CSV',
    'scraper.results.exportXlsx': '📗 Exportar XLSX',
    'scraper.results.artifacts': 'Artefactos',
    'scraper.results.noData': 'No hay datos extraídos disponibles',
    'scraper.results.col.field': 'Campo',
    'scraper.results.col.value': 'Valor',
    'scraper.results.objectKeys': 'Objeto ({count} claves)',
};

// Adopt into the locale engine at module load (single strings mechanism).
registerStringTable(viewScraperTabsText);

/** Resolve a string key through the locale engine (falls back to the key). */
export function t(key: string): string {
    return localeT(key);
}

/** Resolve with ICU `{token}` interpolation via the locale engine. */
export function tWith(key: string, tokens: Record<string, string | number>): string {
    return localeT(key, tokens);
}
