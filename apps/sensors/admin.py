"""Django admin for the sensor capture module."""

from django.contrib import admin

from apps.sensors.models import Sensor, SensorIngestEvent, SensorReading, SensorType


@admin.register(SensorType)
class SensorTypeAdmin(admin.ModelAdmin):
    """Admin for the shared metric catalog."""

    list_display = ("code", "name", "metric_key", "unit")
    search_fields = ("code", "name", "metric_key")
    ordering = ("code",)


@admin.register(Sensor)
class SensorAdmin(admin.ModelAdmin):
    """Admin for the device registry."""

    list_display = (
        "external_id",
        "name",
        "sensor_type",
        "status",
        "farm_ref",
        "last_seen_at",
        "is_active",
    )
    list_filter = ("status", "sensor_type", "is_active", "farm_ref")
    search_fields = ("external_id", "name", "farm_ref", "section_ref")
    readonly_fields = ("auth_token_hash", "last_seen_at", "created_at", "updated_at")
    ordering = ("-created_at",)


@admin.register(SensorReading)
class SensorReadingAdmin(admin.ModelAdmin):
    """Read-only admin over the timeseries rows."""

    list_display = ("sensor", "ts", "metric", "value", "quality")
    list_filter = ("sensor", "quality", "metric")
    date_hierarchy = "ts"
    readonly_fields = (
        "sensor",
        "ts",
        "metric",
        "value",
        "quality",
        "tenant_id",
        "realm",
        "created_at",
        "updated_at",
    )
    ordering = ("-ts",)

    def has_add_permission(self, request):
        """Readings are written only through the ingest path."""
        return False

    def has_change_permission(self, request, obj=None):
        """Readings are immutable through the admin."""
        return False

    def has_delete_permission(self, request, obj=None):
        """Readings are immutable through the admin."""
        return False


@admin.register(SensorIngestEvent)
class SensorIngestEventAdmin(admin.ModelAdmin):
    """Read-only admin over the ingest audit trail."""

    list_display = ("sensor", "received_at", "ip")
    list_filter = ("sensor",)
    date_hierarchy = "received_at"
    readonly_fields = (
        "sensor",
        "received_at",
        "payload",
        "ip",
        "tenant_id",
        "realm",
        "created_at",
        "updated_at",
    )
    ordering = ("-received_at",)

    def has_add_permission(self, request):
        """Ingest events are written only through the ingest path."""
        return False

    def has_change_permission(self, request, obj=None):
        """Ingest events are immutable through the admin."""
        return False
