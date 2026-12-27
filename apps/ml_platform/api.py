"""ML Platform API — REST endpoints for experiments, models, and serving.

The endpoint functions were split into the ``api_*.py`` sibling modules;
they are imported here (which registers every route on the shared
``ml_router``) and re-exported so all pre-split import paths keep resolving
exactly as before.
"""

from __future__ import annotations

import json  # noqa: F401
import logging
from typing import Any  # noqa: F401

from ninja import Router  # noqa: F401
from ninja.errors import HttpError  # noqa: F401

from apps.core.middleware import get_tenant_id  # noqa: F401
from apps.core.security.auth import (  # noqa: F401
    get_current_user,
    require_permission,
)
from apps.ml_platform.api_agents import (  # noqa: F401
    create_agent,
    create_evaluation,
    delete_agent,
    get_agent,
    list_agents,
    list_evaluations,
    run_evaluation,
    update_agent,
)
from apps.ml_platform.api_bindings import (  # noqa: F401
    apply_rebind_endpoint,
    create_binding_endpoint,
    get_binding,
    list_binding_values,
    list_bindings,
    materialize_binding_endpoint,
    rebind_binding_endpoint,
    undo_binding_endpoint,
)
from apps.ml_platform.api_experiments import (  # noqa: F401
    create_experiment,
    create_run,
    get_experiment,
    list_experiments,
    update_run_metrics,
)
from apps.ml_platform.api_predict import (  # noqa: F401
    get_deployment_metrics,
    predict,
    predict_batch,
    rollback_deployment,
)
from apps.ml_platform.api_registry import (  # noqa: F401
    _get_latest_stage,
    create_model_version,
    get_model,
    list_models,
    register_model,
    transition_stage,
)
from apps.ml_platform.api_router import ml_router  # noqa: F401
from apps.ml_platform.api_serving import (  # noqa: F401
    create_endpoint,
    deploy_model,
    get_endpoint_metrics,
    list_endpoints,
    list_experiment_runs,
    list_model_versions,
)
from apps.ml_platform.models import (  # noqa: F401
    Experiment,
    ModelEndpoint,
    ModelVersion,
    RegisteredModel,
    Run,
    ServingMetric,
)

logger = logging.getLogger(__name__)
