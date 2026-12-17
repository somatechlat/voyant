"""Agent Ops (24-agent-ops) — spend · rate · guardrail limit enforcement Django app."""

from django.apps import AppConfig


class AgentOpsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.agent_ops"
    verbose_name = "Agent Ops (spend · limits · guardrails)"
