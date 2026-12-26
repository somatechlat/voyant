"""Kestra REST client — the ONE way the Voyant API talks to the adopted engine.

PKG-Kestra-adapter (W2). Kestra (Apache-2.0, pinned ``kestra/kestra:v2.1.2``) is
the single scheduled-job execution engine behind the Voyant API
(docs/architecture/2026-12-16-SYSTEM-ARCHITECTURE.md §7.4).

Fail-closed rules (VOY-ARCH-LAW-00):

* an unset URL, user, password or tenant is a configuration error at
  construction — nothing connects with a guessed credential;
* an unreachable engine raises :class:`KestraUnavailable`;
* any non-2xx answer raises :class:`KestraAPIError` with status and body;
* there is no retry fallback and no second engine path.

The only non-raising lookup is :meth:`KestraClient.find_flow`: a 404 is the
honest "flow does not exist yet" answer used by sync. Every other failure
still raises.
"""

from __future__ import annotations

from typing import Any

import httpx

from apps.core.config import get_settings

__all__ = [
    "OSS_TENANT",
    "KestraAPIError",
    "KestraClient",
    "KestraConfigError",
    "KestraError",
    "KestraUnavailable",
]

#: Open-source Kestra runs one tenant; the REST path still carries its name.
OSS_TENANT = "main"

_YAML_CONTENT_TYPE = "application/x-yaml"


class KestraError(Exception):
    """Base class for every Kestra adapter failure (named, never silent)."""


class KestraConfigError(KestraError):
    """The adapter is not configured (URL / credential / tenant missing)."""


class KestraUnavailable(KestraError):
    """The Kestra engine cannot be reached over HTTP."""


class KestraAPIError(KestraError):
    """Kestra answered with a non-2xx HTTP status."""

    def __init__(self, method: str, path: str, status_code: int, body: str) -> None:
        self.method = method
        self.path = path
        self.status_code = status_code
        self.body = body
        super().__init__(f"Kestra {method} {path} returned HTTP {status_code}: {body[:500]}")


class KestraClient:
    """Thin, fail-loud REST client for the Kestra open-source API (v2.1).

    Arguments default to the typed settings (``KESTRA_URL``, ``KESTRA_USER``,
    ``KESTRA_PASSWORD``, ``KESTRA_TENANT``). Pass them explicitly only in tests
    that must be independent of the settings cache.
    """

    def __init__(
        self,
        *,
        base_url: str | None = None,
        username: str | None = None,
        password: str | None = None,
        tenant: str | None = None,
        timeout: float = 20.0,
    ) -> None:
        settings = get_settings()
        resolved_base = settings.kestra_url if base_url is None else base_url
        resolved_user = settings.kestra_user if username is None else username
        resolved_password = settings.kestra_password if password is None else password
        resolved_tenant = settings.kestra_tenant if tenant is None else tenant

        if not resolved_base.strip():
            raise KestraConfigError(
                "KESTRA_URL is not set — refusing to talk to an unconfigured engine"
            )
        if not resolved_user.strip():
            raise KestraConfigError("KESTRA_USER is not set — refusing basic auth")
        if not resolved_password:
            raise KestraConfigError("KESTRA_PASSWORD is not set — refusing basic auth")
        if not resolved_tenant.strip():
            raise KestraConfigError("KESTRA_TENANT is empty — refusing an unnamed tenant")

        self.base_url = resolved_base.rstrip("/")
        self.tenant = resolved_tenant.strip()
        self._auth = (resolved_user, resolved_password)
        self._timeout = timeout

    # ── transport ────────────────────────────────────────────────────────

    def _request(
        self,
        method: str,
        path: str,
        *,
        content: str | None = None,
        content_type: str | None = None,
        json_body: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> httpx.Response:
        headers: dict[str, str] = {}
        if content_type is not None:
            headers["Content-Type"] = content_type
        try:
            with httpx.Client(timeout=self._timeout, auth=self._auth) as client:
                response = client.request(
                    method,
                    f"{self.base_url}{path}",
                    content=content,
                    json=json_body,
                    params=params,
                    headers=headers,
                )
        except httpx.RequestError as exc:
            raise KestraUnavailable(f"Kestra engine unreachable at {self.base_url}: {exc}") from exc
        if response.status_code < 200 or response.status_code >= 300:
            raise KestraAPIError(method, path, response.status_code, response.text)
        return response

    def _json(self, response: httpx.Response, *, context: str) -> dict[str, Any]:
        try:
            payload = response.json()
        except ValueError as exc:
            raise KestraError(
                f"Kestra returned a non-JSON answer for {context}: {response.text[:300]}"
            ) from exc
        if not isinstance(payload, dict):
            raise KestraError(
                f"Kestra returned an unexpected answer shape for {context}: "
                f"{type(payload).__name__}"
            )
        return payload

    def _results(self, response: httpx.Response, *, context: str) -> list[dict[str, Any]]:
        payload = self._json(response, context=context)
        results = payload.get("results")
        if not isinstance(results, list):
            raise KestraError(f"Kestra answer for {context} carries no results list")
        return results

    def _paginate(
        self,
        path: str,
        params: dict[str, Any],
        *,
        context: str,
        page_size: int = 200,
    ) -> list[dict[str, Any]]:
        """Collect every page of a Kestra search answer (fail loud on a gap)."""
        collected: list[dict[str, Any]] = []
        page = 1
        while True:
            query = dict(params)
            query["size"] = page_size
            query["page"] = page
            payload = self._json(self._request("GET", path, params=query), context=context)
            results = payload.get("results")
            total = payload.get("total")
            if not isinstance(results, list) or not isinstance(total, int):
                raise KestraError(f"Kestra answer for {context} carries no results/total")
            collected.extend(results)
            if len(collected) >= total:
                return collected
            if not results:
                raise KestraError(
                    f"Kestra {context} stopped at {len(collected)} of {total} rows "
                    f"(page {page} was empty) — refusing a partial list"
                )
            page += 1

    def _tenant_path(self) -> str:
        return f"/api/v1/{self.tenant}"

    # ── connectivity ─────────────────────────────────────────────────────

    def health(self) -> bool:
        """True when the engine answers an authenticated search request.

        This is a real authenticated API call (flows search, size 1), so it
        proves connectivity and credentials together. Any failure raises.
        """
        self._request(
            "GET",
            f"{self._tenant_path()}/flows/search",
            params={"size": 1},
        )
        return True

    # ── flows ────────────────────────────────────────────────────────────

    def create_flow(self, flow_yaml: str) -> dict[str, Any]:
        response = self._request(
            "POST",
            f"{self._tenant_path()}/flows",
            content=flow_yaml,
            content_type=_YAML_CONTENT_TYPE,
        )
        return self._json(response, context="create flow")

    def update_flow(self, namespace: str, flow_id: str, flow_yaml: str) -> dict[str, Any]:
        response = self._request(
            "PUT",
            f"{self._tenant_path()}/flows/{namespace}/{flow_id}",
            content=flow_yaml,
            content_type=_YAML_CONTENT_TYPE,
        )
        return self._json(response, context="update flow")

    def get_flow(self, namespace: str, flow_id: str) -> dict[str, Any]:
        response = self._request(
            "GET",
            f"{self._tenant_path()}/flows/{namespace}/{flow_id}",
        )
        return self._json(response, context="get flow")

    def get_flow_source(self, namespace: str, flow_id: str) -> str:
        response = self._request(
            "GET",
            f"{self._tenant_path()}/flows/{namespace}/{flow_id}",
            params={"source": "true"},
        )
        payload = self._json(response, context="get flow source")
        source = payload.get("source")
        if not isinstance(source, str):
            raise KestraError("Kestra flow answer carries no YAML source")
        return source

    def find_flow(self, namespace: str, flow_id: str) -> dict[str, Any] | None:
        """The flow, or ``None`` when Kestra answers 404 (not created yet)."""
        try:
            return self.get_flow(namespace, flow_id)
        except KestraAPIError as exc:
            if exc.status_code == 404:
                return None
            raise

    def delete_flow(self, namespace: str, flow_id: str) -> None:
        self._request(
            "DELETE",
            f"{self._tenant_path()}/flows/{namespace}/{flow_id}",
        )

    # ── triggers ─────────────────────────────────────────────────────────

    def search_triggers(
        self, namespace: str, *, flow_id: str | None = None
    ) -> list[dict[str, Any]]:
        """Triggers of one namespace (and flow) — filtered locally.

        Kestra 2.1's ``triggers/search`` returned every trigger regardless of
        the ``namespace``/``flowId`` query values in live probing, so the
        filter is applied here on the returned state rows.
        """
        rows = self._paginate(
            f"{self._tenant_path()}/triggers/search",
            {},
            context="search triggers",
        )
        selected: list[dict[str, Any]] = []
        for row in rows:
            state = row.get("state") or {}
            if state.get("namespace") != namespace:
                continue
            if flow_id is not None and state.get("flowId") != flow_id:
                continue
            selected.append(row)
        return selected

    def set_trigger_disabled(
        self,
        namespace: str,
        flow_id: str,
        trigger_id: str,
        *,
        disabled: bool,
    ) -> dict[str, Any]:
        """Flip one trigger's enabled state. Callers pass the approval verdict."""
        response = self._request(
            "PUT",
            f"{self._tenant_path()}/triggers/set-disabled",
            json_body={
                "namespace": namespace,
                "flowId": flow_id,
                "triggerId": trigger_id,
                "disabled": disabled,
                "recoverMissedSchedules": False,
            },
        )
        return self._json(response, context="set trigger disabled")

    # ── executions ───────────────────────────────────────────────────────

    def list_executions(
        self, namespace: str, flow_id: str, *, size: int = 100
    ) -> list[dict[str, Any]]:
        return self._paginate(
            f"{self._tenant_path()}/executions",
            {"namespace": namespace, "flowId": flow_id},
            context="list executions",
            page_size=size,
        )

    def get_execution(self, execution_id: str) -> dict[str, Any]:
        """One execution with its full ``taskRunList`` (attempts, outputs)."""
        response = self._request(
            "GET",
            f"{self._tenant_path()}/executions/{execution_id}",
        )
        return self._json(response, context="get execution")
