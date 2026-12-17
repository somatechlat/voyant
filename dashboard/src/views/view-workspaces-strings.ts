/**
 * `view-workspaces` strings — Spanish-canonical UI copy keyed by English i18n keys.
 *
 * House law (annex SR-01): UI copy is Spanish-canonical and every string is
 * addressed by an English key so the i18n package can swap lookups later
 * without touching component templates. Adopted into the ONE locale engine
 * (`lib/i18n`) via `registerStringTable` — the `shell-strings.ts` /
 * `tool-map-strings.ts` / `approvals-strings.ts` pattern. The table is
 * es-EC-only: an `en` translation pass over these keys is a documented gap and
 * locale switching falls back to this canonical copy.
 *
 * Untranslated on purpose (technical identifiers): the role ENUM values
 * (`owner`/`admin`/`member`/`viewer`) rendered as data by `ROLE_COLORS`, the
 * `asset_type` chip, the `@`-mention handles, and the `✕` glyph. The detail
 * tab labels come from the tab KEY via `ws.tab.*` (not string capitalization).
 * Activity sentences are split at the actor so word order stays natural.
 */

import { registerStringTable, t as localeT } from '../lib/i18n';

export const viewWorkspacesText: Record<string, string> = {
    // Chrome
    'ws.landmark': 'Gestión de espacios de trabajo',
    'ws.title': 'Espacios de trabajo',
    'ws.subtitle': 'Colabora con tu equipo en recursos compartidos',
    'ws.create.aria': 'Crear nuevo espacio de trabajo',
    'ws.create.button': '+ Nuevo espacio de trabajo',
    'ws.loading': 'Cargando…',
    'ws.empty': 'No se encontraron espacios de trabajo. Crea uno para empezar.',

    // Shared vocabulary
    'ws.public': 'Público',
    'ws.private': 'Privado',
    'ws.description': 'Descripción',
    'ws.noDescription': 'Sin descripción',
    'ws.owner': 'Propietario',
    'ws.visibility': 'Visibilidad',
    'ws.created': 'Creado',
    'ws.lastUpdated': 'Última actualización',
    'ws.tags': 'Etiquetas',
    'ws.cancel': 'Cancelar',

    // Card
    'ws.card.aria': 'Espacio de trabajo: {name}',
    'ws.card.owner': 'Propietario: {owner}',

    // Create modal
    'ws.modal.aria': 'Crear espacio de trabajo',
    'ws.modal.title': 'Crear espacio de trabajo',
    'ws.modal.close': 'Cerrar',
    'ws.modal.name': 'Nombre *',
    'ws.modal.namePlaceholder': 'Mi espacio de trabajo',
    'ws.modal.descriptionPlaceholder': '¿Para qué es este espacio de trabajo?',
    'ws.modal.visibility': 'Visibilidad:',
    'ws.modal.togglePublicAria': 'Alternar visibilidad pública',
    'ws.modal.publicNote': 'Público — visible para todos los usuarios del tenant',
    'ws.modal.privateNote': 'Privado — solo por invitación',
    'ws.modal.creating': 'Creando…',
    'ws.modal.create': 'Crear',

    // Detail panel
    'ws.detail.aria': 'Espacio de trabajo: {name}',
    'ws.detail.metaPublic': 'Espacio de trabajo público · Propietario: {owner}',
    'ws.detail.metaPrivate': 'Espacio de trabajo privado · Propietario: {owner}',
    'ws.detail.delete': 'Eliminar',
    'ws.detail.closePanel': 'Cerrar panel',
    'ws.tab.overview': 'Resumen',
    'ws.tab.members': 'Miembros',
    'ws.tab.assets': 'Activos',
    'ws.tab.comments': 'Comentarios',
    'ws.tab.activity': 'Actividad',
    'ws.detail.noDescription': 'No se proporcionó descripción',

    // Members tab
    'ws.members.userPlaceholder': 'ID de usuario',
    'ws.members.role.viewer': 'Visor',
    'ws.members.role.member': 'Miembro',
    'ws.members.role.admin': 'Administrador',
    'ws.members.add': 'Agregar',
    'ws.members.empty': 'Aún no hay miembros',
    'ws.members.joined': 'Se unió {time}',
    'ws.members.remove': 'Eliminar',

    // Assets tab
    'ws.assets.empty': 'No hay activos compartidos',
    'ws.assets.sharedBy': '{type} · Compartido por {by}',

    // Comments tab
    'ws.comments.placeholder': 'Escribe un comentario… Usa @usuario para mencionar',
    'ws.comments.post': 'Publicar',
    'ws.comments.empty': 'Aún no hay comentarios',

    // Activity tab
    'ws.activity.empty': 'Aún no hay actividad',
    'ws.activity.joined': ' se unió al espacio de trabajo',
    'ws.activity.shared': ' compartió un {type}',
    'ws.activity.commented': ' publicó un comentario',

    // Toasts
    'ws.toast.created': 'Espacio de trabajo creado',
    'ws.toast.createFailed': 'No se pudo crear el espacio de trabajo',
    'ws.toast.deleted': 'Espacio de trabajo eliminado',
    'ws.toast.deleteFailed': 'No se pudo eliminar el espacio de trabajo',
    'ws.toast.memberAdded': 'Miembro agregado',
    'ws.toast.memberAddFailed': 'No se pudo agregar al miembro',
    'ws.toast.memberRemoved': 'Miembro eliminado',
    'ws.toast.memberRemoveFailed': 'No se pudo eliminar al miembro',
    'ws.toast.commentFailed': 'No se pudo publicar el comentario',

    // Confirm dialogs
    'ws.confirm.delete': '¿Eliminar este espacio de trabajo? Esto no se puede deshacer.',
    'ws.confirm.removeMember': '¿Eliminar a {userId} de este espacio de trabajo?',

    // Relative time
    'ws.rel.now': 'ahora mismo',
    'ws.rel.minutes': 'hace {n} min',
    'ws.rel.hours': 'hace {n} h',
    'ws.rel.days': 'hace {n} d',
};

// Adopt into the locale engine at module load (single strings mechanism).
registerStringTable(viewWorkspacesText);

/** Resolve a string key through the locale engine (falls back to the key). */
export function t(key: string): string {
    return localeT(key);
}

/** Resolve with ICU `{token}` interpolation via the locale engine. */
export function tWith(key: string, tokens: Record<string, string | number>): string {
    return localeT(key, tokens);
}
