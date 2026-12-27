"""REST surface (Django Ninja) for portable ontology exports.

Mounts the OWL / JSON-LD / OSI exporters over the STORED ontology and over
uploaded documents. The lead wires it in ``apps/core/api.py`` with::

    from apps.ontology.odl.api_portable import portable_export_router
    api.add_router("/export/ontology", portable_export_router,
                   tags=["ontology-portable-export"])

which produces (under the project ``/v1`` prefix)::

    GET  /v1/export/ontology/{ontology_id}/owl     OWL 2 RDF/XML
    GET  /v1/export/ontology/{ontology_id}/jsonld  JSON-LD 1.1
    GET  /v1/export/ontology/{ontology_id}/osi     OSI zip bundle
    POST /v1/export/ontology/document              stateless uploaded-document export

Routes
------

``GET /{ontology_id}/{owl|jsonld|osi}`` exports the **stored** ontology: the
caller tenant's active runtime schema rows reconstructed through the existing
store exporter (``export_package`` — the models are authoritative, ODL is the
interchange format). The runtime store persists no package identity
(ADR-007 Decision 5: package identity is file-level), so the export is
stamped with the caller's package identity: ``{ontology_id}`` must be an ODL
slug and the optional ``?version=`` query parameter (``MAJOR.MINOR.PATCH``,
default ``0.0.0`` — the documented "package version unstated; store truth"
value) becomes the ODL header version. A tenant with no active schema rows has
no stored ontology document to export and gets **404**.

Tenant scoping is fail-closed exactly like ``apps.lineage.api``: the caller's
tenant comes from the ``X-Tenant-ID`` header (``request.headers``, then bound
to the authenticated principal), a missing or
blank header is a 400, every store read is filtered to that tenant, and a
tenant without its own stored ontology gets 404 — one tenant can never obtain
another tenant's document. Exports are tenant-neutral: no tenant id appears in
any exported artefact.

``POST /document`` is stateless and tenant-neutral: the request body is an ODL
YAML **or** JSON document (JSON is valid strict YAML) validated by the
existing ODL loader/validator, and ``?format=`` selects the output
(``owl`` (default) / ``jsonld`` / ``osi`` / ``odl`` — the latter re-exports
canonical ODL YAML). Bad input is rejected fail-closed with actionable 4xx
errors: unknown ``format`` -> 400, unsupported Content-Type -> 415, empty or
undecodable body -> 400, ODL parse/validation failure -> 400 with the
validator's full diagnostics. Failures of the export machinery over stored
rows (corrupt runtime state) are 500s — they are not the caller's input.
"""

from __future__ import annotations

import functools

from django.http import HttpResponse
from ninja import Query, Router
from ninja.errors import HttpError

from apps.core.security.auth import require_permission
from apps.ontology.odl.document import OntologyHeader, OntologyPackage
from apps.ontology.odl.errors import (
    OdlError,
    OdlExportError,
    OdlParseError,
    OdlValidationError,
)
from apps.ontology.odl.export_portable import export_jsonld, export_osi_bundle, export_owl
from apps.ontology.odl.exporter import export_package, render_odl
from apps.ontology.odl.schema import ID_PATTERN, SEMVER_PATTERN, parse_odl

portable_export_router = Router(
    tags=["ontology-portable-export"], auth=require_permission("read:*")
)

#: Content types accepted for ``POST /document`` bodies.
DOCUMENT_CONTENT_TYPES = frozenset(
    {"application/yaml", "application/x-yaml", "text/yaml", "application/json"}
)

#: The documented "package version unstated" default for ``?version=``.
UNSTAMPED_VERSION = "0.0.0"


def _map_errors(func):
    """Translate ODL failures raised inside a route to HTTP statuses."""

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except OdlError as exc:
            raise _http_error(exc) from exc

    return wrapper


def _http_error(exc: OdlError) -> HttpError:
    if isinstance(exc, (OdlParseError, OdlValidationError)):
        return HttpError(400, str(exc))
    if isinstance(exc, OdlExportError):
        # Stored rows that cannot be exported are corrupt runtime state, not
        # caller input — the caller cannot fix this request.
        return HttpError(500, str(exc))
    return HttpError(500, str(exc))


def _tenant_id(request) -> str:
    """The caller's tenant from ``X-Tenant-ID`` (fail-closed, 400 when blank).

    The caller's tenant identity is stated explicitly, following the platform
    convention (lineage, search, scraper): a missing or blank header is
    rejected instead of being silently assigned to a shared default tenant.
    The claim is then bound to the authenticated principal (JWT tenant claim)
    per :mod:`apps.core.security.tenant_binding` — a mismatched header raises
    403.
    """
    tenant_id = (request.headers.get("X-Tenant-ID") or "").strip()
    if not tenant_id:
        raise HttpError(400, "X-Tenant-ID header is required")
    from apps.core.security.tenant_binding import resolve_request_tenant

    return resolve_request_tenant(request)


def _checked_identity(ontology_id: str, version: str) -> OntologyHeader:
    if not ID_PATTERN.fullmatch(ontology_id):
        raise HttpError(400, f"ontology_id {ontology_id!r} is not a valid ODL slug")
    if not SEMVER_PATTERN.fullmatch(version):
        raise HttpError(400, f"version {version!r} is not MAJOR.MINOR.PATCH semver (e.g. '1.2.0')")
    return OntologyHeader(id=ontology_id, version=version)


def _attachment(payload: bytes, content_type: str, filename: str) -> HttpResponse:
    response = HttpResponse(payload, content_type=content_type)
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


def _stored_package(request, ontology_id: str, version: str) -> OntologyPackage:
    """The caller tenant's stored schema as an ODL package (404 when none)."""
    header = _checked_identity(ontology_id, version)
    tenant_id = _tenant_id(request)
    from apps.governance.export_http import authorize_request_download

    authorize_request_download(
        request, tenant_id, resource_type="ontology", resource_id=ontology_id
    )
    package = export_package(tenant_id, header=header)
    if not any(
        (
            package.value_types,
            package.struct_types,
            package.object_types,
            package.link_types,
            package.interfaces,
            package.action_types,
        )
    ):
        raise HttpError(404, f"ontology {ontology_id!r} not found for this tenant")
    return package


# ---------------------------------------------------------------------------
# GET /{ontology_id}/{owl|jsonld|osi} — export the stored ontology
# ---------------------------------------------------------------------------


@portable_export_router.get("/{ontology_id}/owl")
@_map_errors
def export_stored_owl(request, ontology_id: str, version: str = Query(UNSTAMPED_VERSION)):
    """The caller tenant's stored ontology as OWL 2 RDF/XML."""
    package = _stored_package(request, ontology_id, version)
    return _attachment(export_owl(package), "application/rdf+xml", f"{ontology_id}.owl.rdf")


@portable_export_router.get("/{ontology_id}/jsonld")
@_map_errors
def export_stored_jsonld(request, ontology_id: str, version: str = Query(UNSTAMPED_VERSION)):
    """The caller tenant's stored ontology as JSON-LD 1.1."""
    package = _stored_package(request, ontology_id, version)
    return _attachment(export_jsonld(package), "application/ld+json", f"{ontology_id}.jsonld")


@portable_export_router.get("/{ontology_id}/osi")
@_map_errors
def export_stored_osi(request, ontology_id: str, version: str = Query(UNSTAMPED_VERSION)):
    """The caller tenant's stored ontology as an OSI zip bundle."""
    package = _stored_package(request, ontology_id, version)
    return _attachment(export_osi_bundle(package), "application/zip", f"{ontology_id}.osi.zip")


# ---------------------------------------------------------------------------
# POST /document — stateless export of an uploaded document
# ---------------------------------------------------------------------------


def _export_odl(package: OntologyPackage) -> bytes:
    return render_odl(package).encode("utf-8")


#: ``?format=`` -> (renderer, content type, filename suffix).
RENDERERS = {
    "owl": (export_owl, "application/rdf+xml", "owl.rdf"),
    "jsonld": (export_jsonld, "application/ld+json", "jsonld"),
    "osi": (export_osi_bundle, "application/zip", "osi.zip"),
    "odl": (_export_odl, "application/yaml", "odl.yaml"),
}


@portable_export_router.post("/document")
@_map_errors
def export_uploaded_document(
    request,
    format: str = Query("owl"),  # noqa: A002 - public query parameter name
):
    """Export an uploaded ODL YAML/JSON document in the requested format."""
    renderer = RENDERERS.get(format)
    if renderer is None:
        raise HttpError(
            400, f"unknown format {format!r}; use one of: " + ", ".join(sorted(RENDERERS))
        )
    content_type = (request.headers.get("Content-Type") or "").split(";")[0].strip().lower()
    if content_type not in DOCUMENT_CONTENT_TYPES:
        raise HttpError(
            415,
            f"unsupported Content-Type {content_type!r}; send one of: "
            + ", ".join(sorted(DOCUMENT_CONTENT_TYPES)),
        )
    raw = request.body
    if not raw:
        raise HttpError(400, "request body must contain an ODL YAML/JSON document")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise HttpError(400, f"request body is not valid UTF-8: {exc}") from exc
    package = parse_odl(text, filename="<uploaded>")
    auth = getattr(request, "auth", None)
    tenant_id = str(getattr(auth, "tenant_id", "") or "")
    if not tenant_id:
        raise HttpError(403, "tenant claim required to export a document")
    from apps.governance.export_http import authorize_request_download

    authorize_request_download(
        request,
        tenant_id,
        resource_type="ontology_document",
        resource_id=package.header.id,
    )
    export_fn, response_type, suffix = renderer
    return _attachment(export_fn(package), response_type, f"{package.header.id}.{suffix}")
