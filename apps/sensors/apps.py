"""Sensor capture app configuration."""

from django.apps import AppConfig


class SensorsConfig(AppConfig):
    """Configuration for the Sensors app."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.sensors"
    verbose_name = "Sensor Capture"
