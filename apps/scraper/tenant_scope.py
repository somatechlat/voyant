"""Fail-closed tenant scoping for the scraper API surface.

Every scraper read and write must be scoped to the caller's tenant. The
caller's tenant identity is the ``X-Tenant-ID`` request header — the platform
convention shared with the search, sensors and scraper-workflows APIs.

The helper here is deliberately strict: a request that does not state its
tenant is rejected instead of being silently assigned to a shared default
tenant. A silent default is a data-leak vector — a request that loses its
tenant header would read and write rows belonging to another caller.
"""

from ninja.errors import HttpError

from apps.core.security.tenant_binding import resolve_request_tenant


def require_tenant_id(request) -> str:
    """Return the caller's tenant identity from the ``X-Tenant-ID`` header.

    Fail-closed contract:

    -   Missing or blank ``X-Tenant-ID`` raises HTTP 400. Nothing is assumed
        about the caller's tenant; no default tenant is substituted.
    -   The returned value MUST be passed into every queryset lookup
        (``filter``/``get_object_or_404``) and into ``tenant_id=`` on create.

    Args:
        request: The current Django Ninja request.

    Returns:
        str: The caller's tenant identifier.

    Raises:
        HttpError: 400 when the header is missing or blank.
    """
    tenant_id = (request.headers.get("X-Tenant-ID") or "").strip()
    if not tenant_id:
        raise HttpError(400, "X-Tenant-ID header is required")
    # Bind the claim to the authenticated principal (JWT tenant claim):
    # a mismatched header raises 403, and an identity-less tenant claim
    # raises 403 when security is enforced (tenant_binding.py).
    return resolve_request_tenant(request)
