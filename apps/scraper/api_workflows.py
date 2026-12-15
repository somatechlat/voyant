"""ScrapeWorkflow and ScrapeStep endpoints for the v4.0 scraper API."""

from typing import Any

from django.shortcuts import get_object_or_404
from ninja import Schema

from apps.core.security.auth import require_permission

from .api_core import scraper_v2_router
from .tenant_scope import require_tenant_id

# ---------------------------------------------------------------------------
# ScrapeWorkflow Schemas & Endpoints
# ---------------------------------------------------------------------------


class WorkflowCreateSchema(Schema):
    name: str
    description: str = ""
    steps: list[dict[str, Any]] = []
    input_schema: dict[str, Any] = {}
    output_schema: dict[str, Any] = {}


class WorkflowUpdateSchema(Schema):
    name: str | None = None
    description: str | None = None
    steps: list[dict[str, Any]] | None = None
    input_schema: dict[str, Any] | None = None
    output_schema: dict[str, Any] | None = None


class WorkflowResponseSchema(Schema):
    id: str
    name: str
    description: str
    steps: list[dict[str, Any]]
    input_schema: dict[str, Any]
    output_schema: dict[str, Any]
    tenant_id: str
    created_at: str
    updated_at: str


@scraper_v2_router.post(
    "/workflows",
    response={201: WorkflowResponseSchema},
    auth=require_permission("write:jobs"),
)
def create_workflow(request, payload: WorkflowCreateSchema):
    from .models import ScrapeWorkflow

    tenant_id = require_tenant_id(request)
    wf = ScrapeWorkflow.objects.create(
        name=payload.name,
        description=payload.description,
        steps=payload.steps,
        input_schema=payload.input_schema,
        output_schema=payload.output_schema,
        tenant_id=tenant_id,
    )
    return 201, {
        "id": str(wf.id),
        "name": wf.name,
        "description": wf.description,
        "steps": wf.steps,
        "input_schema": wf.input_schema,
        "output_schema": wf.output_schema,
        "tenant_id": wf.tenant_id,
        "created_at": wf.created_at.isoformat(),
        "updated_at": wf.updated_at.isoformat(),
    }


@scraper_v2_router.get("/workflows")
def list_workflows(request, limit: int = 100):
    from .models import ScrapeWorkflow

    tenant_id = require_tenant_id(request)
    qs = ScrapeWorkflow.objects.filter(tenant_id=tenant_id)[:limit]
    return [
        {
            "id": str(wf.id),
            "name": wf.name,
            "description": wf.description,
            "steps": wf.steps,
            "input_schema": wf.input_schema,
            "output_schema": wf.output_schema,
            "tenant_id": wf.tenant_id,
            "created_at": wf.created_at.isoformat(),
            "updated_at": wf.updated_at.isoformat(),
        }
        for wf in qs
    ]


@scraper_v2_router.get("/workflows/{workflow_id}", response=WorkflowResponseSchema)
def get_workflow(request, workflow_id: str):
    from .models import ScrapeWorkflow

    tenant_id = require_tenant_id(request)
    wf = get_object_or_404(ScrapeWorkflow, id=workflow_id, tenant_id=tenant_id)
    return {
        "id": str(wf.id),
        "name": wf.name,
        "description": wf.description,
        "steps": wf.steps,
        "input_schema": wf.input_schema,
        "output_schema": wf.output_schema,
        "tenant_id": wf.tenant_id,
        "created_at": wf.created_at.isoformat(),
        "updated_at": wf.updated_at.isoformat(),
    }


@scraper_v2_router.put(
    "/workflows/{workflow_id}",
    response=WorkflowResponseSchema,
    auth=require_permission("write:jobs"),
)
def update_workflow(request, workflow_id: str, payload: WorkflowUpdateSchema):
    from .models import ScrapeWorkflow

    tenant_id = require_tenant_id(request)
    wf = get_object_or_404(ScrapeWorkflow, id=workflow_id, tenant_id=tenant_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(wf, field, value)
    wf.save()
    return {
        "id": str(wf.id),
        "name": wf.name,
        "description": wf.description,
        "steps": wf.steps,
        "input_schema": wf.input_schema,
        "output_schema": wf.output_schema,
        "tenant_id": wf.tenant_id,
        "created_at": wf.created_at.isoformat(),
        "updated_at": wf.updated_at.isoformat(),
    }


@scraper_v2_router.delete(
    "/workflows/{workflow_id}",
    auth=require_permission("write:jobs"),
)
def delete_workflow(request, workflow_id: str):
    from .models import ScrapeWorkflow

    tenant_id = require_tenant_id(request)
    wf = get_object_or_404(ScrapeWorkflow, id=workflow_id, tenant_id=tenant_id)
    wf.delete()
    return {"deleted": True, "id": workflow_id}


# ---------------------------------------------------------------------------
# ScrapeStep Schemas & Endpoints
# ---------------------------------------------------------------------------


class StepCreateSchema(Schema):
    workflow_id: str
    order: int = 0
    step_type: str
    selector: str = ""
    action: str = ""
    wait_condition: str = ""
    options: dict[str, Any] = {}


class StepUpdateSchema(Schema):
    order: int | None = None
    step_type: str | None = None
    selector: str | None = None
    action: str | None = None
    wait_condition: str | None = None
    options: dict[str, Any] | None = None


class StepResponseSchema(Schema):
    id: str
    workflow_id: str
    order: int
    step_type: str
    selector: str
    action: str
    wait_condition: str
    options: dict[str, Any]


@scraper_v2_router.post(
    "/steps",
    response={201: StepResponseSchema},
    auth=require_permission("write:jobs"),
)
def create_step(request, payload: StepCreateSchema):
    from .models import ScrapeStep, ScrapeWorkflow

    tenant_id = require_tenant_id(request)
    wf = get_object_or_404(
        ScrapeWorkflow, id=payload.workflow_id, tenant_id=tenant_id
    )
    step = ScrapeStep.objects.create(
        workflow=wf,
        order=payload.order,
        step_type=payload.step_type,
        selector=payload.selector,
        action=payload.action,
        wait_condition=payload.wait_condition,
        options=payload.options,
    )
    return 201, {
        "id": str(step.id),
        "workflow_id": str(step.workflow_id),  # type: ignore[attr-defined]
        "order": step.order,
        "step_type": step.step_type,
        "selector": step.selector,
        "action": step.action,
        "wait_condition": step.wait_condition,
        "options": step.options,
    }


@scraper_v2_router.get("/workflows/{workflow_id}/steps")
def list_steps(request, workflow_id: str):
    from .models import ScrapeStep

    tenant_id = require_tenant_id(request)
    qs = ScrapeStep.objects.filter(
        workflow_id=workflow_id, workflow__tenant_id=tenant_id
    )
    return [
        {
            "id": str(s.id),
            "workflow_id": str(s.workflow_id),  # type: ignore[attr-defined]
            "order": s.order,
            "step_type": s.step_type,
            "selector": s.selector,
            "action": s.action,
            "wait_condition": s.wait_condition,
            "options": s.options,
        }
        for s in qs
    ]


@scraper_v2_router.put(
    "/steps/{step_id}",
    response=StepResponseSchema,
    auth=require_permission("write:jobs"),
)
def update_step(request, step_id: str, payload: StepUpdateSchema):
    from .models import ScrapeStep

    tenant_id = require_tenant_id(request)
    step = get_object_or_404(
        ScrapeStep, id=step_id, workflow__tenant_id=tenant_id
    )
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(step, field, value)
    step.save()
    return {
        "id": str(step.id),
        "workflow_id": str(step.workflow_id),  # type: ignore[attr-defined]
        "order": step.order,
        "step_type": step.step_type,
        "selector": step.selector,
        "action": step.action,
        "wait_condition": step.wait_condition,
        "options": step.options,
    }


@scraper_v2_router.delete(
    "/steps/{step_id}",
    auth=require_permission("write:jobs"),
)
def delete_step(request, step_id: str):
    from .models import ScrapeStep

    tenant_id = require_tenant_id(request)
    step = get_object_or_404(
        ScrapeStep, id=step_id, workflow__tenant_id=tenant_id
    )
    step.delete()
    return {"deleted": True, "id": step_id}
