"""Computed data lineage app configuration."""

from django.apps import AppConfig


class LineageConfig(AppConfig):
    """Configuration for the Computed Lineage app."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.lineage"
    verbose_name = "Computed Data Lineage"
