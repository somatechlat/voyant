"""Unit tests for the AEGIS unified policy-decision gate (enforcement.py).

Pure decision-logic tests against policy-shaped objects (no database): the
deny-overrides combining, default-deny posture, MASK redaction, CBAC
classifications, cell-security row/column context and structured audit
emission.  The ORM loader is tested with the store stubbed to fail (fail-closed)
plus one django_db round-trip.
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from apps.governance.enforcement import (
    AccessAction,
    AccessDeniedError,
    AccessRequest,
    AuditRecord,
    DjangoAuditSink,
    Effect,
    EnforcementGate,
    LoggingAuditSink,
    PolicyBundle,
    PolicyStoreError,
    ResourceRef,
    Viewer,
    cell_evaluation,
    decide_access,
    load_policy_bundle,
)
from apps.governance.masking import MaskSpec, redact_value

# ---------------------------------------------------------------------------
# Policy-shaped fixtures (same shape the ORM models expose to the matchers)
# ---------------------------------------------------------------------------


def abac_policy(**overrides):
    base = dict(
        name="abac-1",
        subject_attributes={},
        resource_attributes={},
        environment_attributes={},
        decision="deny",
        priority=100,
    )
    base.update(overrides)
    return SimpleNamespace(**base)


def cell_policy(**overrides):
    base = dict(
        name="cell-1",
        table_name="orders",
        column_name="email",
        row_condition={},
        viewer_condition={},
        decision="mask",
        mask_value="***",
        priority=100,
    )
    base.update(overrides)
    return SimpleNamespace(**base)


def classification(**overrides):
    base = dict(
        name="cls-1",
        target_type="table",
        target_name="orders",
        level="internal",
        requires_masking=False,
    )
    base.update(overrides)
    return SimpleNamespace(**base)


def make_viewer(**overrides) -> Viewer:
    base = dict(
        user_id="u1",
        roles=("analyst",),
        permissions=("read:table:orders",),
        clearances=(),
        attributes={"department": "finance"},
    )
    base.update(overrides)
    return Viewer(**base)


def make_request(**overrides) -> AccessRequest:
    base = dict(
        viewer=make_viewer(),
        resource=ResourceRef("table", "orders"),
        action=AccessAction.READ,
    )
    base.update(overrides)
    return AccessRequest(**base)


class RecordingSink:
    """Captures emitted audit records."""

    def __init__(self) -> None:
        self.records: list[AuditRecord] = []

    def emit(self, record: AuditRecord) -> None:
        self.records.append(record)


# ---------------------------------------------------------------------------
# RBAC layer
# ---------------------------------------------------------------------------


class TestRBACLayer:
    def test_permission_grant_allows(self):
        decision = decide_access(make_request(), PolicyBundle(), tenant_id="t1")
        assert decision.effect is Effect.ALLOW
        assert decision.allowed is True

    def test_missing_permission_denies(self):
        viewer = make_viewer(permissions=())
        decision = decide_access(make_request(viewer=viewer), PolicyBundle())
        assert decision.effect is Effect.DENY
        assert "lacks required permission" in " ".join(decision.reasons)

    def test_wildcard_permission_grants(self):
        viewer = make_viewer(permissions=("*",))
        decision = decide_access(make_request(viewer=viewer), PolicyBundle())
        assert decision.effect is Effect.ALLOW

    def test_derived_permission_string(self):
        request = make_request(resource=ResourceRef("table", "invoices"))
        assert request.permission == "read:table:invoices"

    def test_explicit_permission_wins(self):
        request = make_request(required_permission="execute:sql")
        assert request.permission == "execute:sql"

    def test_empty_explicit_permission_raises(self):
        request = make_request(required_permission="  ")
        with pytest.raises(ValueError, match="non-empty"):
            _ = request.permission

    def test_empty_viewer_identity_raises(self):
        with pytest.raises(ValueError, match="identity"):
            Viewer(user_id="")


# ---------------------------------------------------------------------------
# Deny-overrides precedence
# ---------------------------------------------------------------------------


class TestDenyOverrides:
    def test_abac_deny_overrides_rbac_allow(self):
        bundle = PolicyBundle(
            abac_policies=(
                abac_policy(name="block-finance", subject_attributes={"department": "finance"}),
            )
        )
        decision = decide_access(make_request(), bundle)
        assert decision.effect is Effect.DENY
        assert "abac deny: block-finance" in decision.reasons

    def test_abac_deny_overrides_cell_mask_and_classification_allow(self):
        bundle = PolicyBundle(
            abac_policies=(
                abac_policy(name="block", subject_attributes={"department": "finance"}),
            ),
            cell_policies=(cell_policy(name="mask-email", decision="mask"),),
            classifications=(classification(name="cls", level="internal"),),
        )
        request = make_request(viewer=make_viewer(clearances=("internal",)), columns=("email",))
        decision = decide_access(request, bundle)
        assert decision.effect is Effect.DENY

    def test_classification_deny_overrides_cell_mask(self):
        bundle = PolicyBundle(
            cell_policies=(cell_policy(name="mask-email", decision="mask"),),
            classifications=(classification(name="cls-conf", level="confidential"),),
        )
        decision = decide_access(make_request(columns=("email",)), bundle)
        assert decision.effect is Effect.DENY
        assert any("classification deny" in r for r in decision.reasons)

    def test_rbac_deny_overrides_abac_allow(self):
        bundle = PolicyBundle(abac_policies=(abac_policy(name="allow", decision="allow"),))
        viewer = make_viewer(permissions=())
        decision = decide_access(make_request(viewer=viewer), bundle)
        assert decision.effect is Effect.DENY

    def test_cell_deny_on_requested_column_denies_request(self):
        bundle = PolicyBundle(cell_policies=(cell_policy(name="deny-email", decision="deny"),))
        decision = decide_access(make_request(column="email"), bundle)
        assert decision.effect is Effect.DENY
        assert any("cell deny" in r for r in decision.reasons)

    def test_cell_deny_in_column_sweep_suppresses_cell_not_row(self):
        bundle = PolicyBundle(cell_policies=(cell_policy(name="deny-email", decision="deny"),))
        decision = decide_access(make_request(columns=("id", "email")), bundle)
        assert decision.effect is Effect.MASK
        directive = decision.directive_for("email")
        assert directive is not None and directive.effect is Effect.DENY
        assert decision.directive_for("id") is None


# ---------------------------------------------------------------------------
# Default deny (missing policy = DENY)
# ---------------------------------------------------------------------------


class TestDefaultDeny:
    def test_no_policies_and_no_permission_denies(self):
        decision = decide_access(make_request(viewer=make_viewer(permissions=())), PolicyBundle())
        assert decision.effect is Effect.DENY

    def test_non_matching_policies_do_not_grant(self):
        bundle = PolicyBundle(
            abac_policies=(
                abac_policy(name="other-team", subject_attributes={"department": "hr"}),
            ),
            cell_policies=(cell_policy(name="other-table", table_name="users"),),
            classifications=(classification(name="other-target", target_name="users"),),
        )
        decision = decide_access(make_request(viewer=make_viewer(permissions=())), bundle)
        assert decision.effect is Effect.DENY

    def test_unknown_classification_level_denies(self):
        bundle = PolicyBundle(classifications=(classification(level="topsecret"),))
        viewer = make_viewer(clearances=("restricted",))
        decision = decide_access(make_request(viewer=viewer), bundle)
        assert decision.effect is Effect.DENY

    @pytest.mark.django_db
    def test_load_policy_bundle_raises_on_store_failure(self, monkeypatch):
        from apps.governance.abac import ABACPolicy

        class ExplodingManager:
            def filter(self, **kwargs):
                raise OSError("policy store down")

        monkeypatch.setattr(ABACPolicy, "objects", ExplodingManager())
        with pytest.raises(PolicyStoreError) as excinfo:
            load_policy_bundle("t1")
        assert isinstance(excinfo.value.__cause__, OSError)

    @pytest.mark.django_db
    def test_gate_surfaces_policy_store_failure(self, monkeypatch):
        from apps.governance.abac import ABACPolicy

        class ExplodingManager:
            def filter(self, **kwargs):
                raise OSError("policy store down")

        monkeypatch.setattr(ABACPolicy, "objects", ExplodingManager())
        gate = EnforcementGate(tenant_id="t1", audit_sink=RecordingSink())
        with pytest.raises(PolicyStoreError):
            gate.decide(make_request())


# ---------------------------------------------------------------------------
# Cell security (row / column context)
# ---------------------------------------------------------------------------


class TestCellSecurity:
    def test_viewer_condition_scopes_policy(self):
        policy = cell_policy(viewer_condition={"roles": ["hr_admin"]}, decision="deny")
        evaluation = cell_evaluation((policy,), make_viewer(), "orders", "email", None)
        assert evaluation.effect is None  # policy does not apply to this viewer

    def test_row_condition_resolves_viewer_reference(self):
        policy = cell_policy(
            name="own-dept-allow",
            column_name="salary",
            row_condition={"department": "$viewer.department"},
            decision="allow",
        )
        catch_all = cell_policy(name="otherwise-mask", column_name="salary", decision="mask")
        viewer = make_viewer()
        own = cell_evaluation(
            (policy, catch_all), viewer, "orders", "salary", {"department": "finance"}
        )
        other = cell_evaluation(
            (policy, catch_all), viewer, "orders", "salary", {"department": "hr"}
        )
        assert own.effect is Effect.ALLOW
        assert other.effect is Effect.MASK
        assert other.mask.apply(150000) == "***"

    def test_first_matching_policy_wins(self):
        first = cell_policy(name="first", priority=1, decision="mask", mask_value="A")
        second = cell_policy(name="second", priority=2, decision="mask", mask_value="B")
        evaluation = cell_evaluation((first, second), make_viewer(), "orders", "email", None)
        assert evaluation.effect is Effect.MASK
        assert evaluation.policy_ref == "first"
        assert evaluation.mask.apply("x") == "A"

    def test_no_policy_is_not_applicable(self):
        evaluation = cell_evaluation((), make_viewer(), "orders", "email", None)
        assert evaluation.effect is None

    def test_row_conditioned_policy_deferred_without_row_context(self):
        policy = cell_policy(name="row-scoped", row_condition={"department": "hr"})
        evaluation = cell_evaluation((policy,), make_viewer(), "orders", "email", None)
        assert evaluation.effect is None  # enforced per row while rendering

    def test_unverifiable_row_condition_applies_protective_mask(self):
        policy = cell_policy(row_condition={"department": "$viewer.department"})
        evaluation = cell_evaluation((policy,), make_viewer(), "orders", "email", {"id": 1})
        assert evaluation.effect is Effect.MASK
        assert evaluation.mask.apply("secret") == "***"

    def test_unverifiable_row_condition_deny_nulls_cell(self):
        policy = cell_policy(row_condition={"department": "hr"}, decision="deny")
        evaluation = cell_evaluation((policy,), make_viewer(), "orders", "email", {"id": 1})
        assert evaluation.effect is Effect.DENY

    def test_unverifiable_allow_never_grants_raw(self):
        policy = cell_policy(row_condition={"department": "hr"}, decision="allow")
        evaluation = cell_evaluation((policy,), make_viewer(), "orders", "email", {"id": 1})
        assert evaluation.effect is Effect.MASK  # redacted, not raw

    def test_invalid_cell_decision_raises(self):
        policy = cell_policy(decision="maybe")
        with pytest.raises(ValueError):
            cell_evaluation((policy,), make_viewer(), "orders", "email", None)

    def test_mask_decision_carries_literal_mask(self):
        bundle = PolicyBundle(cell_policies=(cell_policy(mask_value="[classified]"),))
        decision = decide_access(make_request(columns=("email",)), bundle)
        assert decision.effect is Effect.MASK
        directive = decision.directive_for("email")
        assert directive is not None
        assert directive.mask.apply("a@b.c") == "[classified]"


# ---------------------------------------------------------------------------
# Classifications (CBAC + requires_masking)
# ---------------------------------------------------------------------------


class TestClassifications:
    def test_clearance_at_level_grants(self):
        bundle = PolicyBundle(classifications=(classification(level="confidential"),))
        viewer = make_viewer(clearances=("confidential",))
        assert decide_access(make_request(viewer=viewer), bundle).effect is Effect.ALLOW

    def test_higher_clearance_grants(self):
        bundle = PolicyBundle(classifications=(classification(level="confidential"),))
        viewer = make_viewer(clearances=("restricted",))
        assert decide_access(make_request(viewer=viewer), bundle).effect is Effect.ALLOW

    def test_lower_clearance_denies(self):
        bundle = PolicyBundle(classifications=(classification(level="confidential"),))
        viewer = make_viewer(clearances=("internal",))
        assert decide_access(make_request(viewer=viewer), bundle).effect is Effect.DENY

    def test_missing_clearance_denies(self):
        bundle = PolicyBundle(classifications=(classification(),))
        assert decide_access(make_request(), bundle).effect is Effect.DENY

    def test_star_clearance_grants(self):
        bundle = PolicyBundle(classifications=(classification(level="restricted"),))
        viewer = make_viewer(clearances=("*",))
        assert decide_access(make_request(viewer=viewer), bundle).effect is Effect.ALLOW

    def test_requires_masking_masks_all_columns(self):
        bundle = PolicyBundle(
            classifications=(classification(level="internal", requires_masking=True),)
        )
        viewer = make_viewer(clearances=("internal",))
        decision = decide_access(make_request(viewer=viewer, columns=("id", "total")), bundle)
        assert decision.effect is Effect.MASK
        assert decision.mask_all_columns is True

    def test_column_classification_emits_directive(self):
        bundle = PolicyBundle(
            classifications=(
                classification(target_type="column", target_name="email", requires_masking=True),
            )
        )
        viewer = make_viewer(clearances=("internal",))
        decision = decide_access(make_request(viewer=viewer, columns=("email",)), bundle)
        assert decision.effect is Effect.MASK
        directive = decision.directive_for("email")
        assert directive is not None and directive.effect is Effect.MASK
        assert redact_value("a@b.c", directive.mask) == "[REDACTED]"


# ---------------------------------------------------------------------------
# MASK redaction vocabulary
# ---------------------------------------------------------------------------


class TestMaskingRedaction:
    def test_unknown_mask_type_raises(self):
        with pytest.raises(ValueError, match="Unknown mask_type"):
            MaskSpec("scramble")

    def test_redact_and_null(self):
        assert MaskSpec("redact").apply("x") == "[REDACTED]"
        assert MaskSpec("null").apply("x") is None
        assert MaskSpec("null").apply(None) is None

    def test_hash_is_deterministic(self):
        spec = MaskSpec("hash")
        assert spec.apply("a@b.c") == spec.apply("a@b.c")
        assert spec.apply("a@b.c") != "a@b.c"
        assert len(spec.apply("a@b.c")) == 16

    def test_partial_mask(self):
        spec = MaskSpec("partial", {"show_first": 2, "show_last": 2, "mask_char": "#"})
        assert spec.apply("abcdef") == "ab##ef"

    def test_custom_template(self):
        assert MaskSpec("custom", {"template": "<hidden>"}).apply("secret") == "<hidden>"

    def test_bad_mask_config_raises(self):
        with pytest.raises(ValueError, match="show_first"):
            MaskSpec("partial", {"show_first": -1}).apply("abc")
        with pytest.raises(ValueError, match="mask_char"):
            MaskSpec("full", {"mask_char": "??"}).apply("abc")


# ---------------------------------------------------------------------------
# Structured audit
# ---------------------------------------------------------------------------


class TestAuditRecords:
    def test_decision_emits_audit_record(self):
        sink = RecordingSink()
        gate = EnforcementGate(tenant_id="t1", bundle=PolicyBundle(), audit_sink=sink)
        gate.decide(make_request())
        assert len(sink.records) == 1
        record = sink.records[0]
        assert record.actor == "u1"
        assert record.tenant_id == "t1"
        assert record.action == "read"
        assert record.resource_type == "table"
        assert record.resource_id == "orders"
        assert record.decision == "allow"
        assert record.outcome == "success"
        assert record.required_permission == "read:table:orders"
        assert record.permission_granted is True

    def test_denied_decision_is_audited(self):
        sink = RecordingSink()
        gate = EnforcementGate(tenant_id="t1", bundle=PolicyBundle(), audit_sink=sink)
        with pytest.raises(AccessDeniedError):
            gate.check(make_request(viewer=make_viewer(permissions=())))
        assert sink.records[0].decision == "deny"
        assert sink.records[0].outcome == "denied"
        assert sink.records[0].reasons

    def test_policy_refs_and_directives_are_recorded(self):
        sink = RecordingSink()
        gate = EnforcementGate(
            tenant_id="t1",
            bundle=PolicyBundle(cell_policies=(cell_policy(name="mask-email"),)),
            audit_sink=sink,
        )
        gate.decide(make_request(columns=("email",)))
        record = sink.records[0]
        assert "mask-email" in record.policy_refs
        assert record.column_directives[0]["column"] == "email"
        assert record.column_directives[0]["effect"] == "mask"

    def test_row_context_recorded_but_not_row_data(self):
        sink = RecordingSink()
        gate = EnforcementGate(tenant_id="t1", bundle=PolicyBundle(), audit_sink=sink)
        gate.decide(make_request(column="email", row={"salary": 123456}))
        record = sink.records[0]
        assert record.row_context is True
        assert record.column_context == "email"
        assert "salary" not in json.dumps(record.to_dict())

    def test_logging_sink_emits_machine_parseable_line(self):
        # voyant.audit is configured with propagate=False and its own handlers
        # (settings.py LOGGING) so audit lines cannot be lost to root config —
        # observe the logger directly instead of via root-level caplog.
        captured: list[logging.LogRecord] = []

        class _Capture(logging.Handler):
            def emit(self, record: logging.LogRecord) -> None:
                captured.append(record)

        handler = _Capture()
        audit_logger = logging.getLogger("voyant.audit")
        audit_logger.addHandler(handler)
        try:
            LoggingAuditSink().emit(
                AuditRecord.create(
                    actor="u1",
                    tenant_id="t1",
                    action="read",
                    resource_type="table",
                    resource_id="orders",
                    decision="allow",
                    outcome="success",
                )
            )
        finally:
            audit_logger.removeHandler(handler)
        messages = [r.getMessage() for r in captured if r.name == "voyant.audit"]
        assert messages and messages[0].startswith("access_decision ")
        parsed = json.loads(messages[0][len("access_decision ") :])
        assert parsed["actor"] == "u1"
        assert parsed["decision"] == "allow"

    def test_django_sink_failure_propagates(self, monkeypatch):
        from apps.core.models import AuditLog

        class ExplodingManager:
            def create(self, **kwargs):
                raise RuntimeError("audit table down")

        monkeypatch.setattr(AuditLog, "objects", ExplodingManager())
        record = AuditRecord.create(
            actor="u1",
            tenant_id="t1",
            action="read",
            resource_type="table",
            resource_id="orders",
            decision="allow",
            outcome="success",
        )
        with pytest.raises(RuntimeError, match="audit table down"):
            DjangoAuditSink().emit(record)


# ---------------------------------------------------------------------------
# Gate API
# ---------------------------------------------------------------------------


class TestGateAPI:
    def test_check_raises_access_denied_with_decision(self):
        gate = EnforcementGate(tenant_id="t1", bundle=PolicyBundle(), audit_sink=RecordingSink())
        with pytest.raises(AccessDeniedError) as excinfo:
            gate.check(make_request(viewer=make_viewer(permissions=())))
        assert excinfo.value.decision.effect is Effect.DENY
        assert excinfo.value.decision.audit is not None

    def test_check_returns_mask_decision(self):
        gate = EnforcementGate(
            tenant_id="t1",
            bundle=PolicyBundle(cell_policies=(cell_policy(),)),
            audit_sink=RecordingSink(),
        )
        decision = gate.check(make_request(columns=("email",)))
        assert decision.effect is Effect.MASK

    def test_resolve_cell_uses_bundle(self):
        gate = EnforcementGate(
            tenant_id="t1",
            bundle=PolicyBundle(cell_policies=(cell_policy(name="deny-email", decision="deny"),)),
            audit_sink=RecordingSink(),
        )
        evaluation = gate.resolve_cell(make_viewer(), "orders", "email", None)
        assert evaluation.effect is Effect.DENY
        assert evaluation.policy_ref == "deny-email"
        assert gate.cell_columns_for(("orders", "users")) == frozenset({"email"})

    def test_decide_access_is_pure_and_deterministic(self):
        bundle = PolicyBundle(cell_policies=(cell_policy(),))
        request = make_request(columns=("email",))
        fixed_now = datetime(2026, 12, 15, 12, 0, 0, tzinfo=UTC)
        first = decide_access(request, bundle, tenant_id="t1", now=fixed_now)
        second = decide_access(request, bundle, tenant_id="t1", now=fixed_now)
        assert first == second
        assert first.audit.timestamp == fixed_now.isoformat()
