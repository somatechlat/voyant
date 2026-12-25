"""Tenant isolation tests: ORM (RBACManager) + REST (X-Tenant-ID scoping).

The eval engine must never leak a suite, run, or metric across tenants — at
the manager layer (RBACManager user scoping) and at the API layer (explicit
tenant filters on every query).
"""

from __future__ import annotations

import pytest
from django.test import RequestFactory
from ninja.errors import HttpError

from apps.core.config import get_settings
from apps.core.middleware import current_user_var
from apps.core.security.auth import User
from apps.evals.api import (
    create_evaluator,
    get_run,
    get_suite,
    list_metrics,
    list_runs,
    list_suites,
    trigger_run,
)
from apps.evals.models import EvalMetric, EvalRun, EvalSuite, EvalTestCase, Evaluator
from tests.auth_support import TokenSession, jwks_patched
from tests.evals.support import ensure_test_targets  # noqa: F401  (registers test targets)

pytestmark = pytest.mark.django_db

#: Real RS256 identities (VOY-ARCH-LAW-00, P0-E test sweep): the REST half
#: used to trust a bare X-Tenant-ID header with no principal — the killed
#: bypass. Now every request states a genuinely signed token authenticated
#: through the real ``validate_token``, bound exactly as ``RBACMiddleware``
#: binds it. A real principal carries ONE realm (cross-realm tokens are
#: rejected by the auth gate), so the API-level seeds below live in that
#: realm; the ORM half (``TestRBACManagerIsolation``) keeps exercising realm
#: isolation with explicitly constructed principals.
_TOKENS = TokenSession()
REALM = get_settings().keycloak_realm


@pytest.fixture(autouse=True)
def _real_identity_boundary():
    with jwks_patched():
        yield
    _TOKENS.unbind()


def make_user(tenant_id: str, realm: str, roles=()) -> User:
    return User(
        user_id=f"user-{tenant_id}",
        email=f"{tenant_id}@example.com",
        username=tenant_id,
        tenant_id=tenant_id,
        realm=realm,
        roles=list(roles),
        permissions=["read:*"],
        token="",
    )


def request_for(tenant: str, method: str = "get"):
    factory = RequestFactory()
    return getattr(factory, method)(
        "/v1/evals/",
        headers=_TOKENS.headers(
            tenant=tenant, uid=f"u-{tenant}", roles=("voyant-viewer",), bind_context=True
        ),
    )


def seed_suite(tenant: str, realm: str, name: str) -> EvalSuite:
    suite = EvalSuite.objects.create(tenant_id=tenant, realm=realm, name=name)
    EvalTestCase.objects.create(
        tenant_id=tenant,
        realm=realm,
        suite=suite,
        name=f"{name}-case",
        input="hello",
        expected="hello",
    )
    Evaluator.objects.create(
        tenant_id=tenant,
        realm=realm,
        suite=suite,
        key="exact_match",
        label="exact",
        params={"case_sensitive": True, "strip": True},
    )
    return suite


class TestRBACManagerIsolation:
    def test_non_admin_sees_only_own_tenant(self):
        seed_suite("tenant-a", "realm-a", "suite-a")
        seed_suite("tenant-b", "realm-b", "suite-b")

        token = current_user_var.set(make_user("tenant-a", "realm-a", ["voyant-viewer"]))
        try:
            names = sorted(EvalSuite.objects.values_list("name", flat=True))
            assert names == ["suite-a"]
            assert EvalTestCase.objects.count() == 1
            assert Evaluator.objects.count() == 1
        finally:
            current_user_var.reset(token)

    def test_realm_also_isolates(self):
        seed_suite("tenant-a", "realm-x", "suite-in-realm-x")
        seed_suite("tenant-a", "realm-y", "suite-in-realm-y")

        token = current_user_var.set(make_user("tenant-a", "realm-x", ["voyant-viewer"]))
        try:
            assert list(EvalSuite.objects.values_list("name", flat=True)) == ["suite-in-realm-x"]
        finally:
            current_user_var.reset(token)

    def test_admin_sees_all_tenants(self):
        seed_suite("tenant-a", "realm-a", "suite-a")
        seed_suite("tenant-b", "realm-b", "suite-b")

        token = current_user_var.set(make_user("tenant-c", "realm-c", ["voyant-admin"]))
        try:
            assert EvalSuite.objects.count() == 2
        finally:
            current_user_var.reset(token)

    def test_runs_and_metrics_are_tenant_scoped(self):
        suite_a = seed_suite("tenant-a", "realm-a", "suite-a")
        run = EvalRun.objects.create(
            suite=suite_a,
            tenant_id="tenant-a",
            realm="realm-a",
            status=EvalRun.Status.COMPLETED,
            target_label="t",
        )
        EvalMetric.objects.create(
            run=run,
            tenant_id="tenant-a",
            realm="realm-a",
            evaluator_key="exact_match",
            evaluator_label="exact",
            scope=EvalMetric.Scope.CASE,
            score=1.0,
            passed=True,
        )
        EvalRun.objects.create(
            suite=suite_a,
            tenant_id="tenant-b",
            realm="realm-b",
            status=EvalRun.Status.COMPLETED,
            target_label="t",
        )

        token = current_user_var.set(make_user("tenant-a", "realm-a", ["voyant-viewer"]))
        try:
            assert EvalRun.objects.count() == 1
            assert EvalMetric.objects.count() == 1
            assert EvalMetric.objects.get().score == 1.0
        finally:
            current_user_var.reset(token)

        token = current_user_var.set(make_user("tenant-b", "realm-b", ["voyant-viewer"]))
        try:
            assert EvalRun.objects.count() == 1
            assert EvalMetric.objects.count() == 0
        finally:
            current_user_var.reset(token)


class TestAPIIsolation:
    def _seed_and_run(self, tenant: str, realm: str, name: str) -> str:
        suite = seed_suite(tenant, realm, name)
        result = trigger_run(
            request_for(tenant, "post"),
            str(suite.id),
            {"target": "test_echo_target"},
        )
        return result["id"]

    def test_list_suites_and_runs_never_cross_tenants(self):
        self._seed_and_run("tenant-a", REALM, "suite-a")
        self._seed_and_run("tenant-b", REALM, "suite-b")

        names_a = [s["name"] for s in list_suites(request_for("tenant-a"))]
        names_b = [s["name"] for s in list_suites(request_for("tenant-b"))]
        assert names_a == ["suite-a"] and names_b == ["suite-b"]

        runs_a = list_runs(request_for("tenant-a"))
        runs_b = list_runs(request_for("tenant-b"))
        assert len(runs_a) == 1 and len(runs_b) == 1
        assert runs_a[0]["id"] != runs_b[0]["id"]

    def test_cross_tenant_suite_is_404(self):
        suite = seed_suite("tenant-a", REALM, "private-suite")
        with pytest.raises(HttpError) as exc:
            get_suite(request_for("tenant-b"), str(suite.id))
        assert exc.value.status_code == 404

    def test_cross_tenant_run_and_metrics_are_404(self):
        run_id = self._seed_and_run("tenant-a", REALM, "suite-a")
        with pytest.raises(HttpError) as exc:
            get_run(request_for("tenant-b"), run_id)
        assert exc.value.status_code == 404
        with pytest.raises(HttpError) as exc:
            list_metrics(request_for("tenant-b"), run_id)
        assert exc.value.status_code == 404
        # The owning tenant reads it fine.
        assert get_run(request_for("tenant-a"), run_id)["id"] == run_id

    def test_cross_tenant_evaluator_write_is_404(self):
        suite = seed_suite("tenant-a", REALM, "suite-a")
        with pytest.raises(HttpError) as exc:
            create_evaluator(
                request_for("tenant-b", "post"),
                str(suite.id),
                {"key": "keyword", "label": "k", "params": {"required": ["x"]}},
            )
        assert exc.value.status_code == 404

    def test_runner_persists_run_under_calling_tenant(self):
        suite = seed_suite("tenant-a", REALM, "suite-a")
        result = trigger_run(
            request_for("tenant-a", "post"),
            str(suite.id),
            {"target": "test_echo_target"},
        )
        run = EvalRun.objects.get(id=result["id"])
        assert run.tenant_id == "tenant-a"
        assert {m.tenant_id for m in run.metrics.all()} == {"tenant-a"}
        assert get_run(request_for("tenant-a"), result["id"])["id"] == result["id"]
