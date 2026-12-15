"""Dataset versioning Django app configuration (M2 first slice)."""

from django.apps import AppConfig


class VersioningConfig(AppConfig):
    """Configuration for the Dataset Versioning app."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.versioning"
    label = "versioning"
    verbose_name = "Dataset Versioning"
