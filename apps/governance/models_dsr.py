"""DSR (data-subject request) model with the statutory clock (PLAN-M1-04).

Statutory clocks: **LOPDP 15 d / GDPR 30 d** — ``[inferred]`` statutory
interpretation per screens 30/09 (RFP-DM-028); the ``[inferred]`` markers are
permanent and must never be softened.

Clock law (AC-30-007 "the clock never pauses"): the deadline is **derived** —
``due_at = received_at + statutory_days`` — and ``received_at`` / ``statute`` /
``statutory_days`` are frozen after creation at both the instance and the
queryset level. There is no pause, no extension, no reset.

Erasure law (AC-30-008 · VOY-30-008): erasure is **human-only** and writes a
forward-only receipt per destination — enforced in
``apps.governance.dsr.DSRService`` (service DENY + denial receipt), never here.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from django.db import models
from django.utils import timezone as tz

from apps.core.models import TenantModel, UUIDModel

__all__ = [
    "DSRRequest",
    "DSRStatute",
    "StatutoryClockError",
    "STATUTORY_DAYS",
]


class StatutoryClockError(RuntimeError):
    """Raised on any attempt to pause, extend or reset a statutory clock."""


#: Statutory response deadlines (days). ``[inferred]`` statutory interpretation
#: per LOPDP (Ecuador, Arts. 16–22) and GDPR Chapter III — never softened.
STATUTORY_DAYS: dict[str, int] = {
    "LOPDP": 15,
    "GDPR": 30,
}


class DSRStatute(models.TextChoices):
    LOPDP = "LOPDP", "LOPDP (Ecuador)"
    GDPR = "GDPR", "GDPR"


class DSRQuerySet(models.QuerySet):
    """QuerySet that forbids clock tampering (the clock never pauses)."""

    _CLOCK_FIELDS = ("statute", "received_at", "statutory_days")

    def update(self, **kwargs):
        tampered = sorted(set(kwargs) & set(self._CLOCK_FIELDS))
        if tampered:
            raise StatutoryClockError(
                f"DSR statutory clock fields are frozen after creation: {tampered} "
                "(AC-30-007 — the clock never pauses)"
            )
        return super().update(**kwargs)


class DSRRequest(TenantModel, UUIDModel):
    """One data-subject request with its statutory clock."""

    class RequestKind(models.TextChoices):
        ERASURE = "erasure", "Erasure (LOPDP cancel/erase · GDPR Art. 17)"
        ACCESS = "access", "Access"
        RECTIFICATION = "rectification", "Rectification"
        OBJECTION = "objection", "Objection"
        RESTRICTION = "restriction", "Restriction"
        PORTABILITY = "portability", "Portability"

    class Status(models.TextChoices):
        OPEN = "open", "Open (clock running)"
        EXECUTED = "executed", "Executed"
        REFUSED = "refused", "Refused"

    subject_id = models.CharField(
        max_length=256,
        db_index=True,
        help_text="Data subject the request concerns",
    )
    statute = models.CharField(
        max_length=8,
        choices=DSRStatute.choices,
        help_text="Statute the request runs under: LOPDP (15 d) | GDPR (30 d) — [inferred]",
    )
    request_kind = models.CharField(
        max_length=20,
        choices=RequestKind.choices,
        default=RequestKind.ERASURE,
    )
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.OPEN,
        db_index=True,
    )
    actor = models.CharField(
        max_length=256,
        help_text="Principal that filed the request",
    )
    received_at = models.DateTimeField(
        default=tz.now,
        help_text="Clock start — statutory clocks run from receipt and never pause",
    )
    statutory_days = models.PositiveIntegerField(
        help_text="Statutory response window in days (LOPDP 15 · GDPR 30 — [inferred])",
    )
    completed_at = models.DateTimeField(null=True, blank=True)

    objects = DSRQuerySet.as_manager()

    class Meta(TenantModel.Meta, UUIDModel.Meta):
        db_table = "governance_dsr_request"
        indexes = [
            models.Index(
                fields=["tenant_id", "subject_id", "-created_at"],
                name="idx_dsr_tenant_subject",
            ),
            models.Index(fields=["tenant_id", "status"], name="idx_dsr_tenant_status"),
        ]

    def __str__(self) -> str:
        return f"DSR({self.request_kind} {self.subject_id} [{self.statute} {self.status}])"

    @property
    def due_at(self) -> datetime:
        """Derived statutory deadline — never stored, therefore never paused."""
        return self.received_at + timedelta(days=self.statutory_days)

    @property
    def remaining_days(self) -> int:
        """Whole days left on the clock (``queda 12 d de 30``); 0 once overdue."""
        remaining = (self.due_at - tz.now()).total_seconds() / 86400
        return max(0, int(remaining))

    @property
    def is_overdue(self) -> bool:
        return tz.now() > self.due_at

    def clock(self) -> dict:
        """The countdown payload screens render (statute named, never paused)."""
        return {
            "statute": self.statute,
            "statutory_days": self.statutory_days,
            "received_at": self.received_at.isoformat(),
            "due_at": self.due_at.isoformat(),
            "remaining_days": self.remaining_days,
            "overdue": self.is_overdue,
        }

    @classmethod
    def from_db(cls, db, field_names, values):
        instance = super().from_db(db, field_names, values)
        instance._clock_snapshot = (
            instance.statute,
            instance.received_at,
            instance.statutory_days,
        )
        return instance

    def _clock_fields(self) -> tuple:
        return (self.statute, self.received_at, self.statutory_days)

    def save(self, *args, **kwargs):
        current = self._clock_fields()
        if not self._state.adding:
            snapshot = getattr(self, "_clock_snapshot", None)
            if snapshot is None:
                stored = type(self).objects.get(pk=self.pk)
                snapshot = stored._clock_fields()
            if current != snapshot:
                raise StatutoryClockError(
                    "DSR statutory clock fields are frozen after creation "
                    "(AC-30-007 — the clock never pauses)"
                )
        super().save(*args, **kwargs)
        self._clock_snapshot = current
