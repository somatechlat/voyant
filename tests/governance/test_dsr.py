"""DSR statutory clocks + human-only erasure (PLAN-M1-04, PKG-G M1).

These tests quote the screen-30 annex AC register
(``docs/design/screens/30-customer-data-platform.md`` §14) **verbatim** in the
section headers. They are NOT registered in
``scripts/verification/ac_registry.json``: registering any screen-30 entry
forces registering ALL ten annex ACs of that screen (registry doc-truth), and
the screen-30 registry entry belongs to its M6 owner — deferred there, and
flagged for the lead (see the M1 report). The measured law here is the
backend: the statutory clock (AC-30-007), the human-only erasure + the
per-destination erasure receipt chain (AC-30-008), and the agent lane's
service-side erasure ban (AC-30-009).

Statutory deadlines are **LOPDP 15 d / GDPR 30 d** — ``[inferred]`` statutory
interpretation (RFP-DM-028); the markers are permanent and never softened.
The DSR panel render (`queda 12 d de 30`, ``Ver 09`` deep link) and the CDP
activation destinations are screen-30 M6 scope (``spec-only · gap`` there).
"""

from __future__ import annotations

from datetime import timedelta

import pytest
from django.utils import timezone as tz

from apps.governance import dsr as dsr_module
from apps.governance.dsr import DSRRefused, DSRService
from apps.governance.models_dsr import (
    STATUTORY_DAYS,
    DSRRequest,
    StatutoryClockError,
)
from apps.governance.models_receipts import Receipt
from apps.governance.receipts import ReceiptLedger, UndoRefused

TENANT = "t-dsr"
SUBJECT = "data-subject-1"

pytestmark = pytest.mark.django_db


def _filed(statute: str = "LOPDP", request_kind: str = "erasure") -> DSRRequest:
    return DSRService.create(
        TENANT,
        subject_id=SUBJECT,
        statute=statute,
        actor="data-subject-1",
        request_kind=request_kind,
    )


# ---------------------------------------------------------------------------
# AC-30-007 — "The DSR panel shows the statutory clock per request (`queda 12 d
# de 30`) with the statute named and a `Ver 09` deep link; the clock never
# pauses."
# ---------------------------------------------------------------------------


def test_dsr_clock_names_the_statute_and_the_countdown():
    request = _filed("LOPDP")
    clock = request.clock()
    assert clock["statute"] == "LOPDP", "AC-30-007: the statute must be named"
    assert clock["statutory_days"] == 15
    assert clock["remaining_days"] in (14, 15), (
        f"AC-30-007: the countdown (`queda N d de 15`) must be derivable — got "
        f"{clock['remaining_days']}"
    )
    assert clock["overdue"] is False

    gdpr = _filed("GDPR")
    assert gdpr.clock()["statutory_days"] == 30
    assert gdpr.clock()["remaining_days"] in (29, 30)
    assert STATUTORY_DAYS == {"LOPDP": 15, "GDPR": 30}


def test_dsr_due_at_is_derived_from_the_clock_start():
    request = _filed("GDPR")
    assert request.due_at == request.received_at + timedelta(days=30), (
        "AC-30-007: due_at is derived (received_at + statutory days), never stored"
    )
    # an unrelated lifecycle update does not move the clock
    request.status = DSRRequest.Status.REFUSED
    request.save(update_fields=["status", "updated_at"])
    request.refresh_from_db()
    assert request.due_at == request.received_at + timedelta(days=30)


def test_dsr_clock_never_pauses_on_the_instance():
    request = _filed("LOPDP")
    request.received_at = tz.now() - timedelta(days=10)
    with pytest.raises(StatutoryClockError):
        request.save()

    request2 = _filed("LOPDP")
    request2.statutory_days = 999
    with pytest.raises(StatutoryClockError):
        request2.save()

    request3 = _filed("LOPDP")
    request3.statute = "GDPR"
    with pytest.raises(StatutoryClockError):
        request3.save()


def test_dsr_clock_never_pauses_on_the_queryset():
    request = _filed("LOPDP")
    with pytest.raises(StatutoryClockError):
        DSRRequest.objects.filter(id=request.id).update(received_at=tz.now())
    with pytest.raises(StatutoryClockError):
        DSRRequest.objects.filter(id=request.id).update(statutory_days=999)
    request.refresh_from_db()
    assert request.statutory_days == 15
    assert request.due_at == request.received_at + timedelta(days=15)


# ---------------------------------------------------------------------------
# AC-30-008 — "`Ejecutar borrado` is human-only, propagates to all destinations
# and writes an `erasure_executed` receipt whose undo is a `restore` receipt."
# ---------------------------------------------------------------------------


def test_erasure_is_human_only_the_agent_lane_never_erases():
    # AC-30-009 — "The agent lane drafts merges/segments/campaigns within
    # grants and never approves, activates, changes consent or executes erasure
    # (REJECT-SELF, affordance hidden + service fail-closed)."
    request = _filed()
    for lane in (Receipt.Lane.AGENT, Receipt.Lane.SYSTEM):
        with pytest.raises(DSRRefused) as excinfo:
            DSRService.execute_erasure(
                TENANT,
                str(request.id),
                actor="agent-9",
                actor_lane=lane,
            )
        assert excinfo.value.code == "human_only", (
            f"AC-30-008/009: the {lane} lane must never execute erasure"
        )

    request.refresh_from_db()
    assert request.status == DSRRequest.Status.OPEN, "AC-30-008: a refused erasure changes nothing"
    denials = Receipt.objects.filter(
        tenant_id=TENANT,
        kind=Receipt.Kind.DENIAL,
        action="dsr.erasure_denied",
        resource_id=str(request.id),
    )
    assert denials.count() == 2
    assert all(d.details["code"] == "human_only" for d in denials)


def test_erasure_propagates_to_all_destinations_with_a_receipt_chain():
    from apps.ontology.models import ValueType

    request = _filed()
    erasable = ValueType.objects.create(
        tenant_id=TENANT,
        name="ac30-erasable",
        base_type="string",
        created_by=SUBJECT,
    )

    report = DSRService.execute_erasure(
        TENANT,
        str(request.id),
        actor="human-dpo",
        reason="statutory erasure (LOPDP)",
    )

    expected = list(dsr_module.DESTINATION_EXECUTORS)
    assert expected, "the erasure chain must cover every registered destination"
    assert report["all_destinations_processed"] is True
    assert [link["destination"] for link in report["chain"]] == expected

    # per-destination erasure receipt chain: one receipt per store, sequenced
    receipts = Receipt.objects.filter(
        tenant_id=TENANT,
        action="dsr.erasure_executed",
        resource_id=str(request.id),
    ).order_by("details__seq")
    assert receipts.count() == len(expected)
    prev_id = None
    for seq, receipt in enumerate(receipts, start=1):
        details = receipt.details
        assert details["chain_id"] == report["chain_id"]
        assert details["seq"] == seq
        assert details["prev_receipt_id"] == prev_id, (
            "AC-30-008: the per-destination receipts must chain to one another"
        )
        assert details["statute"] == "LOPDP"
        assert receipt.outcome == Receipt.Outcome.SUCCESS
        prev_id = str(receipt.id)

    request.refresh_from_db()
    assert request.status == DSRRequest.Status.EXECUTED
    assert request.completed_at is not None

    # the ontology destination really processed the store (no fake reports)
    assert not ValueType.objects.filter(id=erasable.id).exists()
    ontology_link = report["chain"][0]
    assert ontology_link["destination"] == "ontology"
    assert ontology_link["report"]["domain"] == "ontology"
    assert ontology_link["report"]["value_types"] >= 1, (
        "AC-30-008: the chain receipt must report what the store actually "
        "processed — the erasable ValueType must be counted and gone"
    )


def test_erasure_destination_failure_keeps_the_chain_honest(monkeypatch):
    request = _filed()

    def _destination_down(tenant_id, subject_id):
        raise RuntimeError("destination unreachable")

    monkeypatch.setitem(dsr_module.DESTINATION_EXECUTORS, "scraper", _destination_down)
    report = DSRService.execute_erasure(TENANT, str(request.id), actor="human-dpo")

    assert report["all_destinations_processed"] is False
    failed = [link for link in report["chain"] if link["outcome"] == "failure"]
    assert len(failed) == 1 and failed[0]["destination"] == "scraper"

    receipts = Receipt.objects.filter(
        tenant_id=TENANT,
        action="dsr.erasure_executed",
        resource_id=str(request.id),
    )
    assert receipts.count() == len(report["chain"]), (
        "AC-30-008: every destination — success and failure — is receipted; "
        "a chain missing a link is detectable, never silent"
    )
    request.refresh_from_db()
    assert request.status == DSRRequest.Status.OPEN, (
        "AC-30-008: the request is executed only once every store processed it"
    )


def test_erasure_receipts_undo_is_a_restore_receipt():
    request = _filed()
    report = DSRService.execute_erasure(TENANT, str(request.id), actor="human-dpo")
    first = Receipt.objects.get(id=report["chain"][0]["receipt_id"], tenant_id=TENANT)

    assert first.undo["inverse_action"] == "restore", (
        "AC-30-008: the undo of an erasure receipt is a `restore` receipt"
    )
    # spec-only · gap: the data-plane restore has no engine — undo attempts are
    # refused fail-closed, and the refusal is receipted (never a fake restore).
    with pytest.raises(UndoRefused) as excinfo:
        ReceiptLedger.undo(TENANT, str(first.id), actor="human-dpo")
    assert excinfo.value.code in {"not_undoable", "no_inverse_executor"}
    assert (
        Receipt.objects.filter(
            tenant_id=TENANT,
            kind=Receipt.Kind.DENIAL,
            action="ledger.undo_denied",
            resource_id=str(first.id),
        ).count()
        == 1
    )


# ---------------------------------------------------------------------------
# Lifecycle refusals (the request is the only thing that changes state).
# ---------------------------------------------------------------------------


def test_only_open_erasure_requests_execute():
    access = _filed(request_kind="access")
    with pytest.raises(DSRRefused) as excinfo:
        DSRService.execute_erasure(TENANT, str(access.id), actor="human-dpo")
    assert excinfo.value.code == "not_erasure"

    done = _filed()
    DSRService.execute_erasure(TENANT, str(done.id), actor="human-dpo")
    with pytest.raises(DSRRefused) as excinfo:
        DSRService.execute_erasure(TENANT, str(done.id), actor="human-dpo")
    assert excinfo.value.code == "invalid_status"


def test_unknown_statute_is_refused_at_intake():
    with pytest.raises(ValueError):
        DSRService.create(
            TENANT,
            subject_id=SUBJECT,
            statute="UNKNOWN",
            actor="data-subject-1",
        )
