"""SDK resource namespaces: sources, jobs, artifacts, and SQL."""

from __future__ import annotations

from typing import Any

from .client_base import _Resource

# ===================================================================
# Sources
# ===================================================================


class SourcesResource(_Resource):
    """Manage data sources (connectors)."""

    def list(self, *, limit: int = 100, offset: int = 0) -> list[dict]:
        """List all data sources."""
        return self._client._get("/v1/sources", params={"limit": limit, "offset": offset})

    def get(self, source_id: str) -> dict:
        """Get a single source by ID."""
        return self._client._get(f"/v1/sources/{source_id}")

    def create(
        self,
        *,
        name: str,
        source_type: str,
        connection_config: dict,
        credentials: dict | None = None,
        sync_schedule: str | None = None,
    ) -> dict:
        """Create a new data source."""
        body: dict[str, Any] = {
            "name": name,
            "source_type": source_type,
            "connection_config": connection_config,
        }
        if credentials:
            body["credentials"] = credentials
        if sync_schedule:
            body["sync_schedule"] = sync_schedule
        return self._client._post("/v1/sources", json=body)

    def update(self, source_id: str, **kwargs: Any) -> dict:
        """Update an existing source."""
        return self._client._put(f"/v1/sources/{source_id}", json=kwargs)

    def delete(self, source_id: str) -> dict:
        """Delete a source."""
        return self._client._delete(f"/v1/sources/{source_id}")

    def discover(self, hint: str) -> dict:
        """Discover source type from a hint string."""
        return self._client._post("/v1/sources/discover", json={"hint": hint})

    def connect(
        self,
        *,
        source_id: str,
        source_definition_id: str,
        connection_config: dict,
        destination_config: dict | None = None,
    ) -> dict:
        """Provision an Airbyte source connector."""
        body: dict[str, Any] = {
            "source_id": source_id,
            "source_definition_id": source_definition_id,
            "connection_config": connection_config,
        }
        if destination_config:
            body["destination_config"] = destination_config
        return self._client._post("/v1/ingestion/connect", json=body)


# ===================================================================
# Jobs
# ===================================================================


class JobsResource(_Resource):
    """Manage async data jobs (ingest, profile, quality, analyze)."""

    def list(
        self,
        *,
        status: str | None = None,
        job_type: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict]:
        """List jobs with optional filters."""
        params: dict[str, Any] = {"limit": limit, "offset": offset}
        if status:
            params["status"] = status
        if job_type:
            params["job_type"] = job_type
        return self._client._get("/v1/jobs", params=params)

    def get(self, job_id: str) -> dict:
        """Get job details."""
        return self._client._get(f"/v1/jobs/{job_id}")

    def cancel(self, job_id: str) -> dict:
        """Cancel a running job."""
        return self._client._post(f"/v1/jobs/{job_id}/cancel")

    def ingest(
        self, *, source_id: str, tables: list[str] | None = None, mode: str = "full"
    ) -> dict:
        """Start a data ingestion job."""
        body: dict[str, Any] = {"source_id": source_id, "mode": mode}
        if tables:
            body["tables"] = tables
        return self._client._post("/v1/jobs/ingest", json=body)

    def profile(
        self, *, source_id: str, table: str | None = None, sample_size: int = 10000
    ) -> dict:
        """Run data profiling."""
        body: dict[str, Any] = {"source_id": source_id, "sample_size": sample_size}
        if table:
            body["table"] = table
        return self._client._post("/v1/jobs/profile", json=body)

    def quality(
        self, *, source_id: str, table: str | None = None, checks: list[str] | None = None
    ) -> dict:
        """Run data quality checks."""
        body: dict[str, Any] = {"source_id": source_id}
        if table:
            body["table"] = table
        if checks:
            body["checks"] = checks
        return self._client._post("/v1/jobs/quality", json=body)

    def analyze(
        self,
        *,
        source_id: str | None = None,
        table: str | None = None,
        tables: list[str] | None = None,
        analyzers: list[str] | None = None,
        kpis: list[dict] | None = None,
        sample_size: int = 10000,
        profile: bool = True,
        run_analyzers: bool = True,
        generate_artifacts: bool = True,
    ) -> dict:
        """Run a full analysis job."""
        body: dict[str, Any] = {
            "sample_size": sample_size,
            "profile": profile,
            "run_analyzers": run_analyzers,
            "generate_artifacts": generate_artifacts,
        }
        if source_id:
            body["source_id"] = source_id
        if table:
            body["table"] = table
        if tables:
            body["tables"] = tables
        if analyzers:
            body["analyzers"] = analyzers
        if kpis:
            body["kpis"] = kpis
        return self._client._post("/v1/analyze", json=body)


# ===================================================================
# Artifacts
# ===================================================================


class ArtifactsResource(_Resource):
    """Retrieve job artifacts."""

    def list(self, job_id: str) -> list[dict]:
        """List artifacts for a job."""
        return self._client._get(f"/v1/artifacts/{job_id}")

    def download(self, job_id: str, artifact_type: str) -> bytes:
        """Download an artifact as raw bytes."""
        resp = self._client._http.get(
            f"{self._client._base_url}/v1/artifacts/{job_id}/{artifact_type}/download",
            headers=self._client._headers(),
        )
        resp.raise_for_status()
        return resp.content


# ===================================================================
# SQL
# ===================================================================


class SQLResource(_Resource):
    """Execute SQL queries and explore tables."""

    def tables(self) -> list[dict]:
        """List available tables."""
        return self._client._get("/v1/sql/tables")

    def columns(self, table: str) -> list[dict]:
        """List columns for a table."""
        return self._client._get(f"/v1/sql/tables/{table}/columns")

    def query(self, sql: str, *, limit: int = 1000) -> dict:
        """Execute a SQL query."""
        return self._client._post("/v1/sql/query", json={"sql": sql, "limit": limit})
