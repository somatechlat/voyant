"""[R3] AC registry — screen 15 (Receipts ledger), AC-15-001…011.

Bind the annex AC register (``docs/design/screens/15-receipts-ledger.md``
§14) to the working tree. Every test quotes its acceptance criterion verbatim
in the section header. This lane is backend-only (PLAN-M1-02/03, PKG-G M1
Trust engine).

Honesty map (read before citing any row):

* The ledger + single-action undo **engine are live**; the screen 15 view is
  ``spec-only`` (annex status line; gap register (d) "No receipts API") —
  render clauses ("shows", "chip", "banner") are asserted as the strongest
  executable form (the ledger row contract) and the view residual closes in
  the dashboard/Playwright lane (PLAN-VV-02), disclosed per registry row.
* **Stale gap flag (lead/A4):** gap register (b) claims "nothing links an
  inverse receipt to its parent" — this M1 change lands the ``parent`` link
  (``Receipt.parent`` + ``ReceiptLedger.undo``), so (b)'s inverse-receipt
  clause is now stale. The annex is lead-owned and is **not** edited here.
* Gap register (a) (no HTTP/MCP undo surface — and O-13 forbids ever adding
  an undo **tool**), (c) (no conflict detection), (e) (no audit-read
  self-logging) remain true and are measured/xfail as declared.
* Undo runs through the ONE inverse executor (RFP-DM-011:
  ``ActionExecutor.undo``) over real ``ActionType``/``Object``/
  ``ActionExecution`` rows — nothing is faked.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest
from django.db import IntegrityError, transaction

from apps.governance.models_policy_decisions import PolicyDecision
from apps.governance.models_receipts import Receipt, ReceiptImmutableError
from apps.governance.policy_decisions import PolicyDecisionService
from apps.governance.receipts import (
    ONTOLOGY_ACTION_EXECUTION,
    ReceiptLedger,
    UndoRefused,
)
from apps.ontology.action_executor import ActionExecution
from apps.ontology.models import ActionType, Object, ObjectType

TENANT = "t-ac15"

pytestmark = pytest.mark.django_db


# ── Fixtures (real engine rows — no doubles) ─────────────────────────────────


def _decision() -> PolicyDecision:
    return PolicyDecisionService.record(
        TENANT,
        subject="human-dpo",
        lane="user",
        action="object.updated",
        resource_type="Object",
        resource_id="obj-0001",
        verdict=PolicyDecision.Verdict.ALLOW,
        rules=["abac_policies:allow-update"],
        required_permission="write:objects",
        permission_granted=True,
    )


def _execution(status: str = ActionExecution.STATUS_SUCCESS):
    object_type = ObjectType.objects.create(tenant_id=TENANT, name=f"ac15-type-{status}")
    obj = Object.objects.create(
        tenant_id=TENANT,
        object_type=object_type,
        properties={"status": "open", "assignee": "old-owner"},
    )
    action_type = ActionType.objects.create(
        tenant_id=TENANT,
        name=f"ac15-action-{status}",
        undoable=True,
        undo_rules=[{"type": "field_revert", "fields": ["assignee"]}],
    )
    execution = ActionExecution.objects.create(
        tenant_id=TENANT,
        action_type=action_type,
        target_object=obj,
        previous_values={"assignee": "old-owner"},
        changes={"assignee": "new-owner"},
        status=status,
        actor="agent-1",
    )
    obj.properties["assignee"] = "new-owner"
    obj.save(update_fields=["properties", "version", "updated_at"])
    return execution


def _undoable_receipt(execution: ActionExecution, decision: PolicyDecision | None):
    return ReceiptLedger.write(
        TENANT,
        kind=Receipt.Kind.MUTATION,
        action="object.updated",
        actor="agent-1",
        actor_lane=Receipt.Lane.AGENT,
        resource_type="Object",
        resource_id=str(execution.target_object_id),
        before={"assignee": "old-owner"},
        after={"assignee": "new-owner"},
        policy_decision=decision,
        lineage_impact={"edges": 0},
        undo={
            "undoable": True,
            "inverse_action": "ontology.action.undone",
            "executor": ONTOLOGY_ACTION_EXECUTION,
            "subject_id": str(execution.id),
            "undo_rules": [{"type": "field_revert", "fields": ["assignee"]}],
        },
    )


# ---------------------------------------------------------------------------
# AC-15-001 — "Every receipt row shows before/after values, policy decision,
# lineage edge (or an explicit "not recorded" chip for each) — never a bare
# action string."
# ---------------------------------------------------------------------------


def test_ac_15_001_receipt_row_carries_before_after_policy_and_lineage():
    decision = _decision()
    execution = _execution()
    receipt = _undoable_receipt(execution, decision)

    row = Receipt.objects.get(id=receipt.id, tenant_id=TENANT)
    assert row.before == {"assignee": "old-owner"}
    assert row.after == {"assignee": "new-owner"}
    assert row.lineage_impact == {"edges": 0}
    assert row.policy_trace == decision.trace(), (
        "AC-15-001: the receipt row must show the policy decision (its "
        "re-resolvable trace), never a bare action string"
    )


def test_ac_15_001_missing_artifacts_stay_null_never_fabricated():
    receipt = ReceiptLedger.write(
        TENANT,
        action="object.read",
        actor="agent-1",
        actor_lane=Receipt.Lane.AGENT,
        resource_type="Object",
        resource_id="obj-none",
    )
    row = Receipt.objects.get(id=receipt.id, tenant_id=TENANT)
    assert row.before is None and row.after is None
    assert row.policy_trace is None
    assert row.lineage_impact is None, (
        "AC-15-001: a missing artifact must render as 'not recorded' — "
        "null stays null, it is never fabricated"
    )


# ---------------------------------------------------------------------------
# AC-15-002 — "Delete cascades **keep receipts**: after agent deletion (typed
# confirm, `screens/14` F-14-11) the ledger still shows the agent's full
# history and states "receipts retained"."
# ---------------------------------------------------------------------------


def test_ac_15_002_subject_deletion_keeps_the_full_receipt_history():
    from apps.approvals.models import ApprovalRequest

    subject = ApprovalRequest.objects.create(
        tenant_id=TENANT,
        request_type=ApprovalRequest.RequestType.ACTION_EXECUTION,
        resource_type="ActionType",
        resource_id="at-0009",
        requester_id="agent-1",
    )
    subject_id = str(subject.id)
    first = ReceiptLedger.write(
        TENANT,
        action="agent.item_created",
        actor="agent-1",
        actor_lane=Receipt.Lane.AGENT,
        resource_type="ApprovalRequest",
        resource_id=subject_id,
    )
    second = ReceiptLedger.write(
        TENANT,
        action="approval.approved",
        actor="human-dpo",
        resource_type="ApprovalRequest",
        resource_id=subject_id,
        policy_decision=_decision(),
    )

    # Destructive delete of the subject — its history must survive intact.
    subject.delete()

    history = ReceiptLedger.query(TENANT, resource_type="ApprovalRequest", resource_id=subject_id)
    assert [str(r.id) for r in history] == [str(first.id), str(second.id)], (
        "AC-15-002: the ledger keeps the subject's full history after deletion "
        '("receipts retained")'
    )
    actor_history = ReceiptLedger.query(TENANT, actor="agent-1")
    assert {str(r.id) for r in actor_history} >= {str(first.id)}, (
        "AC-15-002: the deleted agent's own history stays readable"
    )


def test_ac_15_002_receipts_are_undestroyable():
    receipt = ReceiptLedger.write(
        TENANT,
        action="object.updated",
        actor="agent-1",
        resource_type="Object",
        resource_id="obj-immutable",
    )
    row = Receipt.objects.get(id=receipt.id, tenant_id=TENANT)

    with pytest.raises(ReceiptImmutableError):
        row.delete()
    with pytest.raises(ReceiptImmutableError):
        row.details = {"tampered": True}
        row.save()
    with pytest.raises(ReceiptImmutableError):
        Receipt.objects.filter(id=row.id).update(action="tampered")
    with pytest.raises(ReceiptImmutableError):
        Receipt.objects.filter(id=row.id).delete()
    assert Receipt.objects.filter(id=row.id).count() == 1, (
        "AC-15-002: receipts are immutable for everyone — no edit, no delete"
    )


# ---------------------------------------------------------------------------
# AC-15-003 — "Undo single writes an **inverse receipt** and leaves the original
# untouched (forward-only book); the execution record flips to `undone` exactly
# once (`already_undone` guard, `action_executor.py:378-387`)."
# ---------------------------------------------------------------------------


def test_ac_15_003_undo_writes_inverse_receipt_and_original_stays_untouched():
    execution = _execution()
    decision = _decision()
    parent = _undoable_receipt(execution, decision)
    before_snapshot = {
        "kind": parent.kind,
        "action": parent.action,
        "outcome": parent.outcome,
        "before": parent.before,
        "after": parent.after,
        "policy_trace": parent.policy_trace,
        "created_at": parent.created_at,
    }

    inverse = ReceiptLedger.undo(
        TENANT,
        str(parent.id),
        actor="human-dpo",
        reason="rolled back by decision review",
    )

    assert inverse.kind == Receipt.Kind.INVERSE
    assert inverse.parent_id == parent.id, (
        "AC-15-003: the undo must write an inverse receipt referencing its parent"
    )
    assert inverse.before == parent.after and inverse.after == parent.before
    assert not inverse.is_undoable

    parent.refresh_from_db()
    assert {
        "kind": parent.kind,
        "action": parent.action,
        "outcome": parent.outcome,
        "before": parent.before,
        "after": parent.after,
        "policy_trace": parent.policy_trace,
        "created_at": parent.created_at,
    } == before_snapshot, "AC-15-003: the original receipt is never edited"

    execution.refresh_from_db()
    assert execution.status == ActionExecution.STATUS_UNDONE
    obj = Object.objects.get(id=execution.target_object_id, tenant_id=TENANT)
    assert obj.properties["assignee"] == "old-owner", (
        "AC-15-003: the data-plane inverse runs through ActionExecutor.undo "
        "(the ONE inverse executor, RFP-DM-011)"
    )


def test_ac_15_003_execution_flips_undone_exactly_once():
    execution = _execution()
    parent = _undoable_receipt(execution, _decision())

    ReceiptLedger.undo(TENANT, str(parent.id), actor="human-dpo")

    with pytest.raises(UndoRefused) as excinfo:
        ReceiptLedger.undo(TENANT, str(parent.id), actor="human-dpo")
    assert excinfo.value.code == "already_undone"
    denials = Receipt.objects.filter(
        tenant_id=TENANT,
        kind=Receipt.Kind.DENIAL,
        action="ledger.undo_denied",
        resource_id=str(parent.id),
    )
    assert denials.count() == 1
    assert denials.get().details["code"] == "already_undone"

    # DB backstop: at most one inverse receipt per parent, forever.
    with pytest.raises(IntegrityError), transaction.atomic():
        Receipt.objects.create(
            tenant_id=TENANT,
            kind=Receipt.Kind.INVERSE,
            action="second-inverse",
            actor="human-dpo",
            resource_type="Object",
            resource_id=parent.resource_id,
            parent=parent,
        )


def test_ac_15_003_no_undo_tool_in_any_gateway_catalog():
    """O-13 (RFP-S15 §4): undo is a human-decided ledger verb — **no undo tool
    exists in the gateway catalog and none may ever be added**."""
    root = Path(__file__).resolve().parents[2]
    tool_names: list[str] = []
    for folder in ("apps/mcp", "cli"):
        base = root / folder
        if not base.is_dir():
            continue
        for path in base.rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if not isinstance(node, ast.FunctionDef):
                    continue
                for dec in node.decorator_list:
                    func = dec.func if isinstance(dec, ast.Call) else dec
                    if not (isinstance(func, ast.Attribute) and func.attr == "tool"):
                        continue
                    name = node.name
                    if isinstance(dec, ast.Call):
                        for kw in dec.keywords:
                            if kw.arg == "name" and isinstance(kw.value, ast.Constant):
                                name = str(kw.value.value)
                    tool_names.append(name)
    assert tool_names, "the gateway catalog must expose tools (sweep found none)"
    offenders = [n for n in tool_names if "undo" in n.lower()]
    assert offenders == [], (
        "O-13: no undo tool may exist in the gateway catalog — found: "
        f"{offenders}; undo is the ledger verb `ReceiptLedger.undo` only"
    )


# ---------------------------------------------------------------------------
# AC-15-004 — "Undo is offered only when `ActionType.undoable` and `undo_rules`
# cover the changed fields; `not_undoable`/`invalid_status` produce explanatory
# disabled states, not errors after the fact."
# ---------------------------------------------------------------------------


def test_ac_15_004_not_undoable_is_an_explanatory_refusal():
    execution = _execution()
    parent = ReceiptLedger.write(
        TENANT,
        action="object.read",
        actor="human-dpo",
        resource_type="Object",
        resource_id=str(execution.target_object_id),
        undo={"undoable": False, "reason": "decision verb — no inverse executor"},
    )
    with pytest.raises(UndoRefused) as excinfo:
        ReceiptLedger.undo(TENANT, str(parent.id), actor="human-dpo")
    assert excinfo.value.code == "not_undoable"
    assert str(parent.id) in str(excinfo.value), (
        "AC-15-004: the refusal must be explanatory — it names the receipt"
    )
    assert (
        Receipt.objects.filter(
            tenant_id=TENANT,
            kind=Receipt.Kind.DENIAL,
            action="ledger.undo_denied",
            resource_id=str(parent.id),
        ).count()
        == 1
    ), "AC-15-004: an undo that did not happen is receipted too"


def test_ac_15_004_invalid_status_is_an_explanatory_refusal():
    execution = _execution(status=ActionExecution.STATUS_FAILED)
    parent = _undoable_receipt(execution, _decision())
    with pytest.raises(UndoRefused) as excinfo:
        ReceiptLedger.undo(TENANT, str(parent.id), actor="human-dpo")
    assert excinfo.value.code == "invalid_status"
    execution.refresh_from_db()
    assert execution.status == ActionExecution.STATUS_FAILED


def test_ac_15_004_undo_is_human_only():
    execution = _execution()
    parent = _undoable_receipt(execution, _decision())
    with pytest.raises(UndoRefused) as excinfo:
        ReceiptLedger.undo(TENANT, str(parent.id), actor="agent-1", actor_lane=Receipt.Lane.AGENT)
    assert excinfo.value.code == "human_only"
    execution.refresh_from_db()
    assert execution.status == ActionExecution.STATUS_SUCCESS, (
        "AC-15-004: agents never undo receipts (G-15) — nothing inverted"
    )


@pytest.mark.xfail(
    strict=True,
    reason=(
        "spec-only · gap: the offer gate 'undo_rules cover the changed fields' "
        "and the disabled-state affordance are not implemented "
        "(15-receipts-ledger.md gap register (a): undo scope is per-action and "
        "in-process only — no surface 'offers' it; (c): `_undo_field_revert` "
        "restores `previous_values` blindly, so coverage of the changed fields "
        "is never verified)"
    ),
)
def test_ac_15_004_undo_rules_cover_the_changed_fields_before_offer():
    execution = _execution()
    parent = _undoable_receipt(execution, _decision())
    # a field changed outside undo_rules coverage must disable the offer
    obj = Object.objects.get(id=execution.target_object_id, tenant_id=TENANT)
    obj.properties["priority"] = "high"
    obj.save(update_fields=["properties", "version", "updated_at"])
    with pytest.raises(UndoRefused) as excinfo:
        ReceiptLedger.undo(TENANT, str(parent.id), actor="human-dpo")
    assert excinfo.value.code in {"not_undoable", "invalid_status", "uncovered_fields"}


# ---------------------------------------------------------------------------
# AC-15-005 — "Cascade preview lists every dependent later receipt oldest-first
# with per-step inverses; typed confirmation required; each step emits its own
# receipt."
# ---------------------------------------------------------------------------


@pytest.mark.xfail(
    strict=True,
    reason=(
        "spec-only · gap: no cascade exists (15-receipts-ledger.md gap register "
        "(b): 'No cascade, no inverse-receipt API' — cascaded/dependent "
        "reversion is a spec contract with no code behind it); the cascade "
        "preview + typed confirmation are the screen's spec-only surface"
    ),
)
def test_ac_15_005_cascade_preview_lists_dependent_receipts_oldest_first():
    cascades = [
        r for r in ReceiptLedger.query(TENANT) if (r.details or {}).get("cascade_seq") is not None
    ]
    assert cascades and cascades == sorted(cascades, key=lambda r: r.created_at), (
        "AC-15-005: a cascade undo must emit per-step receipts oldest-first"
    )


# ---------------------------------------------------------------------------
# AC-15-006 — "When later edits collide with the undo target, undo is
# **blocked** with the colliding fields and later receipt ids named; Amend (or
# Force-with-approval) are the only exits. **No silent clobbering.**"
# ---------------------------------------------------------------------------


@pytest.mark.xfail(
    strict=True,
    reason=(
        "spec-only · gap: conflict detection is not implemented "
        "(15-receipts-ledger.md gap register (c): `_undo_field_revert` restores "
        "`previous_values[field]` unconditionally — a field edited after the "
        "action is silently overwritten). AC-15-006 is required hardening, not "
        "shipped behavior; the blocked state + Amend/Force-with-approval exits "
        "are spec."
    ),
)
def test_ac_15_006_later_edit_blocks_undo_never_silent_clobber():
    execution = _execution()
    parent = _undoable_receipt(execution, _decision())
    # a LATER edit collides with the undo target's fields
    obj = Object.objects.get(id=execution.target_object_id, tenant_id=TENANT)
    obj.properties["assignee"] = "even-newer-owner"
    obj.save(update_fields=["properties", "version", "updated_at"])
    with pytest.raises(UndoRefused) as excinfo:
        ReceiptLedger.undo(TENANT, str(parent.id), actor="human-dpo")
    assert excinfo.value.code == "conflict", (
        "AC-15-006: a colliding later edit must block undo with the colliding "
        "fields and later receipt ids named — never silently clobber"
    )


# ---------------------------------------------------------------------------
# AC-15-007 — "Policy-store down ⇒ affected receipts show `policy store
# unavailable` and undo is disabled (fail-closed) while the ledger stays
# readable."
# ---------------------------------------------------------------------------


def test_ac_15_007_policy_store_outage_disables_undo_failclosed(monkeypatch):
    execution = _execution()
    parent = _undoable_receipt(execution, _decision())

    def _store_down(tenant_id):
        from apps.governance.enforcement_types import PolicyStoreError

        raise PolicyStoreError("policy store unreachable")

    monkeypatch.setattr("apps.governance.enforcement_types.load_policy_bundle", _store_down)
    with pytest.raises(UndoRefused) as excinfo:
        ReceiptLedger.undo(TENANT, str(parent.id), actor="human-dpo")
    assert excinfo.value.code == "policy_store_unavailable"

    # the ledger stays readable while undo is disabled
    assert ReceiptLedger.query(TENANT), (
        "AC-15-007: the ledger stays readable during a policy-store outage"
    )
    execution.refresh_from_db()
    assert execution.status == ActionExecution.STATUS_SUCCESS, (
        "AC-15-007: nothing inverts during an outage — fail-closed"
    )


def test_ac_15_007_unresolvable_policy_trace_disables_undo():
    execution = _execution()
    parent = ReceiptLedger.write(
        TENANT,
        action="object.updated",
        actor="agent-1",
        actor_lane=Receipt.Lane.AGENT,
        resource_type="Object",
        resource_id=str(execution.target_object_id),
        undo={
            "undoable": True,
            "inverse_action": "ontology.action.undone",
            "executor": ONTOLOGY_ACTION_EXECUTION,
            "subject_id": str(execution.id),
        },
    )
    with pytest.raises(UndoRefused) as excinfo:
        ReceiptLedger.undo(TENANT, str(parent.id), actor="human-dpo")
    assert excinfo.value.code == "unresolvable_trace", (
        "AC-15-007: you may not invert an authorization you cannot verify"
    )


# ---------------------------------------------------------------------------
# AC-15-008 — "Ledger searches/filters are themselves audited (`audit.query`
# action class) — spec forward; see gap register."
# ---------------------------------------------------------------------------


@pytest.mark.xfail(
    strict=True,
    reason=(
        "spec-only · gap: self-logging of audit/ledger reads is parity-forward "
        "(15-receipts-ledger.md gap register (e): 'Self-logging of audit reads "
        "is parity-forward (Palantir ships it; we do not yet)') — the "
        "`audit.query` action class has no writer"
    ),
)
def test_ac_15_008_ledger_searches_are_meta_audited():
    root = Path(__file__).resolve().parents[2]
    hits = [
        path
        for path in (root / "apps").rglob("*.py")
        if '"audit.query"' in path.read_text(encoding="utf-8")
    ]
    assert hits, "AC-15-008: ledger searches must be audited as `audit.query`"


# ---------------------------------------------------------------------------
# AC-15-009 — "Filters map 1:1 to `GET /admin/audit` params (action, actor,
# resource_type, tenant_id) and reflect in the deep-link URL (parity `08` §2)."
# ---------------------------------------------------------------------------


@pytest.mark.xfail(
    strict=True,
    reason=(
        "spec-only · gap: the receipts view is spec-only "
        "(15-receipts-ledger.md gap register (d): 'No receipts API' — the "
        "ledger composition today would read `GET /admin/audit` only); the 1:1 "
        "filter mapping + deep-link URL parity (`08` §2) has no shipped "
        "surface to measure"
    ),
)
def test_ac_15_009_filters_map_one_to_one_to_admin_audit_params():
    source = (Path("apps/governance") / "api_receipts.py").read_text(encoding="utf-8")
    for param in ("action", "actor", "resource_type", "tenant_id"):
        assert param in source, f"AC-15-009: the filter rail must map {param}"


# ---------------------------------------------------------------------------
# AC-15-010 — "Export produces the J5 evidence pack (receipts + verbatim policy
# traces + lineage subgraph) and the export itself lands as a receipt."
# ---------------------------------------------------------------------------


@pytest.mark.xfail(
    strict=True,
    reason=(
        "spec-only · gap: the J5 evidence-pack export has no shipped endpoint "
        "(verified absent 2026-12-16); 'the export itself lands as a receipt' "
        "is structurally enforced by the forward-only ledger (every mutation "
        "receipts) but the export verb is spec"
    ),
)
def test_ac_15_010_export_produces_the_j5_evidence_pack():
    root = Path(__file__).resolve().parents[2]
    hits = [
        path
        for path in (root / "apps").rglob("*.py")
        if "evidence_pack" in path.read_text(encoding="utf-8")
    ]
    assert hits, (
        "AC-15-010: the export must compose the J5 evidence pack (receipts + "
        "verbatim policy traces + lineage subgraph)"
    )


# ---------------------------------------------------------------------------
# AC-15-011 — "Facet parity (Palantir Audit-Explorer class): the filter rail
# supports `any-of` / `includes` / `is-not` facet operators, category pills, and
# a Sessions tab over the same feed; every facet and search query is
# **meta-audited** (`audit.query`) — the explorer observes itself (extends
# AC-15-008)."
# ---------------------------------------------------------------------------


@pytest.mark.xfail(
    strict=True,
    reason=(
        "spec-only · gap: the facet composition (any-of/includes/is-not "
        "operators, category pills, Sessions tab) and its meta-audit extend "
        "AC-15-008's `audit.query` gap (15-receipts-ledger.md gap register "
        "(e)) — no facet surface exists to measure"
    ),
)
def test_ac_15_011_facet_operators_and_meta_audit():
    root = Path(__file__).resolve().parents[2]
    console = "\n".join(
        path.read_text(encoding="utf-8") for path in (root / "dashboard" / "src").rglob("*.ts")
    )
    for operator in ("any-of", "includes", "is-not"):
        assert operator in console, f"AC-15-011: the filter rail must support {operator}"
