"""GraphQL type definitions (graphene-django DjangoObjectType classes).

Module split from apps/graphql/schema.py; every name is re-exported
unchanged from ``apps.graphql.schema``.
"""

from __future__ import annotations

from typing import Any

import graphene
from graphene_django import DjangoObjectType

from apps.ontology.models import (
    Link as LinkInstance,
)
from apps.ontology.models import (
    LinkType,
    Property,
)
from apps.ontology.models import (
    Object as OntObject,
)
from apps.ontology.models import (
    ObjectType as OntObjectType,
)

# ---------------------------------------------------------------------------
# Ontology Types
# ---------------------------------------------------------------------------


class ObjectTypeType(DjangoObjectType):
    """GraphQL type for ontology ObjectType."""

    class Meta:
        model = OntObjectType
        fields = (
            "id",
            "name",
            "description",
            "version",
            "backing_dataset",
            "primary_key_column",
            "created_at",
            "updated_at",
        )

    properties_list = graphene.List(lambda: PropertyTypeGQL)
    instance_count = graphene.Int()

    def resolve_properties_list(self, info: Any) -> Any:
        return self.properties.all()  # type: ignore[attr-defined]

    def resolve_instance_count(self, info: Any) -> int:
        return self.instances.filter(deleted_at__isnull=True).count()  # type: ignore[attr-defined]


class PropertyTypeGQL(DjangoObjectType):
    """GraphQL type for ontology Property."""

    class Meta:
        model = Property
        fields = (
            "id",
            "name",
            "property_type",
            "required",
            "default_value",
            "validation_rules",
            "metadata",
            "created_at",
        )


class ObjectInstanceType(DjangoObjectType):
    """GraphQL type for ontology Object instance."""

    properties = graphene.JSONString()

    class Meta:
        model = OntObject
        fields = (
            "id",
            "object_type",
            "properties",
            "version",
            "created_at",
            "updated_at",
        )

    def resolve_properties(self, info: Any) -> Any:
        """Property-level marking gate (ADR-006): denied keys are removed."""
        from apps.governance.marking_read_gate import filter_object_properties

        context = info.context
        tenant_id = str(getattr(context, "tenant_id", "") or "")
        if not tenant_id:
            return {}
        type_name = self.object_type.name if self.object_type_id else ""
        rows = filter_object_properties(
            tenant_id,
            gate="graphql",
            object_type_name=type_name,
            objects=[{"properties": self.properties or {}}],
            roles=list(getattr(context, "roles", []) or []),
            actor=str(getattr(context, "actor", "") or ""),
        )
        return rows[0]["properties"] if rows else {}


class LinkTypeType(DjangoObjectType):
    """GraphQL type for ontology LinkType."""

    class Meta:
        model = LinkType
        fields = (
            "id",
            "name",
            "description",
            "source_object_type",
            "target_object_type",
            "cardinality",
            "inverse_name",
            "created_at",
        )


class LinkInstanceType(DjangoObjectType):
    """GraphQL type for ontology Link instance."""

    class Meta:
        model = LinkInstance
        fields = (
            "id",
            "link_type",
            "source_object",
            "target_object",
            "properties",
            "created_at",
        )


# ---------------------------------------------------------------------------
# Discovery / Dataset Types
# ---------------------------------------------------------------------------

from apps.discovery.models import Source  # noqa: E402


class SourceType(DjangoObjectType):
    """GraphQL type for data Source."""

    class Meta:
        model = Source
        fields = (
            "id",
            "name",
            "source_type",
            "status",
            "connection_config",
            "sync_schedule",
            "created_at",
            "updated_at",
        )


# ---------------------------------------------------------------------------
# Pipeline Types
# ---------------------------------------------------------------------------

from apps.pipelines.models import Pipeline, PipelineStep  # noqa: E402


class PipelineStepTypeGQL(DjangoObjectType):
    """GraphQL type for PipelineStep."""

    class Meta:
        model = PipelineStep
        fields = (
            "id",
            "step_type",
            "name",
            "order",
            "config",
            "retry_count",
            "timeout_seconds",
        )


class PipelineType(DjangoObjectType):
    """GraphQL type for Pipeline."""

    class Meta:
        model = Pipeline
        fields = (
            "id",
            "name",
            "description",
            "status",
            "schedule",
            "schedule_timezone",
            "config",
            "version",
            "created_at",
            "updated_at",
        )

    steps_list = graphene.List(PipelineStepTypeGQL)

    def resolve_steps_list(self, info: Any) -> Any:
        return self.steps.all().order_by("order")  # type: ignore[attr-defined]


# ---------------------------------------------------------------------------
# ML Platform Types
# ---------------------------------------------------------------------------

from apps.ml_platform.models import (  # noqa: E402
    Experiment,
    ModelVersion,
    RegisteredModel,
    Run,
)


class RunType(DjangoObjectType):
    """GraphQL type for ML Run."""

    class Meta:
        model = Run
        fields = (
            "id",
            "experiment",
            "name",
            "status",
            "params",
            "metrics",
            "tags",
            "started_at",
            "ended_at",
        )


class ExperimentType(DjangoObjectType):
    """GraphQL type for ML Experiment."""

    class Meta:
        model = Experiment
        fields = (
            "id",
            "name",
            "description",
            "tags",
            "artifact_location",
            "created_at",
            "updated_at",
        )

    runs_list = graphene.List(RunType, limit=graphene.Int(default_value=10))

    def resolve_runs_list(self, info: Any, limit: int = 10) -> Any:
        return self.runs.all().order_by("-started_at")[:limit]  # type: ignore[attr-defined]


class ModelVersionTypeGQL(DjangoObjectType):
    """GraphQL type for Model Version."""

    class Meta:
        model = ModelVersion
        fields = (
            "id",
            "registered_model",
            "version",
            "stage",
            "status",
            "run",
            "storage_path",
            "metrics",
            "description",
            "created_at",
        )


class RegisteredModelType(DjangoObjectType):
    """GraphQL type for Registered Model."""

    class Meta:
        model = RegisteredModel
        fields = (
            "id",
            "name",
            "description",
            "tags",
            "created_at",
            "updated_at",
        )

    versions_list = graphene.List(ModelVersionTypeGQL)

    def resolve_versions_list(self, info: Any) -> Any:
        return self.versions.all().order_by("-version")  # type: ignore[attr-defined]


# ---------------------------------------------------------------------------
# Governance Types
# ---------------------------------------------------------------------------

from apps.governance.models import DataContract, SecurityPolicy  # noqa: E402


class DataContractType(DjangoObjectType):
    """GraphQL type for Data Contract."""

    class Meta:
        model = DataContract
        fields = (
            "id",
            "name",
            "description",
            "dataset_urn",
            "schema_definition",
            "quality_rules",
            "status",
            "version",
            "owner",
            "created_at",
        )


class SecurityPolicyType(DjangoObjectType):
    """GraphQL type for Security Policy."""

    class Meta:
        model = SecurityPolicy
        fields = (
            "id",
            "name",
            "description",
            "status",
            "table_name",
            "column_name",
            "filter_expression",
            "roles",
            "created_at",
        )
