"""ODL v1 — Ontology Definition Language: the ontology as code (ADR-007).

ODL is the portable canonical schema for the Voyant ontology: one YAML
package declaring object types, link types, properties (with value/struct
types), interfaces and action types. The runtime store
(``apps.ontology.models``) stays authoritative — ODL is the *interchange
format* (ADR-007 Decision 5), compiled onto real model rows and projected
back out. This module ships a strict parser + schema validator, a
transactional idempotent compiler/applier, and a lossless exporter.

Quick start
-----------

    from apps.ontology.odl import parse_odl, apply_package, export_package, render_odl

    package = parse_odl(yaml_text)          # -> OntologyPackage or raise
    result = apply_package(package, tenant_id)   # -> change plan (one txn)
    text = render_odl(export_package(tenant_id, header=package.header))

Document shape (v1)
-------------------

Every element except link types carries an optional ``version`` (int >= 1,
default 1) and ids are stable slugs ``[A-Za-z][A-Za-z0-9_]*`` that double
as runtime row names.
Unknown keys are **errors** everywhere (fail-closed); sections are optional
except the header. Top level::

    ontology:                    # required package header
      id: fleet                  # slug
      version: 1.2.0             # MAJOR.MINOR.PATCH semver (quote it)
      description: ...           # optional
      markings: [restricted]     # optional ADR-006 lattice slots (slugs)
    value_types: [...]           # reusable domain value constraints
    struct_types: [...]          # nested composite types
    object_types: [...]          # entity types + properties
    link_types: [...]            # relationships between object types
    interfaces: [...]            # multi-type property contracts
    action_types: [...]          # declarative action registry

value_types entry::

    {id, base_type, description?, constraints?, version?}

``base_type`` is a primitive; ``constraints`` keys are the runtime
validators (``regex``, ``min``, ``max``, ``min_length``, ``max_length``,
``enum_values``). ``base_type: enum`` requires ``enum_values``.

struct_types entry::

    {id, fields: [{id, type, required?, description?}], description?, version?}

Field ``type`` is a primitive or a package value/struct type reference;
bare ``enum`` is rejected here (wrap it in a value type). Struct reference
graphs must be acyclic. Field order is preserved.

object_types entry::

    {id, identity: [prop_id], properties: [...], description?,
     backing_dataset?, version?}

``identity`` names exactly one of the type's own properties (the runtime
stores a single ``primary_key_column``). Properties are sorted by id
(canonical form). Property entry::

    {id, type, required?, default?, description?, validation?, metadata?}

``type`` is a primitive, a ``value_types``/``struct_types`` id, or ``enum``
with ``validation: {enum_values: [...]}``. ``validation`` keys are the
runtime rule keys. ``metadata`` passes through to ``Property.metadata``
except the reserved keys ``description`` and ``$odl``. Property
``description`` is stored at ``metadata.description`` (the model has no
description column). Value/struct references keep their provenance in
``metadata.$odl.type_ref`` so export can restore the reference.

link_types entry::

    {id, from, to, cardinality, description?, inverse_name?,
     properties_schema?}

Link types carry no element ``version`` — the runtime ``LinkType`` store
has no version column — and the key is rejected here.

``cardinality`` is ``one-to-one`` / ``one-to-many`` / ``many-to-many``
(underscore spelling accepted; rendered hyphenated). ``many-to-one`` is
rejected: declare ``one-to-many`` with ``from``/``to`` swapped and set
``inverse_name``. ``properties_schema`` is a JSON Schema mapping passed
through to ``LinkType.properties_schema`` verbatim.

interfaces entry::

    {id, members: [object type ids], required_properties: [{id, type}],
     optional_properties: [{id, type}], description?, version?}

Members are sorted by id; every member must declare each required property
with a compatible type (same string, or same resolved base type).

action_types entry::

    {id: <object_type_id>.<verb>, description?, status?, version?,
     parameters?, submission_criteria?, side_effects?, undo?, approvals?,
     required_permission?}

* ``parameters``: ``[{id, type, required?, default?, description?}]`` where
  ``type`` is the executable set ``string|integer|float|boolean|array|object``
  (``_PARAM_TYPE_MAP`` in ``action_handlers.py``).
* ``submission_criteria``: runtime rule dicts (``ActionType.rules``):
  ``{type: status_check|field_value, field, value}``,
  ``{type: field_exists, field}``, ``{type: permission_check}``. ``field``
  must name a property of the target object type.
* ``side_effects``: runtime dicts (``ActionType.side_effects``):
  ``{type: notification, channel}``, ``{type: webhook, url}``,
  ``{type: audit_log}``, ``{type: field_update, updates}``.
* ``undo``: ``{rules: [...]}`` -> ``undoable=True`` + ``undo_rules`` with
  ``{type: status_revert, field}`` / ``{type: field_revert, fields}``. An
  empty ``rules`` list means snapshot-style full property revert (the
  runtime's fallback). ADR-007 ``undo.strategy`` is rejected: it has no
  runtime implementation yet.
* ``approvals``: ``{required: bool}`` -> ``requires_approval``.
* ``required_permission``: the permission gate; required when a
  ``permission_check`` criterion is present.

Deliberately rejected in v1 (each with an actionable error): ``functions``,
``policies``, ``computed`` property types, ``effects``/``security`` action
blocks, ``display`` render hints, ``metadata`` on elements without a
metadata column, YAML anchors/aliases, duplicate mapping keys,
``many-to-one`` cardinality. Nothing is ever silently ignored.

Semantics
---------

* **Validation** is all-or-nothing and reports *every* violation with a JSON
  pointer, source line/column and remediation text
  (:class:`~apps.ontology.odl.errors.OdlValidationError`).
* **Apply** (:func:`apply_package`) is one transaction per package:
  create-or-update, idempotent (a re-apply writes nothing and never bumps
  versions), converging list attributes of declared elements, never
  deleting rows (absent-but-stored elements come back as ``extra`` plan
  entries). On real content changes the element ``version`` auto-increments
  to ``max(declared, current + 1)``. Object/Link *instances* are data and
  are never touched.
* **Export** (:func:`export_package`) projects one tenant's active schema
  rows into a package and :func:`render_odl` writes canonical YAML; the
  package ``header`` is caller-supplied because package identity is
  file-level. Round-trip fidelity —
  ``parse_odl(render_odl(export_package(...))) == applied package`` — is a
  tested release gate; unrepresentable store state raises
  :class:`~apps.ontology.odl.errors.OdlExportError` rather than emitting a
  document that cannot load back. The store is authoritative: after an
  *update* apply, exported elements carry the store's auto-bumped versions,
  so export reports store truth rather than the last declared version.

Module map: ``document`` (dataclasses + canonical rendering), ``loader``
(strict YAML + source map), ``rules`` (runtime rule vocabulary),
``schema``/``schema_objects``/``schema_actions`` (validation),
``applier`` (compiler), ``exporter`` (projection), ``errors`` (diagnostics).
"""

from __future__ import annotations

from apps.ontology.odl.applier import (
    ADDED,
    EXTRA,
    UNCHANGED,
    UPDATED,
    ApplyResult,
    DiffEntry,
    OntologyApplier,
    apply_package,
)
from apps.ontology.odl.document import (
    ActionTypeDef,
    InterfaceDef,
    InterfacePropertyDef,
    LinkTypeDef,
    ObjectTypeDef,
    OntologyHeader,
    OntologyPackage,
    ParameterDef,
    PropertyDef,
    StructFieldDef,
    StructTypeDef,
    ValueTypeDef,
)
from apps.ontology.odl.errors import (
    ErrorDetail,
    OdlApplyError,
    OdlError,
    OdlExportError,
    OdlParseError,
    OdlValidationError,
)
from apps.ontology.odl.exporter import export_package, render_odl
from apps.ontology.odl.schema import parse_odl, parse_odl_file

__all__ = [
    "ADDED",
    "EXTRA",
    "UNCHANGED",
    "UPDATED",
    "ActionTypeDef",
    "ApplyResult",
    "DiffEntry",
    "ErrorDetail",
    "InterfaceDef",
    "InterfacePropertyDef",
    "LinkTypeDef",
    "ObjectTypeDef",
    "OntologyApplier",
    "OntologyHeader",
    "OntologyPackage",
    "OdlApplyError",
    "OdlError",
    "OdlExportError",
    "OdlParseError",
    "OdlValidationError",
    "ParameterDef",
    "PropertyDef",
    "StructFieldDef",
    "StructTypeDef",
    "ValueTypeDef",
    "apply_package",
    "export_package",
    "parse_odl",
    "parse_odl_file",
    "render_odl",
]
