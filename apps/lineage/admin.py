"""Django admin for the computed lineage module."""

from django.contrib import admin

from apps.lineage.models import LineageEdge, LineageNode


@admin.register(LineageNode)
class LineageNodeAdmin(admin.ModelAdmin):
    """Admin for persisted lineage nodes (one row per tenant URN)."""

    list_display = ("urn", "name", "node_type", "tenant_id", "realm", "created_at")
    list_filter = ("node_type", "realm")
    search_fields = ("urn", "name", "tenant_id")
    readonly_fields = ("created_at", "updated_at")
    ordering = ("tenant_id", "urn")


@admin.register(LineageEdge)
class LineageEdgeAdmin(admin.ModelAdmin):
    """Admin for persisted lineage edges (read-only facts with emit counters)."""

    list_display = (
        "source",
        "target",
        "edge_type",
        "origin",
        "emission_count",
        "last_emitted_at",
        "tenant_id",
    )
    list_filter = ("edge_type", "realm")
    search_fields = ("source__urn", "target__urn", "origin", "tenant_id")
    readonly_fields = (
        "emission_count",
        "last_emitted_at",
        "created_at",
        "updated_at",
    )
    ordering = ("-last_emitted_at",)
