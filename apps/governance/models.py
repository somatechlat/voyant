"""Data governance models for contracts, lineage, and policies."""

from __future__ import annotations

from django.db import models

from apps.core.models import TenantModel, UUIDModel
from apps.governance.models_base import (  # noqa: F401
    DataContract,
    LineageNode,
    Policy,
    QuotaTier,
    TenantQuota,
)

# ---------------------------------------------------------------------------
# Row-Level Security (GOV-F-003)
# ---------------------------------------------------------------------------


class RowSecurityPolicy(TenantModel, UUIDModel):
    """Row-level security policy for tenant-scoped data filtering.

    GOV-F-003: Defines row filters that restrict which rows a user/group
    can see in a given table. Enforced at query time by the Trino client
    and the governance middleware.
    """

    STATUS_ACTIVE = "active"
    STATUS_INACTIVE = "inactive"
    STATUS_CHOICES = [
        (STATUS_ACTIVE, "Active"),
        (STATUS_INACTIVE, "Inactive"),
    ]

    name = models.CharField(max_length=255, help_text="Policy name")
    description = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_ACTIVE,
        db_index=True,
    )

    # Target
    table_name = models.CharField(max_length=255, help_text="Table this policy applies to")
    column_name = models.CharField(
        max_length=255,
        blank=True,
        help_text="Column to filter on (optional)",
    )

    # Filter
    filter_type = models.CharField(
        max_length=50,
        choices=[
            ("user_match", "User Match (column = current_user)"),
            ("role_based", "Role-Based (column IN allowed_values)"),
            ("custom_sql", "Custom SQL Filter"),
        ],
        help_text="Type of row filter",
    )
    filter_config = models.JSONField(
        default=dict,
        help_text=(
            'Filter config: {"column": "tenant_id",'
            ' "role_map": {"admin": ["*"], "analyst": ["dept_a"]}}'
        ),
    )
    custom_sql = models.TextField(
        blank=True,
        help_text="Custom SQL WHERE clause (for custom_sql type)",
    )

    # Scope
    applies_to_roles = models.JSONField(
        default=list,
        blank=True,
        help_text='Roles this policy applies to: ["analyst", "viewer"]',
    )
    applies_to_users = models.JSONField(
        default=list,
        blank=True,
        help_text="Specific user IDs this policy applies to",
    )

    class Meta(TenantModel.Meta, UUIDModel.Meta):
        db_table = "governance_row_security_policy"
        indexes = [
            models.Index(fields=["tenant_id", "table_name"]),
            models.Index(fields=["tenant_id", "status"]),
        ]

    def __str__(self) -> str:
        return f"RLS({self.name} on {self.table_name})"


# ---------------------------------------------------------------------------
# Column-Level Masking (GOV-F-004)
# ---------------------------------------------------------------------------


class ColumnMaskPolicy(TenantModel, UUIDModel):
    """Column-level masking policy for PII/sensitive data protection.

    GOV-F-004: Defines masking rules that transform column values at
    query time based on the user's role. For example, masking email
    addresses to show only the domain for non-HR users.
    """

    STATUS_ACTIVE = "active"
    STATUS_INACTIVE = "inactive"
    STATUS_CHOICES = [
        (STATUS_ACTIVE, "Active"),
        (STATUS_INACTIVE, "Inactive"),
    ]

    MASK_TYPE_CHOICES = [
        ("full", "Full Mask (replace with ***)"),
        ("partial", "Partial Mask (show first/last N chars)"),
        ("hash", "Hash (SHA-256 of value)"),
        ("redact", "Redact (replace with [REDACTED])"),
        ("null", "Null (replace with NULL)"),
        ("custom", "Custom (apply custom function)"),
    ]

    name = models.CharField(max_length=255, help_text="Policy name")
    description = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_ACTIVE,
        db_index=True,
    )

    # Target
    table_name = models.CharField(max_length=255, help_text="Table this policy applies to")
    column_name = models.CharField(max_length=255, help_text="Column to mask")

    # Masking
    mask_type = models.CharField(max_length=50, choices=MASK_TYPE_CHOICES)
    mask_config = models.JSONField(
        default=dict,
        help_text='Mask config: {"show_first": 2, "show_last": 4, "mask_char": "*"}',
    )

    # Scope
    applies_to_roles = models.JSONField(
        default=list,
        help_text="Roles this mask applies to (empty = all roles)",
    )
    exempt_roles = models.JSONField(
        default=list,
        help_text='Roles exempt from this mask (e.g. ["hr_admin"])',
    )

    class Meta(TenantModel.Meta, UUIDModel.Meta):
        db_table = "governance_column_mask"
        indexes = [
            models.Index(fields=["tenant_id", "table_name"]),
        ]

    def __str__(self) -> str:
        return f"Mask({self.name} on {self.table_name}.{self.column_name})"


# ---------------------------------------------------------------------------
# Data Classification (Tags & Markings)
# ---------------------------------------------------------------------------


class DataClassification(TenantModel, UUIDModel):
    """Data classification tags for compliance (PII, sensitive, confidential).

    Maps to ISO/IEC 27001 A.8 (Asset Management) and GDPR requirements.
    """

    LEVEL_PUBLIC = "public"
    LEVEL_INTERNAL = "internal"
    LEVEL_CONFIDENTIAL = "confidential"
    LEVEL_RESTRICTED = "restricted"
    LEVEL_CHOICES = [
        (LEVEL_PUBLIC, "Public"),
        (LEVEL_INTERNAL, "Internal"),
        (LEVEL_CONFIDENTIAL, "Confidential"),
        (LEVEL_RESTRICTED, "Restricted"),
    ]

    name = models.CharField(
        max_length=255,
        help_text="Classification name (e.g. 'PII', 'Financial')",
    )
    level = models.CharField(max_length=20, choices=LEVEL_CHOICES, default=LEVEL_INTERNAL)
    description = models.TextField(blank=True, default="")

    # Target (what this classification applies to)
    target_type = models.CharField(
        max_length=50,
        choices=[
            ("table", "Table"),
            ("column", "Column"),
            ("object_type", "Ontology Object Type"),
        ],
    )
    target_name = models.CharField(
        max_length=255,
        help_text="Name of the target (table, column, etc.)",
    )

    # Compliance
    requires_encryption = models.BooleanField(default=False)
    requires_masking = models.BooleanField(default=False)
    retention_days = models.IntegerField(null=True, blank=True, help_text="Data retention period")

    class Meta(TenantModel.Meta, UUIDModel.Meta):
        db_table = "governance_classification"
        indexes = [
            models.Index(fields=["tenant_id", "target_type", "target_name"]),
        ]

    def __str__(self) -> str:
        return f"Classification({self.name} [{self.level}] on {self.target_name})"


# ---------------------------------------------------------------------------
# Security Policy (RLS — GOV-F-006)
# ---------------------------------------------------------------------------


class SecurityPolicy(TenantModel, UUIDModel):
    """Row-level security policy for query-time WHERE clause injection.

    GOV-F-006: Defines row filters that restrict which rows a given set of
    roles can see in a table.  Enforced at query time by the Trino client
    which injects an additional WHERE clause before execution.
    """

    STATUS_ACTIVE = "active"
    STATUS_INACTIVE = "inactive"
    STATUS_CHOICES = [
        (STATUS_ACTIVE, "Active"),
        (STATUS_INACTIVE, "Inactive"),
    ]

    name = models.CharField(max_length=255, help_text="Policy name")
    description = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_ACTIVE,
        db_index=True,
    )

    # Target
    table_name = models.CharField(
        max_length=255,
        help_text="Fully-qualified table name (e.g. catalog.schema.table)",
    )
    column_name = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="Column to filter on (optional, for documentation)",
    )

    # Filter
    filter_expression = models.TextField(
        help_text='SQL WHERE clause fragment, e.g. "tenant_id = current_user"',
    )

    # Scope
    roles = models.JSONField(
        default=list,
        help_text='Roles this policy applies to: ["analyst", "viewer"]',
    )

    class Meta(TenantModel.Meta, UUIDModel.Meta):
        db_table = "governance_security_policy"
        verbose_name = "Security Policy"
        verbose_name_plural = "Security Policies"
        indexes = [
            models.Index(fields=["tenant_id", "table_name"]),
            models.Index(fields=["tenant_id", "status"]),
        ]

    def __str__(self) -> str:
        return f"SecurityPolicy({self.name} on {self.table_name})"


# ---------------------------------------------------------------------------
# Column Mask (GOV-F-007)
# ---------------------------------------------------------------------------


class ColumnMask(TenantModel, UUIDModel):
    """Column-level masking policy for sensitive data protection.

    GOV-F-007: Defines masking transformations applied to column values at
    query time based on the user's role.  Enforced by the Trino client which
    rewrites SELECT clauses to wrap masked columns.
    """

    STATUS_ACTIVE = "active"
    STATUS_INACTIVE = "inactive"
    STATUS_CHOICES = [
        (STATUS_ACTIVE, "Active"),
        (STATUS_INACTIVE, "Inactive"),
    ]

    MASK_TYPE_CHOICES = [
        ("null", "Null (replace with NULL)"),
        ("hash", "Hash (SHA-256 of value)"),
        ("partial", "Partial (show first/last N chars)"),
        ("redact", "Redact (replace with [REDACTED])"),
    ]

    name = models.CharField(max_length=255, help_text="Policy name")
    description = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_ACTIVE,
        db_index=True,
    )

    # Target
    table_name = models.CharField(
        max_length=255,
        help_text="Fully-qualified table name (e.g. catalog.schema.table)",
    )
    column_name = models.CharField(
        max_length=255,
        help_text="Column to mask",
    )

    # Masking
    mask_type = models.CharField(
        max_length=20,
        choices=MASK_TYPE_CHOICES,
        help_text="Masking strategy to apply",
    )
    mask_config = models.JSONField(
        default=dict,
        help_text='Config: {"show_first": 2, "show_last": 4, "mask_char": "*"}',
    )

    # Scope
    roles = models.JSONField(
        default=list,
        help_text='Roles this mask applies to (empty = all roles): ["analyst"]',
    )
    exempt_roles = models.JSONField(
        default=list,
        help_text='Roles exempt from this mask: ["admin", "data_steward"]',
    )

    class Meta(TenantModel.Meta, UUIDModel.Meta):
        db_table = "governance_column_mask_def"
        verbose_name = "Column Mask"
        verbose_name_plural = "Column Masks"
        indexes = [
            models.Index(fields=["tenant_id", "table_name"]),
        ]

    def __str__(self) -> str:
        return f"ColumnMask({self.name} on {self.table_name}.{self.column_name})"


# ---------------------------------------------------------------------------
# Cell-Level Security (GOV-F-011)
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# ABAC Policies (GOV-F-012)
# ---------------------------------------------------------------------------
from apps.governance.abac import ABACPolicy  # noqa: E402, F401
from apps.governance.cell_security import CellSecurityPolicy  # noqa: E402, F401

# ---------------------------------------------------------------------------
# Receipts ledger · stored policy decisions · DSR (PKG-G M1 Trust engine)
# ---------------------------------------------------------------------------
from apps.governance.models_dsr import DSRRequest  # noqa: E402, F401
from apps.governance.models_exports import ExportArtifact  # noqa: E402, F401

# ---------------------------------------------------------------------------
# Marking lattice models (ADR-006 · Phase 1.3)
# ---------------------------------------------------------------------------
from apps.governance.models_markings import (  # noqa: E402, F401
    DeclassificationAudit,
    DeclassificationRule,
    MarkingAttachment,
)
from apps.governance.models_policy_decisions import PolicyDecision  # noqa: E402, F401
from apps.governance.models_receipts import Receipt  # noqa: E402, F401
