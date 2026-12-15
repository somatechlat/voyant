"""Transform spec tests (DB-free): validation, hashing, resolution, registry."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path

from apps.versioning.errors import (
    InvalidVersioningRequest,
    SpecConflictError,
    SpecError,
    SpecNotFound,
    SpecValidationError,
    TransformResolutionError,
    UndeclaredIOError,
)
from apps.versioning.specs import SpecRegistry, TransformSpec

VALID_DECLARATION = {
    "name": "order_totals",
    "version": "1.0.0",
    "transform": "apps.versioning.example_transforms:order_totals",
    "inputs": [{"dataset": "orders", "ref": "main"}],
    "outputs": [{"dataset": "order_totals"}],
}


def make_spec(**overrides) -> TransformSpec:
    data = dict(VALID_DECLARATION)
    data.update(overrides)
    return TransformSpec.from_dict(data)


class SpecValidationTests(unittest.TestCase):
    def test_valid_spec_loads(self) -> None:
        spec = make_spec()
        self.assertEqual(spec.name, "order_totals")
        self.assertEqual(spec.inputs[0].dataset, "orders")
        self.assertEqual(spec.outputs[0].dataset, "order_totals")
        self.assertEqual(spec.retries, 0)

    def test_missing_inputs_reject(self) -> None:
        with self.assertRaises(SpecValidationError):
            make_spec(inputs=[])

    def test_missing_outputs_reject(self) -> None:
        with self.assertRaises(SpecValidationError):
            make_spec(outputs=[])

    def test_input_without_ref_rejects(self) -> None:
        with self.assertRaises(SpecValidationError):
            TransformSpec.from_dict({**VALID_DECLARATION, "inputs": [{"dataset": "orders"}]})

    def test_unknown_keys_reject(self) -> None:
        with self.assertRaises(SpecValidationError):
            TransformSpec.from_dict({**VALID_DECLARATION, "surprise": True})

    def test_bad_transform_path_rejects(self) -> None:
        with self.assertRaises(InvalidVersioningRequest):
            make_spec(transform="not-a-path")

    def test_bad_dataset_name_rejects(self) -> None:
        with self.assertRaises(InvalidVersioningRequest):
            make_spec(outputs=[{"dataset": "bad name"}])

    def test_duplicate_outputs_reject(self) -> None:
        with self.assertRaises(SpecValidationError):
            make_spec(outputs=[{"dataset": "a"}, {"dataset": "a"}])

    def test_retry_bounds(self) -> None:
        with self.assertRaises(SpecValidationError):
            make_spec(retries=99)
        self.assertEqual(make_spec(retries=3).retries, 3)


class SpecHashTests(unittest.TestCase):
    def test_hash_is_stable(self) -> None:
        self.assertEqual(make_spec().spec_hash, make_spec().spec_hash)

    def test_hash_ignores_input_order(self) -> None:
        a = make_spec(
            inputs=[
                {"dataset": "orders", "ref": "main"},
                {"dataset": "regions", "ref": "main"},
            ]
        )
        b = make_spec(
            inputs=[
                {"dataset": "regions", "ref": "main"},
                {"dataset": "orders", "ref": "main"},
            ]
        )
        self.assertEqual(a.spec_hash, b.spec_hash)

    def test_hash_changes_with_declaration(self) -> None:
        self.assertNotEqual(make_spec().spec_hash, make_spec(version="2.0.0").spec_hash)
        self.assertNotEqual(
            make_spec().spec_hash,
            make_spec(retries=1).spec_hash,
        )

    def test_hash_is_sha256_hex(self) -> None:
        digest = make_spec().spec_hash
        self.assertRegex(digest, r"^[0-9a-f]{64}$")


class TransformResolutionTests(unittest.TestCase):
    def test_resolves_real_transform(self) -> None:
        transform = make_spec().resolve_transform()
        import duckdb

        con = duckdb.connect(":memory:")
        try:
            con.execute('CREATE TABLE "orders" (region VARCHAR, amount BIGINT)')
            con.execute("INSERT INTO orders VALUES ('north', 10), ('south', 20)")
            result = transform(con)
        finally:
            con.close()
        self.assertEqual(set(result), {"order_totals"})
        self.assertIn("GROUP BY region", result["order_totals"])

    def test_missing_module_raises(self) -> None:
        spec = make_spec(transform="apps.versioning.no_such_module:fn")
        with self.assertRaises(TransformResolutionError):
            spec.resolve_transform()

    def test_missing_function_raises(self) -> None:
        spec = make_spec(transform="apps.versioning.example_transforms:no_such_fn")
        with self.assertRaises(TransformResolutionError):
            spec.resolve_transform()


class TransformResultValidationTests(unittest.TestCase):
    def test_exact_declared_outputs_pass(self) -> None:
        spec = make_spec()
        validated = spec.validate_transform_result({"order_totals": "SELECT 1"})
        self.assertEqual(validated, {"order_totals": "SELECT 1"})

    def test_undeclared_output_raises(self) -> None:
        spec = make_spec()
        with self.assertRaises(UndeclaredIOError):
            spec.validate_transform_result(
                {"order_totals": "SELECT 1", "sneaky": "SELECT 2"}
            )

    def test_forgotten_output_raises(self) -> None:
        spec = make_spec()
        with self.assertRaises(UndeclaredIOError):
            spec.validate_transform_result({})

    def test_non_sql_value_raises(self) -> None:
        spec = make_spec()
        with self.assertRaises(UndeclaredIOError):
            spec.validate_transform_result({"order_totals": 123})

    def test_non_mapping_raises(self) -> None:
        spec = make_spec()
        with self.assertRaises(UndeclaredIOError):
            spec.validate_transform_result(["order_totals"])


class SpecRegistryTests(unittest.TestCase):
    def test_register_and_get(self) -> None:
        registry = SpecRegistry()
        registry.register(make_spec())
        self.assertEqual(registry.get("order_totals").spec_hash, make_spec().spec_hash)
        self.assertEqual(registry.names(), ["order_totals"])

    def test_register_is_idempotent_on_same_hash(self) -> None:
        registry = SpecRegistry()
        registry.register(make_spec())
        registry.register(make_spec())
        self.assertEqual(registry.names(), ["order_totals"])

    def test_conflicting_registration_raises(self) -> None:
        registry = SpecRegistry()
        registry.register(make_spec())
        with self.assertRaises(SpecConflictError):
            registry.register(make_spec(version="2.0.0"))
        registry.register(make_spec(version="2.0.0"), replace=True)
        self.assertEqual(registry.get("order_totals").version, "2.0.0")

    def test_missing_name_raises(self) -> None:
        with self.assertRaises(SpecNotFound):
            SpecRegistry().get("nope")

    def test_load_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / "order_totals.json").write_text(json.dumps(VALID_DECLARATION))
            registry = SpecRegistry()
            self.assertEqual(registry.load_dir(path), 1)
            self.assertEqual(registry.get("order_totals").name, "order_totals")

    def test_load_dir_rejects_missing_dir(self) -> None:
        with self.assertRaises(SpecError):
            SpecRegistry().load_dir("/no/such/dir")

    def test_from_env_fail_closed(self) -> None:
        previous = os.environ.pop("VOYANT_VERSIONING_SPECS_DIR", None)
        try:
            with self.assertRaises(SpecValidationError):
                SpecRegistry.from_env()
        finally:
            if previous is not None:
                os.environ["VOYANT_VERSIONING_SPECS_DIR"] = previous

    def test_from_env_loads_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "order_totals.json").write_text(json.dumps(VALID_DECLARATION))
            previous = os.environ.get("VOYANT_VERSIONING_SPECS_DIR")
            os.environ["VOYANT_VERSIONING_SPECS_DIR"] = tmp
            try:
                registry = SpecRegistry.from_env()
                self.assertEqual(registry.get("order_totals").name, "order_totals")
            finally:
                if previous is None:
                    os.environ.pop("VOYANT_VERSIONING_SPECS_DIR", None)
                else:
                    os.environ["VOYANT_VERSIONING_SPECS_DIR"] = previous


if __name__ == "__main__":
    unittest.main()
