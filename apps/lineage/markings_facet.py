"""Lineage markings facet (ADR-005 facet vocabulary · ADR-006 propagation).

A derivation records its marking computation on the lineage event under the
OpenLineage-aligned facet key ``run.facets.markings``::

    {"run.facets.markings": {"inputs": [{"level": ..., "compartments": [...]}],
                             "result": {"level": ..., "compartments": [...]}}}

The result marking is the most-restrictive join of every declared input
(``join_derivation``): max level, union compartments. An undeclared input
(``None``) gives the scope-max marking and writes a receipt. Propagation is
therefore provable from the stored lineage edge, not assumed.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from apps.governance.marking_lattice import Marking, default_lattice
from apps.governance.markings_service import join_derivation
from apps.lineage.emitter import emit_build
from apps.lineage.urns import NodeSpec

__all__ = ["MARKINGS_FACET", "build_markings_facet", "emit_marked_build"]

MARKINGS_FACET = "run.facets.markings"


def _as_dict(value: Any) -> dict[str, Any]:
    if isinstance(value, Marking):
        return value.as_dict()
    if isinstance(value, Mapping):
        return default_lattice().parse_dict(dict(value)).as_dict()
    return default_lattice().greatest().as_dict()


def build_markings_facet(input_markings: Iterable[Any], result_marking: Marking) -> dict[str, Any]:
    """Build the ``run.facets.markings`` payload (inputs + result)."""
    return {
        "inputs": [_as_dict(item) for item in input_markings],
        "result": result_marking.as_dict(),
    }


def emit_marked_build(
    *,
    tenant_id: str,
    realm: str,
    inputs: NodeSpec | str | Iterable[NodeSpec | str],
    outputs: NodeSpec | str | Iterable[NodeSpec | str],
    input_markings: Iterable[Any],
    process: NodeSpec | str | None = None,
    origin: str = "",
    actor: str = "",
    correlation_id: str = "",
    derivation_id: str = "",
    extra_metadata: Mapping[str, Any] | None = None,
) -> Marking:
    """Propagate markings over a derivation and emit its lineage event.

    Returns the derived marking. The lineage edge metadata carries the
    ``run.facets.markings`` facet with the inputs list and the joined result.
    """
    markings = list(input_markings)
    result = join_derivation(
        tenant_id,
        inputs=markings,
        actor=actor,
        correlation_id=correlation_id,
        derivation_id=derivation_id,
    )
    metadata: dict[str, Any] = dict(extra_metadata or {})
    metadata[MARKINGS_FACET] = build_markings_facet(markings, result)
    emit_build(
        tenant_id=tenant_id,
        realm=realm,
        inputs=inputs,
        outputs=outputs,
        process=process,
        origin=origin,
        metadata=metadata,
    )
    return result
