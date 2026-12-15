"""Shared building blocks for the versioning models (no concrete models here).

``models.py`` and ``models_release.py`` both build on these so tenant scoping,
validation style and app labeling stay identical across the model set.
"""

from __future__ import annotations

from django.db import models

from apps.core.models import RBACManager
from apps.versioning.errors import InvalidVersioningRequest
from apps.versioning.validators import (
    validate_dataset_name,
    validate_sha256_hex,
)

APP_LABEL = "versioning"

MAX_NAME_LENGTH = 128
MAX_REF_NAME_LENGTH = 256
MAX_ACTOR_LENGTH = 256
MAX_URI_LENGTH = 512
MAX_ERROR_LENGTH = 8192


class TenantScopedQuerySet(models.QuerySet):
    """Queryset helper with explicit tenant scoping (fail-closed)."""

    def for_tenant(self, tenant_id: str) -> TenantScopedQuerySet:
        if not isinstance(tenant_id, str) or not tenant_id.strip():
            raise InvalidVersioningRequest(
                "tenant_id must be a non-empty string — versioning data is never "
                "queried without explicit tenant scoping"
            )
        return self.filter(tenant_id=tenant_id)


class VersioningManager(RBACManager.from_queryset(TenantScopedQuerySet)):  # type: ignore[misc]
    """RBAC-aware manager exposing ``for_tenant`` scoping."""


def validate_snapshot_bindings(bindings: object, what: str) -> None:
    """Validate ``[{dataset, snapshot_hash}]`` run bindings (fail-closed)."""
    if not isinstance(bindings, list):
        raise InvalidVersioningRequest(f"{what} must be a list of bindings")
    for entry in bindings:
        if not isinstance(entry, dict):
            raise InvalidVersioningRequest(f"{what} entries must be dicts")
        unknown = set(entry) - {"dataset", "snapshot_hash"}
        missing = {"dataset", "snapshot_hash"} - set(entry)
        if unknown or missing:
            raise InvalidVersioningRequest(
                f"{what} entry {entry!r} has unknown keys {sorted(unknown)!r} or "
                f"missing keys {sorted(missing)!r}"
            )
        validate_dataset_name(entry["dataset"])
        validate_sha256_hex(entry["snapshot_hash"], what=f"{what} snapshot_hash")
