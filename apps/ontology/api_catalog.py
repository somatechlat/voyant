"""Ontology API — PII Detection and Data Quality endpoints (§4.4).

Endpoint functions moved verbatim from apps/ontology/api.py.
"""

from __future__ import annotations

import logging

from ninja.errors import HttpError

from apps.core.middleware import get_tenant_id
from apps.core.security.auth import require_permission
from apps.ontology.api_router import ontology_router
from apps.ontology.models import PIIDetection, QualityScore
from apps.ontology.schemas import (
    ComputeQualityIn,
    PIIDetectIn,
    PIIDetectionOut,
    QualityReportOut,
    QualityScoreOut,
)

# Same logger name as the pre-split api.py so log output is unchanged.
logger = logging.getLogger("apps.ontology.api")


# ── PII Detection (§4.4 Data Catalog) ──────────────────────────────────────


@ontology_router.post(
    "/pii/detect",
    response=list[PIIDetectionOut],
    auth=require_permission("write:ontology"),
)
def detect_pii(request, payload: PIIDetectIn):
    """Detect PII in a dataset's columns.

    §4.4 CATALOG: Runs pattern-based and name-based PII detection.
    Results with confidence > 0.85 are auto-classified and persisted.
    """
    from apps.ontology.pii_detector import PIIDetector

    tenant_id = get_tenant_id(request)
    detector = PIIDetector()
    detections = detector.detect_pii_in_dataset(
        dataset_columns=payload.dataset_columns,
        sample_data=payload.sample_data,
    )

    # Persist high-confidence detections
    persisted: list[PIIDetectionOut] = []
    for d in detections:
        auto = detector.is_auto_classified(d.confidence)
        if auto:
            try:
                PIIDetection.objects.create(
                    tenant_id=tenant_id,
                    column_name=d.column,
                    dataset_urn=payload.dataset_urn,
                    pii_type=d.pii_type,
                    confidence=d.confidence,
                    method=d.method,
                    auto_classified=True,
                )
            except Exception:
                logger.warning("Failed to persist PII detection for %s", d.column, exc_info=True)

        persisted.append(
            PIIDetectionOut(
                column=d.column,
                pii_type=d.pii_type,
                confidence=d.confidence,
                method=d.method,
            )
        )

    return persisted


# ── Data Quality Scoring (§4.4 Data Catalog) ───────────────────────────────


@ontology_router.get("/quality/{dataset_id}", response=QualityScoreOut)
def get_quality_score(request, dataset_id: str):
    """Get the latest quality score for a dataset.

    §4.4 CATALOG: Returns the most recent quality score computation
    for the given dataset ID.
    """
    tenant_id = get_tenant_id(request)
    qs = (
        QualityScore.objects.filter(
            tenant_id=tenant_id,
            dataset_id=dataset_id,
        )
        .order_by("-computed_at")
        .first()
    )

    if not qs:
        raise HttpError(404, "No quality score found for this dataset")

    return QualityScoreOut(
        id=str(qs.id),
        dataset_id=qs.dataset_id,
        overall=qs.overall,
        completeness=qs.completeness,
        uniqueness=qs.uniqueness,
        timeliness=qs.timeliness,
        consistency=qs.consistency,
        accuracy=qs.accuracy,
        computed_at=qs.computed_at.isoformat(),
        tenant_id=qs.tenant_id,
    )


@ontology_router.post(
    "/quality/{dataset_id}/compute",
    response=QualityReportOut,
    auth=require_permission("write:ontology"),
)
def compute_quality(request, dataset_id: str, payload: ComputeQualityIn):
    """Trigger quality score computation for a dataset.

    §4.4 CATALOG: Computes all five quality dimensions (completeness,
    uniqueness, timeliness, consistency, accuracy) and returns a full
    per-column report.  Results are persisted for future retrieval.
    """
    from apps.ontology.quality_scorer import DataQualityScorer

    tenant_id = get_tenant_id(request)
    scorer = DataQualityScorer()

    # Convert value_ranges from list to tuple
    vr: dict[str, tuple[float, float]] = {}
    for col_name, bounds in payload.value_ranges.items():
        if len(bounds) == 2:
            vr[col_name] = (bounds[0], bounds[1])

    report = scorer.generate_quality_report(
        dataset_id=dataset_id,
        columns=payload.columns,
        rows=payload.rows,
        key_columns=payload.key_columns or None,
        column_types=payload.column_types or None,
        value_ranges=vr or None,
        expected_update_hours=payload.expected_update_hours,
        tenant_id=tenant_id,
    )

    return QualityReportOut(
        dataset_id=report.dataset_id,
        score=report.score.to_dict(),
        row_count=report.row_count,
        column_count=report.column_count,
        columns=[c.to_dict() for c in report.columns],
    )
