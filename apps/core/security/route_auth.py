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
import re
from dataclasses import dataclass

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
    return RouteAuthMode.DEVICE if match_device_route(method, path) else RouteAuthMode.JWT
