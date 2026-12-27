"""HTTP glue for the single export gate (Phase 1.6 · VOY-F-086).

Every REST export or download route calls :func:`authorize_request_download`
so the shared export decision (``authorize_download``) runs and writes its
receipt, and a denial becomes a 403 with the refusal code.
"""

from __future__ import annotations

from ninja.errors import HttpError

from apps.governance.export_service import ExportDenied, authorize_download

__all__ = ["authorize_request_download", "principal_from_request"]


def principal_from_request(request) -> tuple[list[str], str]:
    """The authenticated caller's roles and actor id from the request."""
    auth = getattr(request, "auth", None)
    return list(getattr(auth, "roles", None) or []), str(getattr(auth, "user_id", "") or "")


def authorize_request_download(
    request, tenant_id: str, *, resource_type: str, resource_id: str
) -> None:
    """Run the export gate for one REST export/download; deny with 403."""
    roles, actor = principal_from_request(request)
    try:
        authorize_download(
            tenant_id,
            resource_type=resource_type,
            resource_id=resource_id,
            actor=actor,
            roles=roles,
        )
    except ExportDenied as exc:
        raise HttpError(403, f"{exc.code}: {exc}") from exc
