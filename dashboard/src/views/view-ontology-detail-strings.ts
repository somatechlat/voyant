/**
 * `view-ontology-detail` strings — Spanish-canonical UI copy keyed by English i18n keys.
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
 * shadows `t` (loop + detail variables) in several methods.
 *
 * Untranslated on purpose (technical identifiers): the `v` version prefix, the
 * `→`/`←`/`…`/`✓`/`—`/`✕`/emoji glyphs (`📦`/`✏️`/`⚡`/`💻`/`🗑️`/`▶️`/`🔍`/`🔗`),
 * the `AND`/`OR` filter operators and `FILTER_OPERATORS` values, the bare `ID` /
 * `Tenant` field labels and the data-table `ID` column, and the `status`/
 * `language` ENUM values rendered as data. (The `Tenant ID` / `Object ID` field
 * labels ARE translated to `ID de tenant` / `ID de objeto`.)
 */

import { registerStringTable, t as localeT } from '../lib/i18n';

export const viewOntologyDetailText: Record<string, string> = {
    // Detail panel tabs
    'onto.tab.overview': 'Resumen',
    'onto.tab.actions': 'Acciones',
    'onto.tab.functions': 'Funciones',

    // Type detail
    'onto.detail.noDescription': 'Sin descripción',
    'onto.stat.properties': 'Propiedades',
    'onto.stat.instances': 'Instancias',
    'onto.stat.linkTypes': 'Tipos de enlace',
    'onto.stat.version': 'Versión',
    'onto.props.title': 'Propiedades',
    'onto.props.aria': 'Propiedades del tipo',
    'onto.col.name': 'Nombre',
    'onto.col.type': 'Tipo',
    'onto.col.required': 'Obligatorio',
    'onto.props.loading': 'Cargando propiedades…',
    'onto.links.title': 'Enlaces conectados',
    'onto.links.empty': 'Sin enlaces definidos',
    'onto.meta.title': 'Metadatos',
    'onto.meta.tenantId': 'ID de tenant',
    'onto.meta.created': 'Creado',
    'onto.meta.objectId': 'ID de objeto',
    'onto.actions.title': 'Acciones',
    'onto.actions.aria': 'Acciones del tipo',
    'onto.action.viewObjects': 'Ver objetos',
    'onto.action.viewObjectsAria': 'Ver objetos del tipo {name}',
    'onto.action.editType': 'Editar tipo',
    'onto.action.editTypeAria': 'Editar tipo {name}',
    'onto.action.createAction': 'Crear acción',
    'onto.action.createActionAria': 'Crear acción para el tipo {name}',
    'onto.action.createFunction': 'Crear función',
    'onto.action.createFunctionAria': 'Crear función para el tipo {name}',
    'onto.action.deleteType': 'Eliminar tipo',
    'onto.action.deleteTypeAria': 'Eliminar tipo {name}',

    // Actions tab
    'onto.actionsTab.leadBefore': 'Las acciones definen operaciones que se pueden realizar sobre instancias de ',
    'onto.actionsTab.leadAfter': '.',
    'onto.actionsTab.loading': 'Cargando acciones…',
    'onto.actionsTab.empty': 'Aún sin acciones definidas',
    'onto.actionsTab.create': '⚡ Crear nueva acción',
    'onto.actionsTab.params': '{n} parámetros',
    'onto.actionsTab.hasRules': 'con reglas',
    'onto.actionsTab.noRules': 'sin reglas',
    'onto.actionsTab.undoable': 'reversible',
    'onto.actionsTab.notUndoable': 'no reversible',

    // Functions tab
    'onto.funcTab.leadBefore': 'Las funciones proporcionan lógica personalizada para ',
    'onto.funcTab.leadAfter': ' usando Python o TypeScript.',
    'onto.funcTab.loading': 'Cargando funciones…',
    'onto.funcTab.empty': 'Aún sin funciones definidas',
    'onto.funcTab.entry': 'Entrada:',
    'onto.funcTab.edit': '✏️ Editar',
    'onto.funcTab.run': '▶️ Ejecutar',
    'onto.funcTab.create': '💻 Crear nueva función',

    // Instance detail
    'onto.inst.properties': 'Propiedades',
    'onto.inst.noProperties': 'Sin propiedades',
    'onto.inst.outgoing': 'Enlaces salientes ({count})',
    'onto.inst.noOutgoing': 'Sin enlaces salientes',
    'onto.inst.incoming': 'Enlaces entrantes ({count})',
    'onto.inst.noIncoming': 'Sin enlaces entrantes',
    'onto.inst.audit': 'Rastro de auditoría',
    'onto.inst.created': 'Creado',
    'onto.inst.tenant': 'Tenant',
    'onto.inst.id': 'ID',
    'onto.inst.edit': '✏️ Editar instancia',
    'onto.inst.delete': '🗑️ Eliminar instancia',

    // Filter builder
    'onto.filter.title': 'Constructor de filtros',
    'onto.filter.apply': '🔍 Aplicar filtro',
    'onto.filter.clear': '✕ Limpiar',
    'onto.filter.targetType': 'Tipo de destino',
    'onto.filter.allTypes': 'Todos los tipos',
    'onto.filter.logic': 'Lógica:',
    'onto.filter.selectField': 'Seleccionar campo…',
    'onto.filter.valuePlaceholder': 'Valor',
    'onto.filter.addCondition': '+ Agregar condición',
    'onto.filter.prompt': 'Agrega condiciones arriba y haz clic en "Aplicar filtro" para consultar los datos de tu ontología.',
    'onto.filter.results': 'Resultados ({count})',
    'onto.filter.filtering': 'Filtrando…',
    'onto.filter.col.type': 'Tipo',
    'onto.filter.col.created': 'Creado',
};

// Adopt into the locale engine at module load (single strings mechanism).
registerStringTable(viewOntologyDetailText);

/** Resolve a string key through the locale engine (falls back to the key). */
export function t(key: string): string {
    return localeT(key);
}

/** Resolve with ICU `{token}` interpolation via the locale engine. */
export function tWith(key: string, tokens: Record<string, string | number>): string {
    return localeT(key, tokens);
}
