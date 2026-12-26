"""Kestra adapter — the adopted execution engine behind the Voyant API (PKG-Kestra-adapter).

Kestra (Apache-2.0, pinned ``kestra/kestra:v2.1.2``) is the ONE scheduled-job
execution engine (docs/architecture/2026-12-16-SYSTEM-ARCHITECTURE.md §7.4;
docs/design/research/competitive/vendor/kestra-adoption-study.md).

Modules:

* :mod:`apps.kestra_adapter.client` — REST client. Fails loud on an unreachable
  engine or a non-2xx answer. No retry fallback, no second engine.
* :mod:`apps.kestra_adapter.flows` — compile a stored ``ScrapeSchedule`` to a
  Kestra flow YAML that is ``disabled: true`` at flow and trigger level.
* :mod:`apps.kestra_adapter.sync` — create/update flows in Kestra. Sync never
  enables a trigger; only a human-approved enable grant flips it.
* :mod:`apps.kestra_adapter.enable` — the grant-gated trigger flip (compiles
  the enabled flow variant, flips the trigger, reads state back, receipts).
"""

from __future__ import annotations

from .client import (
    OSS_TENANT,
    KestraAPIError,
    KestraClient,
    KestraConfigError,
    KestraError,
    KestraUnavailable,
)
from .enable import TriggerEnableError, enable_trigger_from_grant, trigger_enabled
from .flows import (
    FlowCompileError,
    flow_yaml,
    namespace_for_tenant,
    scrape_flow_id,
    scrape_schedule_flow,
)
from .sync import sync_scrape_schedule

__all__ = [
    "OSS_TENANT",
    "FlowCompileError",
    "TriggerEnableError",
    "enable_trigger_from_grant",
    "trigger_enabled",
    "KestraAPIError",
    "KestraClient",
    "KestraConfigError",
    "KestraError",
    "KestraUnavailable",
    "flow_yaml",
    "namespace_for_tenant",
    "scrape_flow_id",
    "scrape_schedule_flow",
    "sync_scrape_schedule",
]
