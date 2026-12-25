"""Emitter API: record computed lineage at write/build time.

This is the low-friction surface other subsystems call so lineage is computed
**by construction** (V4.1 deep-dive Part D, D2): a build, transform, action or
app consumption records its inputs/outputs here at the moment it happens, and
the persisted edge becomes part of the tenant's dependency graph.

Two layers:

* :func:`emit_edge` / :func:`emit_build` — plain functions for one-off emissions
  (the common case: call ``emit_build`` right after a write).
* :func:`track_lineage` — a decorator that emits for every successful call of
  the wrapped function, deriving the origin label automatically.

All emissions are idempotent on the structural fact ``(tenant_id, source,
target, edge_type)``: re-running a build updates ``last_emitted_at`` and
``emission_count`` and never duplicates nodes or edges. Everything runs in a
single transaction — a failed emission persists nothing. Failures raise
:class:`apps.lineage.errors.LineageError` subclasses (fail-closed).
"""

from __future__ import annotations

import functools
import inspect
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, TypeAlias

from django.db import transaction
from django.db.models import F
from django.utils import timezone

from apps.core.middleware import get_tenant_id
from apps.lineage.errors import InvalidLineageRequest
from apps.lineage.models import LineageEdge, LineageNode
from apps.lineage.urns import NodeSpec

ACTION = "action"
APP = "app"
DATASET = "dataset"
OBJECT = "object"


@dataclass(frozen=True)
class EmittedEdge:
    """One emitted edge fact: the persisted edge and whether it was created."""

    edge: LineageEdge
    created: bool


@dataclass(frozen=True)
class EmitResult:
    """Outcome of an emission: every edge fact and every node touched."""

    edges: list[EmittedEdge] = field(default_factory=list)
    nodes: list[LineageNode] = field(default_factory=list)

    @property
    def created_count(self) -> int:
        """Number of edge facts that did not exist before this emission."""
        return sum(1 for emitted in self.edges if emitted.created)

    @property
    def reused_count(self) -> int:
        """Number of edge facts that already existed (idempotent re-emission)."""
        return sum(1 for emitted in self.edges if not emitted.created)


def infer_edge_type(source_kind: str, target_kind: str) -> str:
    """Infer the edge type from the two node kinds (see models module docs).

    Rules (target-first): a target action consumes its source; a target app
    uses its source; a source action produced its data target; data -> data is
    a plain derivation. Anything else (notably an app as upstream of a
    non-action) is ambiguous and must be given an explicit ``edge_type``.

    Raises:
        InvalidLineageRequest: If the pair has no unambiguous meaning.
    """
    if target_kind == ACTION:
        return LineageEdge.EdgeType.CONSUMES
    if target_kind == APP:
        return LineageEdge.EdgeType.USES
    if source_kind == ACTION:
        return LineageEdge.EdgeType.PRODUCED_BY
    if source_kind in (DATASET, OBJECT) and target_kind in (DATASET, OBJECT):
        return LineageEdge.EdgeType.DERIVES_FROM
    raise InvalidLineageRequest(
        f"cannot infer a lineage edge type for {source_kind!r} -> {target_kind!r}; "
        "pass edge_type explicitly"
    )


def _require_realm(realm: str, surface: str) -> str:
    """Resolve a non-empty stated realm identity — fail-closed.

    VOY-ARCH-LAW-00 §7 (no fallbacks): a realm is never invented. The caller
    states the realm; the realm is part of the lineage node/edge identity
    (``get_or_create`` key, graph queries, same-realm endpoint validation) and a
    blank realm cannot key an access-scoped fact — it is REFUSED with a named
    reason.
    """
    resolved = (realm or "").strip()
    if not resolved:
        raise InvalidLineageRequest(
            f"{surface}: realm identity required — state the caller's realm "
            "claim; a realm is never invented and a lineage fact is never "
            "keyed to an unclaimed realm"
        )
    return resolved


def upsert_node(
    spec: NodeSpec | str,
    *,
    tenant_id: str,
    realm: str = "",
) -> tuple[LineageNode, bool]:
    """Create or refresh the node identified by ``spec`` within ``tenant_id``.

    Idempotent on ``(tenant_id, realm, urn)``. On refresh, a provided ``name``
    overwrites the stored one and ``metadata`` is merged into the stored dict;
    fields left unset by the spec are untouched.

    Returns:
        ``(node, created)`` — whether the row was created by this call.
    """
    realm = _require_realm(realm, "upsert_node")
    if not tenant_id:
        raise InvalidLineageRequest("lineage nodes must be scoped to a non-empty tenant_id")
    node_spec = NodeSpec.coerce(spec)
    node, created = LineageNode.objects.get_or_create(
        tenant_id=tenant_id,
        realm=realm,
        urn=node_spec.urn,
        defaults={
            "name": node_spec.name or node_spec.identifier,
            "node_type": node_spec.kind,
            "description": node_spec.description,
            "metadata": dict(node_spec.metadata),
        },
    )
    if created:
        return node, True
    changed = False
    if node_spec.name is not None and node.name != node_spec.name:
        node.name = node_spec.name
        changed = True
    if node_spec.description and node.description != node_spec.description:
        node.description = node_spec.description
        changed = True
    if node_spec.metadata:
        merged = {**node.metadata, **dict(node_spec.metadata)}
        if merged != node.metadata:
            node.metadata = merged
            changed = True
    if changed:
        node.save()
    return node, False


def emit_edge(
    *,
    tenant_id: str,
    source: NodeSpec | str,
    target: NodeSpec | str,
    edge_type: str | None = None,
    origin: str = "",
    metadata: Mapping[str, Any] | None = None,
    realm: str = "",
) -> EmittedEdge:
    """Record one directed lineage edge (idempotent).

    Both endpoints are upserted from their specs first, then the edge fact
    ``(tenant_id, realm, source, target, edge_type)`` is created or — when it
    already exists — counted again and re-stamped. ``edge_type`` is inferred
    from the two node kinds when omitted (see :func:`infer_edge_type`).

    Returns:
        The persisted :class:`EmittedEdge` (``created`` is False on re-emission).
    """
    realm = _require_realm(realm, "emit_edge")
    source_spec = NodeSpec.coerce(source)
    target_spec = NodeSpec.coerce(target)
    if source_spec.urn == target_spec.urn:
        raise InvalidLineageRequest(
            f"lineage self-edges are not allowed ({source_spec.urn!r} -> {target_spec.urn!r})"
        )
    resolved_type = edge_type or infer_edge_type(source_spec.kind, target_spec.kind)
    if resolved_type not in LineageEdge.EdgeType.values:
        raise InvalidLineageRequest(f"unknown lineage edge type {resolved_type!r}")
    source_node, _ = upsert_node(source_spec, tenant_id=tenant_id, realm=realm)
    target_node, _ = upsert_node(target_spec, tenant_id=tenant_id, realm=realm)
    now = timezone.now()
    edge, created = LineageEdge.objects.get_or_create(
        tenant_id=tenant_id,
        realm=realm,
        source=source_node,
        target=target_node,
        edge_type=resolved_type,
        defaults={
            "origin": origin,
            "last_emitted_at": now,
            "metadata": dict(metadata or {}),
            "emission_count": 1,
        },
    )
    if not created:
        # Idempotent re-emission: count it, re-stamp it, merge new context in.
        # F() keeps the counter correct under concurrent emitters.
        merged_metadata = {**edge.metadata, **dict(metadata or {})}
        LineageEdge.objects.filter(pk=edge.pk).update(
            metadata=merged_metadata,
            last_emitted_at=now,
            updated_at=now,
            emission_count=F("emission_count") + 1,
        )
        edge.refresh_from_db()
    return EmittedEdge(edge=edge, created=created)


def emit_build(
    *,
    tenant_id: str,
    inputs: NodeSpec | str | Sequence[NodeSpec | str],
    outputs: NodeSpec | str | Sequence[NodeSpec | str],
    process: NodeSpec | str | None = None,
    origin: str = "",
    metadata: Mapping[str, Any] | None = None,
    realm: str = "",
) -> EmitResult:
    """Record one write/build event as its lineage edges (idempotent).

    With ``process`` (an ``action:`` node), the edges are
    ``input -> process`` (consumes) and ``process -> output`` (produced_by) —
    the Palantir dataset->object->action chain. Without ``process``, each
    output is recorded as directly deriving from each input.

    Raises:
        InvalidLineageRequest: If the spec set is empty/ambiguous, the process
            URN is not an ``action:``, or a pair forms a self-edge (a process
            reading and writing the same URN).
    """
    realm = _require_realm(realm, "emit_build")
    input_specs = NodeSpec.coerce_many(inputs)
    output_specs = NodeSpec.coerce_many(outputs)
    process_spec = NodeSpec.coerce(process) if process is not None else None
    if process_spec is not None and process_spec.kind != "action":
        raise InvalidLineageRequest(
            f"emit_build process must be an action: URN, got {process_spec.urn!r}"
        )
    if process_spec is None and (not input_specs or not output_specs):
        raise InvalidLineageRequest(
            "emit_build without a process requires at least one input and one output"
        )
    if process_spec is not None and not input_specs and not output_specs:
        raise InvalidLineageRequest(
            "emit_build with a process requires at least one input or output"
        )
    if process_spec is not None:
        pairs = [(spec, process_spec) for spec in input_specs]
        pairs.extend((process_spec, spec) for spec in output_specs)
    else:
        pairs = [(source, target) for source in input_specs for target in output_specs]

    result = EmitResult()
    seen_pairs: set[tuple[str, str]] = set()
    with transaction.atomic():
        seen_nodes: dict[str, LineageNode] = {}
        for spec in (*input_specs, *output_specs, *([process_spec] if process_spec else [])):
            if spec.urn not in seen_nodes:
                node, _ = upsert_node(spec, tenant_id=tenant_id, realm=realm)
                seen_nodes[spec.urn] = node
        result.nodes.extend(seen_nodes.values())
        for source_spec, target_spec in pairs:
            key = (source_spec.urn, target_spec.urn)
            if key in seen_pairs:
                continue
            seen_pairs.add(key)
            emitted = emit_edge(
                tenant_id=tenant_id,
                source=source_spec,
                target=target_spec,
                origin=origin,
                metadata=metadata,
                realm=realm,
            )
            result.edges.append(emitted)
    return result


# ── Decorator form ───────────────────────────────────────────────────────────

# A resolver receives (result, *args, **kwargs) of the wrapped call and returns
# one node spec, a URN string, or a sequence of either.
NodeRef: TypeAlias = NodeSpec | str
StaticSpecs: TypeAlias = NodeSpec | str | Sequence[NodeSpec | str]
Resolver: TypeAlias = Callable[..., StaticSpecs]


def _resolve_specs(
    value: StaticSpecs | Resolver,
    result: Any,
    args: tuple[Any, ...],
    kwargs: dict[str, Any],
) -> list[NodeSpec]:
    if callable(value):
        value = value(result, *args, **kwargs)
    return NodeSpec.coerce_many(value)


def _resolve_process(
    value: NodeSpec | str | Resolver,
    result: Any,
    args: tuple[Any, ...],
    kwargs: dict[str, Any],
) -> NodeSpec:
    if callable(value):
        value = value(result, *args, **kwargs)
    return NodeSpec.coerce(value)


def _resolve_tenant(
    value: str | Callable[..., str] | None,
    result: Any,
    args: tuple[Any, ...],
    kwargs: dict[str, Any],
) -> str:
    if callable(value):
        resolved = value(result, *args, **kwargs)
    elif value is not None:
        resolved = value
    else:
        resolved = get_tenant_id()
    if not isinstance(resolved, str) or not resolved:
        raise InvalidLineageRequest(
            "track_lineage could not resolve a non-empty tenant_id; pass tenant_id= "
            "explicitly or run inside a request/task tenant context"
        )
    return resolved


def _resolve_realm(
    value: str | Callable[..., str] | None,
    result: Any,
    args: tuple[Any, ...],
    kwargs: dict[str, Any],
) -> str:
    if callable(value):
        resolved = value(result, *args, **kwargs)
    else:
        resolved = value
    # VOY-ARCH-LAW-00 §7: a realm is never invented — unlike tenant_id there
    # is no ambient realm to fall back on, so it must be stated or resolved.
    if not isinstance(resolved, str) or not resolved.strip():
        raise InvalidLineageRequest(
            "track_lineage: realm identity required — state the caller's realm "
            "claim (realm=... or a resolver); a realm is never invented and "
            "there is no ambient realm to fall back on"
        )
    return resolved.strip()


def track_lineage(
    *,
    inputs: StaticSpecs | Resolver = (),
    outputs: StaticSpecs | Resolver = (),
    process: NodeSpec | str | Resolver | None = None,
    tenant_id: str | Callable[..., str] | None = None,
    realm: str | Callable[..., str] | None = None,
    origin: str | None = None,
    metadata: Mapping[str, Any] | None = None,
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Decorator: emit :func:`emit_build` lineage after every successful call.

    Args:
        inputs: Input node specs/URNs, or ``resolver(result, *args, **kwargs)``
            returning them.
        outputs: Output node specs/URNs, or a resolver as above. Resolvers run
            after the call so outputs may depend on the return value.
        process: Optional ``action:`` node spec (static or resolver) the call
            represents; its URN prefix must be ``action:`` when given.
        tenant_id: Explicit tenant, a zero/extra-arg resolver, or ``None`` to
            use the ambient request/task tenant (``get_tenant_id()``).
        realm: Explicit realm claim, or a resolver returning it. Unlike
            ``tenant_id`` there is no ambient realm — a blank realm is refused
            (a realm is never invented).
        origin: Emission origin label; defaults to the wrapped function's
            ``module.qualname``.
        metadata: Extra context merged onto every emitted edge.

    The wrapped function's exceptions propagate untouched and no lineage is
    recorded for failed calls — computed lineage reflects what actually ran.
    Because emission is transactional, wrapping a call (and its emission) in a
    larger ``transaction.atomic()`` couples the data write to the lineage write.
    """
    if process is None and not callable(inputs) and not callable(outputs):
        if not NodeSpec.coerce_many(inputs) or not NodeSpec.coerce_many(outputs):
            raise InvalidLineageRequest(
                "track_lineage requires static inputs and outputs, or resolvers for them"
            )

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        if inspect.iscoroutinefunction(func):
            raise InvalidLineageRequest(
                "track_lineage supports synchronous callables only; emit explicitly "
                "from async code with emit_build"
            )
        resolved_origin = origin if origin is not None else f"{func.__module__}.{func.__qualname__}"

        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            result = func(*args, **kwargs)
            emit_build(
                tenant_id=_resolve_tenant(tenant_id, result, args, kwargs),
                inputs=_resolve_specs(inputs, result, args, kwargs),
                outputs=_resolve_specs(outputs, result, args, kwargs),
                process=(
                    _resolve_process(process, result, args, kwargs) if process is not None else None
                ),
                realm=_resolve_realm(realm, result, args, kwargs),
                origin=resolved_origin,
                metadata=metadata,
            )
            return result

        return wrapper

    return decorator
