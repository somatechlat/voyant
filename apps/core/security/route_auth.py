"""Declared route-auth modes: which authentication each route uses.

VOY-ARCH-LAW-00 (lane P0-E2, lead-ruled adjudication (b)): every route states
its authentication explicitly and there is exactly ONE production auth path
per concern. The JWT/IdP gate (``RBACMiddleware._resolve_user``) consumes
``Authorization: Bearer`` only on routes that declare JWT auth; a declared
device-auth route is never offered the JWT gate and authenticates through the
real per-device token check (``apps.sensors.api_ingest.require_device_identity``
→ ``apps.sensors.auth.authenticate_device``, device-hash verification). There
is NO fallback chain: "try JWT, if it fails try device" is forbidden — the
source states which auth a route uses, and a device token is never tried
against the IdP nor a JWT against the device hash.

This module is the ONE auditable place where device-auth routes are declared.
Anything not declared here is JWT auth (fail-closed: an undeclared route is
never treated as a device route, so a device token presented there is refused
by the JWT gate with the named reason).

Wire contract (preserved, not changed): the device plane carries its token in
``Authorization: Bearer <device token>``. That is the published sensors API
contract — ``apps/sensors/auth.py`` ("Devices authenticate their reading
pushes with a per-device bearer token"; "The incoming HTTP request carrying
``Authorization: Bearer``"), the shipped device client
``docker/mqtt_bridge/bridge.py:20`` ("Authorization: Bearer <device token>"),
and RFP-16-ARTEMIS-V5 IoT-1/IoT-2 + "per-device bearer tokens"
(``docs/rfp/RFP-16-ARTEMIS-V5.md:59,72``). Because the spec pins the wire
contract, the registry shape is used and the dedicated ``X-Device-Token``
header alternative is ruled out (spec conformance wins).
"""

from __future__ import annotations

import enum
import hmac
import re
from dataclasses import dataclass

#: Request attribute carrying the verified machine principal (service auth).
SERVICE_IDENTITY_REQUEST_ATTR = "_voyant_service_identity"

#: Request attribute carrying the verified device identity (a ``Sensor``).
#: Set ONLY by ``apps.sensors.api_ingest.require_device_identity`` after the
#: real device-hash check succeeds; read by
#: :mod:`apps.core.security.tenant_binding` to resolve the device's own tenant
#: claim. An unverified request never gets this attribute.
DEVICE_IDENTITY_REQUEST_ATTR = "_voyant_device_identity"


class RouteAuthMode(enum.Enum):
    """The authentication a route declares. One auth per route, never a chain."""

    #: IdP RS256 token through the JWT gate (``validate_token``). Default.
    JWT = "jwt"

    #: Per-device token through the real device-hash check
    #: (``apps.sensors.auth.authenticate_device``).
    DEVICE = "device"

    #: Machine service token (constant-time compare against the configured
    #: callback token) for internal engine callbacks.
    SERVICE = "service"


@dataclass(frozen=True)
class DeviceAuthRoute:
    """One declared device-auth route.

    ``pattern`` must capture the claimed device as ``external_id`` (the route
    path parameter) — the device identity is resolved and verified against
    that claim at the auth seam.
    """

    method: str
    pattern: re.Pattern[str]
    source: str


#: THE auditable declaration table: every route that authenticates with a
#: device token. One row per route, citing the declaring source. Keep this
#: table exact — the JWT gate skips exactly these (method, path) pairs.
DEVICE_AUTH_ROUTES: tuple[DeviceAuthRoute, ...] = (
    DeviceAuthRoute(
        method="POST",
        pattern=re.compile(r"^/v1/sensors/(?P<external_id>[^/]+)/readings$"),
        source=(
            "apps/sensors/api_ingest.py:push_readings — the route states its "
            "auth (auth=None + require_device_identity): a device push is "
            "authenticated by the device token only"
        ),
    ),
)


@dataclass(frozen=True)
class ServiceAuthRoute:
    """One declared service-auth route (machine callback principal)."""

    method: str
    pattern: re.Pattern[str]
    principal: str
    source: str


#: THE auditable declaration table: every route authenticated by a machine
#: service token (never a JWT, never a device token).
SERVICE_AUTH_ROUTES: tuple[ServiceAuthRoute, ...] = (
    ServiceAuthRoute(
        method="POST",
        pattern=re.compile(r"^/v1/internal/kestra/scrape-start$"),
        principal="kestra",
        source=(
            "apps/scraper/api_kestra_callback.py:kestra_scrape_start — Kestra "
            "schedule flows call this route with the callback bearer token only"
        ),
    ),
)


def match_service_route(method: str, path: str) -> ServiceAuthRoute | None:
    """Return the declared service-route for ``(method, path)``, if any."""
    method = (method or "").upper()
    for route in SERVICE_AUTH_ROUTES:
        if route.method == method and route.pattern.match(path or ""):
            return route
    return None


def authenticate_service_request(request, route: ServiceAuthRoute) -> None:
    """Verify the service bearer token and bind the stated tenant.

    Fail closed: an unset configured token refuses (503), a missing or wrong
    bearer token refuses (401), and a missing ``X-Tenant-ID`` refuses (400).
    The token never grants access to any other route.
    """
    from ninja.errors import HttpError

    from apps.core.config import get_settings

    header = request.headers.get("Authorization", "")
    token = header.split(" ", 1)[1].strip() if header.startswith("Bearer ") else ""
    expected = get_settings().kestra_callback_token or ""
    if not expected:
        raise HttpError(503, "Service callback token is not configured; refusing request")
    if not token or not hmac.compare_digest(token, expected):
        raise HttpError(401, "Invalid service callback token")
    tenant = (request.headers.get("X-Tenant-ID") or "").strip()
    if not tenant:
        raise HttpError(400, "X-Tenant-ID is required on a service callback")
    setattr(
        request,
        SERVICE_IDENTITY_REQUEST_ATTR,
        {"principal": route.principal, "tenant_id": tenant},
    )


def match_device_route(method: str, path: str) -> re.Match[str] | None:
    """Return the declared device-route match for ``(method, path)``, if any.

    Matching is method-scoped: ``GET /v1/sensors/{external_id}/readings`` is
    the JWT-authenticated read side (``apps/sensors/api_read.py``), never a
    device route. An unrecognized route is JWT auth (fail-closed).
    """
    method = (method or "").upper()
    for route in DEVICE_AUTH_ROUTES:
        if route.method == method:
            match = route.pattern.match(path or "")
            if match is not None:
                return match
    return None


def route_auth_mode(method: str, path: str) -> RouteAuthMode:
    """The declared auth for ``(method, path)``; JWT unless declared device."""
    if match_service_route(method, path) is not None:
        return RouteAuthMode.SERVICE
    return RouteAuthMode.DEVICE if match_device_route(method, path) else RouteAuthMode.JWT
