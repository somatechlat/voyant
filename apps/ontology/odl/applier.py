"""ODL compiler/applier — maps a validated package onto the runtime models.

The runtime store (``apps.ontology.models``) stays authoritative; ODL is the
interchange format (ADR-007 Decision 5). ``apply`` is a **transactional,
idempotent** create-or-update of the schema rows owned by the package:

* every element maps onto real model fields (see the ADR-007 mapping table):
  object types -> ``ObjectType`` + ``Property``, link types -> ``LinkType``,
  interfaces -> ``Interface``, value/struct types -> ``ValueType`` /
  ``StructType``, actions -> ``ActionType``;
* ODL ids become model ``name`` values (the stable merge keys), identity
  becomes ``ObjectType.primary_key_column``, action criteria/effects/undo
  are stored verbatim so ``ActionExecutor`` can run them;
* a second apply of the same package writes nothing (rows are only saved
  when a field actually changed) and never bumps schema versions;
* when content does change, ``version`` is bumped to ``max(declared,
  current + 1)`` (auto schema versioning, monotone) unless the package
  declares a higher version;
* the apply **never deletes** rows: elements present in the store but absent
  from the package are reported as ``extra`` diff entries (removal is a
  deliberate, separate decision — the soft-delete flows own it). An absent
  object type is one ``extra`` entry covering its whole property subtree;
  property-level ``extra`` entries appear for object types the package does
  declare. List-shaped attributes of a declared element (interface members,
  action parameters and rules) do converge to the declared content, because
  they are part of the element's own record.

A change plan (added / updated / unchanged / extra, element by element) is
returned in :class:`ApplyResult`; anything that cannot be applied raises
(:class:`~apps.ontology.odl.errors.OdlApplyError` or a database error) and
rolls the whole transaction back — partial application does not exist.
Object/Link **instances** are data rows and are never touched.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from django.db import transaction

from apps.ontology.models import (
    ActionType,
    Interface,
    LinkType,
    ObjectType,
    Property,
    StructType,
    ValueType,
)
from apps.ontology.odl.document import (
    InterfaceDef,
    ObjectTypeDef,
    OntologyPackage,
    ParameterDef,
    PropertyDef,
    StructFieldDef,
)
from apps.ontology.odl.errors import OdlApplyError

ADDED = "added"
UPDATED = "updated"
UNCHANGED = "unchanged"
EXTRA = "extra"

_DELETED_AT_MODELS: dict[str, Any] = {
    "value_types": ValueType,
    "struct_types": StructType,
    "object_types": ObjectType,
    "link_types": LinkType,
    "interfaces": Interface,
    "action_types": ActionType,
}


@dataclass(frozen=True)
class DiffEntry:
    """One element-level change-plan row."""

    section: str
    element_id: str
    change: str
    fields_changed: tuple[str, ...] = ()

    def __str__(self) -> str:
        suffix = f" ({', '.join(self.fields_changed)})" if self.fields_changed else ""
        return f"{self.change}: {self.section}/{self.element_id}{suffix}"


@dataclass(frozen=True)
class ApplyResult:
    """Outcome of one transactional apply."""

    entries: tuple[DiffEntry, ...]

    def by_change(self, change: str) -> tuple[DiffEntry, ...]:
        return tuple(e for e in self.entries if e.change == change)

    @property
    def added(self) -> tuple[DiffEntry, ...]:
        return self.by_change(ADDED)

    @property
    def updated(self) -> tuple[DiffEntry, ...]:
        return self.by_change(UPDATED)

    @property
    def unchanged(self) -> tuple[DiffEntry, ...]:
        return self.by_change(UNCHANGED)

    @property
    def extra(self) -> tuple[DiffEntry, ...]:
        return self.by_change(EXTRA)


def _metadata_for(prop: PropertyDef, resolved_kind: str) -> dict[str, Any]:
    """Canonical ``Property.metadata`` storage for one property definition."""
    metadata = dict(prop.metadata)
    if prop.description:
        metadata["description"] = prop.description
    if resolved_kind != "primitive":
        metadata["$odl"] = {"type_ref": prop.type}
    return metadata


def _struct_fields_doc(fields: tuple[StructFieldDef, ...]) -> list[dict[str, Any]]:
    doc: list[dict[str, Any]] = []
    for field_def in fields:
        entry: dict[str, Any] = {
            "name": field_def.id,
            "type": field_def.type,
            "required": field_def.required,
        }
        if field_def.description:
            entry["description"] = field_def.description
        doc.append(entry)
    return doc


def _interface_props_doc(props: Any) -> list[dict[str, str]]:
    return [{"name": p.id, "type": p.type} for p in props]


def _parameters_doc(params: tuple[ParameterDef, ...]) -> list[dict[str, Any]]:
    doc: list[dict[str, Any]] = []
    for param in params:
        entry: dict[str, Any] = {
            "name": param.id,
            "type": param.type,
            "required": param.required,
        }
        if param.default is not None:
            entry["default"] = param.default
        if param.description:
            entry["description"] = param.description
        doc.append(entry)
    return doc


def _has_version(row_or_model: Any) -> bool:
    """True when the runtime model persists a schema ``version`` column.

    ``Property`` and ``LinkType`` rows do not; auto schema versioning only
    applies to the models that carry the column.
    """
    return hasattr(row_or_model, "version")


def _json_eq(current: Any, value: Any) -> bool:
    """JSON-ish equality where empty containers and NULL are equivalent."""
    if current == value:
        return True
    return current in (None, {}) and value in (None, {})


def _active_rows(model: Any, tenant_id: str, **filters: Any) -> dict[str, Any]:
    """Active rows by ``name`` for one tenant; duplicate names are corruption."""
    query = model.objects.filter(tenant_id=tenant_id, **filters)
    if hasattr(model, "deleted_at"):
        query = query.filter(deleted_at__isnull=True)
    by_name: dict[str, Any] = {}
    for row in query:
        if row.name in by_name:
            raise OdlApplyError(
                f"runtime store has duplicate active {model.__name__} rows named "
                f"{row.name!r} for tenant {tenant_id!r}; refusing to guess which to update"
            )
        by_name[row.name] = row
    return by_name


class OntologyApplier:
    """Applies packages to one tenant's runtime schema rows."""

    def __init__(self, tenant_id: str) -> None:
        if not tenant_id:
            raise OdlApplyError("tenant_id must be a non-empty string")
        self.tenant_id = tenant_id

    def apply(self, package: OntologyPackage) -> ApplyResult:
        """Apply *package* in one transaction and return the change plan."""
        with transaction.atomic():
            entries: list[DiffEntry] = []
            entries.extend(self._apply_value_types(package))
            entries.extend(self._apply_struct_types(package))
            entries.extend(self._apply_object_types(package))
            entries.extend(self._apply_link_types(package))
            entries.extend(self._apply_interfaces(package))
            entries.extend(self._apply_action_types(package))
        return ApplyResult(entries=tuple(entries))

    # -- generic row upsert ----------------------------------------------

    def _create(self, model: Any, fields: dict[str, Any], version: int) -> Any:
        create_fields = dict(fields)
        if _has_version(model):
            create_fields["version"] = version
        return model.objects.create(tenant_id=self.tenant_id, **create_fields)

    def _converge(self, row: Any, fields: dict[str, Any], version: int) -> list[str]:
        """Write *fields* into *row* if needed; returns changed field names."""
        changed = [
            name
            for name, value in fields.items()
            if not _json_eq(getattr(row, name), value)
        ]
        update_fields = list(changed)
        # Auto schema versioning only where the runtime store has a version
        # column (Property and LinkType rows do not).
        if changed and _has_version(row):
            new_version = max(version, (row.version or 0) + 1)
            if new_version != row.version:
                row.version = new_version
                update_fields.append("version")
        if update_fields:
            for name in changed:
                setattr(row, name, fields[name])
            row.save(update_fields=[*update_fields, "updated_at"])
        return changed

    def _upsert_named(
        self,
        section: str,
        model: Any,
        rows: dict[str, Any],
        element_id: str,
        fields: dict[str, Any],
        version: int,
    ) -> tuple[DiffEntry, Any]:
        row = rows.pop(element_id, None)
        if row is None:
            created = self._create(model, fields, version)
            return DiffEntry(section, element_id, ADDED), created
        changed = self._converge(row, fields, version)
        if changed:
            return DiffEntry(section, element_id, UPDATED, tuple(changed)), row
        return DiffEntry(section, element_id, UNCHANGED), row

    @staticmethod
    def _extra_entries(section: str, rows: dict[str, Any]) -> list[DiffEntry]:
        return [DiffEntry(section, name, EXTRA) for name in sorted(rows)]

    # -- sections --------------------------------------------------------

    def _apply_value_types(self, package: OntologyPackage) -> list[DiffEntry]:
        rows = _active_rows(ValueType, self.tenant_id)
        entries = [
            self._upsert_named(
                "value_types",
                ValueType,
                rows,
                value_type.id,
                {
                    "name": value_type.id,
                    "description": value_type.description,
                    "base_type": value_type.base_type,
                    "constraints": dict(value_type.constraints),
                },
                value_type.version,
            )[0]
            for value_type in package.value_types
        ]
        return entries + self._extra_entries("value_types", rows)

    def _apply_struct_types(self, package: OntologyPackage) -> list[DiffEntry]:
        rows = _active_rows(StructType, self.tenant_id)
        entries = [
            self._upsert_named(
                "struct_types",
                StructType,
                rows,
                struct_type.id,
                {
                    "name": struct_type.id,
                    "description": struct_type.description,
                    "fields": _struct_fields_doc(struct_type.fields),
                },
                struct_type.version,
            )[0]
            for struct_type in package.struct_types
        ]
        return entries + self._extra_entries("struct_types", rows)

    def _apply_object_types(self, package: OntologyPackage) -> list[DiffEntry]:
        rows = _active_rows(ObjectType, self.tenant_id)
        entries: list[DiffEntry] = []
        for object_type in package.object_types:
            entry, row = self._upsert_named(
                "object_types",
                ObjectType,
                rows,
                object_type.id,
                {
                    "name": object_type.id,
                    "description": object_type.description,
                    "backing_dataset": object_type.backing_dataset,
                    "primary_key_column": object_type.identity[0],
                },
                object_type.version,
            )
            entries.append(entry)
            entries.extend(self._apply_properties(package, object_type, row))
        return entries + self._extra_entries("object_types", rows)

    def _apply_properties(
        self, package: OntologyPackage, object_type: ObjectTypeDef, object_row: Any
    ) -> list[DiffEntry]:
        prop_rows = _active_rows(Property, self.tenant_id, object_type_id=object_row.id)
        entries: list[DiffEntry] = []
        for prop in object_type.properties:
            resolved = package.resolve_type(prop.type)
            if resolved is None:
                raise OdlApplyError(
                    f"property {object_type.id}.{prop.id} type {prop.type!r} does not "
                    "resolve — the package was not validated before apply"
                )
            kind, base_type, _ref = resolved
            entries.append(
                self._upsert_named(
                    "properties",
                    Property,
                    prop_rows,
                    prop.id,
                    {
                        "name": prop.id,
                        "object_type": object_row,
                        "property_type": base_type,
                        "required": prop.required,
                        "default_value": prop.default,
                        "validation_rules": dict(prop.validation) or None,
                        "metadata": _metadata_for(prop, kind),
                    },
                    1,
                )[0]
            )
        entries.extend(
            DiffEntry("properties", f"{object_type.id}.{name}", EXTRA)
            for name in sorted(prop_rows)
        )
        return entries

    def _apply_link_types(self, package: OntologyPackage) -> list[DiffEntry]:
        rows = _active_rows(LinkType, self.tenant_id)
        object_rows = _active_rows(ObjectType, self.tenant_id)
        entries: list[DiffEntry] = []
        for link_type in package.link_types:
            source = object_rows.get(link_type.from_type)
            target = object_rows.get(link_type.to_type)
            if source is None or target is None:
                raise OdlApplyError(
                    f"link type {link_type.id!r} endpoints are not applied object "
                    "types — the package was not validated before apply"
                )
            entries.append(
                self._upsert_named(
                    "link_types",
                    LinkType,
                    rows,
                    link_type.id,
                    {
                        "name": link_type.id,
                        "description": link_type.description,
                        "source_object_type": source,
                        "target_object_type": target,
                        "cardinality": link_type.cardinality,
                        "properties_schema": link_type.properties_schema,
                        "inverse_name": link_type.inverse_name,
                    },
                    1,  # LinkType rows carry no version column; ignored
                )[0]
            )
        return entries + self._extra_entries("link_types", rows)

    def _apply_interfaces(self, package: OntologyPackage) -> list[DiffEntry]:
        rows = _active_rows(Interface, self.tenant_id)
        object_rows = _active_rows(ObjectType, self.tenant_id)
        entries: list[DiffEntry] = []
        for interface in package.interfaces:
            entry, row = self._upsert_named(
                "interfaces",
                Interface,
                rows,
                interface.id,
                {
                    "name": interface.id,
                    "description": interface.description,
                    "required_properties": _interface_props_doc(
                        interface.required_properties
                    ),
                    "optional_properties": _interface_props_doc(
                        interface.optional_properties
                    ),
                },
                interface.version,
            )
            member_ids = self._member_ids(interface, object_rows)
            current_ids = {m.id for m in row.implementing_types.all()}
            fields_changed = list(entry.fields_changed)
            if current_ids != set(member_ids):
                row.implementing_types.set(member_ids)
                fields_changed.append("members")
            if entry.change == UPDATED or (entry.change == UNCHANGED and fields_changed):
                entry = DiffEntry(
                    "interfaces", interface.id, UPDATED, tuple(fields_changed)
                )
            entries.append(entry)
        return entries + self._extra_entries("interfaces", rows)

    def _member_ids(
        self, interface: InterfaceDef, object_rows: dict[str, Any]
    ) -> list[Any]:
        member_ids = []
        for member in interface.members:
            member_row = object_rows.get(member)
            if member_row is None:
                raise OdlApplyError(
                    f"interface {interface.id!r} member {member!r} is not an "
                    "applied object type — the package was not validated before apply"
                )
            member_ids.append(member_row.id)
        return member_ids

    def _apply_action_types(self, package: OntologyPackage) -> list[DiffEntry]:
        rows = _active_rows(ActionType, self.tenant_id)
        object_rows = _active_rows(ObjectType, self.tenant_id)
        entries: list[DiffEntry] = []
        for action in package.action_types:
            target = object_rows.get(action.target)
            if target is None:
                raise OdlApplyError(
                    f"action {action.id!r} target is not an applied object type "
                    "— the package was not validated before apply"
                )
            entries.append(
                self._upsert_named(
                    "action_types",
                    ActionType,
                    rows,
                    action.id,
                    {
                        "name": action.id,
                        "description": action.description,
                        "status": action.status,
                        "target_object_type": target,
                        "parameters": _parameters_doc(action.parameters),
                        "rules": [dict(r) for r in action.submission_criteria],
                        "side_effects": [dict(r) for r in action.side_effects],
                        "undoable": action.undoable,
                        "undo_rules": [dict(r) for r in action.undo_rules],
                        "required_permission": action.required_permission,
                        "requires_approval": action.requires_approval,
                    },
                    action.version,
                )[0]
            )
        return entries + self._extra_entries("action_types", rows)


def apply_package(package: OntologyPackage, tenant_id: str) -> ApplyResult:
    """Apply *package* to *tenant_id*'s runtime schema rows, idempotently."""
    return OntologyApplier(tenant_id).apply(package)


__all__ = [
    "ADDED",
    "EXTRA",
    "UNCHANGED",
    "UPDATED",
    "ApplyResult",
    "DiffEntry",
    "OntologyApplier",
    "apply_package",
]
