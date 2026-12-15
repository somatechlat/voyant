"""CRUCIBLE (10) — AI Evals & Assurance Django app config."""

from django.apps import AppConfig


class EvalsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.evals"
    verbose_name = "AI Evals (CRUCIBLE)"
