"""GraphQL schema for Voyant — auto-generated types, queries, and mutations.

Uses graphene-django to expose Django models through a GraphQL API with:
- Auto-generated types for ontology, datasets, pipelines, and ML models
- Mutations for create/update/delete of key resources
- DataLoader pattern for N+1 query prevention
- Depth limiting (max 10 levels)
- Tenant-scoped queries

Endpoint: /graphql

The types, queries and mutations were split into the ``schema_*`` sibling
modules; they are imported here and re-exported so all pre-split import
paths keep resolving exactly as before. The schema assembly
(``get_schema``) stays here.
"""

from __future__ import annotations

import logging
from typing import Any

import graphene
from graphene_django import DjangoObjectType  # noqa: F401

from apps.discovery.models import Source  # noqa: F401
from apps.governance.models import DataContract, SecurityPolicy  # noqa: F401
from apps.graphql.schema_dataloaders import (  # noqa: F401
    DataLoaders,
    get_dataloaders,
)
from apps.graphql.schema_mutations import (  # noqa: F401
    CreateExperiment,
    CreateObjectType,
    CreatePipeline,
    CreateRegisteredModel,
    DeleteObjectType,
    DeletePipeline,
    Mutation,
    UpdateExperiment,
    UpdateObjectType,
    UpdatePipeline,
    UpdateRegisteredModel,
)
from apps.graphql.schema_query import Query  # noqa: F401
from apps.graphql.schema_types import (  # noqa: F401
    DataContractType,
    ExperimentType,
    LinkInstanceType,
    LinkTypeType,
    ModelVersionTypeGQL,
    ObjectInstanceType,
    ObjectTypeType,
    PipelineStepTypeGQL,
    PipelineType,
    PropertyTypeGQL,
    RegisteredModelType,
    RunType,
    SecurityPolicyType,
    SourceType,
)
from apps.ml_platform.models import (  # noqa: F401
    Experiment,
    ModelVersion,
    RegisteredModel,
    Run,
)
from apps.ontology.models import (  # noqa: F401
    Link as LinkInstance,
)
from apps.ontology.models import (  # noqa: F401
    LinkType,
    Property,
)
from apps.ontology.models import (  # noqa: F401
    Object as OntObject,
)
from apps.ontology.models import (  # noqa: F401
    ObjectType as OntObjectType,
)
from apps.pipelines.models import Pipeline, PipelineStep  # noqa: F401

logger = logging.getLogger("voyant.graphql")

# ---------------------------------------------------------------------------
# Schema assembly with depth limiting
# ---------------------------------------------------------------------------


def _enforce_depth_limit(query: str, max_depth: int = 10) -> None:
    """Raise an error if the query exceeds the maximum nesting depth.

    A simple heuristic: counts the maximum nesting of curly braces.
    """
    max_nesting = 0
    current = 0
    for char in query:
        if char == "{":
            current += 1
            max_nesting = max(max_nesting, current)
        elif char == "}":
            current -= 1

    if max_nesting > max_depth:
        raise ValueError(
            f"Query depth {max_nesting} exceeds maximum allowed depth of {max_depth}"
        )


def get_schema() -> graphene.Schema:
    """Build and return the GraphQL schema."""
    schema = graphene.Schema(
        query=Query,
        mutation=Mutation,
        auto_camelcase=True,
    )
    return schema


# Middleware for depth limiting
class DepthLimitMiddleware:
    """GraphQL middleware that enforces a maximum query depth of 10."""

    MAX_DEPTH = 10

    def resolve(self, next_: Any, root: Any, info: Any, **args: Any) -> Any:
        if root is None:
            try:
                query_str = str(info.operation.loc.source.body) if info.operation else ""
                _enforce_depth_limit(query_str, self.MAX_DEPTH)
            except ValueError as exc:
                raise ValueError(str(exc)) from exc
        return next_(root, info, **args)
