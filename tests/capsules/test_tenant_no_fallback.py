# pyright: ignore[reportArgumentType]
"""VOY-ARCH-LAW-00 (tenant-fallback purge, wave P0 lane P0-D) — capsule surface.

Every removal ships a test asserting the failure now FAILS:

-   every capsule API endpoint REFUSES a request with no verifiable tenant
    identity (403, named reason) — it is never scoped to an invented
    ``"default"`` tenant or realm (``getattr(user, ..., "default")`` removals);
-   an explicit tenant claim in the install/run payload that disagrees with the
    bound identity is refused (403, named reason) — mirroring the verified
    binding law of ``apps/core/security/tenant_binding.py`` — never silently
    re-scoped or defaulted;
-   the export of a capsule with no tenant claim FAILS loudly (named
    ``ValueError``) and a memory-pointer tenant is derived from the capsule's
    own verified tenant — never invented as ``"default"``;
-   the import of a bundle that states no tenant is REFUSED with a named
    error instead of landing in ``"default"``.

The auth boundary is not mocked: the principal is the real
``apps.core.security.auth.User`` dataclass carrying the broken claims under
test. Per the suite's No-Mocks rule there are no MagicMock/monkeypatch
stand-ins — only inline minimal objects (the refusal guards read nothing
else). DB-backed cases follow the sibling module's convention and are
skipped, visibly, when PostgreSQL is offline.
"""

from __future__ import annotations

import socket
from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

import pytest
from ninja.errors import HttpError

from apps.capsules import api as capsules_api
from apps.capsules.models import Capsule
from apps.capsules.schemas import (
    CapsuleCreateRequest,
    CapsuleInstallRequest,
    CapsuleMemoryPointer,
    CapsuleRunRequest,
)
from apps.capsules.services.capsule_export import (
    _compute_checksum,
    _export_capsule_core,
    export_capsule,
)
from apps.capsules.services.capsule_import import (
    import_capsule,
    import_tenant_capsules,
)
from apps.capsules.services.capsule_registry import (
    discover_capsules,
    install_capsule,
    load_capsule_by_id,
)
from apps.core.security.auth import User

# ---------------------------------------------------------------------------
# Helpers: inline minimal objects
# ---------------------------------------------------------------------------

_RID = "00000000-0000-0000-0000-000000000000"


@dataclass
class FakeRequest:
    """Minimal stand-in for a Ninja request — the endpoints read only ``auth``."""

    auth: Any = None


@dataclass
class TenantlessCapsule:
    """Minimal stand-in carrying only what the export refusal guard reads."""

    id: Any = field(default_factory=uuid4)
    tenant_id: str = ""


def _user(tenant: str, realm: str = "voyant") -> User:
    """A real ``User`` principal carrying the claims under test."""
    return User(
        user_id="u-p0d",
        email="p0d@example.com",
        username="p0d",
        tenant_id=tenant,
        realm=realm,
        roles=[],
        permissions=[],
        token="real-jwt",
    )


def _endpoint_calls(request: FakeRequest) -> dict[str, Any]:
    """Every capsule endpoint, invoked exactly as the router invokes it."""
    return {
        "registry": lambda: capsules_api.list_registry(request),
        "registry_get": lambda: capsules_api.get_capsule_definition(request, _RID),
        "install": lambda: capsules_api.install_capsule_endpoint(
            request, CapsuleInstallRequest(capsule_id="c-1")
        ),
        "installed": lambda: capsules_api.list_installed(request),
        "uninstall": lambda: capsules_api.uninstall_capsule_endpoint(request, _RID),
        "run": lambda: capsules_api.run_capsule(request, CapsuleRunRequest(installation_id="i-1")),
        "instance": lambda: capsules_api.get_instance(request, _RID),
        "create": lambda: capsules_api.create_capsule(
            request, CapsuleCreateRequest(name="law-probe")
        ),
        "certify": lambda: capsules_api.certify_capsule_endpoint(request, _RID),
        "activate": lambda: capsules_api.activate_capsule_endpoint(request, _RID),
        "suspend": lambda: capsules_api.suspend_capsule_endpoint(request, _RID),
        "archive": lambda: capsules_api.archive_capsule_endpoint(request, _RID),
        "import": lambda: capsules_api.import_capsule_endpoint(
            request, {"capsule": {"name": "x", "version": "1.0.0"}}
        ),
        "export": lambda: capsules_api.export_capsule_endpoint(request, _RID),
    }


ENDPOINTS = sorted(_endpoint_calls(FakeRequest()))


# ---------------------------------------------------------------------------
# API endpoints: an unverifiable tenant identity FAILS every endpoint
# ---------------------------------------------------------------------------


class TestCapsuleEndpointsRefuseUnclaimedIdentity:
    """The former `... else "default"` sites: the failure now FAILS (403)."""

    @pytest.mark.parametrize("endpoint", ENDPOINTS)
    def test_no_principal_refused(self, endpoint):
        with pytest.raises(HttpError) as exc:
            _endpoint_calls(FakeRequest(auth=None))[endpoint]()
        assert exc.value.status_code == 403
        assert "no authenticated principal" in exc.value.message
        assert "unclaimed tenant" in exc.value.message

    @pytest.mark.parametrize("endpoint", ENDPOINTS)
    def test_empty_tenant_claim_refused(self, endpoint):
        request = FakeRequest(auth=_user(""))
        with pytest.raises(HttpError) as exc:
            _endpoint_calls(request)[endpoint]()
        assert exc.value.status_code == 403
        # Named reason mirrors apps/core/security/tenant_binding.py:72's shape.
        assert "no tenant claim (tenant_id)" in exc.value.message
        assert "unclaimed tenant" in exc.value.message

    @pytest.mark.parametrize("endpoint", ENDPOINTS)
    def test_blank_tenant_claim_refused(self, endpoint):
        request = FakeRequest(auth=_user("   "))
        with pytest.raises(HttpError) as exc:
            _endpoint_calls(request)[endpoint]()
        assert exc.value.status_code == 403
        assert "no tenant claim (tenant_id)" in exc.value.message

    @pytest.mark.parametrize("endpoint", ENDPOINTS)
    def test_realm_less_principal_refused(self, endpoint):
        request = FakeRequest(auth=_user("acme", realm=""))
        with pytest.raises(HttpError) as exc:
            _endpoint_calls(request)[endpoint]()
        assert exc.value.status_code == 403
        assert "no realm claim" in exc.value.message

    def test_verified_identity_resolves_unchanged(self):
        # Honest control: the refusal is not blanket — a verified identity
        # resolves to exactly the principal's own claims.
        assert capsules_api._require_tenant_identity(_user("acme")) == ("acme", "voyant")


# ---------------------------------------------------------------------------
# Stated tenant claims are verified, never trusted and never defaulted
# ---------------------------------------------------------------------------


class TestStatedTenantClaimsAreVerified:
    """The former `payload.tenant_id or "default"` sites at install/run."""

    def test_install_payload_tenant_mismatch_refused(self):
        request = FakeRequest(auth=_user("acme"))
        payload = CapsuleInstallRequest(capsule_id="c-1", tenant_id="other-tenant")
        with pytest.raises(HttpError) as exc:
            capsules_api.install_capsule_endpoint(request, payload)
        assert exc.value.status_code == 403
        assert "does not match the authenticated token's tenant" in exc.value.message
        assert "'other-tenant'" in exc.value.message

    def test_run_payload_tenant_mismatch_refused(self):
        request = FakeRequest(auth=_user("acme"))
        payload = CapsuleRunRequest(installation_id="i-1", tenant_id="other-tenant")
        with pytest.raises(HttpError) as exc:
            capsules_api.run_capsule(request, payload)
        assert exc.value.status_code == 403
        assert "does not match the authenticated token's tenant" in exc.value.message

    def test_absent_or_matching_claim_is_not_refused(self):
        capsules_api._refuse_tenant_mismatch(None, "acme", "install")
        capsules_api._refuse_tenant_mismatch("acme", "acme", "install")


# ---------------------------------------------------------------------------
# Export: a capsule with no tenant claim FAILS the export loudly
# ---------------------------------------------------------------------------


class TestExportTenantLaw:
    """The former `capsule.tenant_id or "default"` export site."""

    def test_export_core_refuses_tenantless_capsule(self):
        with pytest.raises(ValueError) as exc:
            _export_capsule_core(TenantlessCapsule(tenant_id=""))
        assert "no tenant claim (tenant_id)" in str(exc.value)
        assert "refusing to export" in str(exc.value)

    def test_export_core_refuses_blank_tenant_capsule(self):
        with pytest.raises(ValueError) as exc:
            _export_capsule_core(TenantlessCapsule(tenant_id="   "))
        assert "no tenant claim (tenant_id)" in str(exc.value)


# ---------------------------------------------------------------------------
# Import: a bundle that states no tenant is REFUSED, never defaulted
# ---------------------------------------------------------------------------


class TestImportTenantLaw:
    """The former `... .get("tenant", "default")` import sites."""

    def test_import_refuses_bundle_without_any_tenant(self):
        result = import_capsule({"capsule": {"name": "x", "version": "1.0.0"}}, skip_checksum=True)
        assert result.success is False
        assert result.capsule is None
        assert "no tenant" in result.error
        assert "refusing to import into an unclaimed tenant" in result.error

    def test_tenant_export_import_refuses_bundle_without_tenant(self):
        bundle: dict[str, Any] = {"capsules": []}
        bundle["export_checksum"] = _compute_checksum(bundle)
        result = import_tenant_capsules(bundle)
        assert result["failure_count"] == 1
        assert result["successful_imports"] == []
        assert (
            "refusing to import into an unclaimed tenant" in (result["failed_imports"][0]["error"])
        )

    def test_stated_target_tenant_is_honored(self):
        # Honest control: a stated target tenant proceeds — the law removes
        # the invented default, not the import itself.
        bundle: dict[str, Any] = {"capsules": []}
        bundle["export_checksum"] = _compute_checksum(bundle)
        result = import_tenant_capsules(bundle, target_tenant_id="acme")
        assert result["failure_count"] == 0
        assert result["failed_imports"] == []


# ---------------------------------------------------------------------------
# Realm identity: a realm is never invented (lead follow-up, wave P0 gate)
# ---------------------------------------------------------------------------


class TestRealmIdentityLaw:
    """The former `realm: str = "default"` service-contract defaults.

    The API always passes the verified realm claim
    (``_require_tenant_identity``) — these guards make direct service calls
    equally honest: a blank realm can never drive an access decision. The
    refusals fire BEFORE any query/write, so no DB is needed to prove them.
    """

    @pytest.mark.parametrize("realm", ["", "   ", None])
    def test_discover_refuses_unclaimed_realm(self, realm):
        with pytest.raises(ValueError) as exc:
            discover_capsules("acme", realm)  # type: ignore[arg-type]
        assert "realm identity required" in str(exc.value)
        assert "never invented" in str(exc.value)

    @pytest.mark.parametrize("realm", ["", "   ", None])
    def test_install_refuses_unclaimed_realm(self, realm):
        with pytest.raises(ValueError) as exc:
            install_capsule(_RID, "acme", realm)  # type: ignore[arg-type]
        assert "realm identity required" in str(exc.value)

    @pytest.mark.parametrize("realm", ["", "   ", None])
    def test_load_refuses_unclaimed_realm(self, realm):
        with pytest.raises(ValueError) as exc:
            load_capsule_by_id(_RID, "acme", realm)  # type: ignore[arg-type]
        assert "realm identity required" in str(exc.value)


# ---------------------------------------------------------------------------
# Memory pointer: the tenant field is never invented
# ---------------------------------------------------------------------------


class TestMemoryPointerHonestEmpty:
    def test_memory_pointer_tenant_is_honest_empty_not_default(self):
        pointer = CapsuleMemoryPointer()
        assert pointer.tenant == ""
        assert pointer.tenant != "default"

    def test_memory_pointer_stated_tenant_kept(self):
        assert CapsuleMemoryPointer(tenant="acme").tenant == "acme"


# ---------------------------------------------------------------------------
# DB-backed: the public export/import paths against real models
# ---------------------------------------------------------------------------

DB_AVAILABLE = False
try:
    _sock = socket.create_connection(("localhost", 45432), timeout=1)
    _sock.close()
    DB_AVAILABLE = True
except OSError:
    # DB not reachable — DB-backed tests are skipped visibly via the marker.
    DB_AVAILABLE = False


def _make_capsule(**kwargs) -> Capsule:
    defaults = {
        "name": "p0d-capsule",
        "version": "1.0.0",
        "tenant_id": "acme",
        "realm": "voyant",
        "status": Capsule.STATUS_DRAFT,
        "execution_graph": [],
        "parameters_schema": {},
    }
    defaults.update(kwargs)
    return Capsule.objects.create(**defaults)


@pytest.mark.skipif(not DB_AVAILABLE, reason="Database unreachable on localhost:45432")
@pytest.mark.django_db(transaction=True)
class TestExportImportTenantLawDB:
    def test_export_refuses_capsule_without_tenant(self):
        capsule = _make_capsule(name="tenantless-export", tenant_id="")
        with pytest.raises(ValueError) as exc:
            export_capsule(capsule.id)
        assert "no tenant claim (tenant_id)" in str(exc.value)
        assert "refusing to export" in str(exc.value)

    def test_export_never_invents_memory_pointer_tenant(self):
        capsule = _make_capsule(
            name="mp-tenant",
            memory_pointer={"namespace": "agent_mem", "recall_limit": 5},
        )
        bundle = export_capsule(capsule.id)
        memory_pointer = bundle["capsule"]["memory_pointer"]
        assert memory_pointer["tenant"] == "acme"
        assert memory_pointer["tenant"] != "default"

    def test_import_adopts_bundle_stated_tenant(self):
        result = import_capsule(
            {
                "capsule": {
                    "name": "bundle-tenant-capsule",
                    "version": "1.0.0",
                    "tenant": "acme-bundle",
                    "soul": {"system_prompt": "honest"},
                }
            },
            skip_checksum=True,
        )
        assert result.success, result.error
        assert result.capsule.tenant_id == "acme-bundle"
        assert result.capsule.tenant_id != "default"

    def test_import_never_invents_a_realm(self):
        """A bundle that states no realm lands with an HONEST EMPTY realm —
        never the invented ``"default"`` (VOY-ARCH-LAW-00 §7)."""
        result = import_capsule(
            {
                "capsule": {
                    "name": "realmless-capsule",
                    "version": "1.0.0",
                    "tenant": "acme-bundle",
                    "soul": {"system_prompt": "honest"},
                }
            },
            skip_checksum=True,
        )
        assert result.success, result.error
        assert result.capsule.realm == ""
        assert result.capsule.realm != "default"

    def test_import_stated_target_realm_is_honored_verbatim(self):
        """A stated target realm is the destination — stated values are kept,
        only the INVENTED default is removed."""
        result = import_capsule(
            {
                "capsule": {
                    "name": "realmed-capsule",
                    "version": "1.0.0",
                    "tenant": "acme-bundle",
                    "soul": {"system_prompt": "honest"},
                }
            },
            target_realm="acme-realm",
            skip_checksum=True,
        )
        assert result.success, result.error
        assert result.capsule.realm == "acme-realm"

    def test_stated_realm_proceeds_to_the_real_lookup(self):
        """Honest control: a stated realm reaches the lookup (the capsule does
        not exist — the point is the realm guard no longer refuses)."""
        with pytest.raises(ValueError, match="not found"):
            load_capsule_by_id(_RID, "acme", "acme-realm")
