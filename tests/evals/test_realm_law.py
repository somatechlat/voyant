"""VOY-ARCH-LAW-00 §7 — no invented realms on eval runs (gate class
``[tenant-fallback]``).

``SuiteRunner.run`` stamps the run (and its metric rows) with the caller's
stated realm; eval rows are read under :class:`~apps.core.models.RBACManager`
realm scoping. A blank realm cannot scope the run and is REFUSED with a named
reason; a stated realm proceeds verbatim onto the persisted run.
"""

from __future__ import annotations

import pytest

from apps.evals.errors import EvalRunError
from apps.evals.models import EvalMetric, EvalRun, EvalSuite, EvalTestCase, Evaluator
from apps.evals.runner import SuiteRunner

pytestmark = pytest.mark.django_db


def _suite() -> EvalSuite:
    suite = EvalSuite.objects.create(tenant_id="tenant-law", realm="realm-stated", name="law-suite")
    EvalTestCase.objects.create(
        tenant_id="tenant-law",
        realm="realm-stated",
        suite=suite,
        name="c1",
        input="alpha",
        expected="alpha",
        order=0,
    )
    Evaluator.objects.create(
        tenant_id="tenant-law",
        realm="realm-stated",
        suite=suite,
        key="exact_match",
        label="exact",
        params={},
        order=0,
    )
    return suite


def test_run_refuses_blank_realm_with_a_named_reason():
    suite = _suite()
    runner = SuiteRunner(lambda case_input: case_input)
    with pytest.raises(EvalRunError, match="realm identity required"):
        runner.run(suite, target_label="echo", tenant_id="tenant-law")
    assert EvalRun.objects.count() == 0


def test_run_stated_realm_proceeds_verbatim():
    suite = _suite()
    runner = SuiteRunner(lambda case_input: case_input)
    run = runner.run(suite, target_label="echo", tenant_id="tenant-law", realm="realm-stated")
    assert run.status == EvalRun.Status.COMPLETED
    assert run.realm == "realm-stated"
    assert EvalRun.objects.get(pk=run.pk).realm == "realm-stated"
    metrics = EvalMetric.objects.filter(run=run)
    assert metrics.count() > 0
    assert {m.realm for m in metrics} == {"realm-stated"}
