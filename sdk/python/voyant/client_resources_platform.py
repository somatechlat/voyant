"""SDK resource namespaces: ml, governance, auth, search, intent, capsules, discovery, admin."""

from __future__ import annotations

from typing import Any

from .client_base import _Resource

# ===================================================================
# ML Platform
# ===================================================================


class MLResource(_Resource):
    """ML platform: models, experiments, agents, endpoints."""

    def list_models(self, *, limit: int = 100) -> list[dict]:
        return self._client._get("/v1/ml/models", params={"limit": limit})

    def get_model(self, model_id: str) -> dict:
        return self._client._get(f"/v1/ml/models/{model_id}")

    def create_model(self, *, name: str, description: str = "", **kwargs: Any) -> dict:
        body: dict[str, Any] = {"name": name, "description": description, **kwargs}
        return self._client._post("/v1/ml/models", json=body)

    def create_model_version(self, model_id: str, **kwargs: Any) -> dict:
        return self._client._post(f"/v1/ml/models/{model_id}/versions", json=kwargs)

    def set_model_stage(self, version_id: str, stage: str) -> dict:
        return self._client._put(f"/v1/ml/model-versions/{version_id}/stage", json={"stage": stage})

    def list_experiments(self, *, limit: int = 100) -> list[dict]:
        return self._client._get("/v1/ml/experiments", params={"limit": limit})

    def get_experiment(self, experiment_id: str) -> dict:
        return self._client._get(f"/v1/ml/experiments/{experiment_id}")

    def create_experiment(self, *, name: str, **kwargs: Any) -> dict:
        body: dict[str, Any] = {"name": name, **kwargs}
        return self._client._post("/v1/ml/experiments", json=body)

    def create_run(self, experiment_id: str, **kwargs: Any) -> dict:
        return self._client._post(f"/v1/ml/experiments/{experiment_id}/runs", json=kwargs)

    def log_metrics(self, run_id: str, metrics: dict) -> dict:
        return self._client._put(f"/v1/ml/runs/{run_id}/metrics", json=metrics)

    def list_agents(self, *, limit: int = 100) -> list[dict]:
        return self._client._get("/v1/ml/agents", params={"limit": limit})

    def get_agent(self, agent_id: str) -> dict:
        return self._client._get(f"/v1/ml/agents/{agent_id}")

    def create_agent(self, *, name: str, **kwargs: Any) -> dict:
        body: dict[str, Any] = {"name": name, **kwargs}
        return self._client._post("/v1/ml/agents", json=body)

    def update_agent(self, agent_id: str, **kwargs: Any) -> dict:
        return self._client._put(f"/v1/ml/agents/{agent_id}", json=kwargs)

    def delete_agent(self, agent_id: str) -> dict:
        return self._client._delete(f"/v1/ml/agents/{agent_id}")

    def list_endpoints(self, *, limit: int = 100) -> list[dict]:
        return self._client._get("/v1/ml/endpoints", params={"limit": limit})

    def create_endpoint(self, **kwargs: Any) -> dict:
        return self._client._post("/v1/ml/endpoints", json=kwargs)


# ===================================================================
# Governance
# ===================================================================


class GovernanceResource(_Resource):
    """Data governance: lineage, schemas, quotas, policies, classifications."""

    def search(self, query: str, *, limit: int = 20) -> list[dict]:
        """Search governed datasets."""
        return self._client._get("/v1/governance/search", params={"q": query, "limit": limit})

    def lineage(self, urn: str) -> dict:
        """Get data lineage graph for a dataset URN."""
        return self._client._get(f"/v1/governance/lineage/{urn}")

    def schema(self, urn: str) -> dict:
        """Get schema for a dataset URN."""
        return self._client._get(f"/v1/governance/schema/{urn}")

    def list_classifications(self) -> list[dict]:
        return self._client._get("/v1/governance/classifications")

    def create_classification(self, **kwargs: Any) -> dict:
        return self._client._post("/v1/governance/classifications", json=kwargs)

    def list_column_masks(self) -> list[dict]:
        return self._client._get("/v1/governance/column-masks")

    def create_column_mask(self, **kwargs: Any) -> dict:
        return self._client._post("/v1/governance/column-masks", json=kwargs)

    def list_row_security_policies(self) -> list[dict]:
        return self._client._get("/v1/governance/row-security-policies")

    def create_row_security_policy(self, **kwargs: Any) -> dict:
        return self._client._post("/v1/governance/row-security-policies", json=kwargs)

    def quota_tiers(self) -> list[dict]:
        return self._client._get("/v1/governance/quotas/tiers")

    def quota_usage(self) -> dict:
        return self._client._get("/v1/governance/quotas/usage")

    def quota_limits(self) -> dict:
        return self._client._get("/v1/governance/quotas/limits")

    def set_quota_tier(self, *, tenant_id: str, tier: str) -> dict:
        return self._client._post(
            "/v1/governance/quotas/set-tier",
            json={"tenant_id": tenant_id, "tier": tier},
        )


# ===================================================================
# Auth
# ===================================================================


class AuthResource(_Resource):
    """Authentication: login, logout, refresh, current user."""

    def login(self, *, username: str, password: str) -> dict:
        """Authenticate and get tokens."""
        return self._client._post(
            "/v1/auth/login",
            json={"username": username, "password": password},
        )

    def logout(self) -> dict:
        """Invalidate current session."""
        return self._client._post("/v1/auth/logout")

    def refresh(self, refresh_token: str) -> dict:
        """Refresh an access token."""
        return self._client._post("/v1/auth/refresh", json={"refresh_token": refresh_token})

    def me(self) -> dict:
        """Get current user info."""
        return self._client._get("/v1/auth/me")

    def token(self, **kwargs: Any) -> dict:
        """Get a token (OAuth2-compatible)."""
        return self._client._post("/v1/auth/token", json=kwargs)


# ===================================================================
# Search (Vector / Full-Text)
# ===================================================================


class SearchResource(_Resource):
    """Vector and full-text search."""

    def index(self, *, text: str, item_id: str | None = None, metadata: dict | None = None) -> dict:
        body: dict[str, Any] = {"text": text}
        if item_id:
            body["item_id"] = item_id
        if metadata:
            body["metadata"] = metadata
        return self._client._post("/v1/search/index", json=body)

    def query(self, *, query: str, limit: int = 10, **kwargs: Any) -> dict:
        body: dict[str, Any] = {"query": query, "limit": limit, **kwargs}
        return self._client._post("/v1/search/query", json=body)

    def get_item(self, item_id: str) -> dict:
        return self._client._get(f"/v1/search/{item_id}")

    def delete_item(self, item_id: str) -> dict:
        return self._client._delete(f"/v1/search/{item_id}")


# ===================================================================
# Intent Engine
# ===================================================================


class IntentResource(_Resource):
    """Natural language intent engine."""

    def query(self, *, text: str, context: dict | None = None) -> dict:
        body: dict[str, Any] = {"text": text}
        if context:
            body["context"] = context
        return self._client._post("/v1/intent/intent/query", json=body)

    def execute(self, *, text: str, context: dict | None = None) -> dict:
        body: dict[str, Any] = {"text": text}
        if context:
            body["context"] = context
        return self._client._post("/v1/intent/intent/execute", json=body)

    def config(self) -> dict:
        return self._client._get("/v1/intent/intent/config")

    def update_config(self, **kwargs: Any) -> dict:
        return self._client._put("/v1/intent/intent/config", json=kwargs)

    def cache_stats(self) -> dict:
        return self._client._get("/v1/intent/intent/cache/stats")

    def cache_clear(self) -> dict:
        return self._client._post("/v1/intent/intent/cache/clear")


# ===================================================================
# Capsules
# ===================================================================


class CapsulesResource(_Resource):
    """Intelligence Recipes / Capsules lifecycle."""

    def registry(self) -> list[dict]:
        return self._client._get("/v1/capsules/registry")

    def get_capsule(self, capsule_id: str) -> dict:
        return self._client._get(f"/v1/capsules/registry/{capsule_id}")

    def create(self, *, name: str, **kwargs: Any) -> dict:
        body: dict[str, Any] = {"name": name, **kwargs}
        return self._client._post("/v1/capsules/create", json=body)

    def install(self, *, capsule_id: str, parameter_overrides: dict | None = None) -> dict:
        body: dict[str, Any] = {"capsule_id": capsule_id}
        if parameter_overrides:
            body["parameter_overrides"] = parameter_overrides
        return self._client._post("/v1/capsules/install", json=body)

    def installed(self) -> list[dict]:
        return self._client._get("/v1/capsules/installed")

    def run(self, *, installation_id: str, parameter_values: dict | None = None) -> dict:
        body: dict[str, Any] = {"installation_id": installation_id}
        if parameter_values:
            body["parameter_values"] = parameter_values
        return self._client._post("/v1/capsules/run", json=body)

    def uninstall(self, installation_id: str) -> dict:
        return self._client._delete(f"/v1/capsules/installed/{installation_id}")


# ===================================================================
# Discovery
# ===================================================================


class DiscoveryResource(_Resource):
    """Service discovery and scanning."""

    def list_services(self) -> list[dict]:
        return self._client._get("/v1/discovery/services")

    def get_service(self, name: str) -> dict:
        return self._client._get(f"/v1/discovery/services/{name}")

    def create_service(self, **kwargs: Any) -> dict:
        return self._client._post("/v1/discovery/services", json=kwargs)

    def scan(self, **kwargs: Any) -> dict:
        return self._client._post("/v1/discovery/scan", json=kwargs)


# ===================================================================
# Admin
# ===================================================================


class AdminResource(_Resource):
    """Admin panel: dashboard, settings, audit, tenants."""

    def dashboard(self) -> dict:
        return self._client._get("/v1/admin/dashboard")

    def list_tenants(self) -> list[dict]:
        return self._client._get("/v1/admin/tenants")

    def settings(self) -> dict:
        return self._client._get("/v1/admin/settings")

    def update_setting(self, key: str, value: Any) -> dict:
        return self._client._put(f"/v1/admin/settings/{key}", json={"value": value})

    def audit_log(self, *, limit: int = 50) -> list[dict]:
        return self._client._get("/v1/admin/audit", params={"limit": limit})

    def list_admin_jobs(self, *, limit: int = 50) -> list[dict]:
        return self._client._get("/v1/admin/jobs", params={"limit": limit})

    def get_admin_job(self, job_id: str) -> dict:
        return self._client._get(f"/v1/admin/jobs/{job_id}")

    def cancel_admin_job(self, job_id: str) -> dict:
        return self._client._post(f"/v1/admin/jobs/{job_id}/cancel")

    def sql_execute(self, sql: str) -> dict:
        return self._client._post("/v1/admin/sql/execute", json={"sql": sql})

    def sql_tables(self) -> list[dict]:
        return self._client._get("/v1/admin/sql/tables")
