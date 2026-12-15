"""Portable exports — OWL 2, JSON-LD 1.1 and the OSI bundle.

Renders a validated ODL :class:`~apps.ontology.odl.document.OntologyPackage`
into the three portable interchange formats promised by the V5 master plan
(§3.2: "Every element above is exportable to OWL/JSON-LD/OSI"). The vocabulary
(namespace, IRI slots, type mapping, annotation choices, JSON-LD graph) is
normative and documented in :mod:`apps.ontology.odl.portable_schema`; this
module validates and serialises.

Fail-closed guarantee
---------------------

Every export starts by re-validating the package through the **existing** ODL
validator (``load_yaml_document`` + ``validate_document``): a document that
violates the ODL v1 schema raises
:class:`~apps.ontology.odl.errors.OdlValidationError` and is never exported
silently. Unresolvable types inside the renderers raise
:class:`~apps.ontology.odl.errors.OdlExportError`.

Determinism
-----------

All three formats are byte-deterministic: the same document exported twice is
byte-identical (fixed element ordering — vocabulary declarations, ontology,
value types, struct types, interfaces, object types, properties, links,
actions; fixed key ordering everywhere). The only time-dependent artefact is
the OSI manifest's ``exported_at``; pass ``exported_at`` explicitly to get a
byte-identical bundle.

OWL 2 (RDF/XML)
---------------

``export_owl`` renders an ``rdf:RDF`` document (stdlib ``xml.etree``, no
third-party RDF stack) declaring the ``voyant:`` vocabulary terms and the
``voyant:JsonLiteral`` opaque datatype, then the ``owl:Ontology`` node and one
node per schema element: object types as ``owl:Class`` (interface conformance
as ``rdfs:subClassOf`` — ODL v1 has no inheritance), properties and struct
fields as ``owl:DatatypeProperty`` with ``rdfs:domain``/``rdfs:range`` (identity
properties also ``owl:FunctionalProperty``), link types as ``owl:ObjectProperty``
(cardinality mapped to functional/inverse-functional characteristics plus the
``voyant:cardinality`` annotation, ``owl:inverseOf`` when ``inverse_name`` is
set), value types as opaque ``owl:Datatype`` descriptors, and action types as
``owl:NamedIndividual``s of ``voyant:ActionType``.

JSON-LD 1.1
-----------

``export_jsonld`` serialises the graph built by
:func:`apps.ontology.odl.portable_schema.jsonld_graph` as
``{"@context": ..., "@graph": [...]}``. ``@context`` maps the Voyant + standard
prefixes; ``@id`` values are full IRIs (document identity = the ODL package
header, tenant-neutral), annotation JSON bags are canonical-JSON string
literals so the graph stays valid JSON-LD.

OSI — Ontology Schema Interchange (honest definition)
-----------------------------------------------------

"OSI" is our own, documented zip bundle layout (not an industry format):

    ontology.odl.yaml   canonical ODL YAML (existing exporter ``render_odl``)
    ontology.owl.rdf    OWL 2 RDF/XML (``export_owl``)
    ontology.jsonld     JSON-LD 1.1 (``export_jsonld``)
    manifest.json       bundle manifest (below)

``manifest.json``::

    {
      "format": "voyant-osi",
      "format_version": "1.0",
      "odl_version": "1",
      "package": {"id": "<odl header id>", "version": "<semver>"},
      "exported_at": "<UTC ISO-8601 second precision>",
      "members": [
        {"name": "ontology.jsonld", "sha256": "<hex>", "size": <bytes>}, ...
      ]
    }

``members`` lists the three payload members (sorted by name) with real
sha256 content hashes and byte sizes. ``manifest.json`` cannot hash itself —
it is verified structurally instead (exact key sets, format constants, member
coverage, and the member set of the zip must equal the layout exactly).
``verify_osi_bundle`` re-checks every payload member against the manifest and
raises :class:`OsiBundleError` on any tampering, truncation, extra or missing
member — bundle round-trip is verified, not hoped for.
"""

from __future__ import annotations

import hashlib
import io
import json
import re
import zipfile
from datetime import UTC, datetime
from typing import Any
from xml.etree import ElementTree as ET

import yaml

from apps.ontology.odl.document import (
    ActionTypeDef,
    InterfaceDef,
    LinkTypeDef,
    ObjectTypeDef,
    OntologyPackage,
    PropertyDef,
    StructTypeDef,
    ValueTypeDef,
)
from apps.ontology.odl.errors import OdlExportError
from apps.ontology.odl.exporter import render_odl
from apps.ontology.odl.loader import load_yaml_document
from apps.ontology.odl.portable_schema import (
    ACTION_TYPE_CLASS,
    JSON_LITERAL,
    ODL_LANGUAGE_VERSION,
    OWL,
    OWL_NS,
    RDF,
    RDF_NS,
    RDFS,
    RDFS_NS,
    VOCABULARY_PROPERTIES,
    VOYANT_NS,
    XSD_BOOLEAN,
    XSD_NS,
    action_annotations,
    action_iri,
    canonical_json,
    class_iri,
    field_annotations,
    interface_annotations,
    interface_iri,
    interface_parents,
    jsonld_context,
    jsonld_graph,
    link_annotations,
    link_characteristics,
    link_inverse_iri,
    link_iri,
    ontology_iri,
    prop_iri,
    property_annotations,
    resolve_range,
    struct_iri,
    value_type_iri,
)
from apps.ontology.odl.schema import validate_document

#: OSI bundle layout constants (see module docstring).
OSI_FORMAT = "voyant-osi"
OSI_FORMAT_VERSION = "1.0"
OSI_MANIFEST_NAME = "manifest.json"
OSI_MEMBERS: tuple[str, ...] = (
    "ontology.jsonld",
    "ontology.odl.yaml",
    "ontology.owl.rdf",
)

_MANIFEST_KEYS = frozenset(
    {"format", "format_version", "odl_version", "package", "exported_at", "members"}
)
_MEMBER_KEYS = frozenset({"name", "sha256", "size"})
_PACKAGE_KEYS = frozenset({"id", "version"})
_SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")
_TIMESTAMP_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

_EXPORT_FILENAME = "<portable-export>"


class OsiBundleError(OdlExportError):
    """An OSI bundle failed structural or hash verification (fail-closed)."""


# ---------------------------------------------------------------------------
# Fail-closed revalidation
# ---------------------------------------------------------------------------


def revalidate_package(package: OntologyPackage) -> OntologyPackage:
    """Re-validate *package* with the existing ODL validator; fail-closed.

    Returns the canonicalised package (element order/materialised defaults
    exactly as :func:`~apps.ontology.odl.schema.parse_odl` produces them) so
    every renderer consumes one canonical shape.
    """
    try:
        doc = package.to_doc()
    except KeyError as exc:
        raise OdlExportError(
            f"document cannot be rendered to canonical ODL: {exc}",
            remediation="Fix the element (e.g. an unknown link cardinality) "
            "before exporting.",
        ) from exc
    text = yaml.safe_dump(
        doc,
        sort_keys=False,
        allow_unicode=True,
        default_flow_style=False,
        width=100,
    )
    data, sourcemap = load_yaml_document(text, filename=_EXPORT_FILENAME)
    return validate_document(data, sourcemap, _EXPORT_FILENAME)


# ---------------------------------------------------------------------------
# OWL 2 (RDF/XML)
# ---------------------------------------------------------------------------

_RDF_ABOUT = RDF + "about"
_RDF_RESOURCE = RDF + "resource"
_RDF_TYPE = RDF + "type"
_RDF_DATATYPE = RDF + "datatype"


def _elem(
    parent: ET.Element,
    tag: str,
    attrs: dict[str, str] | None = None,
    text: str | None = None,
) -> ET.Element:
    node = ET.SubElement(parent, tag, attrs or {})
    if text is not None:
        node.text = text
    return node


def _ann(parent: ET.Element, name: str, value: Any) -> None:
    """Emit one ``voyant:`` annotation (booleans get ``xsd:boolean``)."""
    tag = f"{{{VOYANT_NS}}}{name}"
    if isinstance(value, bool):
        _elem(parent, tag, {_RDF_DATATYPE: XSD_BOOLEAN}, "true" if value else "false")
    else:
        _elem(parent, tag, text=str(value))


def _ann_all(parent: ET.Element, ann: dict[str, Any]) -> None:
    for name in sorted(ann):
        _ann(parent, name, ann[name])


def _comment(parent: ET.Element, text: str) -> None:
    if text:
        _elem(parent, RDFS + "comment", text=text)


def _version(parent: ET.Element, version: Any) -> None:
    _elem(parent, OWL + "versionInfo", text=str(version))


def _vocabulary(root: ET.Element) -> None:
    """Declare every fixed ``voyant:`` vocabulary term used by the export."""
    for name in sorted(VOCABULARY_PROPERTIES):
        tag = OWL + (
            "ObjectProperty" if VOCABULARY_PROPERTIES[name] == "object" else "AnnotationProperty"
        )
        _elem(root, tag, {_RDF_ABOUT: VOYANT_NS + name})
    datatype = _elem(root, OWL + "Datatype", {_RDF_ABOUT: JSON_LITERAL})
    _elem(
        datatype,
        RDFS + "comment",
        text="Opaque type: the value is carried as a canonical JSON literal "
        "(ODL array/map/struct/geopoint properties).",
    )
    action_class = _elem(root, OWL + "Class", {_RDF_ABOUT: ACTION_TYPE_CLASS})
    _elem(
        action_class,
        RDFS + "comment",
        text="Vocabulary class instantiated by ODL action types "
        "(rendered as owl:NamedIndividuals).",
    )


def _ontology_node(root: ET.Element, package: OntologyPackage) -> None:
    node = _elem(root, OWL + "Ontology", {_RDF_ABOUT: ontology_iri(package.header.id)})
    _comment(node, package.header.description)
    _version(node, package.header.version)
    _ann(node, "odlVersion", ODL_LANGUAGE_VERSION)
    for marking in package.header.markings:
        _ann(node, "marking", marking)


def _value_type_node(root: ET.Element, value_type: ValueTypeDef) -> None:
    node = _elem(root, OWL + "Datatype", {_RDF_ABOUT: value_type_iri(value_type.id)})
    _comment(node, value_type.description)
    _version(node, value_type.version)
    _ann(node, "baseType", value_type.base_type)
    if value_type.constraints:
        _ann(node, "constraints", canonical_json(value_type.constraints))


def _struct_nodes(
    root: ET.Element, package: OntologyPackage, struct_type: StructTypeDef
) -> None:
    node = _elem(root, OWL + "Class", {_RDF_ABOUT: struct_iri(struct_type.id)})
    _comment(node, struct_type.description)
    _version(node, struct_type.version)
    for field in struct_type.fields:
        kind, ref, range_iri = resolve_range(package, f"{struct_type.id}.{field.id}", field.type)
        field_node = _elem(
            root, OWL + "DatatypeProperty", {_RDF_ABOUT: prop_iri(struct_type.id, field.id)}
        )
        _elem(field_node, RDFS + "domain", {_RDF_RESOURCE: struct_iri(struct_type.id)})
        _elem(field_node, RDFS + "range", {_RDF_RESOURCE: range_iri})
        _comment(field_node, field.description)
        _ann_all(field_node, field_annotations(field, kind, ref))


def _interface_node(root: ET.Element, interface: InterfaceDef) -> None:
    node = _elem(root, OWL + "Class", {_RDF_ABOUT: interface_iri(interface.id)})
    _comment(node, interface.description)
    _version(node, interface.version)
    _ann_all(node, interface_annotations(interface))


def _object_type_node(
    root: ET.Element, object_type: ObjectTypeDef, parent_iris: list[str]
) -> None:
    node = _elem(root, OWL + "Class", {_RDF_ABOUT: class_iri(object_type.id)})
    _comment(node, object_type.description)
    _version(node, object_type.version)
    if object_type.backing_dataset:
        _ann(node, "backingDataset", object_type.backing_dataset)
    _ann(node, "identityProperty", object_type.identity[0])
    for parent_iri in parent_iris:
        _elem(node, RDFS + "subClassOf", {_RDF_RESOURCE: parent_iri})


def _property_node(
    root: ET.Element,
    package: OntologyPackage,
    object_type: ObjectTypeDef,
    prop: PropertyDef,
) -> None:
    kind, ref, range_iri = resolve_range(package, f"{object_type.id}.{prop.id}", prop.type)
    identity = prop.id == object_type.identity[0]
    node = _elem(root, OWL + "DatatypeProperty", {_RDF_ABOUT: prop_iri(object_type.id, prop.id)})
    if identity:
        _elem(node, _RDF_TYPE, {_RDF_RESOURCE: OWL_NS + "FunctionalProperty"})
    _elem(node, RDFS + "domain", {_RDF_RESOURCE: class_iri(object_type.id)})
    _elem(node, RDFS + "range", {_RDF_RESOURCE: range_iri})
    _comment(node, prop.description)
    ann = property_annotations(package, prop, kind, ref)
    if identity:
        ann["identityKey"] = True
    _ann_all(node, ann)


def _link_nodes(root: ET.Element, link: LinkTypeDef) -> None:
    node = _elem(root, OWL + "ObjectProperty", {_RDF_ABOUT: link_iri(link.id)})
    for characteristic in link_characteristics(link.cardinality):
        _elem(node, _RDF_TYPE, {_RDF_RESOURCE: OWL_NS + characteristic})
    _comment(node, link.description)
    _elem(node, RDFS + "domain", {_RDF_RESOURCE: class_iri(link.from_type)})
    _elem(node, RDFS + "range", {_RDF_RESOURCE: class_iri(link.to_type)})
    if link.inverse_name:
        _elem(node, OWL + "inverseOf", {_RDF_RESOURCE: link_inverse_iri(link.id)})
    _ann_all(node, link_annotations(link))
    if link.inverse_name:
        inverse = _elem(root, OWL + "ObjectProperty", {_RDF_ABOUT: link_inverse_iri(link.id)})
        _elem(
            inverse,
            RDFS + "comment",
            text=f"Inverse of link type {link.id} ({link.inverse_name}).",
        )
        _elem(inverse, RDFS + "domain", {_RDF_RESOURCE: class_iri(link.to_type)})
        _elem(inverse, RDFS + "range", {_RDF_RESOURCE: class_iri(link.from_type)})
        _elem(inverse, OWL + "inverseOf", {_RDF_RESOURCE: link_iri(link.id)})
        _ann(inverse, "inverseName", link.inverse_name)


def _action_node(root: ET.Element, action: ActionTypeDef) -> None:
    node = _elem(root, OWL + "NamedIndividual", {_RDF_ABOUT: action_iri(action.id)})
    _elem(node, _RDF_TYPE, {_RDF_RESOURCE: ACTION_TYPE_CLASS})
    _comment(node, action.description)
    _version(node, action.version)
    _elem(node, f"{{{VOYANT_NS}}}actionTarget", {_RDF_RESOURCE: class_iri(action.target)})
    _ann_all(node, action_annotations(action))


def _render_owl(package: OntologyPackage) -> bytes:
    for prefix, uri in (
        ("rdf", RDF_NS),
        ("rdfs", RDFS_NS),
        ("owl", OWL_NS),
        ("xsd", XSD_NS),
        ("voyant", VOYANT_NS),
    ):
        ET.register_namespace(prefix, uri)
    root = ET.Element(RDF + "RDF")
    _vocabulary(root)
    _ontology_node(root, package)
    for value_type in package.value_types:
        _value_type_node(root, value_type)
    for struct_type in package.struct_types:
        _struct_nodes(root, package, struct_type)
    parents = interface_parents(package)
    for interface in package.interfaces:
        _interface_node(root, interface)
    for object_type in package.object_types:
        _object_type_node(root, object_type, parents.get(object_type.id, []))
        for prop in object_type.properties:
            _property_node(root, package, object_type, prop)
    for link in package.link_types:
        _link_nodes(root, link)
    for action in package.action_types:
        _action_node(root, action)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True) + b"\n"


def export_owl(package: OntologyPackage) -> bytes:
    """Render *package* as OWL 2 RDF/XML (UTF-8 bytes, byte-deterministic).

    Raises :class:`~apps.ontology.odl.errors.OdlValidationError` when the
    document violates the ODL v1 schema (fail-closed — never export invalid
    ontology silently).
    """
    return _render_owl(revalidate_package(package))


# ---------------------------------------------------------------------------
# JSON-LD 1.1
# ---------------------------------------------------------------------------


def export_jsonld(package: OntologyPackage) -> bytes:
    """Render *package* as a JSON-LD 1.1 document (UTF-8 bytes, deterministic).

    Raises :class:`~apps.ontology.odl.errors.OdlValidationError` when the
    document violates the ODL v1 schema (fail-closed).
    """
    package = revalidate_package(package)
    document = {"@context": jsonld_context(), "@graph": jsonld_graph(package)}
    return (json.dumps(document, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


# ---------------------------------------------------------------------------
# OSI bundle (layout: see module docstring)
# ---------------------------------------------------------------------------


def _manifest_bytes(manifest: dict[str, Any]) -> bytes:
    return (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")


def export_osi_bundle(
    package: OntologyPackage, *, exported_at: datetime | None = None
) -> bytes:
    """Pack *package* into an OSI zip bundle (layout: see module docstring).

    ``exported_at`` pins the manifest timestamp (and the zip member
    timestamps) for byte-identical bundles; it must be timezone-aware. By
    default the current UTC time is used.
    """
    package = revalidate_package(package)
    if exported_at is None:
        exported_at = datetime.now(tz=UTC)
    if exported_at.tzinfo is None:
        raise OsiBundleError(
            "exported_at must be a timezone-aware datetime",
            remediation="Pass a datetime with tzinfo (e.g. datetime.now(tz=UTC)).",
        )
    moment = exported_at.astimezone(UTC)
    members = {
        "ontology.jsonld": export_jsonld(package),
        "ontology.odl.yaml": render_odl(package).encode("utf-8"),
        "ontology.owl.rdf": export_owl(package),
    }
    manifest = {
        "format": OSI_FORMAT,
        "format_version": OSI_FORMAT_VERSION,
        "odl_version": ODL_LANGUAGE_VERSION,
        "package": {"id": package.header.id, "version": package.header.version},
        "exported_at": moment.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "members": [
            {
                "name": name,
                "sha256": hashlib.sha256(members[name]).hexdigest(),
                "size": len(members[name]),
            }
            for name in sorted(members)
        ],
    }
    members[OSI_MANIFEST_NAME] = _manifest_bytes(manifest)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        for name in sorted(members):
            info = zipfile.ZipInfo(name, date_time=moment.timetuple()[:6])
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            bundle.writestr(info, members[name])
    return buffer.getvalue()


def _parse_manifest(raw: bytes) -> dict[str, Any]:
    try:
        manifest = json.loads(raw)
    except (ValueError, UnicodeDecodeError) as exc:
        raise OsiBundleError(
            f"manifest.json is not valid JSON: {exc}",
            remediation="The bundle is corrupt; re-export it.",
        ) from exc
    if not isinstance(manifest, dict):
        raise OsiBundleError("manifest.json must be a JSON object")
    missing = _MANIFEST_KEYS - set(manifest)
    unknown = set(manifest) - _MANIFEST_KEYS
    if missing or unknown:
        raise OsiBundleError(
            f"manifest.json key set is wrong (missing={sorted(missing)}, "
            f"unknown={sorted(unknown)})",
            remediation=f"An OSI manifest has exactly {sorted(_MANIFEST_KEYS)}.",
        )
    if manifest["format"] != OSI_FORMAT or manifest["format_version"] != OSI_FORMAT_VERSION:
        raise OsiBundleError(
            f"manifest format {manifest['format']!r} "
            f"{manifest['format_version']!r} is not {OSI_FORMAT} {OSI_FORMAT_VERSION}"
        )
    if manifest["odl_version"] != ODL_LANGUAGE_VERSION:
        raise OsiBundleError(
            f"manifest odl_version {manifest['odl_version']!r} is not "
            f"{ODL_LANGUAGE_VERSION!r} (this exporter only writes ODL v1)"
        )
    package = manifest["package"]
    if not isinstance(package, dict) or set(package) != _PACKAGE_KEYS:
        raise OsiBundleError("manifest package must be {'id', 'version'}")
    if not all(isinstance(package[key], str) for key in _PACKAGE_KEYS):
        raise OsiBundleError("manifest package id/version must be strings")
    if not isinstance(manifest["exported_at"], str) or not _TIMESTAMP_PATTERN.fullmatch(
        manifest["exported_at"]
    ):
        raise OsiBundleError(
            "manifest exported_at must be UTC ISO-8601 second precision "
            "(YYYY-MM-DDTHH:MM:SSZ)"
        )
    members = manifest["members"]
    if not isinstance(members, list):
        raise OsiBundleError("manifest members must be a list")
    seen: set[str] = set()
    for entry in members:
        if not isinstance(entry, dict) or set(entry) != _MEMBER_KEYS:
            raise OsiBundleError("each manifest member must be {'name', 'sha256', 'size'}")
        name, digest, size = entry["name"], entry["sha256"], entry["size"]
        if not isinstance(name, str) or not isinstance(digest, str) or not isinstance(size, int):
            raise OsiBundleError("manifest member name/sha256/size have wrong types")
        if not _SHA256_PATTERN.fullmatch(digest):
            raise OsiBundleError(f"manifest member {name!r} sha256 is not 64 hex chars")
        if size < 0:
            raise OsiBundleError(f"manifest member {name!r} size is negative")
        if name in seen:
            raise OsiBundleError(f"manifest lists member {name!r} twice")
        seen.add(name)
    return manifest


def verify_osi_bundle(blob: bytes) -> dict[str, Any]:
    """Verify an OSI bundle end-to-end and return its manifest.

    Fails closed with :class:`OsiBundleError` on: an unreadable zip, a member
    set that differs from the OSI layout, a malformed manifest, or any member
    whose real size/sha256 does not match the manifest (tampered or truncated
    payloads).
    """
    try:
        bundle = zipfile.ZipFile(io.BytesIO(blob))
    except zipfile.BadZipFile as exc:
        raise OsiBundleError(
            f"not a readable ZIP bundle: {exc}", remediation="Re-export the bundle."
        ) from exc
    with bundle:
        names = bundle.namelist()
        if len(names) != len(set(names)):
            raise OsiBundleError("bundle contains duplicate member names")
        expected = set(OSI_MEMBERS) | {OSI_MANIFEST_NAME}
        if set(names) != expected:
            raise OsiBundleError(
                f"bundle members {sorted(set(names))} do not match the OSI layout "
                f"{sorted(expected)}",
                remediation="An OSI bundle contains exactly: " + ", ".join(sorted(expected)),
            )
        manifest = _parse_manifest(bundle.read(OSI_MANIFEST_NAME))
        listed = {entry["name"]: entry for entry in manifest["members"]}
        if set(listed) != set(OSI_MEMBERS):
            raise OsiBundleError(
                f"manifest members {sorted(listed)} do not cover the OSI payload "
                f"members {sorted(OSI_MEMBERS)}"
            )
        for name in OSI_MEMBERS:
            payload = bundle.read(name)
            entry = listed[name]
            if len(payload) != entry["size"]:
                raise OsiBundleError(
                    f"member {name!r} size {len(payload)} does not match manifest "
                    f"size {entry['size']}",
                    remediation="The bundle was modified after export; re-export it.",
                )
            digest = hashlib.sha256(payload).hexdigest()
            if digest != entry["sha256"]:
                raise OsiBundleError(
                    f"member {name!r} sha256 {digest} does not match manifest "
                    f"sha256 {entry['sha256']}",
                    remediation="The bundle was modified after export; re-export it.",
                )
    return manifest


__all__ = [
    "OSI_FORMAT",
    "OSI_FORMAT_VERSION",
    "OSI_MANIFEST_NAME",
    "OSI_MEMBERS",
    "OsiBundleError",
    "export_jsonld",
    "export_osi_bundle",
    "export_owl",
    "revalidate_package",
    "verify_osi_bundle",
]
