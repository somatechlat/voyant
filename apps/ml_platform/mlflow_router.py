"""Shared Django Ninja router for the MLflow-compatible API.

``mlflow_router`` lives here so the ``mlflow_*`` endpoint modules can
register routes without a circular import of
:mod:`apps.ml_platform.mlflow_api`. The router is re-exported unchanged
from ``apps.ml_platform.mlflow_api`` under its original name.
"""

from ninja import Router

mlflow_router = Router(tags=["mlflow-compat"])
