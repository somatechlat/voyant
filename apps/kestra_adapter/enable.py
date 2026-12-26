"""Flip a Kestra trigger ONLY on a human-approved enable grant (PKG-Kestra-adapter).

The approval grant from ``apps.scraper.scheduler.service.is_enable_granted`` is
the one and only thing that enables a trigger (VOY-19-013 · AC-19-015):

* sync creates and updates flows disabled; this module is the single path that
  compiles the enabled flow variant, updates the flow and flips the trigger;
* the grant is checked BEFORE any engine write — a schedule without a
  human-decided, consumed, approved grant is refused fail-closed and the
  refusal writes a ``schedule.trigger_enable_denied`` denial receipt;
* the write is verified by reading the trigger state back from Kestra: the
  call succeeds only when BOTH ``disabled`` and ``sourceDisabled`` are false;
* the flip writes a ``schedule.trigger_enabled`` receipt with namespace, flow
  id and revision. Engine failures raise unchanged (no retry fallback).
"""

from __future__ import annotations

import logging
from typing import Any

from apps.core.config import get_settings
from apps.governance.models_receipts import Receipt
from apps.governance.receipts import ReceiptLedger

from .client import KestraClient
from .flows import (
    SCHEDULE_TRIGGER_ID,
    flow_yaml,
    namespace_for_tenant,
    scrape_flow_id,
    scrape_schedule_flow,
)
from .sync import sync_scrape_schedule

logger = logging.getLogger("voyant.kestra_adapter.enable")

__all__ = [
    "TriggerEnableError",
    "enable_trigger_from_grant",
    "trigger_enabled",
]


class TriggerEnableError(Exception):
    """The trigger could not be enabled — named reason, never silent."""

    def __init__(self, code: str, message: str, denial_receipt_id: str | None = None):
        self.code = code
        self.denial_receipt_id = denial_receipt_id
        super().__init__(message)


def _trigger_state(client: KestraClient, namespace: str, flow_id: str) -> dict[str, Any]:
    rows = client.search_triggers(namespace, flow_id=flow_id)
    matches = [
        row for row in rows if (row.get("state") or {}).get("triggerId") == SCHEDULE_TRIGGER_ID
    ]
    if len(matches) != 1:
        raise TriggerEnableError(
            "trigger_state_unreadable",
            f"expected 1 Kestra trigger {SCHEDULE_TRIGGER_ID} on "
            f"{namespace}.{flow_id}, found {len(matches)}",
        )
    state = matches[0].get("state") or {}
    api_disabled = state.get("disabled")
    source_disabled = state.get("sourceDisabled")
    if not isinstance(api_disabled, bool) or not isinstance(source_disabled, bool):
        raise TriggerEnableError(
            "trigger_state_unreadable",
            f"Kestra trigger {SCHEDULE_TRIGGER_ID} on {namespace}.{flow_id} carries "
            "no boolean disabled/sourceDisabled state",
        )
    return {"disabled": api_disabled, "sourceDisabled": source_disabled}


def trigger_enabled(client: KestraClient, namespace: str, flow_id: str) -> bool:
    """True only when both Kestra disable flags are false."""
    state = _trigger_state(client, namespace, flow_id)
    return not state["disabled"] and not state["sourceDisabled"]


def enable_trigger_from_grant(
    schedule: Any,
    client: KestraClient,
    *,
    callback_base_url: str | None = None,
    request_id: str = "",
    actor: str = "",
) -> dict[str, Any]:
    """Enable the Kestra trigger of ``schedule`` under its approval grant.

    Refuses with :class:`TriggerEnableError` (and a denial receipt) when the
    schedule does not hold a live human-decided grant. Raises client errors
    unchanged when the engine is unreachable or refuses the write.
    """
    from apps.scraper.scheduler.service import SYSTEM_ACTOR, is_enable_granted

    tenant_id = str(getattr(schedule, "tenant_id", ""))
    schedule_id = str(getattr(schedule, "id", ""))
    if not is_enable_granted(schedule):
        message = (
            "trigger enable refused: the schedule holds no live human-approved "
            "enable grant (VOY-19-013 — human-only, fail-closed)"
        )
        denial = ReceiptLedger.write(
            tenant_id,
            kind=Receipt.Kind.DENIAL,
            action="schedule.trigger_enable_denied",
            actor=SYSTEM_ACTOR,
            actor_lane=Receipt.Lane.SYSTEM,
            resource_type="ScrapeSchedule",
            resource_id=schedule_id,
            outcome=Receipt.Outcome.DENIED,
            request_id=request_id,
            details={
                "code": "enable_not_granted",
                "message": message,
                "enable_approval_id": getattr(schedule, "enable_approval_id", ""),
            },
        )
        logger.warning("Trigger enable refused: schedule=%s denial=%s", schedule_id, denial.id)
        raise TriggerEnableError("enable_not_granted", message, denial_receipt_id=str(denial.id))

    settings = get_settings()
    base = settings.kestra_callback_url if callback_base_url is None else callback_base_url
    flow = scrape_schedule_flow(schedule, callback_base_url=base, enabled=True)
    namespace = namespace_for_tenant(tenant_id)
    flow_id = scrape_flow_id(schedule)

    # A schedule that holds a grant but has no synced flow yet (row created
    # outside the API, or a previous sync failed) gets the disabled flow first;
    # the grant was verified above, so this is the single approved path.
    if client.find_flow(namespace, flow_id) is None:
        sync_scrape_schedule(schedule, client, callback_base_url=base)

    written = client.update_flow(namespace, flow_id, flow_yaml(flow))
    client.set_trigger_disabled(namespace, flow_id, SCHEDULE_TRIGGER_ID, disabled=False)
    if not trigger_enabled(client, namespace, flow_id):
        raise TriggerEnableError(
            "engine_state_mismatch",
            f"Kestra trigger {SCHEDULE_TRIGGER_ID} on {namespace}.{flow_id} is still "
            "disabled after the approved enable write",
        )

    # Publish is human-only: the grant path records the published flow version
    # (enabled variant) in the append-only version history.
    from .versions import record_flow_version

    record_flow_version(
        schedule,
        yaml_source=flow_yaml(flow),
        namespace=namespace,
        flow_id=flow_id,
        kestra_revision=written.get("revision"),
        enabled=True,
        published=True,
        actor=actor,
        approval_request_id=str(getattr(schedule, "enable_approval_id", "")),
    )

    receipt = ReceiptLedger.write(
        tenant_id,
        kind=Receipt.Kind.MUTATION,
        action="schedule.trigger_enabled",
        actor=SYSTEM_ACTOR,
        actor_lane=Receipt.Lane.SYSTEM,
        resource_type="ScrapeSchedule",
        resource_id=schedule_id,
        outcome=Receipt.Outcome.SUCCESS,
        before={"trigger_disabled": True},
        after={"trigger_disabled": False, "namespace": namespace, "flow_id": flow_id},
        request_id=request_id,
        details={
            "namespace": namespace,
            "flow_id": flow_id,
            "trigger_id": SCHEDULE_TRIGGER_ID,
            "revision": written.get("revision"),
            "approval_request_id": str(getattr(schedule, "enable_approval_id", "")),
        },
        undo={"undoable": False},
    )
    logger.info(
        "Kestra trigger enabled: schedule=%s flow=%s.%s revision=%s receipt=%s",
        schedule_id,
        namespace,
        flow_id,
        written.get("revision"),
        receipt.id,
    )
    return {
        "namespace": namespace,
        "flow_id": flow_id,
        "trigger_id": SCHEDULE_TRIGGER_ID,
        "revision": written.get("revision"),
        "trigger_enabled": True,
        "receipt_id": str(receipt.id),
    }
