"""Model tests (isolated sqlite): validation, uniqueness, immutability, scoping."""

from __future__ import annotations

import uuid

from apps.versioning.errors import (
    DatasetConflictError,
    InvalidVersioningRequest,
    ManifestConflictError,
    ManifestImmutableError,
    ManifestStateError,
    RefConflictError,
    RunStateError,
    SnapshotConflictError,
)
from apps.versioning.models import (
    Dataset,
    DatasetRef,
    DatasetSnapshot,
    PipelineRun,
    ReleaseManifest,
)
from tests.versioning.db_support import VersioningTestCase

HASH_A = "a" * 64
HASH_B = "b" * 64


class DatasetModelTests(VersioningTestCase):
    def test_create_and_scoped_query(self) -> None:
        self.seed_dataset("orders")
        self.assertEqual(Dataset.objects.for_tenant(self.tenant).count(), 1)
        self.assertEqual(Dataset.objects.for_tenant("other-tenant").count(), 0)

    def test_for_tenant_requires_tenant(self) -> None:
        with self.assertRaises(InvalidVersioningRequest):
            Dataset.objects.for_tenant("")

    def test_invalid_name_rejected(self) -> None:
        with self.assertRaises(InvalidVersioningRequest):
            Dataset(tenant_id=self.tenant, name="bad name").save()
        with self.assertRaises(InvalidVersioningRequest):
            Dataset(tenant_id=self.tenant, name="").save()

    def test_unique_per_tenant(self) -> None:
        self.seed_dataset("orders")
        with self.assertRaises(DatasetConflictError):
            self.seed_dataset("orders")
        Dataset(tenant_id="other-tenant", name="orders").save()

    def test_update_keeps_identity(self) -> None:
        dataset = self.seed_dataset("orders")
        dataset.description = "sales orders"
        dataset.save()
        refreshed = Dataset.objects.for_tenant(self.tenant).get(name="orders")
        self.assertEqual(refreshed.description, "sales orders")


class SnapshotModelTests(VersioningTestCase):
    def _dataset(self) -> Dataset:
        return self.seed_dataset("orders")

    def test_record_and_idempotence(self) -> None:
        dataset = self._dataset()
        kwargs = dict(
            tenant_id=self.tenant,
            dataset=dataset,
            content_hash=HASH_A,
            ref_name="main",
            created_by="tester",
            row_count=3,
            byte_size=100,
            storage_uri="file:///tmp/one.duckdb",
        )
        snapshot, created = DatasetSnapshot.record(**kwargs)
        self.assertTrue(created)
        again, created_again = DatasetSnapshot.record(**kwargs)
        self.assertFalse(created_again)
        self.assertEqual(again.pk, snapshot.pk)

    def test_invalid_hash_rejected(self) -> None:
        with self.assertRaises(InvalidVersioningRequest):
            DatasetSnapshot(
                tenant_id=self.tenant,
                dataset=self._dataset(),
                content_hash="not-a-hash",
                ref_name="main",
                created_by="t",
                row_count=0,
                byte_size=0,
                storage_uri="file:///x",
            ).save()

    def test_non_file_storage_uri_rejected(self) -> None:
        with self.assertRaises(InvalidVersioningRequest):
            DatasetSnapshot(
                tenant_id=self.tenant,
                dataset=self._dataset(),
                content_hash=HASH_A,
                ref_name="main",
                created_by="t",
                row_count=0,
                byte_size=0,
                storage_uri="s3://bucket/key",
            ).save()

    def test_negative_row_count_rejected(self) -> None:
        with self.assertRaises(InvalidVersioningRequest):
            DatasetSnapshot(
                tenant_id=self.tenant,
                dataset=self._dataset(),
                content_hash=HASH_A,
                ref_name="main",
                created_by="t",
                row_count=-1,
                byte_size=0,
                storage_uri="file:///x",
            ).save()

    def test_duplicate_hash_per_dataset_rejected(self) -> None:
        dataset = self._dataset()
        first = self.seed_snapshot(dataset)
        # record() is idempotent (same content -> same snapshot, no error) ...
        again, created = DatasetSnapshot.record(
            tenant_id=self.tenant,
            dataset=dataset,
            content_hash=first.content_hash,
            ref_name="main",
            created_by="seed",
            row_count=first.row_count,
            byte_size=first.byte_size,
            storage_uri=first.storage_uri,
        )
        self.assertFalse(created)
        self.assertEqual(again.pk, first.pk)
        # ... but a raw second row for the same (dataset, hash) conflicts.
        with self.assertRaises(SnapshotConflictError):
            DatasetSnapshot(
                tenant_id=self.tenant,
                dataset=dataset,
                content_hash=first.content_hash,
                ref_name="main",
                created_by="seed",
                row_count=first.row_count,
                byte_size=first.byte_size,
                storage_uri=first.storage_uri,
            ).save()

    def test_same_hash_different_datasets_allowed(self) -> None:
        orders = self.seed_dataset("orders")
        events = self.seed_dataset("events")
        for dataset in (orders, events):
            DatasetSnapshot.record(
                tenant_id=self.tenant,
                dataset=dataset,
                content_hash=HASH_A,
                ref_name="main",
                created_by="t",
                row_count=0,
                byte_size=0,
                storage_uri="file:///x",
            )


class RefModelTests(VersioningTestCase):
    def test_hash_ref_name_must_match_head(self) -> None:
        dataset = self.seed_dataset("orders")
        snapshot = self.seed_snapshot(dataset)
        with self.assertRaises(InvalidVersioningRequest):
            DatasetRef(
                tenant_id=self.tenant,
                dataset=dataset,
                name=HASH_B,
                ref_type="hash",
                head_snapshot=snapshot,
                created_by="t",
            ).save()

    def test_tag_requires_head(self) -> None:
        dataset = self.seed_dataset("orders")
        with self.assertRaises(InvalidVersioningRequest):
            DatasetRef(
                tenant_id=self.tenant,
                dataset=dataset,
                name="v1",
                ref_type="tag",
                head_snapshot=None,
                created_by="t",
            ).save()

    def test_bad_ref_type_rejected(self) -> None:
        dataset = self.seed_dataset("orders")
        with self.assertRaises(InvalidVersioningRequest):
            DatasetRef(
                tenant_id=self.tenant,
                dataset=dataset,
                name="x",
                ref_type="pointer",
                created_by="t",
            ).save()

    def test_unique_ref_per_dataset(self) -> None:
        dataset = self.seed_dataset("orders")
        DatasetRef(
            tenant_id=self.tenant,
            dataset=dataset,
            name="main",
            ref_type="branch",
            created_by="t",
        ).save()
        with self.assertRaises(RefConflictError):
            DatasetRef(
                tenant_id=self.tenant,
                dataset=dataset,
                name="main",
                ref_type="branch",
                created_by="t",
            ).save()
        self.assertEqual(DatasetRef.objects.for_tenant("other-tenant").count(), 0)


class ManifestModelTests(VersioningTestCase):
    def _manifest(self) -> ReleaseManifest:
        return ReleaseManifest(
            tenant_id=self.tenant,
            name="release-1",
            dataset_snapshots=[{"dataset": "orders", "snapshot_hash": HASH_A, "ref": "main"}],
            git_sha="",
            ontology_version="",
            created_by="tester",
            notes="first",
        )

    def test_draft_create_and_release(self) -> None:
        manifest = self._manifest()
        manifest.save()
        self.assertEqual(manifest.status, ReleaseManifest.Status.DRAFT)
        manifest.release()
        self.assertEqual(manifest.status, ReleaseManifest.Status.RELEASED)

    def test_released_manifest_is_immutable(self) -> None:
        manifest = self._manifest()
        manifest.save()
        manifest.release()
        manifest.notes = "tampered"
        with self.assertRaises(ManifestImmutableError):
            manifest.save()

    def test_release_cannot_be_replayed(self) -> None:
        manifest = self._manifest()
        manifest.save()
        manifest.release()
        with self.assertRaises(ManifestStateError):
            manifest.release()

    def test_status_transitions_only_via_methods(self) -> None:
        manifest = self._manifest()
        manifest.status = ReleaseManifest.Status.RELEASED
        with self.assertRaises(ManifestStateError):
            manifest.save()
        manifest.status = ReleaseManifest.Status.DRAFT
        manifest.save()
        manifest.release()
        manifest.merge()
        self.assertEqual(manifest.status, ReleaseManifest.Status.MERGED)
        with self.assertRaises(ManifestStateError):
            manifest.merge()

    def test_invalid_bindings_rejected(self) -> None:
        dataset = self.seed_dataset("orders")
        self.seed_snapshot(dataset)
        with self.assertRaises(InvalidVersioningRequest):
            ReleaseManifest(
                tenant_id=self.tenant,
                name="bad",
                dataset_snapshots=[],
                created_by="t",
            ).save()
        with self.assertRaises(InvalidVersioningRequest):
            ReleaseManifest(
                tenant_id=self.tenant,
                name="bad",
                dataset_snapshots=[{"dataset": "orders"}],
                created_by="t",
            ).save()
        with self.assertRaises(InvalidVersioningRequest):
            ReleaseManifest(
                tenant_id=self.tenant,
                name="bad",
                dataset_snapshots=[
                    {"dataset": "orders", "snapshot_hash": HASH_A},
                    {"dataset": "orders", "snapshot_hash": HASH_A},
                ],
                created_by="t",
            ).save()

    def test_manifest_name_unique_per_tenant(self) -> None:
        manifest = self._manifest()
        manifest.save()
        twin = ReleaseManifest(
            tenant_id=self.tenant,
            name="release-1",
            dataset_snapshots=[{"dataset": "orders", "snapshot_hash": HASH_A, "ref": None}],
            created_by="t",
        )
        with self.assertRaises(ManifestConflictError):
            twin.save()


class PipelineRunModelTests(VersioningTestCase):
    def _run(self, **overrides) -> PipelineRun:
        kwargs = dict(
            tenant_id=self.tenant,
            spec_name="order_totals_pipeline",
            spec_hash="c" * 64,
            created_by="tester",
            input_snapshots=[{"dataset": "orders", "snapshot_hash": HASH_A}],
        )
        kwargs.update(overrides)
        return PipelineRun(**kwargs)

    def test_create_and_scope(self) -> None:
        run = self._run()
        run.save()
        self.assertEqual(run.status, "pending")
        self.assertIsInstance(run.run_id, uuid.UUID)
        self.assertEqual(PipelineRun.objects.for_tenant(self.tenant).count(), 1)
        self.assertEqual(PipelineRun.objects.for_tenant("nope").count(), 0)

    def test_status_transitions_enforced(self) -> None:
        run = self._run()
        run.save()
        run.transition_to("running")
        run.transition_to("killed")
        run.transition_to("running")
        run.transition_to("succeeded")
        with self.assertRaises(RunStateError):
            run.transition_to("running")
        with self.assertRaises(RunStateError):
            run.transition_to("failed")

    def test_git_sha_must_be_real_or_absent(self) -> None:
        self._run().save()
        self._run(spec_hash="d" * 64, git_sha="f" * 40).save()
        with self.assertRaises(InvalidVersioningRequest):
            self._run(spec_hash="e" * 64, git_sha="HEAD -> main").save()

    def test_bad_bindings_rejected(self) -> None:
        with self.assertRaises(InvalidVersioningRequest):
            self._run(input_snapshots=[{"dataset": "orders"}]).save()
        with self.assertRaises(InvalidVersioningRequest):
            self._run(output_snapshots=[{"snapshot_hash": HASH_A}]).save()

    def test_bad_spec_hash_rejected(self) -> None:
        with self.assertRaises(InvalidVersioningRequest):
            self._run(spec_hash="nope").save()

    def test_backfill_link(self) -> None:
        parent = self._run()
        parent.save()
        child = self._run(spec_hash="d" * 64, backfill_of=parent)
        child.save()
        self.assertEqual(child.backfill_of.pk, parent.pk)
        self.assertEqual(parent.backfill_runs.count(), 1)
