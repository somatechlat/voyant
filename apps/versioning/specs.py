"""Declarative transform specs — lineage by construction.

A :class:`TransformSpec` declares everything a pipeline run needs up front:
its name/version, the **inputs** it reads (``dataset`` + ``ref``), the
**outputs** it writes (``dataset``) and the transform callable to execute
(``module:function``). Undeclared I/O is impossible by contract: the runner
gives the transform a DuckDB connection containing *only* the declared input
tables, and the transform must return exactly the declared outputs — anything
else raises :class:`UndeclaredIOError`.

Transform callable contract — the callable receives the DuckDB connection (one
view per declared input, named after the dataset) and returns a mapping of
``output dataset name -> SQL SELECT statement``::

    def my_transform(conn):
        return {"output_dataset": "SELECT ... FROM input_dataset"}

The returned mapping is ``output dataset name -> SQL SELECT statement``. The
runner executes each statement into a scratch table and snapshots the result.
The callable must not write anything else: the only state that survives a run
is what comes back through the declared return value.

``spec_hash`` is a sha256 over the **canonicalized declaration only**
(name, version, transform path, sorted inputs/outputs, retries) — transform
source code is deliberately not hashed here (documented boundary: two different
implementations under the same declaration share a spec_hash; the run's
``git_sha`` is what identifies the code).
"""

from __future__ import annotations

import hashlib
import importlib
import json
import os
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import duckdb

from apps.versioning.errors import (
    SpecConflictError,
    SpecNotFound,
    SpecValidationError,
    TransformResolutionError,
    UndeclaredIOError,
)
from apps.versioning.validators import (
    validate_dataset_name,
    validate_ref_name,
    validate_transform_path,
)

#: Env knob for the on-disk spec catalog (JSON files, one spec per file).
SPECS_DIR_ENV = "VOYANT_VERSIONING_SPECS_DIR"

MAX_SPEC_NAME_LENGTH = 128
MAX_RETRIES = 10

#: A transform receives the DuckDB connection (declared inputs attached as
#: named views) and returns ``{output dataset: SQL SELECT}``.
TransformFn = Callable[[duckdb.DuckDBPyConnection], Mapping[str, str]]


def _require_str(value: Any, what: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise SpecValidationError(f"{what} must be a non-empty string")
    return value


def _require_exact_keys(
    data: Mapping[str, Any], allowed: set[str], required: set[str], where: str
) -> None:
    unknown = set(data) - allowed
    missing = required - set(data)
    if unknown:
        raise SpecValidationError(f"{where} has unknown keys: {sorted(unknown)!r}")
    if missing:
        raise SpecValidationError(f"{where} is missing required keys: {sorted(missing)!r}")


@dataclass(frozen=True)
class SpecInput:
    """One declared input: a dataset read through a named ref."""

    dataset: str
    ref: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "dataset", validate_dataset_name(self.dataset))
        object.__setattr__(self, "ref", validate_ref_name(self.ref))

    def to_dict(self) -> dict[str, str]:
        return {"dataset": self.dataset, "ref": self.ref}


@dataclass(frozen=True)
class SpecOutput:
    """One declared output: a dataset written by the transform."""

    dataset: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "dataset", validate_dataset_name(self.dataset))

    def to_dict(self) -> dict[str, str]:
        return {"dataset": self.dataset}


@dataclass(frozen=True)
class TransformSpec:
    """A validated, hashable declaration of one pipeline transform."""

    name: str
    version: str
    transform: str
    inputs: tuple[SpecInput, ...] = field(default_factory=tuple)
    outputs: tuple[SpecOutput, ...] = field(default_factory=tuple)
    retries: int = 0

    def __post_init__(self) -> None:
        object.__setattr__(self, "name", _require_str(self.name, "spec name"))
        if len(self.name) > MAX_SPEC_NAME_LENGTH:
            raise SpecValidationError(
                f"spec name {self.name!r} exceeds {MAX_SPEC_NAME_LENGTH} characters"
            )
        object.__setattr__(self, "version", _require_str(self.version, "spec version"))
        object.__setattr__(self, "transform", validate_transform_path(self.transform))
        if not isinstance(self.inputs, tuple) or not all(
            isinstance(i, SpecInput) for i in self.inputs
        ):
            raise SpecValidationError("spec inputs must be a tuple of SpecInput")
        if not self.inputs:
            raise SpecValidationError(
                f"spec {self.name!r} declares no inputs — every transform must declare "
                "its inputs (lineage by construction)"
            )
        if not isinstance(self.outputs, tuple) or not all(
            isinstance(o, SpecOutput) for o in self.outputs
        ):
            raise SpecValidationError("spec outputs must be a tuple of SpecOutput")
        if not self.outputs:
            raise SpecValidationError(
                f"spec {self.name!r} declares no outputs — every transform must declare "
                "its outputs (lineage by construction)"
            )
        input_names = [i.dataset for i in self.inputs]
        if len(set(input_names)) != len(input_names):
            raise SpecValidationError(f"spec {self.name!r} declares duplicate inputs")
        output_names = [o.dataset for o in self.outputs]
        if len(set(output_names)) != len(output_names):
            raise SpecValidationError(f"spec {self.name!r} declares duplicate outputs")
        if not isinstance(self.retries, int) or isinstance(self.retries, bool):
            raise SpecValidationError("spec retries must be an integer")
        if not 0 <= self.retries <= MAX_RETRIES:
            raise SpecValidationError(
                f"spec retries must be between 0 and {MAX_RETRIES}, got {self.retries}"
            )

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> TransformSpec:
        """Validate a raw declaration mapping into a spec (fail-closed)."""
        if not isinstance(data, Mapping):
            raise SpecValidationError("spec declaration must be a mapping")
        _require_exact_keys(
            data,
            {"name", "version", "transform", "inputs", "outputs", "retries"},
            {"name", "version", "transform", "inputs", "outputs"},
            "spec",
        )
        raw_inputs = data["inputs"]
        if isinstance(raw_inputs, (str, bytes)) or not isinstance(raw_inputs, Sequence):
            raise SpecValidationError("spec inputs must be a list of {dataset, ref} mappings")
        raw_outputs = data["outputs"]
        if isinstance(raw_outputs, (str, bytes)) or not isinstance(raw_outputs, Sequence):
            raise SpecValidationError("spec outputs must be a list of {dataset} mappings")

        inputs: list[SpecInput] = []
        for entry in raw_inputs:
            if not isinstance(entry, Mapping):
                raise SpecValidationError("each spec input must be a {dataset, ref} mapping")
            _require_exact_keys(entry, {"dataset", "ref"}, {"dataset", "ref"}, "spec input")
            inputs.append(SpecInput(dataset=entry["dataset"], ref=entry["ref"]))
        outputs: list[SpecOutput] = []
        for entry in raw_outputs:
            if not isinstance(entry, Mapping):
                raise SpecValidationError("each spec output must be a {dataset} mapping")
            _require_exact_keys(entry, {"dataset"}, {"dataset"}, "spec output")
            outputs.append(SpecOutput(dataset=entry["dataset"]))
        retries = data.get("retries", 0)
        return cls(
            name=data["name"],
            version=data["version"],
            transform=data["transform"],
            inputs=tuple(inputs),
            outputs=tuple(outputs),
            retries=retries,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "version": self.version,
            "transform": self.transform,
            "inputs": [i.to_dict() for i in self.inputs],
            "outputs": [o.to_dict() for o in self.outputs],
            "retries": self.retries,
        }

    @property
    def spec_hash(self) -> str:
        """Deterministic hash of the canonicalized declaration (not the code)."""
        canonical = {
            "name": self.name,
            "version": self.version,
            "transform": self.transform,
            "inputs": sorted((i.to_dict() for i in self.inputs), key=lambda d: (d["dataset"], d["ref"])),
            "outputs": sorted((o.to_dict() for o in self.outputs), key=lambda d: d["dataset"]),
            "retries": self.retries,
        }
        payload = json.dumps(canonical, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def resolve_transform(self) -> TransformFn:
        """Import ``module:function`` and return the callable (fail-closed)."""
        module_path, _, attr_path = self.transform.partition(":")
        try:
            module = importlib.import_module(module_path)
        except ImportError as exc:
            raise TransformResolutionError(
                f"cannot import module {module_path!r} for transform {self.transform!r}: {exc}"
            ) from exc
        target: Any = module
        for attr in attr_path.split("."):
            try:
                target = getattr(target, attr)
            except AttributeError as exc:
                raise TransformResolutionError(
                    f"transform {self.transform!r}: {module_path!r} has no attribute "
                    f"{attr_path!r}"
                ) from exc
        if not callable(target):
            raise TransformResolutionError(
                f"transform {self.transform!r} resolved to {type(target).__name__}, "
                "which is not callable"
            )
        return target

    def validate_transform_result(self, produced: Mapping[str, str]) -> dict[str, str]:
        """Check the transform's return value against the declared I/O.

        Raises :class:`UndeclaredIOError` when the transform produced a dataset
        it did not declare, forgot one it declared, or returned non-SQL values.
        """
        if not isinstance(produced, Mapping):
            raise UndeclaredIOError(
                f"transform {self.name!r} must return a mapping of "
                "output dataset name -> SQL SELECT statement"
            )
        declared = {o.dataset for o in self.outputs}
        produced_names = set(produced)
        undeclared = produced_names - declared
        forgotten = declared - produced_names
        if undeclared:
            raise UndeclaredIOError(
                f"transform {self.name!r} produced undeclared outputs {sorted(undeclared)!r}; "
                f"declared outputs are {sorted(declared)!r}"
            )
        if forgotten:
            raise UndeclaredIOError(
                f"transform {self.name!r} did not produce declared outputs "
                f"{sorted(forgotten)!r}"
            )
        validated: dict[str, str] = {}
        for name, sql in produced.items():
            if not isinstance(sql, str) or not sql.strip():
                raise UndeclaredIOError(
                    f"transform {self.name!r} output {name!r} must be a non-empty SQL "
                    "SELECT statement"
                )
            validated[name] = sql.strip()
        return validated


class SpecRegistry:
    """Name → spec catalog: in-memory registrations plus an on-disk loader."""

    def __init__(self) -> None:
        self._specs: dict[str, TransformSpec] = {}

    def register(self, spec: TransformSpec, *, replace: bool = False) -> TransformSpec:
        existing = self._specs.get(spec.name)
        if existing is not None and not replace:
            if existing.spec_hash == spec.spec_hash:
                return existing
            raise SpecConflictError(
                f"a different spec is already registered under name {spec.name!r}; "
                "unregister it or pass replace=True explicitly"
            )
        self._specs[spec.name] = spec
        return spec

    def unregister(self, name: str) -> None:
        if name not in self._specs:
            raise SpecNotFound(f"no spec registered under name {name!r}")
        del self._specs[name]

    def get(self, name: str) -> TransformSpec:
        try:
            return self._specs[name]
        except KeyError:
            raise SpecNotFound(
                f"no spec registered under name {name!r}; register it or load the "
                f"spec catalog from {SPECS_DIR_ENV}"
            ) from None

    def names(self) -> list[str]:
        return sorted(self._specs)

    def load_dir(self, path: str | os.PathLike[str]) -> int:
        """Load every ``*.json`` spec declaration in ``path``; return the count."""
        directory = Path(path)
        if not directory.is_dir():
            raise SpecValidationError(
                f"spec catalog directory {str(directory)!r} does not exist"
            )
        loaded = 0
        for entry in sorted(directory.glob("*.json")):
            try:
                data = json.loads(entry.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise SpecValidationError(f"cannot read spec file {entry}: {exc}") from exc
            self.register(TransformSpec.from_dict(data))
            loaded += 1
        return loaded

    @classmethod
    def from_env(cls) -> SpecRegistry:
        """Build a registry from ``VOYANT_VERSIONING_SPECS_DIR`` (fail-closed)."""
        env_value = os.environ.get(SPECS_DIR_ENV, "").strip()
        if not env_value:
            raise SpecValidationError(
                f"{SPECS_DIR_ENV} is not set; point it at a directory of *.json spec "
                "declarations or register specs programmatically"
            )
        registry = cls()
        registry.load_dir(env_value)
        return registry
