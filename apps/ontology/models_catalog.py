"""Ontology Engine — Django models for the §4.4 Data Catalog.

Model classes moved verbatim from apps/ontology/models.py.
"""

from __future__ import annotations

from django.db import models

from apps.core.models import TenantModel, UUIDModel

# ---------------------------------------------------------------------------
# 4.4 Catalog — PII Detection & Data Quality (§4.4)
# ---------------------------------------------------------------------------


class PIIDetection(TenantModel, UUIDModel):
    """
    Stores PII detection results for dataset columns.

    §4.4 CATALOG: PII Detection Engine with pattern-based, name-based,
    and ML-based detection.  Confidence scoring from 0.0–1.0 with
    auto-classification at confidence > 0.85.
    """

    PII_TYPE_EMAIL = "email"
    PII_TYPE_PHONE = "phone"
    PII_TYPE_SSN = "ssn"
    PII_TYPE_CREDIT_CARD = "credit_card"
    PII_TYPE_IP_ADDRESS = "ip_address"
    PII_TYPE_NAME = "name"
    PII_TYPE_ADDRESS = "address"
    PII_TYPE_DOB = "dob"
    PII_TYPE_CHOICES = [
        (PII_TYPE_EMAIL, "Email Address"),
        (PII_TYPE_PHONE, "Phone Number"),
        (PII_TYPE_SSN, "Social Security Number"),
        (PII_TYPE_CREDIT_CARD, "Credit Card Number"),
        (PII_TYPE_IP_ADDRESS, "IP Address"),
        (PII_TYPE_NAME, "Person Name"),
        (PII_TYPE_ADDRESS, "Physical Address"),
        (PII_TYPE_DOB, "Date of Birth"),
    ]

    METHOD_REGEX = "regex"
    METHOD_NAME_PATTERN = "name_pattern"
    METHOD_ML = "ml"
    METHOD_CHOICES = [
        (METHOD_REGEX, "Regex Pattern"),
        (METHOD_NAME_PATTERN, "Column Name Pattern"),
        (METHOD_ML, "Machine Learning"),
    ]

    column_name = models.CharField(
        max_length=255,
        help_text="Name of the column where PII was detected",
    )
    dataset_urn = models.CharField(
        max_length=512,
        blank=True,
        default="",
        db_index=True,
        help_text="URN of the dataset this detection belongs to",
    )
    pii_type = models.CharField(
        max_length=32,
        choices=PII_TYPE_CHOICES,
        help_text="Type of PII detected",
    )
    confidence = models.FloatField(
        help_text="Detection confidence score (0.0 to 1.0)",
    )
    method = models.CharField(
        max_length=32,
        choices=METHOD_CHOICES,
        help_text="Detection method used",
    )
    detected_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When the detection was performed",
    )
    auto_classified = models.BooleanField(
        default=False,
        help_text="True if auto-classified (confidence > 0.85)",
    )

    class Meta(TenantModel.Meta, UUIDModel.Meta):
        db_table = "ontology_pii_detection"
        indexes = [
            models.Index(
                fields=["tenant_id", "dataset_urn"],
                name="idx_pii_tenant_dataset",
            ),
            models.Index(
                fields=["tenant_id", "column_name"],
                name="idx_pii_tenant_column",
            ),
        ]

    def __str__(self) -> str:
        return f"PII({self.column_name}: {self.pii_type} [{self.confidence:.2f}])"


class QualityScore(TenantModel, UUIDModel):
    """
    Stores computed data quality scores for datasets.

    §4.4 CATALOG: Data Quality Scoring with five dimensions:
    completeness, uniqueness, timeliness, consistency, accuracy.
    Each scored 0–100 with weighted overall score.
    """

    dataset_id = models.CharField(
        max_length=512,
        db_index=True,
        help_text="Identifier of the dataset (URN or ID)",
    )
    overall = models.FloatField(
        help_text="Weighted overall quality score (0–100)",
    )
    completeness = models.FloatField(
        help_text="% of non-null values across all columns",
    )
    uniqueness = models.FloatField(
        help_text="% of unique values in key columns",
    )
    timeliness = models.FloatField(
        help_text="Freshness score based on expected update frequency",
    )
    consistency = models.FloatField(
        help_text="% of values matching expected format/type",
    )
    accuracy = models.FloatField(
        help_text="% of values within expected range",
    )
    computed_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When the quality score was computed",
    )
    report = models.JSONField(
        default=dict,
        blank=True,
        help_text="Detailed per-column quality report",
    )

    class Meta(TenantModel.Meta, UUIDModel.Meta):
        db_table = "ontology_quality_score"
        indexes = [
            models.Index(
                fields=["tenant_id", "dataset_id"],
                name="idx_qs_tenant_dataset",
            ),
            models.Index(
                fields=["tenant_id", "-computed_at"],
                name="idx_qs_tenant_computed",
            ),
        ]

    def __str__(self) -> str:
        return f"Quality({self.dataset_id}: {self.overall:.1f})"
