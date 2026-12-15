"""Computed data lineage models: persisted nodes and directed edges.

This app stores lineage **computed by construction** (V4.1 deep-dive Part D,
D1/D2/D4): subsystems record edges at write/build time through
``apps.lineage.emitter`` and the resulting dependency graph is queried through
``apps.lineage.graph`` / ``apps.lineage.impact``. Unlike the declared
``apps.governance.models.LineageNode`` (manual URN lists) and the in-memory
``apps.governance.lib.lineage.LineageGraph``, every row here is persisted in
the platform database and tenant-scoped.

Direction convention: an edge ``source -> target`` always means "data flows
from source to target", i.e. **source is upstream of target**. The edge type
names read ``target <type> source``:

* ``target DERIVES_FROM source`` — generic derivation between data assets.
* ``target CONSUMES source``    — a process/action reads its input.
* ``target PRODUCED_BY source`` — a process/action wrote its output.
* ``target USES source``         — an application consumes an asset.
"""

from __future__ import annotations

from django.db import models

from apps.core.models import TenantModel, UUIDModel
from apps.lineage.errors import (
    CrossTenantLineage,
    InvalidLineageRequest,
    InvalidLineageUrn,
)
from apps.lineage.urns import MAX_NAME_LENGTH, parse_urn


class LineageNode(TenantModel, UUIDModel):
    """
    A tenant-scoped lineage asset: dataset, ontology object, action, or app.

    Identity is the URN (``<kind>:<identifier>``); ``node_type`` is always
    derived from the URN kind and validated on save so the two can never
    disagree. Rows are created/updated idempotently by the emitter.
    """

    class NodeType(models.TextChoices):
        """Type of lineage node (mirrors the URN kind prefix)."""

        DATASET = "dataset", "Dataset"
        OBJECT = "object", "Ontology Object"
        ACTION = "action", "Ontology Action"
        APP = "app", "Application"

    urn = models.CharField(
        max_length=512,
        help_text="Node identity: '<kind>:<identifier>' (kind in dataset/object/action/app)",
    )
    name = models.CharField(
        max_length=MAX_NAME_LENGTH,
        help_text="Human-readable name; defaults to the URN identifier on save",
    )
    node_type = models.CharField(
        max_length=16,
        choices=NodeType.choices,
        db_index=True,
        help_text="Node kind, always derived from the URN prefix",
    )
    description = models.TextField(
        blank=True,
        default="",
        help_text="Detailed description of the asset this node represents",
    )
    metadata = models.JSONField(
        default=dict,
        help_text="Arbitrary structured context recorded by the emitting subsystem",
    )

    class Meta:  # type: ignore[reportIncompatibleVariableOverride]
        db_table = "voyant_lineage_graph_node"
        verbose_name = "Lineage Node"
        verbose_name_plural = "Lineage Nodes"
        ordering = ["urn"]
        indexes = [
            models.Index(fields=["tenant_id", "node_type", "urn"]),
            models.Index(fields=["urn"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "urn"],
                name="unique_lineage_node_urn_per_tenant",
            ),
        ]

    def save(self, *args, **kwargs) -> None:
        """Persist with fail-closed URN/type validation and name derivation."""
        kind, identifier = parse_urn(self.urn)
        if self.node_type != kind:
            raise InvalidLineageUrn(
                f"node_type {self.node_type!r} does not match URN kind {kind!r} "
                f"for {self.urn!r}"
            )
        if not self.name:
            self.name = identifier
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.urn} ({self.node_type})"


class LineageEdge(TenantModel, UUIDModel):
    """
    A directed, tenant-scoped lineage edge: ``source`` is upstream of ``target``.

    Edges are idempotent by ``(tenant_id, source, target, edge_type)``: repeated
    emissions of the same fact update ``last_emitted_at``/``emission_count`` and
    never duplicate the row. ``origin`` names the first emitting subsystem.
    """

    class EdgeType(models.TextChoices):
        """Relation of the target to the source (reads ``target <type> source``)."""

        DERIVES_FROM = "derives_from", "Derives From"
        CONSUMES = "consumes", "Consumes"
        PRODUCED_BY = "produced_by", "Produced By"
        USES = "uses", "Uses"

    source = models.ForeignKey(
        LineageNode,
        on_delete=models.CASCADE,
        related_name="outgoing_edges",
        help_text="Upstream node (data flows out of it)",
    )
    target = models.ForeignKey(
        LineageNode,
        on_delete=models.CASCADE,
        related_name="incoming_edges",
        help_text="Downstream node (data flows into it)",
    )
    edge_type = models.CharField(
        max_length=32,
        choices=EdgeType.choices,
        db_index=True,
        help_text="How the target relates to the source (see module docstring)",
    )
    origin = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="Subsystem that first emitted this edge (e.g. 'apps.worker.ingest')",
    )
    emission_count = models.PositiveIntegerField(
        default=1,
        help_text="How many times this edge fact has been emitted (idempotent re-runs counted)",
    )
    last_emitted_at = models.DateTimeField(
        help_text="Timestamp of the most recent emission of this edge fact",
    )
    metadata = models.JSONField(
        default=dict,
        help_text="Structured context merged in at emission time (build ids, run ids, ...)",
    )

    class Meta:  # type: ignore[reportIncompatibleVariableOverride]
        db_table = "voyant_lineage_graph_edge"
        verbose_name = "Lineage Edge"
        verbose_name_plural = "Lineage Edges"
        ordering = ["-last_emitted_at"]
        indexes = [
            models.Index(fields=["tenant_id", "source", "target"]),
            models.Index(fields=["tenant_id", "target", "source"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(source=models.F("target")),
                name="lineage_edge_not_self",
            ),
            models.UniqueConstraint(
                fields=["tenant_id", "source", "target", "edge_type"],
                name="unique_lineage_edge_endpoints_per_tenant",
            ),
        ]

    def save(self, *args, **kwargs) -> None:
        """Persist with fail-closed endpoint validation (no self, no cross-tenant)."""
        if self.source_id is None or self.target_id is None:
            raise InvalidLineageRequest("lineage edges require persisted source and target")
        if self.edge_type not in self.EdgeType.values:
            raise InvalidLineageRequest(f"unknown lineage edge type {self.edge_type!r}")
        if self.source_id == self.target_id:
            raise InvalidLineageRequest(
                f"lineage self-edges are not allowed (node {self.source_id})"
            )
        for node in (self.source, self.target):
            if node.tenant_id != self.tenant_id or node.realm != self.realm:
                raise CrossTenantLineage(
                    "lineage edge endpoints must belong to the same tenant and realm "
                    f"as the edge: node {node.urn!r} is tenant={node.tenant_id!r}/"
                    f"realm={node.realm!r}, edge is tenant={self.tenant_id!r}/"
                    f"realm={self.realm!r}"
                )
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.source.urn} -{self.edge_type}-> {self.target.urn}"
