"""Sync stored schedules to Kestra — every write lands disabled.

Rules (VOY-19-013 · PLAN-GOV-02 · Kestra study §6):

* a sync creates or updates the flow; the compiled artifact carries
  ``disabled: true`` at flow level and on the Schedule trigger;
* the trigger is also flipped to disabled through the API, so an out-of-band
  enable cannot survive a sync;
* sync NEVER enables a trigger. Enabling is the human-approved grant path and
  lands with the atomic-flip slice of PKG-Kestra-adapter;
* the result is an honest record of what happened in the engine: action,
  namespace, flow id, revision and the trigger state read back from Kestra.
"""

from __future__ import annotations

from typing import Any

from apps.core.config import get_settings

from .client import KestraClient
from .flows import SCHEDULE_TRIGGER_ID, flow_yaml, scrape_schedule_flow

__all__ = ["sync_scrape_schedule"]


def _trigger_disabled_state(
    client: KestraClient, namespace: str, flow_id: str, trigger_id: str
) -> bool:
    """Read the trigger's effective disabled state back from Kestra.

    Kestra carries two flags: ``disabled`` (the API toggle) and
    ``sourceDisabled`` (the YAML ``disabled: true``). The trigger is safely
    disabled when EITHER flag is true; an absent or non-boolean flag is a named
    error, never guessed.
    """
    rows = client.search_triggers(namespace, flow_id=flow_id)
    matches = [row for row in rows if (row.get("state") or {}).get("triggerId") == trigger_id]
    if len(matches) != 1:
        raise ValueError(
            f"expected 1 Kestra trigger {trigger_id} on {namespace}.{flow_id}, found {len(matches)}"
        )
    state = matches[0].get("state") or {}
    api_disabled = state.get("disabled")
    source_disabled = state.get("sourceDisabled")
    if not isinstance(api_disabled, bool) or not isinstance(source_disabled, bool):
        raise ValueError(
            f"Kestra trigger {trigger_id} on {namespace}.{flow_id} carries no "
            "boolean disabled/sourceDisabled state"
        )
    return api_disabled or source_disabled


def sync_scrape_schedule(
    schedule: Any,
    client: KestraClient,
    *,
    callback_base_url: str | None = None,
    actor: str = "",
) -> dict[str, Any]:
    """Create or update the Kestra flow for ``schedule``; always disabled.

    Raises every client error unchanged (engine unreachable, non-2xx, bad
    flow YAML) — a failed sync is visible, never quiet.
    """
    settings = get_settings()
    base = settings.kestra_callback_url if callback_base_url is None else callback_base_url
    flow = scrape_schedule_flow(schedule, callback_base_url=base)
    yaml_source = flow_yaml(flow)
    namespace = flow["namespace"]
    flow_id = flow["id"]

    existing = client.find_flow(namespace, flow_id)
    if existing is None:
        written = client.create_flow(yaml_source)
        action = "created"
    else:
        written = client.update_flow(namespace, flow_id, yaml_source)
        action = "updated"

    client.set_trigger_disabled(namespace, flow_id, SCHEDULE_TRIGGER_ID, disabled=True)
    disabled = _trigger_disabled_state(client, namespace, flow_id, SCHEDULE_TRIGGER_ID)
    if disabled is not True:
        raise ValueError(
            f"Kestra trigger {SCHEDULE_TRIGGER_ID} on {namespace}.{flow_id} is not "
            "disabled after sync — refusing to report a safe state"
        )

    from .versions import record_flow_version

    version = record_flow_version(
        schedule,
        yaml_source=yaml_source,
        namespace=namespace,
        flow_id=flow_id,
        kestra_revision=written.get("revision"),
        enabled=False,
        published=False,
        actor=actor,
    )
    return {
        "action": action,
        "namespace": namespace,
        "flow_id": flow_id,
        "revision": written.get("revision"),
        "trigger_disabled": disabled,
        "flow_version_seq": version.seq if version is not None else None,
    }
