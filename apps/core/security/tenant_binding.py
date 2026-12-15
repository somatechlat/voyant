"""JWT ↔ ``X-Tenant-ID`` binding — the single tenant-identity contract.

Every data-plane tenant resolution in the platform flows through this module
(``get_tenant_id`` in :mod:`apps.core.middleware`, the scraper and lineage
fail-closed helpers, and the request-entry middleware). The contract is
fail-closed:

1.  **A validated JWT principal is authoritative.** The tenant is the token's
    ``tenant_id`` claim (``KeycloakAuth.validate_token`` resolves a missing
    claim to the deployment default tenant — single-tenant contract;
    multi-tenant deployments MUST map the claim in their IdP). An
    ``X-Tenant-ID`` header that disagrees is rejected (403) — it is a
    spoofing attempt or a client bug, and both must surface. A principal
    whose tenant resolves to empty scopes nothing (403).
2.  **A presented-but-unvalidated Bearer token never downgrades silently.**
    When auth is enforced and the token cannot be validated, the request is
    rejected (401). It is never re-scoped as anonymous header trust.
3.  **Selecting a tenant requires an identity when auth is enforced.** A bare
    ``X-Tenant-ID`` claim with no principal is rejected (403). With no
    identity claim at all the request is unscoped system traffic and the
    caller decides (``bind_tenant`` returns ``None``; the data-plane helper
    raises 400 because data access cannot be scoped).
4.  **Auth-disabled mode is an explicit developer/test opt-out**, the same
    class of opt-out as PLAINTEXT transport: when
    :func:`apps.core.security.auth._auth_disabled` reports disabled (``env=
    local`` or ``VOYANT_SECURITY_ENABLED=false``), the header is trusted
    exactly as before, so local development and the test suite keep their
    documented header-driven tenancy.
"""

from __future__ import annotations

from typing import Any

from ninja.errors import HttpError

from apps.core.security.auth import _auth_disabled, _get_bearer_token


def auth_enforced() -> bool:
    """Return True when JWT tenancy is enforced (production posture)."""
    return not _auth_disabled()


def bind_tenant(
    user: Any | None,
    header_tenant: str | None,
    token_present: bool,
    enforced: bool,
) -> str | None:
    """Bind the requested tenant identity to the authenticated principal.

    Args:
        user: The validated principal (``apps.core.security.auth.User``) or
            ``None`` when no token could be validated for this request.
        header_tenant: The raw ``X-Tenant-ID`` header value (``None`` when the
            header is absent).
        token_present: True when the request carries a Bearer token.
        enforced: True when auth enforcement is active.

    Returns:
        The bound tenant id, or ``None`` when the request carries no tenant
        identity at all (unscoped system/public traffic).

    Raises:
        HttpError: 403 on a mismatched or unverifiable tenant claim, 401 when
            a presented token could not be validated under enforcement.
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

    if token_present and enforced:
        raise HttpError(
            401,
            "Bearer token could not be validated; tenant selection denied",
        )

    if header is not None:
        if enforced:
            raise HttpError(
                403,
                "X-Tenant-ID requires an authenticated principal when "
                "security is enforced",
            )
        # Explicit dev/test opt-out (auth disabled): header-driven tenancy.
        return header

    return None


def resolve_request_tenant(request: Any, user: Any | None = None) -> str | None:
    """Bind this request's tenant identity (``None`` when unscoped).

    When ``user`` is not given, the principal resolved by ``RBACMiddleware``
    (``current_user_var``) is used.
    """
    if user is None:
        from apps.core.middleware import current_user_var

        user = current_user_var.get()
    header = request.headers.get("X-Tenant-ID") if request is not None else None
    token_present = (
        bool(_get_bearer_token(request)) if request is not None else False
    )
    return bind_tenant(user, header, token_present, auth_enforced())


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
