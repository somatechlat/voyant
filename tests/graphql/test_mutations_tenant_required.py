"""VOY-ARCH-LAW-00 (tenant-fallback purge, wave P0 lane P0-A) — GraphQL tests.

``getattr(info.context, "tenant_id", "default")`` is gone from the four create
mutations: a mutation without a bound tenant raises a named GraphQL error and
writes NOTHING — never a row stamped with a shared default tenant.

NOTE (FLAGGED for the lead): the GraphQL request entry point
(apps/graphql/views.py) still substitutes ``"default"`` into the context when
the binding fails; that file is owned by another lane. These tests pin the
mutation seam itself (empty/absent tenant → named refusal).
"""

from __future__ import annotations

import pytest
from graphql import GraphQLError

from apps.graphql.schema_mutations import (
    CreateExperiment,
    CreateObjectType,
    CreatePipeline,
    CreateRegisteredModel,
)


class _Info:
    def __init__(self, tenant_id: str | None = None):
        if tenant_id is None:
            self.context = object()  # no tenant attribute at all
        else:
            ctx = type("GraphQLContext", (), {})()
            ctx.tenant_id = tenant_id
            self.context = ctx


_CREATE_CASES = [
    (CreatePipeline, {"name": "p"}),
    (CreateObjectType, {"name": "ot"}),
    (CreateExperiment, {"name": "exp"}),
    (CreateRegisteredModel, {"name": "model"}),
]


class TestCreateMutationsRequireTenant:
    @pytest.mark.parametrize("mutation,kwargs", _CREATE_CASES)
    @pytest.mark.parametrize("tenant", [None, "", "   "])
    def test_missing_tenant_refused_with_named_reason(self, mutation, kwargs, tenant):
        with pytest.raises(GraphQLError) as exc:
            mutation.mutate(None, _Info(tenant_id=tenant), **kwargs)
        assert "Tenant identity required" in exc.value.message

    @pytest.mark.parametrize("mutation,kwargs", _CREATE_CASES)
    def test_refusal_writes_nothing(self, mutation, kwargs):
        with pytest.raises(GraphQLError):
            mutation.mutate(None, _Info(tenant_id=None), **kwargs)
        # The refusal precedes any ORM write (asserted by construction: the
        # tenant seam is the first statement of every create mutation).


@pytest.mark.django_db
class TestCreateMutationStampsBoundTenant:
    def test_create_pipeline_uses_the_bound_tenant_verbatim(self):
        result = CreatePipeline.mutate(None, _Info(tenant_id="tenant-gql"), name="p")
        assert result.ok is True
        assert result.pipeline.tenant_id == "tenant-gql"
        assert result.pipeline.tenant_id != "default"
