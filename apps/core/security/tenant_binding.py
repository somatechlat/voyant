"""JWT ↔ ``X-Tenant-ID`` binding — the single tenant-identity contract.

Every data-plane tenant resolution in the platform flows through this module
(``get_tenant_id`` in :mod:`apps.core.middleware`, the scraper and lineage
fail-closed helpers, and the request-entry middleware). The contract is
fail-closed, in every environment (VOY-ARCH-LAW-00 §7: one production path,
no dev-mode branches):

1.  **A validated JWT principal is authoritative.** The tenant is the token's
    ``tenant_id`` claim (``KeycloakAuth.validate_token`` passes a missing
    claim through as empty — never substituted). An ``X-Tenant-ID`` header
    that disagrees is rejected (403) — it is a spoofing attempt or a client
    bug, and both must surface. A principal whose tenant resolves to empty
    scopes nothing (403).
2.  **A presented-but-unvalidated Bearer token never downgrades silently.**
    The request is rejected (401). It is never re-scoped as anonymous header
    trust.
3.  **Selecting a tenant requires an identity.** A bare ``X-Tenant-ID``
    claim with no principal is rejected (403). With no identity claim at all
    the request is unscoped system traffic and the caller decides
    (``bind_tenant`` returns ``None``; the data-plane helper raises 400
    because data access cannot be scoped).
4.  **There is no auth-disabled mode.** The former developer/test opt-out
    (trusted bare ``X-Tenant-ID`` headers, ignored unvalidated tokens) was a
    bypass and has been deleted. Enforcement is unconditional: the same
    refusal a production caller gets, a test or local caller gets. Tests
    authenticate with real signed tokens or assert the named refusal.
"""

from __future__ import annotations

from typing import Any

from ninja.errors import HttpError

from apps.core.security.auth import _get_bearer_token


def auth_enforced() -> bool:
    """Return True: JWT tenancy is always enforced (VOY-ARCH-LAW-00).

    Kept as a named API because :mod:`apps.core.middleware` and the test
    matrix read the posture from here. The former switch
    (``not _auth_disabled()``) is gone — there is no configuration that
    turns enforcement off, and this function is not one either: it states
    the only posture the platform has.
    """
    return True


def bind_tenant(
    user: Any | None,
    header_tenant: str | None,
    token_present: bool,
) -> str | None:
    """Bind the requested tenant identity to the authenticated principal.

    Args:
        user: The validated principal (``apps.core.security.auth.User``) or
            ``None`` when no token could be validated for this request.
        header_tenant: The raw ``X-Tenant-ID`` header value (``None`` when the
            header is absent).
        token_present: True when the request carries a Bearer token.

    Returns:
        The bound tenant id, or ``None`` when the request carries no tenant
        identity at all (unscoped system/public traffic).

    Raises:
        HttpError: 403 on a mismatched or unverifiable tenant claim, 401 when
            a presented token could not be validated. There is no
            non-enforcing mode (VOY-ARCH-LAW-00): header trust without a
            principal is refused, never granted.
    """
    header = (header_tenant or "").strip() or None

    if user is not None:
        token_tenant = (getattr(user, "tenant_id", "") or "").strip()
        if not token_tenant:
            raise HttpError(
                403,
                "Authenticated token has no tenant claim (tenant_id); "
                "refusing to scope data to an unclaimed tenant",
            )
        if header is not None and header != token_tenant:
            raise HttpError(
                403,
                f"X-Tenant-ID '{header}' does not match the authenticated "
                f"token's tenant '{token_tenant}'",
            )
        return token_tenant

    if token_present:
        raise HttpError(
            401,
            "Bearer token could not be validated; tenant selection denied",
        )

    if header is not None:
        raise HttpError(
            403,
            "X-Tenant-ID requires an authenticated principal; refusing "
            "header-trust tenant selection (no auth-disabled mode — "
            "VOY-ARCH-LAW-00)",
        )

    return None


def resolve_request_tenant(request: Any, user: Any | None = None) -> str | None:
    """Bind this request's tenant identity (``None`` when unscoped).

    When ``user`` is not given, the principal resolved by ``RBACMiddleware``
    (``current_user_var``) is used.

    Declared device-auth routes (lane P0-E2): the identity is the DEVICE's own
    claim — the sensor row verified by
    ``apps.sensors.api_ingest.require_device_identity`` at the auth seam. The
    tenant of a device push is the authenticated device's ``tenant_id``; it is
    never taken from a header and never from an IdP principal (a device is not
    one). A stated ``X-Tenant-ID`` is honoured only when it matches the
    authenticated device's claim — the same mismatch refusal as the JWT plane.
    """
    from apps.core.security.route_auth import (
        DEVICE_IDENTITY_REQUEST_ATTR,
        SERVICE_IDENTITY_REQUEST_ATTR,
    )

    service = getattr(request, SERVICE_IDENTITY_REQUEST_ATTR, None) if request is not None else None
    if service is not None:
        return service["tenant_id"]

    device = getattr(request, DEVICE_IDENTITY_REQUEST_ATTR, None) if request is not None else None
    if device is not None:
        header = request.headers.get("X-Tenant-ID")
        if header and header != device.tenant_id:
            raise HttpError(
                403,
                f"X-Tenant-ID '{header}' does not match the authenticated "
                f"device's tenant '{device.tenant_id}'",
            )
        return device.tenant_id
    if user is None:
        from apps.core.middleware import current_user_var

        user = current_user_var.get()
    header = request.headers.get("X-Tenant-ID") if request is not None else None
    token_present = bool(_get_bearer_token(request)) if request is not None else False
    return bind_tenant(user, header, token_present)


def require_request_tenant(request: Any, user: Any | None = None) -> str:
    """Data-plane tenant: the bound identity, or fail-closed 400.

    Data access must be scoped to a stated identity; a request that resolves
    to no tenant at all is rejected instead of being silently assigned to a
    shared default tenant (a data-leak vector).
    """
    tenant_id = resolve_request_tenant(request, user)
    if tenant_id is None:
        raise HttpError(
            400,
            "Tenant identity required: authenticate or state X-Tenant-ID",
        )
    return tenant_id
