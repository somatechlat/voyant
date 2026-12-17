"""Pure decision logic for the AEGIS enforcement gate.

One function per policy layer plus the deny-overrides combining in
:func:`decide_access`.  No I/O: policy objects are duck-typed and provided by
the caller (see ``enforcement_types.load_policy_bundle``), and the engines'
canonical condition matchers (``ABACEngine._matches_conditions``,
``CellSecurityEngine._matches_viewer`` / ``_matches_row``) are reused so the
gate cannot drift from them.  Everything is re-exported from
``apps.governance.enforcement``.

Fail-closed rules encoded here:

* a row-conditioned cell policy whose row context cannot verify its condition
  (the condition columns are not present in the row) applies its protective
  effect — DENY suppresses the cell, MASK redacts it, and ALLOW never grants a
  raw value it cannot justify;
* a row-conditioned cell policy with no row context at all (request-level
  check) is deferred to result rendering, where every row is evaluated;
* an unknown classification level is never granted, and an unknown cell
  decision raises.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from apps.governance.abac import ABACDecision, ABACEngine
from apps.governance.cell_security import CellAccessDecision, CellSecurityEngine
from apps.governance.enforcement_audit import AuditRecord
from apps.governance.enforcement_types import (
    _NO_GRANT_REASON,
    CLASSIFICATION_RANKS,
    AccessDecision,
    AccessRequest,
    CellEvaluation,
    ColumnDirective,
    Effect,
    PolicyBundle,
    Viewer,
)
from apps.governance.masking import MaskSpec

__all__ = [
    "cell_evaluation",
    "decide_access",
]


@dataclass(frozen=True)
class _LayerVerdict:
    layer: str
    effect: Effect | None  # None = layer has no opinion (not applicable)
    reason: str
    policy_ref: str | None = None


def _rbac_verdict(request: AccessRequest) -> _LayerVerdict:
    permission = request.permission
    if request.viewer.has_permission(permission):
        return _LayerVerdict("rbac", Effect.ALLOW, f"rbac grant: {permission}", permission)
    return _LayerVerdict(
        "rbac", Effect.DENY, f"rbac: viewer lacks required permission {permission!r}", permission
    )


def _abac_verdict(policies: Sequence[Any], request: AccessRequest) -> _LayerVerdict:
    if not policies:
        return _LayerVerdict("abac", None, "abac: no policies configured")
    subject = request.viewer.subject_attributes()
    resource = request.resource.as_attributes()
    environment = dict(request.environment)
    matched: list[str] = []
    for policy in policies:
        if not ABACEngine._matches_conditions(policy, subject, resource, environment):
            continue
        matched.append(policy.name)
        if policy.decision == ABACDecision.DENY:
            return _LayerVerdict("abac", Effect.DENY, f"abac deny: {policy.name}", policy.name)
    if matched:
        return _LayerVerdict("abac", Effect.ALLOW, f"abac allow: {', '.join(matched)}", matched[0])
    return _LayerVerdict("abac", None, "abac: no matching policy")


def _unverifiable_effect(policy: Any) -> CellEvaluation:
    """Protective outcome for a cell policy whose row condition cannot be verified."""
    decision = CellAccessDecision(policy.decision)
    if decision is CellAccessDecision.DENY:
        return CellEvaluation(
            Effect.DENY, policy_ref=policy.name, reason=f"cell deny: {policy.name}"
        )
    mask = (
        MaskSpec.literal(policy.mask_value) if decision is CellAccessDecision.MASK else MaskSpec()
    )
    return CellEvaluation(
        Effect.MASK, mask=mask, policy_ref=policy.name, reason=f"cell mask: {policy.name}"
    )


def cell_evaluation(
    policies: Sequence[Any],
    viewer: Viewer,
    table: str,
    column: str,
    row: Mapping[str, Any] | None,
) -> CellEvaluation:
    """Evaluate cell-security policies for one cell (first match wins), reusing
    :class:`CellSecurityEngine`'s canonical matchers so the two can never disagree.

    ``row`` is the row context (the projected result row while rendering, or a
    specific row for a cell-level request).  ``None`` means no row context: row
    conditions cannot be evaluated, so row-conditioned policies are deferred to
    rendering and only column-level policies take effect here.
    """
    subject = viewer.subject_attributes()
    row_data = dict(row) if row is not None else None
    for policy in policies:
        if policy.table_name != table or policy.column_name != column:
            continue
        if not CellSecurityEngine._matches_viewer(policy, subject):
            continue
        row_condition: dict[str, Any] = getattr(policy, "row_condition", None) or {}
        if row_data is None:
            if row_condition:
                continue  # row-scoped policy: enforced per row while rendering
        elif not all(key in row_data for key in row_condition):
            return _unverifiable_effect(policy)  # fail closed on unverifiable rows
        elif not CellSecurityEngine._matches_row(policy, subject, row_data):
            continue
        decision = CellAccessDecision(policy.decision)
        if decision is CellAccessDecision.DENY:
            return CellEvaluation(
                Effect.DENY, policy_ref=policy.name, reason=f"cell deny: {policy.name}"
            )
        if decision is CellAccessDecision.MASK:
            return CellEvaluation(
                Effect.MASK,
                mask=MaskSpec.literal(policy.mask_value),
                policy_ref=policy.name,
                reason=f"cell mask: {policy.name}",
            )
        return CellEvaluation(
            Effect.ALLOW, policy_ref=policy.name, reason=f"cell allow: {policy.name}"
        )
    return CellEvaluation(None)


def _cell_effects(
    policies: Sequence[Any], request: AccessRequest
) -> tuple[_LayerVerdict | None, tuple[ColumnDirective, ...]]:
    columns: list[str] = []
    if request.column is not None:
        columns.append(request.column)
    for col in request.columns:
        if col not in columns:
            columns.append(col)

    verdict: _LayerVerdict | None = None
    directives: list[ColumnDirective] = []
    for col in columns:
        evaluation = cell_evaluation(
            policies, request.viewer, request.resource.resource_id, col, request.row
        )
        if request.column == col and evaluation.effect is not None:
            verdict = _LayerVerdict(
                "cell_security", evaluation.effect, evaluation.reason, evaluation.policy_ref
            )
        if evaluation.effect in (Effect.MASK, Effect.DENY):
            directives.append(
                ColumnDirective(
                    column=col,
                    effect=evaluation.effect,
                    mask=evaluation.mask,
                    reason=evaluation.reason,
                    policy_ref=evaluation.policy_ref,
                )
            )
    return verdict, tuple(directives)


def _clearance_granted(held: Sequence[str], required: str) -> bool:
    """CBAC check: the viewer must hold *required* or a more restricted level.

    Clearance is never inferred; an unknown level is not granted (fail-closed)."""
    if "*" in held:
        return True
    required_rank = CLASSIFICATION_RANKS.get(required)
    if required_rank is None:
        return False
    return any(CLASSIFICATION_RANKS.get(level, -1) >= required_rank for level in held)


def _classification_effects(
    classifications: Sequence[Any], request: AccessRequest
) -> tuple[_LayerVerdict, tuple[ColumnDirective, ...], bool]:
    matched_refs: list[str] = []
    directives: list[ColumnDirective] = []
    mask_all_columns = False
    matched = False

    for classification in classifications:
        is_column_target = classification.target_type == "column"
        if is_column_target:
            if (
                classification.target_name != request.column
                and classification.target_name not in request.columns
            ):
                continue
        else:
            expected_type = "table" if classification.target_type == "table" else "object_type"
            if (
                request.resource.resource_type != expected_type
                or classification.target_name != request.resource.resource_id
            ):
                continue

        matched = True
        ref = f"{classification.target_type}:{classification.target_name}:{classification.level}"
        matched_refs.append(ref)
        if not _clearance_granted(request.viewer.clearances, classification.level):
            verdict = _LayerVerdict(
                "classification",
                Effect.DENY,
                f"classification deny: level {classification.level!r} on "
                f"{classification.target_name!r} not covered by viewer clearance",
                ref,
            )
            return verdict, (), False
        if classification.requires_masking:
            if is_column_target:
                directives.append(
                    ColumnDirective(
                        column=classification.target_name,
                        effect=Effect.MASK,
                        mask=MaskSpec("redact"),
                        reason=f"classification requires masking: {classification.name}",
                        policy_ref=ref,
                    )
                )
            else:
                mask_all_columns = True

    if not matched:
        return _LayerVerdict("classification", None, "classification: none applicable"), (), False
    verdict = _LayerVerdict(
        "classification",
        Effect.ALLOW,
        "classification: clearance verified",
        matched_refs[0],
    )
    return verdict, tuple(directives), mask_all_columns


def _merge_directives(
    cell_directives: tuple[ColumnDirective, ...],
    classification_directives: tuple[ColumnDirective, ...],
) -> tuple[ColumnDirective, ...]:
    """Merge directive families; cell-security is most specific and wins per column."""
    merged: dict[str, ColumnDirective] = {}
    for directive in classification_directives + cell_directives:
        merged.setdefault(directive.column, directive)
    return tuple(merged.values())


def decide_access(
    request: AccessRequest,
    bundle: PolicyBundle,
    *,
    tenant_id: str = "",
    now: datetime | None = None,
) -> AccessDecision:
    """Pure deny-overrides decision for *request* against *bundle*.

    No I/O: the caller provides the bundle and the decision carries its own
    audit record.  This is the testable core of the gate.
    """
    rbac = _rbac_verdict(request)
    abac = _abac_verdict(bundle.abac_policies, request)
    classification, cls_directives, mask_all = _classification_effects(
        bundle.classifications, request
    )
    cell, cell_directives = _cell_effects(bundle.cell_policies, request)

    verdicts = [v for v in (rbac, abac, classification, cell) if v is not None]
    reasons = [v.reason for v in verdicts if v.reason]
    directives = _merge_directives(cell_directives, cls_directives)
    policy_refs = [v.policy_ref for v in verdicts if v.policy_ref] + [
        d.policy_ref for d in directives if d.policy_ref
    ]

    if any(v.effect is Effect.DENY for v in verdicts):
        effect = Effect.DENY
    elif mask_all or directives:
        effect = Effect.MASK
    elif any(v.effect is Effect.ALLOW for v in verdicts):
        effect = Effect.ALLOW
    else:
        effect = Effect.DENY
        reasons.append(_NO_GRANT_REASON)

    record = AuditRecord.create(
        actor=request.viewer.user_id,
        tenant_id=tenant_id,
        action=request.action.value,
        resource_type=request.resource.resource_type,
        resource_id=request.resource.resource_id,
        decision=effect.value,
        outcome="denied" if effect is Effect.DENY else "success",
        required_permission=request.permission,
        permission_granted=rbac.effect is Effect.ALLOW,
        reasons=reasons,
        policy_refs=policy_refs,
        column_directives=[d.as_dict() for d in directives],
        column_context=request.column,
        row_context=request.row is not None,
        timestamp=now,
    )
    return AccessDecision(
        effect=effect,
        reasons=tuple(reasons),
        policy_refs=tuple(policy_refs),
        column_directives=directives,
        mask_all_columns=mask_all,
        audit=record,
    )
