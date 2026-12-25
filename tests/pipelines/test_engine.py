"""Pipeline execution engine tests (VOY-F-048) on the real stack.

Covers: real transform execution in DAG order, dependent-step input wiring,
receipts on success/failure, fail-closed unknown transform, unsupported step
type, SQL step without SQL, invalid DAG refusal, and tenant isolation.
"""

from __future__ import annotations

import unittest
import uuid

import pytest
from ninja.testing import TestClient

from apps.governance.models_receipts import Receipt
from apps.pipelines.api import pipelines_router
from apps.pipelines.engine import (
    PipelineActorRequiredError,
    run_pipeline,
)
from apps.pipelines.models import Pipeline, PipelineExecution, PipelineStep
from tests.auth_support import TokenSession, jwks_patched

ROWS = [
    {"region": "north", "amount": 10},
    {"region": "north", "amount": 40},
    {"region": "south", "amount": 50},
]


class PipelineEngineTests(unittest.TestCase):
    pytestmark = pytest.mark.django_db

    def setUp(self) -> None:
        super().setUp()
        self.tenant = f"t-{uuid.uuid4().hex[:12]}"
        self.client = TestClient(pipelines_router)
        self._jwks_ctx = jwks_patched()
        self._jwks_ctx.__enter__()
        self.addCleanup(self._jwks_ctx.__exit__, None, None, None)
        tokens = TokenSession()
        self.addCleanup(tokens.unbind)
        self.other_headers = tokens.headers(
            tenant=f"t-other-{uuid.uuid4().hex[:8]}", uid="u-2", bind_context=False
        )
        self.headers = tokens.headers(tenant=self.tenant, uid="u-1")

    def _pipeline(self, tenant: str | None = None) -> Pipeline:
        return Pipeline.objects.create(
            tenant_id=tenant or self.tenant,
            name=f"p-{uuid.uuid4().hex[:8]}",
            description="engine test",
        )

    def _step(
        self, pipeline: Pipeline, step_type: str, config: dict, name: str = ""
    ) -> PipelineStep:
        count = PipelineStep.objects.filter(pipeline=pipeline).count()
        return PipelineStep.objects.create(
            pipeline=pipeline,
            step_type=step_type,
            name=name or f"{step_type}-{count + 1}",
            order=count + 1,
            config=config,
        )

    # ── Real execution ────────────────────────────────────────────────────

    def test_run_filter_chain_succeeds_with_receipt(self) -> None:
        p = self._pipeline()
        s1 = self._step(
            p,
            "filter",
            {
                "transform_type": "filter",
                "field": "region",
                "operator": "==",
                "value": "north",
                "input_rows": ROWS,
            },
            name="only-north",
        )
        s2 = self._step(
            p,
            "filter",
            {"transform_type": "filter", "field": "amount", "operator": ">", "value": 20},
            name="big-north",
        )
        s2.depends_on.add(s1)

        resp = self.client.post(f"/{p.id}/run", headers=self.headers)
        self.assertEqual(resp.status_code, 200, resp.content)
        body = resp.json()
        self.assertEqual(body["status"], "succeeded")
        self.assertEqual(body["created_by"], "u-1")
        self.assertEqual(body["execution_order"], [str(s1.id), str(s2.id)])
        self.assertEqual([r["rows"] for r in body["step_results"]], [2, 1])
        self.assertIsNone(body["error"])
        self.assertIsNotNone(body["finished_at"])

        receipt = Receipt.objects.filter(
            tenant_id=self.tenant, action="pipeline.run", resource_id=str(p.id)
        ).get()
        self.assertEqual(receipt.outcome, Receipt.Outcome.SUCCESS)
        self.assertEqual(receipt.actor, "u-1")
        self.assertEqual(receipt.after["run_id"], body["run_id"])

        listed = self.client.get(f"/{p.id}/runs", headers=self.headers)
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(len(listed.json()), 1)
        fetched = self.client.get(f"/runs/{body['run_id']}", headers=self.headers)
        self.assertEqual(fetched.status_code, 200)
        self.assertEqual(fetched.json()["run_id"], body["run_id"])

    def test_unknown_transform_fails_closed_and_receipts_failure(self) -> None:
        p = self._pipeline()
        self._step(p, "transform", {"transform_type": "does_not_exist"})
        resp = self.client.post(f"/{p.id}/run", headers=self.headers)
        self.assertEqual(resp.status_code, 502, resp.content)
        self.assertIn("unknown transform", resp.json()["detail"])
        execution = PipelineExecution.objects.get(tenant_id=self.tenant, pipeline=p)
        self.assertEqual(execution.status, PipelineExecution.Status.FAILED)
        self.assertIn("unknown transform", execution.error)
        receipt = Receipt.objects.get(
            tenant_id=self.tenant, action="pipeline.run", resource_id=str(p.id)
        )
        self.assertEqual(receipt.outcome, Receipt.Outcome.FAILURE)

    def test_unsupported_step_type_refused(self) -> None:
        p = self._pipeline()
        self._step(p, "ingest", {"source": "s3://bucket/path"})
        resp = self.client.post(f"/{p.id}/run", headers=self.headers)
        self.assertEqual(resp.status_code, 422, resp.content)
        self.assertIn("no real executor", resp.json()["detail"])
        execution = PipelineExecution.objects.get(tenant_id=self.tenant, pipeline=p)
        self.assertEqual(execution.status, PipelineExecution.Status.FAILED)

    def test_sql_query_without_sql_refused(self) -> None:
        p = self._pipeline()
        self._step(p, "sql_query", {})
        resp = self.client.post(f"/{p.id}/run", headers=self.headers)
        self.assertEqual(resp.status_code, 502, resp.content)
        self.assertIn("config.sql", resp.json()["detail"])

    def test_invalid_dag_refused_before_execution(self) -> None:
        p = self._pipeline()
        s1 = self._step(p, "filter", {"transform_type": "filter", "field": "a", "value": 1})
        s2 = self._step(p, "filter", {"transform_type": "filter", "field": "a", "value": 2})
        s1.depends_on.add(s2)
        s2.depends_on.add(s1)
        resp = self.client.post(f"/{p.id}/run", headers=self.headers)
        self.assertEqual(resp.status_code, 422, resp.content)
        self.assertIn("DAG is invalid", resp.json()["detail"])
        self.assertEqual(PipelineExecution.objects.filter(pipeline=p).count(), 0)

    def test_blank_actor_refused(self) -> None:
        p = self._pipeline()
        self._step(p, "filter", {"transform_type": "filter", "field": "a", "value": 1})
        with self.assertRaises(PipelineActorRequiredError):
            run_pipeline(p, actor="  ", tenant_id=self.tenant)

    # ── Tenant isolation ─────────────────────────────────────────────────

    def test_other_tenant_cannot_run_or_read(self) -> None:
        p = self._pipeline()
        self._step(
            p,
            "filter",
            {
                "transform_type": "filter",
                "field": "region",
                "operator": "==",
                "value": "north",
                "input_rows": ROWS,
            },
        )
        # Another tenant's principal carries a different X-Tenant-ID than the
        # bound request context: the tenant-mismatch guard refuses it (403)
        # before any pipeline lookup can leak.
        self.assertEqual(
            self.client.post(f"/{p.id}/run", headers=self.other_headers).status_code, 403
        )
        run = self.client.post(f"/{p.id}/run", headers=self.headers)
        self.assertEqual(run.status_code, 200)
        run_id = run.json()["run_id"]
        self.assertEqual(
            self.client.get(f"/runs/{run_id}", headers=self.other_headers).status_code, 403
        )
        self.assertEqual(
            self.client.get(f"/{p.id}/runs", headers=self.other_headers).status_code, 403
        )
        self.assertEqual(
            self.client.post(f"/{p.id}/run", headers={}).status_code,
            401,
        )
