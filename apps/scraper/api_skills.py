"""AgentSkill endpoints for the v4.0 scraper API."""

from typing import Any

from django.shortcuts import get_object_or_404
from ninja import Schema

from apps.core.security.auth import require_permission

from .api_core import scraper_v2_router
from .tenant_scope import require_tenant_id

# ---------------------------------------------------------------------------
# AgentSkill Schemas & Endpoints
# ---------------------------------------------------------------------------


class AgentSkillCreateSchema(Schema):
    name: str
    description: str = ""
    steps: list[dict[str, Any]] = []
    tools: list[str] = []
    parameters: dict[str, Any] = {}


class AgentSkillUpdateSchema(Schema):
    name: str | None = None
    description: str | None = None
    steps: list[dict[str, Any]] | None = None
    tools: list[str] | None = None
    parameters: dict[str, Any] | None = None


class AgentSkillResponseSchema(Schema):
    id: str
    name: str
    description: str
    steps: list[dict[str, Any]]
    tools: list[str]
    parameters: dict[str, Any]
    created_at: str
    updated_at: str


@scraper_v2_router.post(
    "/agent-skills",
    response={201: AgentSkillResponseSchema},
    auth=require_permission("write:jobs"),
)
def create_agent_skill(request, payload: AgentSkillCreateSchema):
    from .models import AgentSkill

    tenant_id = require_tenant_id(request)
    skill = AgentSkill.objects.create(
        tenant_id=tenant_id,
        name=payload.name,
        description=payload.description,
        steps=payload.steps,
        tools=payload.tools,
        parameters=payload.parameters,
    )
    return 201, {
        "id": str(skill.id),
        "name": skill.name,
        "description": skill.description,
        "steps": skill.steps,
        "tools": skill.tools,
        "parameters": skill.parameters,
        "created_at": skill.created_at.isoformat(),
        "updated_at": skill.updated_at.isoformat(),
    }


@scraper_v2_router.get("/agent-skills")
def list_agent_skills(request, limit: int = 100):
    from .models import AgentSkill

    tenant_id = require_tenant_id(request)
    qs = AgentSkill.objects.filter(tenant_id=tenant_id)[:limit]
    return [
        {
            "id": str(s.id),
            "name": s.name,
            "description": s.description,
            "steps": s.steps,
            "tools": s.tools,
            "parameters": s.parameters,
            "created_at": s.created_at.isoformat(),
            "updated_at": s.updated_at.isoformat(),
        }
        for s in qs
    ]


@scraper_v2_router.get(
    "/agent-skills/{skill_id}",
    response=AgentSkillResponseSchema,
)
def get_agent_skill(request, skill_id: str):
    from .models import AgentSkill

    tenant_id = require_tenant_id(request)
    skill = get_object_or_404(AgentSkill, id=skill_id, tenant_id=tenant_id)
    return {
        "id": str(skill.id),
        "name": skill.name,
        "description": skill.description,
        "steps": skill.steps,
        "tools": skill.tools,
        "parameters": skill.parameters,
        "created_at": skill.created_at.isoformat(),
        "updated_at": skill.updated_at.isoformat(),
    }


@scraper_v2_router.put(
    "/agent-skills/{skill_id}",
    response=AgentSkillResponseSchema,
    auth=require_permission("write:jobs"),
)
def update_agent_skill(request, skill_id: str, payload: AgentSkillUpdateSchema):
    from .models import AgentSkill

    tenant_id = require_tenant_id(request)
    skill = get_object_or_404(AgentSkill, id=skill_id, tenant_id=tenant_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(skill, field, value)
    skill.save()
    return {
        "id": str(skill.id),
        "name": skill.name,
        "description": skill.description,
        "steps": skill.steps,
        "tools": skill.tools,
        "parameters": skill.parameters,
        "created_at": skill.created_at.isoformat(),
        "updated_at": skill.updated_at.isoformat(),
    }


@scraper_v2_router.delete(
    "/agent-skills/{skill_id}",
    auth=require_permission("write:jobs"),
)
def delete_agent_skill(request, skill_id: str):
    from .models import AgentSkill

    tenant_id = require_tenant_id(request)
    skill = get_object_or_404(AgentSkill, id=skill_id, tenant_id=tenant_id)
    skill.delete()
    return {"deleted": True, "id": skill_id}
