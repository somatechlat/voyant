"""
API Middleware for Django.

Request ID, Tenant, Soma context, and API Version handling.
"""

from __future__ import annotations

import re
import uuid
from contextvars import ContextVar
from typing import Any

from django.http import JsonResponse

# Context variables for request-scoped data
request_id_var: ContextVar[str] = ContextVar("request_id", default="")
tenant_id_var: ContextVar[str] = ContextVar("tenant_id", default="default")
api_version_var: ContextVar[str] = ContextVar("api_version", default="v1")
soma_session_id_var: ContextVar[str] = ContextVar("soma_session_id", default="")
soma_user_id_var: ContextVar[str] = ContextVar("soma_user_id", default="")
traceparent_var: ContextVar[str] = ContextVar("traceparent", default="")
authorization_var: ContextVar[str] = ContextVar("authorization", default="")
current_user_var: ContextVar[Any | None] = ContextVar("current_user", default=None)

SUPPORTED_VERSIONS = ["v1"]
DEFAULT_VERSION = "v1"
CURRENT_VERSION = "v1"

VERSION_PATTERN = re.compile(r"application/vnd\.voyant\.v(\d+)\+json")


class RequestIdMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        request_id_var.set(request_id)
        response = self.get_response(request)
        response["X-Request-ID"] = request_id
        return response


class TenantMiddleware:
    """Bind the request's tenant identity (JWT ↔ ``X-Tenant-ID``).

    Runs after ``RBACMiddleware`` (the MIDDLEWARE order is the contract) so
    the validated principal is available. The binding rule lives in
    :mod:`apps.core.security.tenant_binding` — the single source of truth.
    A violated claim (header/token mismatch, unvalidated token, or a tenant
    claim with no principal under enforcement) is rejected here, before any
    view or raw header reader can scope data by it.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        from ninja.errors import HttpError

        from apps.core.security.tenant_binding import resolve_request_tenant

        try:
            bound_tenant = resolve_request_tenant(request)
        except HttpError as exc:
            return JsonResponse({"detail": exc.message}, status=exc.status_code)
        token = tenant_id_var.set(bound_tenant or "default")
        try:
            return self.get_response(request)
        finally:
            # Restore the previous value: the tenant is request-scoped and
            # must not leak into later requests or background work running on
            # the same thread (same discipline as current_user_var above).
            tenant_id_var.reset(token)


class SomaContextMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        soma_session_id_var.set(request.headers.get("X-Soma-Session-ID", ""))
        soma_user_id_var.set(request.headers.get("X-User-ID", ""))
        traceparent_var.set(request.headers.get("traceparent", ""))
        authorization_var.set(request.headers.get("Authorization", ""))
        return self.get_response(request)


class APIVersionMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path in ("/health", "/ready", "/healthz", "/readyz"):
            return self.get_response(request)

        version = self._extract_version(request)
        if version and f"v{version}" not in SUPPORTED_VERSIONS:
            return JsonResponse(
                {
                    "error": "Not Acceptable",
                    "message": f"API version v{version} is not supported",
                    "supported_versions": SUPPORTED_VERSIONS,
                    "current_version": CURRENT_VERSION,
                },
                status=406,
                headers={"X-API-Version": CURRENT_VERSION},
            )

        api_version = f"v{version}" if version else DEFAULT_VERSION
        api_version_var.set(api_version)
        response = self.get_response(request)
        response["X-API-Version"] = api_version
        return response

    def _extract_version(self, request) -> str | None:
        if header_version := request.headers.get("X-API-Version"):
            return header_version.lstrip("v")

        accept = request.headers.get("Accept", "")
        match = VERSION_PATTERN.search(accept)
        if match:
            return match.group(1)
        return None


def get_request_id() -> str:
    return request_id_var.get()


def get_tenant_id(request=None) -> str:
    """Return the request's bound tenant identity.

    When a request is given, the tenant claim is bound to the authenticated
    principal per :mod:`apps.core.security.tenant_binding` (a mismatched
    ``X-Tenant-ID`` raises 403). Data-plane access that resolves to no
    identity at all raises 400 under enforcement instead of silently scoping
    to a shared default tenant. Background/system calls (no request) read the
    middleware-bound context variable.
    """
    if request is None:
        return tenant_id_var.get()
    from ninja.errors import HttpError

    from apps.core.security.tenant_binding import (
        auth_enforced,
        resolve_request_tenant,
    )

    bound_tenant = resolve_request_tenant(request)
    if bound_tenant is not None:
        return bound_tenant
    if auth_enforced():
        raise HttpError(
            400, "Tenant identity required: authenticate or state X-Tenant-ID"
        )
    return tenant_id_var.get()


def get_api_version() -> str:
    return api_version_var.get()


def get_soma_session_id() -> str:
    return soma_session_id_var.get()


def get_soma_user_id() -> str:
    return soma_user_id_var.get()


def get_traceparent() -> str:
    return traceparent_var.get()


def get_authorization() -> str:
    return authorization_var.get()


class RBACMiddleware:
    """
    Injects the authenticated user into a thread-local context variable.

    This allows the ORM layer (via RBACManager) to auto-filter querysets
    based on the current user's realm and tenant_id. The middleware
    resolves the Bearer token if present. Missing tokens leave the user as
    ``None`` so that public endpoints continue to work. A PRESENT but
    unvalidated token never downgrades silently: under enforcement
    (production) the request is rejected with the real failure status (401
    for a bad token, 503 when the identity provider is unreachable); with
    auth disabled (explicit dev/test opt-out) it is ignored, as before.

    Must run BEFORE ``TenantMiddleware``: the tenant binding needs the
    resolved principal (see ``voyant_project/settings.MIDDLEWARE``).
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        from ninja.errors import HttpError

        try:
            user = self._resolve_user(request)
        except HttpError as exc:
            return JsonResponse({"detail": exc.message}, status=exc.status_code)
        current_user_var.set(user)
        response = self.get_response(request)
        # Reset to None after the request to prevent leakage across contexts.
        current_user_var.set(None)
        return response

    @staticmethod
    def _resolve_user(request) -> Any | None:
        from ninja.errors import HttpError

        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return None
        token = auth_header.split(" ", 1)[1].strip()
        if not token:
            return None
        from apps.core.security.auth import get_auth
        from apps.core.security.tenant_binding import auth_enforced

        try:
            return get_auth().validate_token(token)
        except HttpError:
            if auth_enforced():
                raise
            return None
        except Exception as exc:
            if auth_enforced():
                raise HttpError(
                    500, f"Token validation failed: {exc}"
                ) from exc
            return None


def get_current_user() -> Any | None:
    return current_user_var.get()


def get_version_info() -> dict:
    return {
        "current_version": CURRENT_VERSION,
        "supported_versions": SUPPORTED_VERSIONS,
        "default_version": DEFAULT_VERSION,
        "accept_format": "application/vnd.voyant.{version}+json",
    }
