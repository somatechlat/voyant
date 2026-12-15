"""
MLflow-Compatible API — Drop-in REST endpoints for MLflow Python client.

Provides /api/2.0/mlflow/* endpoints that mirror the MLflow Tracking Server
API surface, enabling `mlflow.set_tracking_uri("voyant")` compatibility.

Part of Voyant v4.0 Phase 3.

The endpoint functions and helpers were split into the ``mlflow_*`` sibling
modules; they are imported here (which registers every route on the shared
``mlflow_router``) and re-exported so all pre-split import paths keep
resolving exactly as before.
"""

from __future__ import annotations

import time  # noqa: F401
from datetime import UTC, datetime  # noqa: F401
from typing import Any  # noqa: F401

from django.db.models import Q  # noqa: F401
from ninja import Router  # noqa: F401
from ninja.errors import HttpError  # noqa: F401

from apps.core.middleware import get_tenant_id  # noqa: F401
from apps.core.security.auth import require_permission  # noqa: F401
from apps.ml_platform.mlflow_experiments import (  # noqa: F401
    mlflow_create_experiment,
    mlflow_delete_experiment,
    mlflow_get_experiment,
    mlflow_search_experiments,
    mlflow_update_experiment,
)
from apps.ml_platform.mlflow_helpers import (  # noqa: F401
    _experiment_to_mlflow,
    _mlflow_tags_to_dict,
    _model_version_brief,
    _model_version_to_mlflow,
    _now_ms,
    _parse_filter,
    _parse_run_filter,
    _registered_model_to_mlflow,
    _run_info_to_mlflow,
    _run_to_mlflow,
    _ts_ms,
)
from apps.ml_platform.mlflow_registry import (  # noqa: F401
    mlflow_create_model_version,
    mlflow_create_registered_model,
    mlflow_get_model_version,
    mlflow_get_registered_model,
    mlflow_search_registered_models,
    mlflow_update_model_version,
)
from apps.ml_platform.mlflow_router import mlflow_router  # noqa: F401
from apps.ml_platform.mlflow_runs import (  # noqa: F401
    mlflow_create_run,
    mlflow_delete_run,
    mlflow_get_run,
    mlflow_log_batch,
    mlflow_log_metric,
    mlflow_log_parameter,
    mlflow_search_runs,
    mlflow_update_run,
)
from apps.ml_platform.models import (  # noqa: F401
    Experiment,
    ModelVersion,
    RegisteredModel,
    Run,
)
