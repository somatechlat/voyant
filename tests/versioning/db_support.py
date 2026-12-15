"""Shared seeding helpers for the DB-backed versioning tests (isolated sqlite).

Under central pytest these run against the shared test DB; the module is
marked ``django_db`` on the base class (pytest-django honours class-level
``pytestmark`` on unittest-style tests). The isolated runner is unaffected.
"""

from __future__ import annotations

import os
import shutil
import tempfile
import unittest
import uuid
from pathlib import Path

import pytest

from apps.versioning import refs as refs_api
from apps.versioning.models import Dataset, DatasetSnapshot
from apps.versioning.specs import TransformSpec
from apps.versioning.store import STORE_ROOT_ENV, SnapshotStore

ORDER_TOTALS_SPEC = {
    "name": "order_totals_pipeline",
    "version": "1.0.0",
    "transform": "apps.versioning.example_transforms:order_totals",
    "inputs": [{"dataset": "orders", "ref": "main"}],
    "outputs": [{"dataset": "order_totals"}],
}

ORDER_BREAKDOWN_SPEC = {
    "name": "order_breakdown_pipeline",
    "version": "1.0.0",
    "transform": "apps.versioning.example_transforms:order_breakdown",
    "inputs": [{"dataset": "orders", "ref": "main"}],
    "outputs": [{"dataset": "region_totals"}, {"dataset": "grand_total"}],
}

DEFAULT_ROWS = [["north", 10], ["north", 20], ["south", 50]]


class VersioningTestCase(unittest.TestCase):
    """Base class: per-test tenant, isolated store root, common seeders."""

    # Every test in the hierarchy writes real model rows.
    pytestmark = pytest.mark.django_db

    def setUp(self) -> None:
        super().setUp()
        self.tenant = f"t-{uuid.uuid4().hex[:12]}"
        self.store_root = Path(tempfile.mkdtemp(prefix="versioning-case-"))
        self.store = SnapshotStore(self.store_root)
        # The API surface resolves SnapshotStore() from the environment at
        # call time. Point it at this test's throwaway root: snapshot writes
        # are content-idempotent and one test corrupts a file on purpose —
        # sharing a root across tests (or runs) would poison later lookups.
        self._prior_store_root = os.environ.get(STORE_ROOT_ENV)
        os.environ[STORE_ROOT_ENV] = str(self.store_root)

    def tearDown(self) -> None:
        if self._prior_store_root is None:
            os.environ.pop(STORE_ROOT_ENV, None)
        else:
            os.environ[STORE_ROOT_ENV] = self._prior_store_root
        shutil.rmtree(self.store_root, ignore_errors=True)
        super().tearDown()

    def seed_dataset(self, name: str) -> Dataset:
        dataset = Dataset(tenant_id=self.tenant, name=name, description="")
        dataset.save()
        return dataset

    def seed_snapshot(
        self,
        dataset: Dataset,
        rows: list[list] | None = None,
        *,
        columns: list[str] | None = None,
        ref_name: str = "main",
        parent: DatasetSnapshot | None = None,
    ) -> DatasetSnapshot:
        record = self.store.write(
            dataset.name,
            columns or ["region", "amount"],
            rows if rows is not None else DEFAULT_ROWS,
        )
        snapshot, _ = DatasetSnapshot.record(
            tenant_id=self.tenant,
            dataset=dataset,
            content_hash=record.content_hash,
            ref_name=ref_name,
            created_by="seed",
            row_count=record.row_count,
            byte_size=record.byte_size,
            storage_uri=record.storage_uri,
            parent_snapshot=parent,
        )
        return snapshot

    def seed_branch(
        self,
        dataset_name: str,
        *,
        rows: list[list] | None = None,
        ref: str = "main",
        unborn: bool = False,
    ) -> tuple[Dataset, DatasetSnapshot | None]:
        dataset = self.seed_dataset(dataset_name)
        if unborn:
            refs_api.create_branch(
                tenant_id=self.tenant,
                dataset_name=dataset_name,
                name=ref,
                created_by="seed",
            )
            return dataset, None
        snapshot = self.seed_snapshot(dataset, rows, ref_name=ref)
        refs_api.create_branch(
            tenant_id=self.tenant,
            dataset_name=dataset_name,
            name=ref,
            created_by="seed",
            initial_snapshot=snapshot,
        )
        return dataset, snapshot

    def make_spec(self, declaration: dict) -> TransformSpec:
        return TransformSpec.from_dict(declaration)
