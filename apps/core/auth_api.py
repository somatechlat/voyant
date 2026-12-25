"""
Authentication API — Keycloak login endpoints for humans and agents.

Human login:  POST /auth/login  {username, password} → {access_token, refresh_token, user}
Agent login:  POST /auth/token  {client_id, client_secret} → {access_token, token_type}
Token refresh: POST /auth/refresh {refresh_token} → {access_token}
Logout:       POST /auth/logout
Who am I:     GET /auth/me
"""

from __future__ import annotations

import logging
from typing import Any

import httpx
from jose import jwt  # type: ignore
from ninja import Router, Schema
from ninja.errors import HttpError

from apps.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

auth_router = Router(tags=["auth"])


# ── Schemas ─────────────────────────────────────────────────────────────────


class LoginRequest(Schema):
    username: str
    password: str


class TokenRequest(Schema):
    client_id: str
    client_secret: str


class RefreshRequest(Schema):
    refresh_token: str


class AuthResponse(Schema):
    access_token: str
    refresh_token: str = ""
    expires_in: int = 0
    token_type: str = "Bearer"
    user: dict[str, Any] = {}


class UserInfo(Schema):
    user_id: str
    email: str
    username: str
    tenant_id: str
    realm: str
    roles: list[str]
    permissions: list[str]


# ── Keycloak helpers ────────────────────────────────────────────────────────


def _keycloak_token(body: dict[str, str]) -> dict[str, Any]:
    """Exchange credentials for a Keycloak token."""
    token_url = (
        f"{settings.keycloak_url}/realms/{settings.keycloak_realm}/protocol/openid-connect/token"
    )
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(token_url, data=body)
            resp.raise_for_status()
            return resp.json()
    except httpx.HTTPStatusError as exc:
        detail = exc.response.json().get("error_description", str(exc))
        raise HttpError(401, f"Authentication failed: {detail}")
    except httpx.HTTPError as exc:
        raise HttpError(503, f"Keycloak unavailable: {exc}")


def _decode_token_info(token: str) -> dict[str, Any]:
    """Decode the JWT claims into the stated identity of the principal.

    Identity law (VOY-ARCH-LAW-00 §7): the claims chain is the source — the
    caller's stated value, else the entity's own stated claim. ``tenant_id``
    and ``realm`` are NEVER invented: a token whose claims state neither is
    REFUSED at issuance with a named 401, and unreadable claims are a named
    refusal too — never a silent empty envelope. This dict is the identity
    every client binds its session context from, so an invented value here
    would poison every downstream tenant scope.

    Decodes without signature verification because the token was minted by
    the Keycloak exchange in ``_keycloak_token`` moments earlier; the claims
    themselves (sub / tenant_id / iss) are read verbatim from that exchange.
    """
    try:
        payload = jwt.get_unverified_claims(token)
    except Exception as exc:
        raise HttpError(
            401,
            "identity required: the token's identity claims are unreadable "
            f"({exc}); identity is never invented",
        ) from exc

    realm_access = payload.get("realm_access", {})
    roles = realm_access.get("roles", [])

    tenant_id = payload.get("tenant_id") or ""
    if not str(tenant_id).strip():
        raise HttpError(
            401,
            "identity required: state the caller's tenant claim; tenant_id is never invented",
        )

    # The realm is the token issuer's stated realm claim, else the declared
    # config realm the credential exchange ran against (settings.keycloak_realm
    # — the same resolution apps/core/security/auth.py validates). Neither
    # stated = refuse: a realm is never invented.
    realm = _extract_realm(payload.get("iss", "")) or (settings.keycloak_realm or "")
    if not str(realm).strip():
        raise HttpError(
            401,
            "identity required: state the caller's realm claim; realm is never invented",
        )

    return {
        "user_id": payload.get("sub", ""),
        "email": payload.get("email", ""),
        "username": payload.get("preferred_username", ""),
        "tenant_id": tenant_id,
        "realm": realm,
        "roles": roles,
        "permissions": _derive_permissions(roles),
    }


def _extract_realm(issuer: str) -> str:
    """Parse the realm stated by the token issuer claim (``.../realms/<name>``).

    Returns the stated realm verbatim; ``""`` when the issuer states none
    (unstated — a realm is never invented, VOY-ARCH-LAW-00). The caller
    resolves the declared-config realm next and refuses a realm-less token.
    """
    parts = issuer.rstrip("/").split("/")
    return parts[-1] if len(parts) >= 2 and parts[-2].lower() == "realms" else ""


def _derive_permissions(roles: list[str]) -> list[str]:
    role_map = {
        "voyant-admin": ["*"],
        "voyant-engineer": [
            "read:*",
            "write:sources",
            "write:jobs",
            "execute:sql",
            "execute:presets",
        ],
        "voyant-analyst": ["read:*", "execute:sql", "execute:presets"],
        "voyant-viewer": ["read:dashboards", "read:reports", "read:artifacts"],
    }
    permissions = []
    for role in roles:
        if role in role_map:
            permissions.extend(role_map[role])
    return list(set(permissions))


# ── Endpoints ───────────────────────────────────────────────────────────────


@auth_router.post("/login", response=AuthResponse)
def login(request, payload: LoginRequest):
    """
    Human login via Keycloak password grant.

    Exchanges username + password for an access token.
    Returns user info decoded from the JWT.
    """
    data = _keycloak_token(
        {
            "grant_type": "password",
            "client_id": settings.keycloak_client_id,
            "client_secret": settings.keycloak_client_secret,
            "username": payload.username,
            "password": payload.password,
            "scope": "openid profile email",
        }
    )

    access_token = data.get("access_token", "")
    refresh_token = data.get("refresh_token", "")
    expires_in = data.get("expires_in", 300)
    user = _decode_token_info(access_token)

    return AuthResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=expires_in,
        user=user,
    )


@auth_router.post("/token", response=AuthResponse)
def agent_token(request, payload: TokenRequest):
    """
    Agent/service login via Keycloak client credentials grant.

    For MCP tools, automated agents, and service-to-service auth.
    """
    data = _keycloak_token(
        {
            "grant_type": "client_credentials",
            "client_id": payload.client_id,
            "client_secret": payload.client_secret,
            "scope": "openid",
        }
    )

    access_token = data.get("access_token", "")
    expires_in = data.get("expires_in", 300)
    user = _decode_token_info(access_token)

    return AuthResponse(
        access_token=access_token,
        expires_in=expires_in,
        user=user,
    )


@auth_router.post("/refresh", response=AuthResponse)
def refresh(request, payload: RefreshRequest):
    """Refresh an expired access token."""
    data = _keycloak_token(
        {
            "grant_type": "refresh_token",
            "client_id": settings.keycloak_client_id,
            "client_secret": settings.keycloak_client_secret,
            "refresh_token": payload.refresh_token,
        }
    )

    access_token = data.get("access_token", "")
    refresh_token = data.get("refresh_token", "")
    expires_in = data.get("expires_in", 300)
    user = _decode_token_info(access_token)

    return AuthResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=expires_in,
        user=user,
    )


@auth_router.get("/me", response=UserInfo)
def me(request):
    """Get current authenticated user info from the Bearer token."""
    from apps.core.security.auth import get_current_user

    user = get_current_user(request)
    return UserInfo(
        user_id=user.user_id,
        email=user.email,
        username=user.username,
        tenant_id=user.tenant_id,
        realm=user.realm,
        roles=user.roles,
        permissions=user.permissions,
    )


@auth_router.post("/logout")
def logout(request):
    """Logout — client should discard tokens."""
    return {
        "status": "ok",
        "message": "Discard your tokens. Keycloak session revoked client-side.",
    }
