"""
Alerting Rules Engine for Voyant.

Provides a rule-based alerting system that evaluates conditions against
Prometheus metrics and application events, fires notifications through
configurable channels, and exposes API endpoints for rule management
and notification tracking.
"""

from __future__ import annotations

from apps.core.alerting_api import get_alerting_router  # noqa: F401
from apps.core.alerting_engine import AlertEngine  # noqa: F401
from apps.core.alerting_models import (  # noqa: F401
    AlertNotification,
    AlertRule,
)
