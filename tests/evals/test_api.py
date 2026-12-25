"""REST API tests for the eval engine (Django Ninja handlers).

Handlers are exercised directly with ``RequestFactory`` requests — the repo's
established API-test style (see tests/workflows/test_api.py). The router itself
is registered by the integrator in apps/core/api.py.
"""

from __future__ import annotations

import pytest
from django.test import RequestFactory
from ninja.errors import HttpError

from apps.evals.api import (
    create_case,
    create_evaluator,
    create_suite,
    get_run,
    get_suite,
    list_cases,
    list_evaluator_types,
    list_metrics,
    list_runs,
    list_suites,
    list_target_types,
    trigger_run,
)
from apps.evals.models import EvalRun
from tests.auth_support import TokenSession, jwks_patched

pytestmark = pytest.mark.django_db

#: Real RS256 identities (VOY-ARCH-LAW-00, P0-E test sweep): these handler
#: tests used to trust a bare X-Tenant-ID header with no principal — the
#: killed bypass. Now every request states a genuinely signed token whose
#: claims are authenticated through the real ``validate_token`` and whose
#: validated principal is bound exactly as ``RBACMiddleware`` does.
_TOKENS = TokenSession()


@pytest.fixture(autouse=True)
def _real_identity_boundary():
    with jwks_patched():
        yield
    _TOKENS.unbind()


def request_for(tenant="tenant-a", method="get"):
    factory = RequestFactory()
    maker = getattr(factory, method)
    return maker(
        "/v1/evals/",
        headers=_TOKENS.headers(
            tenant=tenant, uid=f"u-{tenant}", roles=("voyant-viewer",), bind_context=True
        ),
    )


def make_suite(tenant="tenant-a", name="suite-1"):
    return create_suite(request_for(tenant, "post"), {"name": name})


def make_case(suite, tenant="tenant-a", name="case-1", case_input="in", expected="in"):
    return create_case(
        request_for(tenant, "post"),
        str(suite["id"]),
        {"name": name, "input": case_input, "expected": expected},
    )


class TestSuiteEndpoints:
    def test_create_and_get_suite(self):
        suite = make_suite(name="api-suite")
        assert suite["name"] == "api-suite"
        assert suite["tenant_id"] == "tenant-a"
        assert suite["test_case_count"] == 0

        detail = get_suite(request_for(), str(suite["id"]))
        assert detail["id"] == suite["id"]
        assert detail["test_cases"] == [] and detail["evaluators"] == []

    def test_list_suites_scoped_to_header_tenant(self):
        make_suite("tenant-a", "a-suite")
        make_suite("tenant-b", "b-suite")
        names_a = [s["name"] for s in list_suites(request_for("tenant-a"))]
        names_b = [s["name"] for s in list_suites(request_for("tenant-b"))]
        assert names_a == ["a-suite"]
        assert names_b == ["b-suite"]

    def test_create_suite_validation(self):
        with pytest.raises(HttpError) as exc:
            create_suite(request_for("tenant-a", "post"), {"name": "  "})
        assert exc.value.status_code == 400

        with pytest.raises(HttpError) as exc:
            create_suite(request_for("tenant-a", "post"), {"name": "x", "tags": "nope"})
        assert exc.value.status_code == 400

        with pytest.raises(HttpError) as exc:
            create_suite(request_for("tenant-a", "post"), {"name": "x", "metadata": []})
        assert exc.value.status_code == 400

    def test_duplicate_suite_name_is_conflict(self):
        make_suite("tenant-a", "dup")
        with pytest.raises(HttpError) as exc:
            make_suite("tenant-a", "dup")
        assert exc.value.status_code == 409

    def test_same_name_allowed_in_other_tenant(self):
        make_suite("tenant-a", "shared-name")
        suite_b = make_suite("tenant-b", "shared-name")
        assert suite_b["tenant_id"] == "tenant-b"

    def test_get_suite_invalid_uuid_is_400(self):
        with pytest.raises(HttpError) as exc:
            get_suite(request_for("tenant-a"), "not-a-uuid")
        assert exc.value.status_code == 400

    def test_get_suite_unknown_is_404(self):
        with pytest.raises(HttpError) as exc:
            get_suite(request_for("tenant-a"), "00000000-0000-0000-0000-000000000000")
        assert exc.value.status_code == 404


class TestCaseEndpoints:
    def test_create_and_list_cases(self):
        suite = make_suite()
        case = make_case(suite, name="c1", case_input={"q": 1}, expected={"a": 1})
        assert case["input"] == {"q": 1} and case["expected"] == {"a": 1}
        listed = list_cases(request_for(), str(suite["id"]))
        assert [c["name"] for c in listed] == ["c1"]

    def test_missing_input_or_expected_is_400(self):
        suite = make_suite()
        with pytest.raises(HttpError) as exc:
            create_case(
                request_for("tenant-a", "post"), str(suite["id"]), {"name": "x", "expected": 1}
            )
        assert exc.value.status_code == 400
        with pytest.raises(HttpError) as exc:
            create_case(
                request_for("tenant-a", "post"), str(suite["id"]), {"name": "x", "input": 1}
            )
        assert exc.value.status_code == 400

    def test_duplicate_case_name_is_conflict(self):
        suite = make_suite()
        make_case(suite, name="dup")
        with pytest.raises(HttpError) as exc:
            make_case(suite, name="dup")
        assert exc.value.status_code == 409

    def test_non_integer_order_is_400(self):
        suite = make_suite()
        with pytest.raises(HttpError) as exc:
            create_case(
                request_for("tenant-a", "post"),
                str(suite["id"]),
                {"name": "x", "input": 1, "expected": 1, "order": "first"},
            )
        assert exc.value.status_code == 400


class TestEvaluatorEndpoints:
    def test_evaluator_library_is_exposed(self):
        keys = [e["key"] for e in list_evaluator_types(request_for())]
        assert "exact_match" in keys and "llm_judge" in keys

    def test_targets_are_exposed(self):
        names = [t["name"] for t in list_target_types(request_for())]
        assert "llm_completion" in names and "test_echo_target" in names

    def test_create_evaluator_materializes_param_defaults(self):
        suite = make_suite()
        evaluator = create_evaluator(
            request_for("tenant-a", "post"),
            str(suite["id"]),
            {"key": "exact_match", "params": {"case_sensitive": False}},
        )
        assert evaluator["key"] == "exact_match"
        assert evaluator["label"] == "exact_match"
        assert evaluator["params"] == {"case_sensitive": False, "strip": True}

    def test_create_evaluator_unknown_key_is_400(self):
        suite = make_suite()
        with pytest.raises(HttpError) as exc:
            create_evaluator(
                request_for("tenant-a", "post"), str(suite["id"]), {"key": "bogus_eval"}
            )
        assert exc.value.status_code == 400

    def test_create_evaluator_invalid_params_is_400(self):
        suite = make_suite()
        with pytest.raises(HttpError) as exc:
            create_evaluator(
                request_for("tenant-a", "post"),
                str(suite["id"]),
                {"key": "regex", "params": {"pattern": "("}},
            )
        assert exc.value.status_code == 400

    def test_duplicate_label_is_conflict(self):
        suite = make_suite()
        create_evaluator(request_for("tenant-a", "post"), str(suite["id"]), {"key": "exact_match"})
        with pytest.raises(HttpError) as exc:
            create_evaluator(
                request_for("tenant-a", "post"), str(suite["id"]), {"key": "exact_match"}
            )
        assert exc.value.status_code == 409


class TestRunEndpoints:
    def _suite_with_case_and_evaluator(self, tenant="tenant-a"):
        suite = make_suite(tenant, f"run-suite-{tenant}")
        make_case(suite, tenant, name="c1", case_input="hello", expected="HELLO")
        create_evaluator(
            request_for(tenant, "post"),
            str(suite["id"]),
            {"key": "exact_match", "label": "exact"},
        )
        return suite

    def test_trigger_run_and_read_metrics(self):
        suite = self._suite_with_case_and_evaluator()
        result = trigger_run(
            request_for("tenant-a", "post"),
            str(suite["id"]),
            {"target": "test_echo_target", "config": {"exp": 1}},
        )
        assert result["status"] == EvalRun.Status.COMPLETED
        assert result["target_label"] == "test_echo_target"
        assert result["config"] == {"exp": 1}
        assert result["error"] == ""
        assert len(result["metrics"]) == 1
        assert result["metrics"][0]["score"] == 1.0
        assert result["metrics"][0]["passed"] is True

        run_id = result["id"]
        detail = get_run(request_for("tenant-a"), run_id)
        assert detail["summary"]["case_count"] == 1
        assert detail["summary"]["aggregates"]["exact"]["mean"] == 1.0

        case_metrics = list_metrics(request_for("tenant-a"), run_id, scope="case")
        assert len(case_metrics) == 1
        agg_metrics = list_metrics(request_for("tenant-a"), run_id, scope="aggregate")
        assert len(agg_metrics) == 1 and agg_metrics[0]["scope"] == "aggregate"
        assert len(list_metrics(request_for("tenant-a"), run_id)) == 2

    def test_trigger_run_unknown_target_is_400(self):
        suite = self._suite_with_case_and_evaluator()
        with pytest.raises(HttpError) as exc:
            trigger_run(request_for("tenant-a", "post"), str(suite["id"]), {"target": "bogus"})
        assert exc.value.status_code == 400

    def test_trigger_run_missing_target_is_400(self):
        suite = self._suite_with_case_and_evaluator()
        with pytest.raises(HttpError) as exc:
            trigger_run(request_for("tenant-a", "post"), str(suite["id"]), {})
        assert exc.value.status_code == 400

    def test_trigger_run_target_failure_is_422_and_run_is_failed(self):
        suite = self._suite_with_case_and_evaluator()
        with pytest.raises(HttpError) as exc:
            trigger_run(
                request_for("tenant-a", "post"),
                str(suite["id"]),
                {"target": "test_exploding_target"},
            )
        assert exc.value.status_code == 422
        assert "target exploded" in str(exc.value)

        run = EvalRun.objects.get(suite_id=suite["id"])
        assert run.status == EvalRun.Status.FAILED
        assert "target exploded" in run.error
        assert get_run(request_for("tenant-a"), str(run.id))["status"] == EvalRun.Status.FAILED

    def test_trigger_run_on_empty_suite_is_422(self):
        suite = make_suite("tenant-a", "empty-suite")
        with pytest.raises(HttpError) as exc:
            trigger_run(
                request_for("tenant-a", "post"), str(suite["id"]), {"target": "test_echo_target"}
            )
        assert exc.value.status_code == 422
        assert EvalRun.objects.count() == 0

    def test_list_runs_filter_by_suite(self):
        suite_a = self._suite_with_case_and_evaluator()
        suite_b = make_suite("tenant-a", "other-suite")
        trigger_run(
            request_for("tenant-a", "post"), str(suite_a["id"]), {"target": "test_echo_target"}
        )
        all_runs = list_runs(request_for("tenant-a"))
        assert len(all_runs) == 1
        filtered = list_runs(request_for("tenant-a"), suite_id=str(suite_a["id"]))
        assert len(filtered) == 1
        assert list_runs(request_for("tenant-a"), suite_id=str(suite_b["id"])) == []

    def test_list_runs_invalid_suite_filter_is_400(self):
        with pytest.raises(HttpError) as exc:
            list_runs(request_for("tenant-a"), suite_id="not-a-uuid")
        assert exc.value.status_code == 400

    def test_metrics_invalid_scope_is_400(self):
        suite = self._suite_with_case_and_evaluator()
        result = trigger_run(
            request_for("tenant-a", "post"), str(suite["id"]), {"target": "test_echo_target"}
        )
        with pytest.raises(HttpError) as exc:
            list_metrics(request_for("tenant-a"), result["id"], scope="weekly")
        assert exc.value.status_code == 400

    def test_get_run_unknown_is_404(self):
        with pytest.raises(HttpError) as exc:
            get_run(request_for("tenant-a"), "00000000-0000-0000-0000-000000000000")
        assert exc.value.status_code == 404
