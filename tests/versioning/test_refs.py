"""Ref catalog tests (isolated sqlite): branches, fast-forward, immutability."""

from __future__ import annotations

from apps.versioning import refs as refs_api
from apps.versioning.errors import (
    InvalidVersioningRequest,
    NonFastForwardError,
    RefBoundToReleasedManifestError,
    RefConflictError,
    RefNotFound,
    RefTypeError,
    UnbornRefError,
)
from apps.versioning.models import DatasetRef, ReleaseManifest
from tests.versioning.db_support import VersioningTestCase


class BranchTests(VersioningTestCase):
    def test_create_and_resolve_branch(self) -> None:
        _, snapshot = self.seed_branch("orders")
        resolved = refs_api.resolve_ref(self.tenant, "orders", "main")
        self.assertEqual(resolved.pk, snapshot.pk)

    def test_unborn_branch_resolves_with_error(self) -> None:
        self.seed_branch("orders", unborn=True)
        with self.assertRaises(UnbornRefError):
            refs_api.resolve_ref(self.tenant, "orders", "main")

    def test_duplicate_ref_conflicts(self) -> None:
        self.seed_branch("orders")
        with self.assertRaises(RefConflictError):
            refs_api.create_branch(
                tenant_id=self.tenant,
                dataset_name="orders",
                name="main",
                created_by="tester",
            )

    def test_missing_dataset_or_ref_raises(self) -> None:
        with self.assertRaises(RefNotFound):
            refs_api.resolve_ref(self.tenant, "ghost", "main")
        self.seed_branch("orders")
        with self.assertRaises(RefNotFound):
            refs_api.resolve_ref(self.tenant, "orders", "ghost")

    def test_cross_tenant_is_not_found(self) -> None:
        self.seed_branch("orders")
        with self.assertRaises(RefNotFound):
            refs_api.resolve_ref("other-tenant", "orders", "main")

    def test_list_refs(self) -> None:
        self.seed_branch("orders")
        refs_api.create_branch(
            tenant_id=self.tenant,
            dataset_name="orders",
            name="dev",
            created_by="tester",
        )
        names = [r.name for r in refs_api.list_refs(self.tenant, "orders")]
        self.assertEqual(names, ["dev", "main"])
        branch_only = refs_api.list_refs(self.tenant, "orders", ref_type="branch")
        self.assertEqual({r.ref_type for r in branch_only}, {"branch"})


class FastForwardTests(VersioningTestCase):
    def _chain(self):
        dataset, s1 = self.seed_branch("orders", rows=[["north", 1]])
        s2 = self.seed_snapshot(dataset, [["north", 2]], parent=s1)
        s3 = self.seed_snapshot(dataset, [["north", 3]], parent=s2)
        return dataset, s1, s2, s3

    def test_fast_forward_move(self) -> None:
        _, s1, _, s3 = self._chain()
        update = refs_api.move_ref(
            tenant_id=self.tenant,
            dataset_name="orders",
            name="main",
            new_snapshot=s3,
            actor="tester",
        )
        self.assertFalse(update.forced)
        self.assertEqual(update.previous_head_hash, s1.content_hash)
        self.assertEqual(update.new_head_hash, s3.content_hash)
        self.assertEqual(update.audit["kind"], "fast-forward")
        self.assertEqual(refs_api.resolve_ref(self.tenant, "orders", "main").pk, s3.pk)

    def test_non_fast_forward_raises_without_force(self) -> None:
        _, s1, _, s3 = self._chain()
        refs_api.move_ref(
            tenant_id=self.tenant,
            dataset_name="orders",
            name="main",
            new_snapshot=s3,
            actor="tester",
        )
        with self.assertRaises(NonFastForwardError):
            refs_api.move_ref(
                tenant_id=self.tenant,
                dataset_name="orders",
                name="main",
                new_snapshot=s1,
                actor="tester",
            )

    def test_force_move_is_audited(self) -> None:
        _, s1, _, s3 = self._chain()
        refs_api.move_ref(
            tenant_id=self.tenant,
            dataset_name="orders",
            name="main",
            new_snapshot=s3,
            actor="tester",
        )
        update = refs_api.move_ref(
            tenant_id=self.tenant,
            dataset_name="orders",
            name="main",
            new_snapshot=s1,
            actor="tester",
            force=True,
        )
        self.assertTrue(update.forced)
        self.assertTrue(update.audit["forced"])
        self.assertEqual(update.audit["kind"], "forced-move")
        self.assertEqual(refs_api.resolve_ref(self.tenant, "orders", "main").pk, s1.pk)

    def test_unborn_branch_accepts_any_snapshot(self) -> None:
        dataset, _ = self.seed_branch("orders", unborn=True)
        snapshot = self.seed_snapshot(dataset, [["south", 9]])
        update = refs_api.move_ref(
            tenant_id=self.tenant,
            dataset_name="orders",
            name="main",
            new_snapshot=snapshot,
            actor="tester",
        )
        self.assertFalse(update.forced)
        self.assertIsNone(update.previous_head_hash)

    def test_move_same_head_is_noop(self) -> None:
        _, snapshot = self.seed_branch("orders")
        update = refs_api.move_ref(
            tenant_id=self.tenant,
            dataset_name="orders",
            name="main",
            new_snapshot=snapshot,
            actor="tester",
        )
        self.assertEqual(update.audit["kind"], "no-op")


class ImmutableRefTests(VersioningTestCase):
    def test_tag_never_moves(self) -> None:
        dataset, s1 = self.seed_branch("orders")
        s2 = self.seed_snapshot(dataset, [["north", 2]], parent=s1)
        refs_api.create_tag(
            tenant_id=self.tenant,
            dataset_name="orders",
            name="v1",
            snapshot=s1,
            created_by="tester",
        )
        with self.assertRaises(RefTypeError):
            refs_api.move_ref(
                tenant_id=self.tenant,
                dataset_name="orders",
                name="v1",
                new_snapshot=s2,
                actor="tester",
                force=True,
            )

    def test_hash_ref_is_the_content_hash(self) -> None:
        dataset, s1 = self.seed_branch("orders")
        ref = refs_api.create_hash_ref(
            tenant_id=self.tenant,
            dataset_name="orders",
            snapshot=s1,
            created_by="tester",
        )
        self.assertEqual(ref.name, s1.content_hash)
        self.assertEqual(ref.ref_type, DatasetRef.RefType.HASH)
        with self.assertRaises(RefTypeError):
            refs_api.move_ref(
                tenant_id=self.tenant,
                dataset_name="orders",
                name=ref.name,
                new_snapshot=s1,
                actor="tester",
            )

    def test_hash_ref_name_must_match(self) -> None:
        dataset, s1 = self.seed_branch("orders")
        with self.assertRaises(InvalidVersioningRequest):
            refs_api.create_ref(
                tenant_id=self.tenant,
                dataset_name="orders",
                name="b" * 64,
                ref_type="hash",
                created_by="tester",
                head_snapshot=s1,
            )


class DeleteGuardTests(VersioningTestCase):
    def _released_manifest_binding_main(self) -> None:
        dataset, snapshot = self.seed_branch("orders")
        ReleaseManifest(
            tenant_id=self.tenant,
            name="release-1",
            dataset_snapshots=[
                {
                    "dataset": "orders",
                    "snapshot_hash": snapshot.content_hash,
                    "ref": "main",
                }
            ],
            created_by="tester",
        ).save()  # draft

    def test_delete_ref_bound_to_released_manifest_raises(self) -> None:
        self._released_manifest_binding_main()
        manifest = ReleaseManifest.objects.for_tenant(self.tenant).get(name="release-1")
        manifest.release()
        with self.assertRaises(RefBoundToReleasedManifestError):
            refs_api.delete_ref(self.tenant, "orders", "main", actor="tester")

    def test_delete_ref_allowed_while_manifest_is_draft(self) -> None:
        self._released_manifest_binding_main()
        refs_api.delete_ref(self.tenant, "orders", "main", actor="tester")
        with self.assertRaises(RefNotFound):
            refs_api.resolve_ref(self.tenant, "orders", "main")

    def test_delete_unbound_ref_ok_after_release(self) -> None:
        dataset, snapshot = self.seed_branch("orders")
        refs_api.create_tag(
            tenant_id=self.tenant,
            dataset_name="orders",
            name="v1",
            snapshot=snapshot,
            created_by="tester",
        )
        ReleaseManifest(
            tenant_id=self.tenant,
            name="release-1",
            dataset_snapshots=[
                {"dataset": "orders", "snapshot_hash": snapshot.content_hash, "ref": "v1"}
            ],
            created_by="tester",
        ).save()
        manifest = ReleaseManifest.objects.for_tenant(self.tenant).get(name="release-1")
        manifest.release()
        refs_api.delete_ref(self.tenant, "orders", "main", actor="tester")
        with self.assertRaises(RefBoundToReleasedManifestError):
            refs_api.delete_ref(self.tenant, "orders", "v1", actor="tester")
