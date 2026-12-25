"""GraphQL mutation classes and root Mutation type.

Module split from apps/graphql/schema.py; every name is re-exported
unchanged from ``apps.graphql.schema``.
"""

from __future__ import annotations

from typing import Any

import graphene
from graphql import GraphQLError

from apps.graphql.schema_types import (
    ExperimentType,
    ObjectTypeType,
    PipelineType,
    RegisteredModelType,
)
from apps.ml_platform.models import Experiment, RegisteredModel
from apps.ontology.models import (
    ObjectType as OntObjectType,
)
from apps.pipelines.models import Pipeline

# ---------------------------------------------------------------------------
# Tenant seam
# ---------------------------------------------------------------------------


def _require_tenant(info: Any) -> str:
    """Tenant for mutation writes — the identity the request entry point bound
    from the verified JWT ↔ X-Tenant-ID binding.

    Fail-closed (VOY-ARCH-LAW-00): a missing or empty tenant identity is
    REFUSED with a named GraphQL error. It is never substituted with a shared
    default tenant — a write without a stated tenant must fail, loudly.
    """
    tenant_id = (getattr(info.context, "tenant_id", "") or "").strip()
    if not tenant_id:
        raise GraphQLError(
            "Tenant identity required: this mutation refuses to write without "
            "a bound tenant (authenticate or state X-Tenant-ID)"
        )
    return tenant_id


# ---------------------------------------------------------------------------
# Mutations
# ---------------------------------------------------------------------------


class CreatePipeline(graphene.Mutation):
    """Create a new pipeline."""

    class Arguments:
        name = graphene.String(required=True)
        description = graphene.String()
        schedule = graphene.String()
        config = graphene.JSONString()

    ok = graphene.Boolean()
    pipeline = graphene.Field(PipelineType)

    def mutate(
        self,
        info: Any,
        name: str,
        description: str = "",
        schedule: str = "",
        config: dict | None = None,
    ) -> CreatePipeline:
        tenant_id = _require_tenant(info)
        pipeline = Pipeline.objects.create(
            tenant_id=tenant_id,
            name=name,
            description=description,
            schedule=schedule,
            config=config or {},
        )
        return CreatePipeline(ok=True, pipeline=pipeline)


class UpdatePipeline(graphene.Mutation):
    """Update an existing pipeline."""

    class Arguments:
        id = graphene.UUID(required=True)
        name = graphene.String()
        description = graphene.String()
        status = graphene.String()
        schedule = graphene.String()
        config = graphene.JSONString()

    ok = graphene.Boolean()
    pipeline = graphene.Field(PipelineType)

    def mutate(self, info: Any, id: str, **kwargs: Any) -> UpdatePipeline:
        try:
            pipeline = Pipeline.objects.get(id=id, deleted_at__isnull=True)
        except Pipeline.DoesNotExist:
            return UpdatePipeline(ok=False, pipeline=None)

        for field, value in kwargs.items():
            if value is not None:
                setattr(pipeline, field, value)
        pipeline.save()
        return UpdatePipeline(ok=True, pipeline=pipeline)


class DeletePipeline(graphene.Mutation):
    """Soft-delete a pipeline."""

    class Arguments:
        id = graphene.UUID(required=True)

    ok = graphene.Boolean()

    def mutate(self, info: Any, id: str) -> DeletePipeline:
        from django.utils import timezone

        try:
            pipeline = Pipeline.objects.get(id=id, deleted_at__isnull=True)
        except Pipeline.DoesNotExist:
            return DeletePipeline(ok=False)

        pipeline.deleted_at = timezone.now()
        pipeline.save(update_fields=["deleted_at", "updated_at"])
        return DeletePipeline(ok=True)


class CreateObjectType(graphene.Mutation):
    """Create a new ontology object type."""

    class Arguments:
        name = graphene.String(required=True)
        description = graphene.String()
        backing_dataset = graphene.String()

    ok = graphene.Boolean()
    object_type = graphene.Field(ObjectTypeType)

    def mutate(
        self,
        info: Any,
        name: str,
        description: str = "",
        backing_dataset: str = "",
    ) -> CreateObjectType:
        tenant_id = _require_tenant(info)
        ot = OntObjectType.objects.create(
            tenant_id=tenant_id,
            name=name,
            description=description,
            backing_dataset=backing_dataset,
        )
        return CreateObjectType(ok=True, object_type=ot)


class UpdateObjectType(graphene.Mutation):
    """Update an existing object type."""

    class Arguments:
        id = graphene.UUID(required=True)
        name = graphene.String()
        description = graphene.String()
        backing_dataset = graphene.String()

    ok = graphene.Boolean()
    object_type = graphene.Field(ObjectTypeType)

    def mutate(self, info: Any, id: str, **kwargs: Any) -> UpdateObjectType:
        try:
            ot = OntObjectType.objects.get(id=id, deleted_at__isnull=True)
        except OntObjectType.DoesNotExist:
            return UpdateObjectType(ok=False, object_type=None)

        for field, value in kwargs.items():
            if value is not None:
                setattr(ot, field, value)
        ot.version += 1
        ot.save()
        return UpdateObjectType(ok=True, object_type=ot)


class DeleteObjectType(graphene.Mutation):
    """Soft-delete an object type."""

    class Arguments:
        id = graphene.UUID(required=True)

    ok = graphene.Boolean()

    def mutate(self, info: Any, id: str) -> DeleteObjectType:
        from django.utils import timezone

        try:
            ot = OntObjectType.objects.get(id=id, deleted_at__isnull=True)
        except OntObjectType.DoesNotExist:
            return DeleteObjectType(ok=False)

        ot.deleted_at = timezone.now()
        ot.save(update_fields=["deleted_at", "updated_at"])
        return DeleteObjectType(ok=True)


class CreateExperiment(graphene.Mutation):
    """Create a new ML experiment."""

    class Arguments:
        name = graphene.String(required=True)
        description = graphene.String()
        tags = graphene.JSONString()

    ok = graphene.Boolean()
    experiment = graphene.Field(ExperimentType)

    def mutate(
        self,
        info: Any,
        name: str,
        description: str = "",
        tags: dict | None = None,
    ) -> CreateExperiment:
        tenant_id = _require_tenant(info)
        exp = Experiment.objects.create(
            tenant_id=tenant_id,
            name=name,
            description=description,
            tags=tags or {},
        )
        return CreateExperiment(ok=True, experiment=exp)


class UpdateExperiment(graphene.Mutation):
    """Update an existing ML experiment."""

    class Arguments:
        id = graphene.UUID(required=True)
        name = graphene.String()
        description = graphene.String()
        tags = graphene.JSONString()

    ok = graphene.Boolean()
    experiment = graphene.Field(ExperimentType)

    def mutate(self, info: Any, id: str, **kwargs: Any) -> UpdateExperiment:
        try:
            exp = Experiment.objects.get(id=id)
        except Experiment.DoesNotExist:
            return UpdateExperiment(ok=False, experiment=None)

        for field, value in kwargs.items():
            if value is not None:
                setattr(exp, field, value)
        exp.save()
        return UpdateExperiment(ok=True, experiment=exp)


class CreateRegisteredModel(graphene.Mutation):
    """Register a new ML model."""

    class Arguments:
        name = graphene.String(required=True)
        description = graphene.String()
        tags = graphene.JSONString()

    ok = graphene.Boolean()
    model = graphene.Field(RegisteredModelType)

    def mutate(
        self,
        info: Any,
        name: str,
        description: str = "",
        tags: dict | None = None,
    ) -> CreateRegisteredModel:
        tenant_id = _require_tenant(info)
        model = RegisteredModel.objects.create(
            tenant_id=tenant_id,
            name=name,
            description=description,
            tags=tags or {},
        )
        return CreateRegisteredModel(ok=True, model=model)


class UpdateRegisteredModel(graphene.Mutation):
    """Update a registered ML model."""

    class Arguments:
        id = graphene.UUID(required=True)
        name = graphene.String()
        description = graphene.String()
        tags = graphene.JSONString()

    ok = graphene.Boolean()
    model = graphene.Field(RegisteredModelType)

    def mutate(self, info: Any, id: str, **kwargs: Any) -> UpdateRegisteredModel:
        try:
            model = RegisteredModel.objects.get(id=id)
        except RegisteredModel.DoesNotExist:
            return UpdateRegisteredModel(ok=False, model=None)

        for field, value in kwargs.items():
            if value is not None:
                setattr(model, field, value)
        model.save()
        return UpdateRegisteredModel(ok=True, model=model)


class Mutation(graphene.ObjectType):
    """Root mutation type for the Voyant GraphQL API."""

    # Pipeline mutations
    create_pipeline = CreatePipeline.Field()
    update_pipeline = UpdatePipeline.Field()
    delete_pipeline = DeletePipeline.Field()

    # Ontology mutations
    create_object_type = CreateObjectType.Field()
    update_object_type = UpdateObjectType.Field()
    delete_object_type = DeleteObjectType.Field()

    # ML mutations
    create_experiment = CreateExperiment.Field()
    update_experiment = UpdateExperiment.Field()
    create_registered_model = CreateRegisteredModel.Field()
    update_registered_model = UpdateRegisteredModel.Field()
