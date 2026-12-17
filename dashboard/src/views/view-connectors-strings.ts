/**
 * `view-connectors` strings — Spanish-canonical UI copy keyed by English i18n keys.
 *
 * House law (annex SR-01): UI copy is Spanish-canonical and every string is
 * addressed by an English key so the i18n package can swap lookups later
 * without touching component templates. Adopted into the ONE locale engine
 * (`lib/i18n`) via `registerStringTable` — the `shell-strings.ts` /
 * `tool-map-strings.ts` / `approvals-strings.ts` pattern. The table is
 * es-EC-only: an `en` translation pass over these keys is a documented gap and
 * locale switching falls back to this canonical copy.
 *
 * Untranslated on purpose (technical identifiers): the connector type ids and
 * technology names (`PostgreSQL` · `MySQL` · `Amazon S3`), the field-example
 * placeholders (`localhost`, `5432`, `mydb`, `us-east-1`, `AKIA...`, …),
 * `ms` and the `✕`/`—` glyphs. `REST API` renders as `API REST` (Spanish
 * technical convention); the config keys shown in the detail panel (`host`,
 * `password`, …) are data keys from the server payload, never copy.
 */

import { registerStringTable, t as localeT } from '../lib/i18n';

export const viewConnectorsText: Record<string, string> = {
    // Chrome
    'connectors.landmark': 'Conectores de datos',
    'connectors.title': 'Conectores de datos',
    'connectors.subtitle': 'Gestiona las conexiones de fuentes de datos, prueba la conectividad y descubre datasets',
    'connectors.refresh': 'Actualizar',
    'connectors.add': '+ Agregar conexión',
    'connectors.retry': 'Reintentar',
    'connectors.loading': 'Cargando conexiones…',

    // Connections table
    'connectors.table.title': 'Conexiones',
    'connectors.table.count': '{count} conexiones',
    'connectors.table.aria': 'Conexiones de datos',
    'connectors.col.name': 'Nombre',
    'connectors.col.type': 'Tipo',
    'connectors.col.status': 'Estado',
    'connectors.col.lastSync': 'Última sincronización',
    'connectors.col.datasets': 'Datasets',
    'connectors.col.actions': 'Acciones',
    'connectors.table.emptyTitle': 'No hay conexiones configuradas',
    'connectors.table.emptyNote': 'Agrega un conector de datos para empezar a ingerir datos de fuentes externas.',
    'connectors.details': 'Detalles',

    // Detail panel
    'connectors.detail.aria': 'Conexión: {name}',
    'connectors.detail.config': 'Configuración',
    'connectors.detail.datasets': 'Datasets descubiertos',
    'connectors.detail.datasetsLoading': 'Cargando datasets…',
    'connectors.detail.datasetsEmpty': 'No se descubrieron datasets. Prueba la conexión para descubrir los datasets disponibles.',
    'connectors.detail.dsName': 'Nombre',
    'connectors.detail.dsNamespace': 'Espacio de nombres',
    'connectors.detail.dsDescription': 'Descripción',
    'connectors.detail.dsRows': 'Filas',
    'connectors.close': 'Cerrar',

    // Wizard
    'connectors.wizard.aria': 'Agregar conexión',
    'connectors.wizard.title': 'Agregar conexión — Paso {step} de 4',
    'connectors.wizard.selectType': 'Seleccionar tipo de conector',
    'connectors.wizard.fieldsCount': '{count} campos',
    'connectors.wizard.configTitle': 'Configuración de {label}',
    'connectors.wizard.name': 'Nombre de la conexión *',
    'connectors.wizard.namePlaceholder': 'p. ej. Base de datos de producción',
    'connectors.wizard.back': 'Atrás',
    'connectors.wizard.next': 'Siguiente',
    'connectors.wizard.test': 'Probar conexión',
    'connectors.wizard.testing': 'Probando la conexión…',
    'connectors.wizard.testOk': 'Conexión exitosa',
    'connectors.wizard.testFail': 'Conexión fallida',
    'connectors.wizard.latency': 'Latencia: {ms}ms',
    'connectors.wizard.save': 'Guardar conexión',
    'connectors.wizard.saving': 'Guardando…',
    'connectors.wizard.saveName': 'Nombre',
    'connectors.wizard.saveType': 'Tipo',
    'connectors.wizard.saveNote': 'La conexión se guardará y los datasets se descubrirán automáticamente.',

    // Connector type + field labels (the type ids and example placeholders
    // stay technical — see file header)
    'connectors.type.postgresql': 'PostgreSQL',
    'connectors.type.mysql': 'MySQL',
    'connectors.type.s3': 'Amazon S3',
    'connectors.type.restApi': 'API REST',
    'connectors.field.host': 'Host',
    'connectors.field.port': 'Puerto',
    'connectors.field.database': 'Base de datos',
    'connectors.field.user': 'Usuario',
    'connectors.field.password': 'Contraseña',
    'connectors.field.schema': 'Esquema',
    'connectors.field.bucket': 'Bucket',
    'connectors.field.prefix': 'Prefijo',
    'connectors.field.region': 'Región',
    'connectors.field.accessKey': 'Clave de acceso',
    'connectors.field.secretKey': 'Clave secreta',
    'connectors.field.endpointUrl': 'URL del endpoint (opcional)',
    'connectors.field.baseUrl': 'URL base',
    'connectors.field.authType': 'Tipo de autenticación',
    'connectors.field.authToken': 'Token / clave de autenticación',

    // Error strings (fail reasons shown in the banner / test card)
    'connectors.error.load': 'No se pudieron cargar las conexiones',
    'connectors.error.test': 'La prueba de conexión falló',
};

// Adopt into the locale engine at module load (single strings mechanism).
registerStringTable(viewConnectorsText);

/** Resolve a string key through the locale engine (falls back to the key). */
export function t(key: string): string {
    return localeT(key);
}

/** Resolve with ICU `{token}` interpolation via the locale engine. */
export function tWith(key: string, tokens: Record<string, string | number>): string {
    return localeT(key, tokens);
}
