"""GraphQL root Query type.

Module split from apps/graphql/schema.py; every name is re-exported
unchanged from ``apps.graphql.schema``.
"""

from __future__ import annotations

from typing import Any

import graphene

from apps.discovery.models import Source
from apps.governance.marking_read_gate import filter_records, record_allowed
from apps.governance.models import DataContract, SecurityPolicy
from apps.graphql.schema_types import (
    DataContractType,
    ExperimentType,
    LinkTypeType,
    ObjectInstanceType,
    ObjectTypeType,
    PipelineType,
    RegisteredModelType,
    SecurityPolicyType,
    SourceType,
)
from apps.ml_platform.models import Experiment, RegisteredModel
from apps.ontology.models import (
    LinkType,
)
from apps.ontology.models import (
    Object as OntObject,
)
from apps.ontology.models import (
    ObjectType as OntObjectType,
)
from apps.pipelines.models import Pipeline

# ---------------------------------------------------------------------------
# Marking gate helpers (ADR-006 · shared gate)
# ---------------------------------------------------------------------------


def _gate_context(info: Any) -> tuple[str, list[str], str]:
    context = info.context
    tenant_id = str(getattr(context, "tenant_id", "") or "")
    roles = list(getattr(context, "roles", []) or [])
    actor = str(getattr(context, "actor", "") or "")
    return tenant_id, roles, actor


def _allowed(info: Any, resource_type: str, resource_id: Any) -> bool:
    tenant_id, roles, actor = _gate_context(info)
    if not tenant_id:
        return False
    return record_allowed(
        tenant_id,
        gate="graphql",
        record={"id": str(resource_id)},
        roles=roles,
        actor=actor,
        resource_type=resource_type,
    )


def _filtered(qs: Any, info: Any, resource_type: str) -> list[Any]:
    tenant_id, roles, actor = _gate_context(info)
    if not tenant_id:
        return []
    rows = list(qs)
    allowed = {
        str(record["id"])
        for record in filter_records(
            tenant_id,
            gate="graphql",
            records=[{"id": str(row.pk)} for row in rows],
            roles=roles,
            actor=actor,
            resource_type=resource_type,
        )
    }
    return [row for row in rows if str(row.pk) in allowed]


# ---------------------------------------------------------------------------
# Queries
# ---------------------------------------------------------------------------


class Query(graphene.ObjectType):
    """Root query type for the Voyant GraphQL API."""

    # Ontology
    ontology_types = graphene.List(
        ObjectTypeType,
        description="List all ontology object types",
    )
    ontology_type = graphene.Field(
        ObjectTypeType,
        id=graphene.UUID(required=True),
        description="Get a single object type by ID",
    )
    ontology_objects = graphene.List(
        ObjectInstanceType,
        type_id=graphene.UUID(),
        limit=graphene.Int(default_value=50),
        description="List ontology object instances",
    )
    ontology_links = graphene.List(
        LinkTypeType,
        description="List all link types",
    )

    # Datasets / Sources
    sources = graphene.List(
        SourceType,
        description="List all data sources",
    )
    source = graphene.Field(
        SourceType,
        id=graphene.UUID(required=True),
        description="Get a single data source by ID",
    )

    # Pipelines
    pipelines = graphene.List(
        PipelineType,
        status=graphene.String(),
        description="List pipelines, optionally filtered by status",
    )
    pipeline = graphene.Field(
        PipelineType,
        id=graphene.UUID(required=True),
        description="Get a single pipeline by ID",
    )

    # ML Platform
    experiments = graphene.List(
        ExperimentType,
        description="List ML experiments",
    )
    experiment = graphene.Field(
        ExperimentType,
        id=graphene.UUID(required=True),
        description="Get a single experiment by ID",
    )
    registered_models = graphene.List(
        RegisteredModelType,
        description="List registered ML models",
    )
    registered_model = graphene.Field(
        RegisteredModelType,
        id=graphene.UUID(required=True),
        description="Get a single registered model by ID",
    )

    # Governance
    data_contracts = graphene.List(
        DataContractType,
        status=graphene.String(),
        description="List data contracts",
    )
    security_policies = graphene.List(
        SecurityPolicyType,
        description="List security policies",
    )

    # ── Resolvers ──────────────────────────────────────────────────────────

    def resolve_ontology_types(self, info: Any) -> Any:
        qs = OntObjectType.objects.filter(deleted_at__isnull=True)
        tenant_id = getattr(info.context, "tenant_id", None)
        if tenant_id:
            qs = qs.filter(tenant_id=tenant_id)
        return _filtered(qs, info, "object_type")

    def resolve_ontology_type(self, info: Any, id: str) -> Any:
        try:
            obj = OntObjectType.objects.get(id=id, deleted_at__isnull=True)
        except OntObjectType.DoesNotExist:
            return None
        return obj if _allowed(info, "object_type", obj.pk) else None

    def resolve_ontology_objects(
        self, info: Any, type_id: str | None = None, limit: int = 50
    ) -> Any:
        qs = OntObject.objects.filter(deleted_at__isnull=True)
        if type_id:
            qs = qs.filter(object_type_id=type_id)
        tenant_id = getattr(info.context, "tenant_id", None)
        if tenant_id:
            qs = qs.filter(tenant_id=tenant_id)
        return _filtered(qs[:limit], info, "object_instance")

    def resolve_ontology_links(self, info: Any) -> Any:
        qs = LinkType.objects.filter(deleted_at__isnull=True)
        tenant_id = getattr(info.context, "tenant_id", None)
        if tenant_id:
            qs = qs.filter(tenant_id=tenant_id)
        return _filtered(qs, info, "object_type")

    def resolve_sources(self, info: Any) -> Any:
        qs = Source.objects.all()
        tenant_id = getattr(info.context, "tenant_id", None)
        if tenant_id:
            qs = qs.filter(tenant_id=tenant_id)
        return _filtered(qs, info, "dataset")

    def resolve_source(self, info: Any, id: str) -> Any:
        try:
            obj = Source.objects.get(id=id)
        except Source.DoesNotExist:
            return None
        return obj if _allowed(info, "dataset", obj.pk) else None

    def resolve_pipelines(self, info: Any, status: str | None = None) -> Any:
        qs = Pipeline.objects.filter(deleted_at__isnull=True)
        if status:
            qs = qs.filter(status=status)
        tenant_id = getattr(info.context, "tenant_id", None)
        if tenant_id:
            qs = qs.filter(tenant_id=tenant_id)
        return _filtered(qs, info, "dataset")

    def resolve_pipeline(self, info: Any, id: str) -> Any:
        try:
            obj = Pipeline.objects.get(id=id, deleted_at__isnull=True)
        except Pipeline.DoesNotExist:
            return None
        return obj if _allowed(info, "dataset", obj.pk) else None

    def resolve_experiments(self, info: Any) -> Any:
        qs = Experiment.objects.all()
        tenant_id = getattr(info.context, "tenant_id", None)
        if tenant_id:
            qs = qs.filter(tenant_id=tenant_id)
        return _filtered(qs, info, "object_type")

    def resolve_experiment(self, info: Any, id: str) -> Any:
        try:
            obj = Experiment.objects.get(id=id)
        except Experiment.DoesNotExist:
            return None
        return obj if _allowed(info, "object_type", obj.pk) else None

    def resolve_registered_models(self, info: Any) -> Any:
        qs = RegisteredModel.objects.all()
        tenant_id = getattr(info.context, "tenant_id", None)
        if tenant_id:
            qs = qs.filter(tenant_id=tenant_id)
        return _filtered(qs, info, "object_type")

    def resolve_registered_model(self, info: Any, id: str) -> Any:
        try:
            obj = RegisteredModel.objects.get(id=id)
        except RegisteredModel.DoesNotExist:
            return None
        return obj if _allowed(info, "object_type", obj.pk) else None

    def resolve_data_contracts(self, info: Any, status: str | None = None) -> Any:
        qs = DataContract.objects.all()
        if status:
            qs = qs.filter(status=status)
        tenant_id = getattr(info.context, "tenant_id", None)
        if tenant_id:
            qs = qs.filter(tenant_id=tenant_id)
        return _filtered(qs, info, "dataset")

    def resolve_security_policies(self, info: Any) -> Any:
        qs = SecurityPolicy.objects.filter(status="active")
        tenant_id = getattr(info.context, "tenant_id", None)
        if tenant_id:
            qs = qs.filter(tenant_id=tenant_id)
        return _filtered(qs, info, "table")
