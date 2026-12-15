"""Snapshot store tests (DB-free): hashing, round-trips, integrity, failure paths."""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

import duckdb

from apps.versioning.errors import (
    InvalidSnapshotContent,
    InvalidVersioningRequest,
    SnapshotCorruptError,
    SnapshotNotFound,
    StoreRootMissing,
)
from apps.versioning.store import SNAPSHOT_TABLE, SnapshotStore, canonicalize


class StoreRootTests(unittest.TestCase):
    def test_missing_root_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "does-not-exist"
            with self.assertRaises(StoreRootMissing):
                SnapshotStore(missing)

    def test_root_from_env(self) -> None:
        import os

        with tempfile.TemporaryDirectory() as tmp:
            previous = os.environ.get("VOYANT_VERSIONING_STORE_ROOT")
            os.environ["VOYANT_VERSIONING_STORE_ROOT"] = tmp
            try:
                store = SnapshotStore()
                self.assertEqual(store.root, Path(tmp).resolve())
            finally:
                if previous is None:
                    os.environ.pop("VOYANT_VERSIONING_STORE_ROOT", None)
                else:
                    os.environ["VOYANT_VERSIONING_STORE_ROOT"] = previous


class CanonicalHashTests(unittest.TestCase):
    def test_same_content_same_hash(self) -> None:
        a = canonicalize(["region", "amount"], [["north", 10], ["south", 20]])
        b = canonicalize(["region", "amount"], [["north", 10], ["south", 20]])
        self.assertEqual(a.content_hash, b.content_hash)

    def test_row_order_does_not_change_hash(self) -> None:
        a = canonicalize(["region", "amount"], [["north", 10], ["south", 20]])
        b = canonicalize(["region", "amount"], [["south", 20], ["north", 10]])
        self.assertEqual(a.content_hash, b.content_hash)

    def test_different_content_different_hash(self) -> None:
        a = canonicalize(["region", "amount"], [["north", 10]])
        b = canonicalize(["region", "amount"], [["north", 11]])
        c = canonicalize(["region", "amount"], [["north", 10], ["south", 1]])
        self.assertNotEqual(a.content_hash, b.content_hash)
        self.assertNotEqual(a.content_hash, c.content_hash)

    def test_column_reorder_is_different_content(self) -> None:
        a = canonicalize(["a", "b"], [[1, 2]])
        b = canonicalize(["b", "a"], [[2, 1]])
        self.assertNotEqual(a.content_hash, b.content_hash)

    def test_int_and_float_columns_have_stable_hashes(self) -> None:
        mixed = canonicalize(["v"], [[1], [2.5]])
        self.assertEqual(mixed.kinds, ("double",))
        # Re-normalizing already-normalized rows reproduces the same hash.
        again = canonicalize(["v"], [list(r) for r in mixed.rows])
        self.assertEqual(mixed.content_hash, again.content_hash)

    def test_rejects_mixed_kinds(self) -> None:
        with self.assertRaises(InvalidSnapshotContent):
            canonicalize(["v"], [[1], ["two"]])

    def test_rejects_bool_int_mix(self) -> None:
        with self.assertRaises(InvalidSnapshotContent):
            canonicalize(["v"], [[True], [2]])

    def test_rejects_ragged_rows(self) -> None:
        with self.assertRaises(InvalidSnapshotContent):
            canonicalize(["a", "b"], [[1]])

    def test_rejects_duplicate_columns(self) -> None:
        with self.assertRaises(InvalidSnapshotContent):
            canonicalize(["a", "a"], [[1, 2]])

    def test_rejects_nan_and_inf(self) -> None:
        with self.assertRaises(InvalidSnapshotContent):
            canonicalize(["v"], [[float("nan")]])
        with self.assertRaises(InvalidSnapshotContent):
            canonicalize(["v"], [[float("inf")]])

    def test_rejects_int_out_of_range(self) -> None:
        with self.assertRaises(InvalidSnapshotContent):
            canonicalize(["v"], [[2**64]])


class SnapshotStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="versioning-store-test-"))
        self.store = SnapshotStore(self.tmp)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_write_read_roundtrip(self) -> None:
        rows = [["north", 10], ["south", 20], ["east", None]]
        record = self.store.write("orders", ["region", "amount"], rows)
        columns, read_rows = self.store.read(record.content_hash)
        self.assertEqual(columns, ("region", "amount"))
        self.assertEqual(sorted(read_rows), sorted(tuple(r) for r in rows))
        self.assertEqual(record.row_count, 3)
        self.assertGreater(record.byte_size, 0)
        self.assertTrue(record.storage_uri.startswith("file://"))
        self.assertTrue(record.path.is_file())

    def test_write_is_idempotent_on_content(self) -> None:
        first = self.store.write("orders", ["region", "amount"], [["north", 10]])
        second = self.store.write("orders", ["region", "amount"], [["north", 10]])
        self.assertEqual(first.content_hash, second.content_hash)
        self.assertEqual(first.byte_size, second.byte_size)

    def test_duckdb_attach_reads_snapshot_as_table(self) -> None:
        record = self.store.write("orders", ["region", "amount"], [["north", 10], ["south", 20]])
        con = duckdb.connect(":memory:")
        try:
            relation = self.store.attach(con, record.content_hash, "snap")
            self.assertEqual(relation, f'"snap"."{SNAPSHOT_TABLE}"')
            total = con.execute(f"SELECT SUM(amount) FROM {relation}").fetchone()
            self.assertEqual(total, (30,))
            con.execute(f'CREATE VIEW "orders" AS SELECT * FROM {relation}')
            regions = con.execute('SELECT region FROM "orders" ORDER BY region').fetchall()
            self.assertEqual(regions, [("north",), ("south",)])
        finally:
            con.close()

    def test_verify_passes_on_pristine_snapshot(self) -> None:
        record = self.store.write("orders", ["a"], [[1], [2]])
        verified = self.store.verify(record.content_hash)
        self.assertEqual(verified.content_hash, record.content_hash)
        self.assertEqual(verified.row_count, 2)

    def test_verify_catches_truncated_file(self) -> None:
        record = self.store.write("orders", ["a"], [[1], [2]])
        with open(record.path, "r+b") as fh:
            fh.truncate(4)
        with self.assertRaises(SnapshotCorruptError):
            self.store.verify(record.content_hash)

    def test_verify_catches_content_swap(self) -> None:
        original = self.store.write("orders", ["a"], [[1]])
        other = self.store.write("orders", ["a"], [[999]])
        shutil.copyfile(other.path, original.path)
        with self.assertRaises(SnapshotCorruptError) as ctx:
            self.store.verify(original.content_hash)
        self.assertIn("altered", str(ctx.exception))

    def test_get_missing_snapshot_raises(self) -> None:
        with self.assertRaises(SnapshotNotFound):
            self.store.get("0" * 64)

    def test_write_rejects_invalid_dataset_name(self) -> None:
        with self.assertRaises(InvalidVersioningRequest):
            self.store.write("bad name", ["a"], [[1]])


if __name__ == "__main__":
    unittest.main()
