"""SDK resource namespaces: ontology and scraper."""

from __future__ import annotations

from typing import Any

from .client_base import _Resource

# ===================================================================
# Ontology
# ===================================================================


class OntologyResource(_Resource):
    """Manage the type system: object types, properties, links, actions, functions."""

    # Object Types
    def list_types(self, *, limit: int = 100) -> list[dict]:
        return self._client._get("/v1/ontology/types", params={"limit": limit})

    def get_type(self, type_id: str) -> dict:
        return self._client._get(f"/v1/ontology/types/{type_id}")

    def create_type(
        self, *, name: str, description: str = "", properties: list[dict] | None = None
    ) -> dict:
        body: dict[str, Any] = {"name": name, "description": description}
        if properties:
            body["properties"] = properties
        return self._client._post("/v1/ontology/types", json=body)

    def update_type(self, type_id: str, **kwargs: Any) -> dict:
        return self._client._put(f"/v1/ontology/types/{type_id}", json=kwargs)

    def delete_type(self, type_id: str) -> dict:
        return self._client._delete(f"/v1/ontology/types/{type_id}")

    # Objects
    def list_objects(self, *, type_id: str | None = None, limit: int = 100) -> list[dict]:
        params: dict[str, Any] = {"limit": limit}
        if type_id:
            params["object_type_id"] = type_id
        return self._client._get("/v1/ontology/objects", params=params)

    def get_object(self, object_id: str) -> dict:
        return self._client._get(f"/v1/ontology/objects/{object_id}")

    def create_object(self, *, object_type_id: str, properties: dict | None = None) -> dict:
        body: dict[str, Any] = {"object_type_id": object_type_id}
        if properties:
            body["properties"] = properties
        return self._client._post("/v1/ontology/objects", json=body)

    def update_object(self, object_id: str, **kwargs: Any) -> dict:
        return self._client._put(f"/v1/ontology/objects/{object_id}", json=kwargs)

    def delete_object(self, object_id: str) -> dict:
        return self._client._delete(f"/v1/ontology/objects/{object_id}")

    def batch_create(self, *, object_type_id: str, items: list[dict]) -> dict:
        return self._client._post(
            "/v1/ontology/objects/batch",
            json={"object_type_id": object_type_id, "items": items},
        )

    def upsert_object(self, *, object_type_id: str, properties: dict) -> dict:
        return self._client._post(
            "/v1/ontology/objects/upsert",
            json={"object_type_id": object_type_id, "properties": properties},
        )

    def traverse(
        self, object_id: str, *, depth: int = 2, link_types: list[str] | None = None
    ) -> dict:
        body: dict[str, Any] = {"depth": depth}
        if link_types:
            body["link_types"] = link_types
        return self._client._post(f"/v1/ontology/objects/{object_id}/traverse", json=body)

    # Links
    def list_links(self, *, limit: int = 100) -> list[dict]:
        return self._client._get("/v1/ontology/links", params={"limit": limit})

    def create_link(
        self,
        *,
        link_type_id: str,
        source_object_id: str,
        target_object_id: str,
        properties: dict | None = None,
    ) -> dict:
        body: dict[str, Any] = {
            "link_type_id": link_type_id,
            "source_object_id": source_object_id,
            "target_object_id": target_object_id,
        }
        if properties:
            body["properties"] = properties
        return self._client._post("/v1/ontology/links", json=body)

    def delete_link(self, link_id: str) -> dict:
        return self._client._delete(f"/v1/ontology/links/{link_id}")

    # Link Types
    def list_link_types(self, *, limit: int = 100) -> list[dict]:
        return self._client._get("/v1/ontology/link-types", params={"limit": limit})

    def create_link_type(
        self,
        *,
        name: str,
        source_object_type_id: str,
        target_object_type_id: str,
        cardinality: str = "one_to_many",
        description: str = "",
    ) -> dict:
        return self._client._post(
            "/v1/ontology/link-types",
            json={
                "name": name,
                "source_object_type_id": source_object_type_id,
                "target_object_type_id": target_object_type_id,
                "cardinality": cardinality,
                "description": description,
            },
        )

    # Actions
    def list_actions(self, *, limit: int = 100) -> list[dict]:
        return self._client._get("/v1/ontology/actions", params={"limit": limit})

    def create_action(self, *, name: str, description: str = "", **kwargs: Any) -> dict:
        body: dict[str, Any] = {"name": name, "description": description, **kwargs}
        return self._client._post("/v1/ontology/actions", json=body)

    # Functions
    def list_functions(self, *, limit: int = 100) -> list[dict]:
        return self._client._get("/v1/ontology/functions", params={"limit": limit})

    def create_function(self, *, name: str, description: str = "", **kwargs: Any) -> dict:
        body: dict[str, Any] = {"name": name, "description": description, **kwargs}
        return self._client._post("/v1/ontology/functions", json=body)

    # Interfaces
    def list_interfaces(self, *, limit: int = 100) -> list[dict]:
        return self._client._get("/v1/ontology/interfaces", params={"limit": limit})

    def create_interface(self, *, name: str, description: str = "", **kwargs: Any) -> dict:
        body: dict[str, Any] = {"name": name, "description": description, **kwargs}
        return self._client._post("/v1/ontology/interfaces", json=body)


# ===================================================================
# Scraper
# ===================================================================


class ScraperResource(_Resource):
    """Web scraping operations: fetch, extract, OCR, PDF, transcription."""

    def start_scrape(
        self,
        *,
        urls: list[str],
        selectors: dict | None = None,
        options: dict | None = None,
    ) -> dict:
        """Start a new web scraping job."""
        body: dict[str, Any] = {"urls": urls}
        if selectors:
            body["selectors"] = selectors
        if options:
            body["options"] = options
        return self._client._post("/v1/scrape/start", json=body)

    def get_status(self, job_id: str) -> dict:
        """Get scrape job status."""
        return self._client._get(f"/v1/scrape/status/{job_id}")

    def get_result(self, job_id: str) -> dict:
        """Get scrape job results and artifacts."""
        return self._client._get(f"/v1/scrape/result/{job_id}")

    def cancel_scrape(self, job_id: str) -> dict:
        """Cancel a scrape job."""
        return self._client._post("/v1/scrape/cancel", json={"job_id": job_id})

    def get_metrics(self, job_id: str) -> dict:
        """Get scrape job metrics."""
        return self._client._get(f"/v1/scrape/metrics/{job_id}")

    def fetch(
        self,
        *,
        url: str,
        engine: str = "playwright",
        wait_for: str | None = None,
        scroll: bool = False,
        timeout: int = 30,
        wait_until: str | None = None,
        settle_ms: int | None = None,
        block_resources: bool | None = None,
        capture_json: bool = False,
    ) -> dict:
        """Fetch a single web page."""
        body: dict[str, Any] = {"url": url, "engine": engine, "scroll": scroll, "timeout": timeout}
        if wait_for:
            body["wait_for"] = wait_for
        if wait_until:
            body["wait_until"] = wait_until
        if settle_ms is not None:
            body["settle_ms"] = settle_ms
        if block_resources is not None:
            body["block_resources"] = block_resources
        if capture_json:
            body["capture_json"] = capture_json
        return self._client._post("/v1/scrape/fetch", json=body)

    def extract(self, *, html: str, selectors: dict[str, Any]) -> dict:
        """Extract data from HTML using CSS/XPath selectors."""
        return self._client._post("/v1/scrape/extract", json={"html": html, "selectors": selectors})

    def ocr(self, *, image_url: str, language: str = "spa+eng") -> dict:
        """Run OCR on an image."""
        return self._client._post(
            "/v1/scrape/ocr", json={"image_url": image_url, "language": language}
        )

    def parse_pdf(self, *, pdf_url: str, extract_tables: bool = False) -> dict:
        """Parse a PDF document."""
        return self._client._post(
            "/v1/scrape/parse_pdf",
            json={"pdf_url": pdf_url, "extract_tables": extract_tables},
        )

    def transcribe(self, *, media_url: str, language: str = "es") -> dict:
        """Transcribe audio/media."""
        return self._client._post(
            "/v1/scrape/transcribe",
            json={"media_url": media_url, "language": language},
        )

    def deep_archive(
        self,
        *,
        url: str,
        target_dir: str,
        interaction_selectors: list[str] | None = None,
        download_patterns: list[str] | None = None,
        wait_settle_ms: int = 2000,
        timeout_ms: int = 60000,
    ) -> dict:
        """Deep archival scrape with interaction and download patterns."""
        body: dict[str, Any] = {
            "url": url,
            "target_dir": target_dir,
            "wait_settle_ms": wait_settle_ms,
            "timeout_ms": timeout_ms,
        }
        if interaction_selectors:
            body["interaction_selectors"] = interaction_selectors
        if download_patterns:
            body["download_patterns"] = download_patterns
        return self._client._post("/v1/scrape/deep_archive", json=body)

    def health(self) -> dict:
        """Scraper health check."""
        return self._client._get("/v1/scrape/health")

    # v2 Scraper resources
    def list_workflows(self, *, limit: int = 100) -> list[dict]:
        return self._client._get("/v1/scraper/v2/workflows", params={"limit": limit})

    def list_proxies(self, *, limit: int = 100) -> list[dict]:
        return self._client._get("/v1/scraper/v2/proxies", params={"limit": limit})

    def list_schedules(self, *, limit: int = 100) -> list[dict]:
        return self._client._get("/v1/scraper/v2/schedules", params={"limit": limit})

    def list_runs(self, *, task_id: str | None = None, limit: int = 100) -> list[dict]:
        params: dict[str, Any] = {"limit": limit}
        if task_id:
            params["task_id"] = task_id
        return self._client._get("/v1/scraper/v2/runs", params=params)

    def list_fingerprints(self, *, limit: int = 100) -> list[dict]:
        return self._client._get("/v1/scraper/v2/fingerprints", params={"limit": limit})

    def generate_fingerprint(self) -> dict:
        return self._client._post("/v1/scraper/v2/fingerprints/generate")
