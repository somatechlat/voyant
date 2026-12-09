"""Analysis app configuration."""

from django.apps import AppConfig


class AnalysisConfig(AppConfig):
    """Configuration for the Statistical Analysis Django app."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.analysis"
    verbose_name = "Statistical Analysis"

    def ready(self) -> None:
        """Register analyzer plugins when Django starts.

        Import plugin modules here so their ``@register_plugin`` decorators run
        at startup. Without this import the registry stays empty and
        ``run_analyzers`` silently analyzes nothing. Each import is a real,
        tested analyzer plugin — no stubs.
        """
        # AnalysisError must be importable in plugin modules.
        from apps.analysis.lib import anomaly_detection  # noqa: F401
