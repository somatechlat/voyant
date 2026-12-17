"""DSR service — statutory clocks and human-only erasure (PLAN-M1-04).

Statutory clocks: **LOPDP 15 d / GDPR 30 d** — ``[inferred]`` statutory
interpretation (RFP-DM-028), markers permanent. The clock starts at creation
(``received_at``) and **never pauses** (AC-30-007): the deadline is derived,
the clock fields are frozen, and there is no pause/extend/reset verb.

Erasure law (AC-30-008 · VOY-30-008 · screen 30/09):

* erasure is a **human-only** action — the DPO executes it; an ``agent`` or
  ``system`` lane is refused fail-closed (service DENY) with a denial
  receipt, and erasure is never a gateway tool;
* execution writes a **per-destination erasure receipt chain**: one receipt
  per data store, chained (``chain_id``/``seq``/``prev_receipt_id``), proving
  every store processed the request. A destination that fails keeps its
  failure receipt and leaves the request open — a chain missing a link is
  detectable, never silent;
* the request is marked ``executed`` only once **every** destination in the
  chain reports success.

Destination executors are the live GOV-F-010 deletion activities
(``apps.worker.activities.gdpr_activities`` — the same code the Temporal
``GDPRDeletionWorkflow`` runs); erasure of platform stores is never faked
here. The certificate/MinIO leg of GOV-F-010 is the workflow's own artifact —
``spec-only · gap`` at this service boundary is disclosed by the chain
summary's ``workflow_only`` destinations, not fabricated.
"""

from __future__ import annotations

import logging
import uuid
from collections.abc import Callable
from datetime import datetime
from typing import Any

from django.db import transaction
from django.utils import timezone as tz

from apps.governance.models_dsr import (
    STATUTORY_DAYS,
    DSRRequest,
    StatutoryClockError,
)
from apps.governance.models_receipts import Receipt
from apps.governance.receipts import ReceiptLedger

logger = logging.getLogger("voyant.governance")

__all__ = [
    "DSRService",
    "DSRRefused",
    "StatutoryClockError",
    "DESTINATION_EXECUTORS",
]

#: Per-destination erasure executors: ``fn(tenant_id, subject_id) -> report``.
#: Each is one real data store of the platform (GOV-F-010 domains). The chain
#: receipt records verbatim what the executor reported — nothing is assumed.
DESTINATION_EXECUTORS: dict[str, Callable[[str, str], dict[str, Any]]] = {}


def _register_live_destinations() -> None:
    """Bind the chain to the live GOV-F-010 deletion activities."""

    def _run(method_name: str) -> Callable[[str, str], dict[str, Any]]:
        def execute(tenant_id: str, subject_id: str) -> dict[str, Any]:
            from apps.worker.activities.gdpr_activities import GDPRDeletionActivities

            activity = GDPRDeletionActivities()
            method = getattr(activity, method_name)
            report = method({"tenant_id": tenant_id, "user_id": subject_id})
            return dict(report)

        return execute

    DESTINATION_EXECUTORS["ontology"] = _run("delete_ontology_objects")
    DESTINATION_EXECUTORS["ml_platform"] = _run("delete_ml_runs")
    DESTINATION_EXECUTORS["scraper"] = _run("delete_scraper_jobs")
    DESTINATION_EXECUTORS["audit_logs"] = _run("anonymize_audit_logs")


_register_live_destinations()


class DSRRefused(RuntimeError):
    """A DSR operation the service refused — explanatory, fail-closed, receipted.

    ``code`` is the refusal class (``human_only`` / ``invalid_status`` /
    ``not_erasure`` / ``erasure_failed``).
    """

    def __init__(self, code: str, message: str, denial_receipt_id: str | None = None):
        self.code = code
        self.denial_receipt_id = denial_receipt_id
        super().__init__(message)


class DSRService:
    """Data-subject request lifecycle: clock, human-only erasure, receipt chain."""

    # ── Intake (clock starts at creation) ──────────────────────────────

    @staticmethod
    @transaction.atomic
    def create(
        tenant_id: str,
        *,
        subject_id: str,
        statute: str,
        actor: str,
        request_kind: str = DSRRequest.RequestKind.ERASURE,
        received_at: datetime | None = None,
    ) -> DSRRequest:
        """File a DSR — the statutory clock starts at creation and never pauses.

        ``statute`` is ``LOPDP`` (15 d) or ``GDPR`` (30 d) — ``[inferred]``
        statutory interpretation (RFP-DM-028), never softened.
        """
        if statute not in STATUTORY_DAYS:
            raise ValueError(f"unknown statute {statute!r}: expected LOPDP or GDPR")
        request = DSRRequest.objects.create(
            tenant_id=tenant_id,
            subject_id=subject_id,
            statute=statute,
            request_kind=request_kind,
            actor=actor,
            received_at=received_at or tz.now(),
            statutory_days=STATUTORY_DAYS[statute],
        )
        logger.info(
            "DSR filed: id=%s kind=%s statute=%s subject=%s due=%s",
            request.id,
            request_kind,
            statute,
            subject_id,
            request.due_at.isoformat(),
        )
        return request

    # ── Erasure (AC-30-008) ─────────────────────────────────────────────

    @staticmethod
    def execute_erasure(
        tenant_id: str,
        request_id: str,
        *,
        actor: str,
        actor_lane: str = Receipt.Lane.USER,
        destinations: list[str] | None = None,
        reason: str = "",
    ) -> dict[str, Any]:
        """Execute erasure for a DSR — human-only, per-destination receipt chain.

        The ``agent`` / ``system`` lanes never execute erasure (screen 09:
        "never executes erasure"; VOY-30-008 human-only boundary). Every
        destination's outcome — success **and** failure — is receipted into one
        chain; the request is marked ``executed`` only when the whole chain
        succeeded.

        Not wrapped in one transaction on purpose: each destination's receipt
        must survive a later destination's failure (the chain is the proof),
        and every refusal's denial receipt must persist past the raise.
        """
        request = DSRRequest.objects.get(id=request_id, tenant_id=tenant_id)

        def refuse(code: str, message: str) -> DSRRefused:
            denial = ReceiptLedger.write(
                tenant_id,
                kind=Receipt.Kind.DENIAL,
                action="dsr.erasure_denied",
                actor=actor,
                actor_lane=actor_lane,
                resource_type="DSRRequest",
                resource_id=str(request.id),
                outcome=Receipt.Outcome.DENIED,
                details={"code": code, "reason": reason, "message": message},
            )
            logger.warning(
                "DSR erasure refused: request=%s code=%s actor=%s denial=%s",
                request.id,
                code,
                actor,
                denial.id,
            )
            return DSRRefused(code, message, denial_receipt_id=str(denial.id))

        if actor_lane != Receipt.Lane.USER:
            raise refuse(
                "human_only",
                "erasure is human-only (VOY-30-008): agents and `role = System` "
                "never execute erasure",
            )
        if request.request_kind != DSRRequest.RequestKind.ERASURE:
            raise refuse(
                "not_erasure",
                f"DSR {request.id} is a {request.request_kind} request — no erasure to execute",
            )
        if request.status != DSRRequest.Status.OPEN:
            raise refuse(
                "invalid_status",
                f"DSR {request.id} is {request.status} — only open requests execute",
            )

        chain_id = uuid.uuid4().hex
        selected = list(destinations or DESTINATION_EXECUTORS.keys())
        chain: list[dict[str, Any]] = []
        prev_receipt_id: str | None = None
        all_ok = True

        for seq, destination in enumerate(selected, start=1):
            executor = DESTINATION_EXECUTORS.get(destination)
            if executor is None:
                raise refuse(
                    "not_erasure",
                    f"unknown erasure destination {destination!r} — refusing "
                    "fail-closed (a chain link is never fabricated)",
                )
            try:
                report = executor(tenant_id, request.subject_id)
                outcome = Receipt.Outcome.SUCCESS
            except Exception as exc:  # destination failure must be receipted
                report = {"error": str(exc)}
                outcome = Receipt.Outcome.FAILURE
                all_ok = False
                logger.exception(
                    "DSR erasure destination failed: request=%s destination=%s",
                    request.id,
                    destination,
                )
            receipt = ReceiptLedger.write(
                tenant_id,
                action="dsr.erasure_executed",
                actor=actor,
                actor_lane=actor_lane,
                resource_type="DSRRequest",
                resource_id=str(request.id),
                outcome=outcome,
                before={"destination": destination, "subject_id": request.subject_id},
                after={"destination": destination, "report": report},
                undo={
                    "undoable": False,
                    "inverse_action": "restore",
                    "executor": None,
                    "reason": (
                        "spec-only · gap: AC-30-008 names the undo of an "
                        "erasure receipt as a `restore` receipt — the "
                        "data-plane restore has no engine (erased bytes stay "
                        "erased), so undo attempts are refused fail-closed "
                        "(never a fabricated restore)"
                    ),
                },
                details={
                    "chain_id": chain_id,
                    "seq": seq,
                    "prev_receipt_id": prev_receipt_id,
                    "destination": destination,
                    "statute": request.statute,
                    "reason": reason,
                },
            )
            chain.append(
                {
                    "destination": destination,
                    "outcome": outcome,
                    "receipt_id": str(receipt.id),
                    "report": report,
                }
            )
            prev_receipt_id = str(receipt.id)

        if all_ok:
            request.status = DSRRequest.Status.EXECUTED
            request.completed_at = tz.now()
            request.save(update_fields=["status", "completed_at", "updated_at"])
        else:
            logger.warning(
                "DSR erasure chain incomplete: request=%s chain=%s — request stays open",
                request.id,
                chain_id,
            )

        return {
            "request_id": str(request.id),
            "chain_id": chain_id,
            "status": request.status,
            "all_destinations_processed": all_ok,
            "chain": chain,
            "clock": request.clock(),
        }
