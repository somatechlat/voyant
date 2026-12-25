"""VOY-ARCH-LAW-00 identity law — token issuance (apps/core/auth_api.py).

The token envelope is the identity SOURCE: ``_decode_token_info`` carries the
STATED identity of the authenticated principal or issuance is REFUSED with a
named reason. ``"default"`` is never minted as a tenant/realm identity (test
DATA may state any string explicitly).
"""

from __future__ import annotations

import base64
import json
from types import SimpleNamespace

import pytest
from ninja.errors import HttpError

from apps.core import auth_api
from apps.core.auth_api import _decode_token_info, _extract_realm

TENANT_REFUSAL = "identity required: state the caller's tenant claim; tenant_id is never invented"
REALM_REFUSAL = "identity required: state the caller's realm claim; realm is never invented"


def _token(claims: dict) -> str:
    """A structurally valid JWT whose claims segment decodes (decode is
    unverified by design — the token was minted by the Keycloak exchange)."""

    def b64(obj: dict) -> str:
        raw = json.dumps(obj).encode()
        return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()

    return f"{b64({'alg': 'none', 'typ': 'JWT'})}.{b64(claims)}.sig"


class TestDecodeTokenInfoIdentity:
    """The stated claims chain, or a named refusal — never an invented identity."""

    def test_missing_tenant_claim_is_refused_with_named_reason(self):
        token = _token({"sub": "u-1", "iss": "https://idp.example/realms/voyant-prod"})
        with pytest.raises(HttpError) as excinfo:
            _decode_token_info(token)
        assert excinfo.value.status_code == 401
        assert TENANT_REFUSAL in str(excinfo.value)

    def test_blank_tenant_claim_is_refused_with_named_reason(self):
        token = _token(
            {"sub": "u-1", "tenant_id": "", "iss": "https://idp.example/realms/voyant-prod"}
        )
        with pytest.raises(HttpError) as excinfo:
            _decode_token_info(token)
        assert excinfo.value.status_code == 401
        assert TENANT_REFUSAL in str(excinfo.value)

    def test_missing_realm_everywhere_is_refused_with_named_reason(self, monkeypatch):
        monkeypatch.setattr(auth_api, "settings", SimpleNamespace(keycloak_realm=""))
        token = _token({"sub": "u-1", "tenant_id": "acme-eu-7"})
        with pytest.raises(HttpError) as excinfo:
            _decode_token_info(token)
        assert excinfo.value.status_code == 401
        assert REALM_REFUSAL in str(excinfo.value)

    def test_unreadable_claims_are_named_refusal_not_empty_envelope(self):
        with pytest.raises(HttpError) as excinfo:
            _decode_token_info("not-a-jwt")
        assert excinfo.value.status_code == 401
        assert "identity required" in str(excinfo.value)
        assert "identity is never invented" in str(excinfo.value)

    def test_stated_identity_proceeds_verbatim(self):
        token = _token(
            {
                "sub": "u-7",
                "email": "u7@example.com",
                "preferred_username": "u7",
                "tenant_id": "acme-eu-7",
                "iss": "https://idp.example/realms/voyant-prod",
                "realm_access": {"roles": ["voyant-analyst"]},
            }
        )
        user = _decode_token_info(token)
        assert user["tenant_id"] == "acme-eu-7"  # VERBATIM
        assert user["realm"] == "voyant-prod"  # VERBATIM from the issuer claim
        assert user["roles"] == ["voyant-analyst"]

    def test_declared_config_realm_threads_when_issuer_states_none(self, monkeypatch):
        """Documented chain step (mirrors apps/core/security/auth.py): the
        issuer claim first, else the declared config realm the credential
        exchange ran against — still never invented."""
        monkeypatch.setattr(auth_api, "settings", SimpleNamespace(keycloak_realm="voyant-cfg"))
        token = _token({"sub": "u-1", "tenant_id": "acme-eu-7", "iss": "https://idp.example/auth"})
        user = _decode_token_info(token)
        assert user["realm"] == "voyant-cfg"

    def test_extract_realm_honest_empty_when_unstated(self):
        assert _extract_realm("https://idp.example/auth") == ""  # never "default"
        assert _extract_realm("https://idp.example/realms/") == ""
        assert _extract_realm("https://idp.example/realms/voyant-prod") == "voyant-prod"


class TestIssuanceEndpoint:
    """The issuance endpoint's envelope: stated identity or named refusal.

    The handler is called directly (the request-tenant seams of the HTTP stack
    are other lanes' contract); what this site owns is the identity the login
    response carries — it comes from the exchanged token's own claims and is
    never invented.
    """

    def test_login_refuses_when_claims_state_no_tenant(self, monkeypatch):
        token = _token({"sub": "u-1", "iss": "https://idp.example/realms/voyant-prod"})
        monkeypatch.setattr(
            auth_api, "_keycloak_token", lambda body: {"access_token": token, "refresh_token": "r"}
        )
        with pytest.raises(HttpError) as excinfo:
            auth_api.login(None, auth_api.LoginRequest(username="u", password="p"))
        assert excinfo.value.status_code == 401
        assert TENANT_REFUSAL in str(excinfo.value)

    def test_login_carries_stated_identity_verbatim(self, monkeypatch):
        token = _token(
            {
                "sub": "u-7",
                "tenant_id": "acme-eu-7",
                "iss": "https://idp.example/realms/voyant-prod",
            }
        )
        monkeypatch.setattr(
            auth_api, "_keycloak_token", lambda body: {"access_token": token, "refresh_token": "r"}
        )
        response = auth_api.login(None, auth_api.LoginRequest(username="u", password="p"))
        user = response.user
        assert user["tenant_id"] == "acme-eu-7"  # VERBATIM
        assert user["realm"] == "voyant-prod"  # VERBATIM
