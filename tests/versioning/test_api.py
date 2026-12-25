"""REST API tests (isolated sqlite): tenant isolation, manifests, runs."""

from __future__ import annotations

import json
import os
import shutil
import tempfile
import uuid
from pathlib import Path

from ninja.testing import TestClient

from apps.versioning.api import versioning_router
from apps.versioning.store import SnapshotStore
from tests.auth_support import TokenSession, jwks_patched
from tests.versioning.db_support import ORDER_TOTALS_SPEC, VersioningTestCase


class ApiTestCase(VersioningTestCase):
    """TestClient-isolated API case.

    Router-template hygiene across tests (django-ninja 1.6.x binds per mount
    with cloned operations; the shared ``_frozen`` flag is snapshotted and
    restored by the autouse fixture in ``tests/versioning/conftest.py``) is
    owned by that fixture — do not snapshot router state here again.
    """

    def setUp(self) -> None:
        super().setUp()
        self.client = TestClient(versioning_router)
        self.other_tenant = f"t-other-{uuid.uuid4().hex[:8]}"
        # Real RS256 identities (VOY-ARCH-LAW-00): one genuinely validated
        # principal per tenant — the bare X-Tenant-ID header-trust convention
        # is gone. Ninja runs the router's require_permission per request
        # against each request's own token, so cross-tenant calls really are
        # the other principal. The only stand-in is the JWKS document (the
        # external IdP boundary, tests/auth_support.py) and it must stay open
        # across the requests themselves.
        self._jwks_ctx = jwks_patched()
        self._jwks_ctx.__enter__()
        self.addCleanup(self._jwks_ctx.__exit__, None, None, None)
        tokens = TokenSession()
        self.addCleanup(tokens.unbind)
        self.h = tokens.headers(tenant=self.tenant, bind_context=False)
        self.other_h = tokens.headers(tenant=self.other_tenant, uid="u-other", bind_context=False)


class DatasetApiTests(ApiTestCase):
    def test_crud_and_tenant_isolation(self) -> None:
        created = self.client.post(
            "/datasets",
            json={"name": "orders", "description": "sales"},
            headers=self.h,
        )
        self.assertEqual(created.status_code, 200, created.json())
        self.assertEqual(created.json()["name"], "orders")

        listed = self.client.get("/datasets", headers=self.h)
        self.assertEqual(listed.status_code, 200)
        self.assertEqual([d["name"] for d in listed.json()], ["orders"])

        fetched = self.client.get("/datasets/orders", headers=self.h)
        self.assertEqual(fetched.status_code, 200)
        self.assertEqual(fetched.json()["description"], "sales")

        # Cross-tenant: 404, never leak.
        self.assertEqual(self.client.get("/datasets/orders", headers=self.other_h).status_code, 404)
        self.assertEqual(self.client.get("/datasets", headers=self.other_h).json(), [])

        updated = self.client.patch("/datasets/orders", json={"description": "v2"}, headers=self.h)
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["description"], "v2")

    def test_missing_tenant_header_is_400(self) -> None:
        # Authenticated (real token) but no X-Tenant-ID: this router's own
        # contract demands the explicit header — fail-closed 400. (A request
        # with no identity at all never reaches here: the router auth refuses
        # it 401 first — covered in tests/security/test_no_dev_bypass.py.)
        resp = self.client.post(
            "/datasets",
            json={"name": "orders"},
            headers={"Authorization": self.h["Authorization"]},
        )
        self.assertEqual(resp.status_code, 400)
        self.assertIn("X-Tenant-ID", resp.json()["detail"])

    def test_duplicate_dataset_is_409(self) -> None:
        self.client.post("/datasets", json={"name": "orders"}, headers=self.h)
        again = self.client.post("/datasets", json={"name": "orders"}, headers=self.h)
        self.assertEqual(again.status_code, 409)

    def test_invalid_dataset_name_is_400(self) -> None:
        resp = self.client.post("/datasets", json={"name": "bad name"}, headers=self.h)
        self.assertEqual(resp.status_code, 400)

    def test_delete_dataset_with_history_is_409(self) -> None:
        self.client.post("/datasets", json={"name": "orders"}, headers=self.h)
        self.client.post(
            "/refs",
            json={
                "dataset": "orders",
                "name": "main",
                "ref_type": "branch",
                "created_by": "t",
                "initial_content": {"columns": ["a"], "rows": [[1]]},
            },
            headers=self.h,
        )
        self.assertEqual(self.client.delete("/datasets/orders", headers=self.h).status_code, 409)
        self.client.post("/datasets", json={"name": "empty"}, headers=self.h)
        self.assertEqual(self.client.delete("/datasets/empty", headers=self.h).status_code, 200)


class RefApiTests(ApiTestCase):
    def _create_branch_with_content(self) -> str:
        self.client.post("/datasets", json={"name": "orders"}, headers=self.h)
        resp = self.client.post(
            "/refs",
            json={
                "dataset": "orders",
                "name": "main",
                "ref_type": "branch",
                "created_by": "tester",
                "initial_content": {"columns": ["a"], "rows": [[1], [2]]},
            },
            headers=self.h,
        )
        self.assertEqual(resp.status_code, 200, resp.json())
        return resp.json()["head_snapshot_hash"]

    def test_create_resolve_list_refs(self) -> None:
        content_hash = self._create_branch_with_content()
        resolved = self.client.get("/refs/main", query_params={"dataset": "orders"}, headers=self.h)
        self.assertEqual(resolved.status_code, 200)
        self.assertEqual(resolved.json()["content_hash"], content_hash)

        listed = self.client.get("/refs", query_params={"dataset": "orders"}, headers=self.h)
        self.assertEqual([r["name"] for r in listed.json()], ["main"])
        # Missing required query param is a validation error (422), not a leak.
        self.assertEqual(self.client.get("/refs", headers=self.other_h).status_code, 422)
        # Cross-tenant access to the dataset is a 404 — never a leak, never a list.
        cross = self.client.get("/refs", query_params={"dataset": "orders"}, headers=self.other_h)
        self.assertEqual(cross.status_code, 404)

    def test_move_fast_forward_and_non_fast_forward(self) -> None:
        from apps.versioning.models import DatasetSnapshot

        first_hash = self._create_branch_with_content()
        first = DatasetSnapshot.objects.for_tenant(self.tenant).get(content_hash=first_hash)
        snap2 = self.seed_snapshot(
            self._dataset("orders"),
            [[1], [2], [3]],
            columns=["a"],
            ref_name="main",
            parent=first,
        )
        moved = self.client.post(
            "/refs/main/move",
            json={"snapshot_hash": snap2.content_hash, "actor": "tester"},
            query_params={"dataset": "orders"},
            headers=self.h,
        )
        self.assertEqual(moved.status_code, 200, moved.json())
        self.assertFalse(moved.json()["forced"])

        reverted = self.client.post(
            "/refs/main/move",
            json={
                "snapshot_hash": moved.json()["previous_head_hash"],
                "actor": "tester",
            },
            query_params={"dataset": "orders"},
            headers=self.h,
        )
        self.assertEqual(reverted.status_code, 409)

        forced = self.client.post(
            "/refs/main/move",
            json={
                "snapshot_hash": moved.json()["previous_head_hash"],
                "actor": "tester",
                "force": True,
            },
            query_params={"dataset": "orders"},
            headers=self.h,
        )
        self.assertEqual(forced.status_code, 200)
        self.assertTrue(forced.json()["forced"])
        self.assertTrue(forced.json()["audit"]["forced"])

    def _dataset(self, name: str):
        from apps.versioning.models import Dataset

        return Dataset.objects.for_tenant(self.tenant).get(name=name)

    def test_tag_is_immutable_via_move(self) -> None:
        content_hash = self._create_branch_with_content()
        created = self.client.post(
            "/refs",
            json={
                "dataset": "orders",
                "name": "v1",
                "ref_type": "tag",
                "created_by": "tester",
                "head_snapshot_hash": content_hash,
            },
            headers=self.h,
        )
        self.assertEqual(created.status_code, 200, created.json())
        moved = self.client.post(
            "/refs/v1/move",
            json={"snapshot_hash": content_hash, "actor": "t", "force": True},
            query_params={"dataset": "orders"},
            headers=self.h,
        )
        self.assertEqual(moved.status_code, 422)

    def test_hash_ref_name_must_equal_content_hash(self) -> None:
        content_hash = self._create_branch_with_content()
        bad = self.client.post(
            "/refs",
            json={
                "dataset": "orders",
                "name": "b" * 64,
                "ref_type": "hash",
                "created_by": "tester",
                "head_snapshot_hash": content_hash,
            },
            headers=self.h,
        )
        self.assertEqual(bad.status_code, 400)
        good = self.client.post(
            "/refs",
            json={
                "dataset": "orders",
                "name": content_hash,
                "ref_type": "hash",
                "created_by": "tester",
                "head_snapshot_hash": content_hash,
            },
            headers=self.h,
        )
        self.assertEqual(good.status_code, 200, good.json())


class SnapshotApiTests(ApiTestCase):
    def test_list_get_verify_and_corruption(self) -> None:
        self.client.post("/datasets", json={"name": "orders"}, headers=self.h)
        self.client.post(
            "/refs",
            json={
                "dataset": "orders",
                "name": "main",
                "ref_type": "branch",
                "created_by": "t",
                "initial_content": {"columns": ["a"], "rows": [[1], [2]]},
            },
            headers=self.h,
        )
        listed = self.client.get("/snapshots", query_params={"dataset": "orders"}, headers=self.h)
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(len(listed.json()), 1)
        content_hash = listed.json()[0]["content_hash"]

        got = self.client.get(f"/snapshots/{content_hash}", headers=self.h)
        self.assertEqual(got.status_code, 200)
        self.assertEqual(got.json()["row_count"], 2)
        self.assertEqual(
            self.client.get(f"/snapshots/{content_hash}", headers=self.other_h).status_code, 404
        )

        verified = self.client.post(f"/snapshots/{content_hash}/verify", headers=self.h)
        self.assertEqual(verified.status_code, 200, verified.json())
        self.assertTrue(verified.json()["verified"])

        with open(SnapshotStore().path_for(content_hash), "r+b") as fh:
            fh.truncate(3)
        corrupt = self.client.post(f"/snapshots/{content_hash}/verify", headers=self.h)
        self.assertEqual(corrupt.status_code, 500)


class ManifestApiTests(ApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.client.post("/datasets", json={"name": "orders"}, headers=self.h)
        self.content_hash = self.client.post(
            "/refs",
            json={
                "dataset": "orders",
                "name": "main",
                "ref_type": "branch",
                "created_by": "t",
                "initial_content": {"columns": ["a"], "rows": [[1]]},
            },
            headers=self.h,
        ).json()["head_snapshot_hash"]

    def test_create_release_and_immutability(self) -> None:
        created = self.client.post(
            "/manifests",
            json={
                "name": "release-1",
                "created_by": "tester",
                "entries": [{"dataset": "orders", "ref": "main"}],
                "git_sha": "0123456789abcdef0123456789abcdef01234567",
                "ontology_version": "1",
            },
            headers=self.h,
        )
        self.assertEqual(created.status_code, 200, created.json())
        self.assertEqual(created.json()["status"], "draft")
        self.assertEqual(created.json()["dataset_snapshots"][0]["ref"], "main")
        self.assertEqual(created.json()["dataset_snapshots"][0]["snapshot_hash"], self.content_hash)

        released = self.client.post("/manifests/release-1/release", headers=self.h)
        self.assertEqual(released.status_code, 200)
        self.assertEqual(released.json()["status"], "released")

        again = self.client.post("/manifests/release-1/release", headers=self.h)
        self.assertEqual(again.status_code, 409)

        merged = self.client.post("/manifests/release-1/merge", headers=self.h)
        self.assertEqual(merged.status_code, 200)
        self.assertEqual(merged.json()["status"], "merged")
        self.assertEqual(
            self.client.post("/manifests/release-1/merge", headers=self.h).status_code, 409
        )

    def test_cross_tenant_manifest_is_404(self) -> None:
        self.client.post(
            "/manifests",
            json={
                "name": "release-1",
                "created_by": "t",
                "entries": [{"dataset": "orders", "ref": "main"}],
            },
            headers=self.h,
        )
        self.assertEqual(
            self.client.get("/manifests/release-1", headers=self.other_h).status_code, 404
        )
        self.assertEqual(
            self.client.post("/manifests/release-1/release", headers=self.other_h).status_code,
            404,
        )

    def test_entry_ref_and_hash_are_exclusive(self) -> None:
        bad = self.client.post(
            "/manifests",
            json={
                "name": "release-2",
                "created_by": "t",
                "entries": [{"dataset": "orders"}],
            },
            headers=self.h,
        )
        self.assertEqual(bad.status_code, 400)

    def test_released_manifest_blocks_ref_delete(self) -> None:
        self.client.post(
            "/manifests",
            json={
                "name": "release-1",
                "created_by": "t",
                "entries": [{"dataset": "orders", "ref": "main"}],
            },
            headers=self.h,
        )
        self.assertEqual(
            self.client.delete(
                "/refs/main", query_params={"dataset": "orders"}, headers=self.h
            ).status_code,
            200,
        )
        self.client.post("/manifests/release-1/release", headers=self.h)
        # Re-create the ref to show the guard fires on the released binding.
        self.client.post(
            "/refs",
            json={
                "dataset": "orders",
                "name": "main",
                "ref_type": "branch",
                "created_by": "t",
            },
            headers=self.h,
        )
        blocked = self.client.delete(
            "/refs/main", query_params={"dataset": "orders"}, headers=self.h
        )
        self.assertEqual(blocked.status_code, 409)


class RunApiTests(ApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.specs_dir = Path(tempfile.mkdtemp(prefix="versioning-specs-"))
        (self.specs_dir / "order_totals.json").write_text(json.dumps(ORDER_TOTALS_SPEC))
        self._prior_specs_env = os.environ.get("VOYANT_VERSIONING_SPECS_DIR")
        os.environ["VOYANT_VERSIONING_SPECS_DIR"] = str(self.specs_dir)
        self.client.post("/datasets", json={"name": "orders"}, headers=self.h)
        self.client.post("/datasets", json={"name": "order_totals"}, headers=self.h)
        self.client.post(
            "/refs",
            json={
                "dataset": "orders",
                "name": "main",
                "ref_type": "branch",
                "created_by": "t",
                "initial_content": {
                    "columns": ["region", "amount"],
                    "rows": [["north", 10], ["south", 20]],
                },
            },
            headers=self.h,
        )
        self.client.post(
            "/refs",
            json={
                "dataset": "order_totals",
                "name": "main",
                "ref_type": "branch",
                "created_by": "t",
            },
            headers=self.h,
        )

    def tearDown(self) -> None:
        shutil.rmtree(self.specs_dir, ignore_errors=True)
        if self._prior_specs_env is None:
            os.environ.pop("VOYANT_VERSIONING_SPECS_DIR", None)
        else:
            os.environ["VOYANT_VERSIONING_SPECS_DIR"] = self._prior_specs_env
        super().tearDown()

    def test_trigger_get_and_tenant_isolation(self) -> None:
        triggered = self.client.post(
            "/runs",
            json={
                "spec_name": "order_totals_pipeline",
                "created_by": "tester",
                "input_refs": {"orders": "main"},
            },
            headers=self.h,
        )
        self.assertEqual(triggered.status_code, 200, triggered.json())
        body = triggered.json()
        self.assertEqual(body["status"], "succeeded")
        self.assertEqual([e["dataset"] for e in body["input_snapshots"]], ["orders"])
        self.assertEqual([e["dataset"] for e in body["output_snapshots"]], ["order_totals"])
        from apps.versioning.specs import TransformSpec

        self.assertEqual(body["spec_hash"], TransformSpec.from_dict(ORDER_TOTALS_SPEC).spec_hash)

        fetched = self.client.get(f"/runs/{body['run_id']}", headers=self.h)
        self.assertEqual(fetched.status_code, 200)
        self.assertEqual(fetched.json()["run_id"], body["run_id"])
        self.assertEqual(
            self.client.get(f"/runs/{body['run_id']}", headers=self.other_h).status_code, 404
        )

        listed = self.client.get("/runs", headers=self.other_h)
        self.assertEqual(listed.json(), [])

    def test_trigger_unknown_spec_is_404(self) -> None:
        resp = self.client.post(
            "/runs",
            json={"spec_name": "ghost", "created_by": "t"},
            headers=self.h,
        )
        self.assertEqual(resp.status_code, 404)

    def test_backfill_endpoint_creates_children(self) -> None:
        triggered = self.client.post(
            "/runs",
            json={
                "spec_name": "order_totals_pipeline",
                "created_by": "tester",
                "input_refs": {"orders": "main"},
            },
            headers=self.h,
        )
        self.assertEqual(triggered.status_code, 200, triggered.json())
        run_id = triggered.json()["run_id"]
        backfilled = self.client.post(
            f"/runs/{run_id}/backfill",
            json={
                "created_by": "tester",
                "ref_maps": [{"orders": "main"}],
            },
            headers=self.h,
        )
        self.assertEqual(backfilled.status_code, 200, backfilled.json())
        children = backfilled.json()
        self.assertEqual(len(children), 1)
        self.assertEqual(children[0]["status"], "pending")
        self.assertEqual(children[0]["backfill_of"], run_id)
