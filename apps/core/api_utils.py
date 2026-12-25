import logging
from typing import Any

from asgiref.sync import async_to_sync
from ninja.errors import HttpError

from admin.common.messages import get_message
from apps.core.lib.policy import (
    SomaContextError,
    SomaPolicyDenied,
    SomaPolicyUnavailable,
    enforce_policy,
)
from apps.core.security.auth import get_current_user

logger = logging.getLogger(__name__)


def run_async(func, *args, **kwargs):
    """Run an async function from a sync context."""
    return async_to_sync(func)(*args, **kwargs)


def auth_guard(request):
    """
    Enforce authentication on every guarded endpoint, in every environment.

    VOY-ARCH-LAW-00 (lane P0-E2, lead-ruled adjudication (a)): the local-mode
    bypass that returned ``True`` — a fabricated "authenticated" principal —
    whenever ``env == "local"`` and no token was presented is deleted with NO
    replacement. A guarded endpoint is authenticated by a real RS256 token
    (``validate_token``) or it is refused with the named reason; there is no
    auth-disabled mode and no fabricated identity on any path.

    Returns:
        User: the authenticated principal (never ``True``, never a stand-in).

    Raises:
        HttpError 401/403: Missing, invalid, expired or cross-realm token, or
            a denied role/permission — the named refusal from
            :func:`apps.core.security.auth.get_current_user`.
    """
    return get_current_user(request)


def apply_policy(action: str, prompt: str, metadata: dict[str, Any]) -> None:
    """
    A wrapper to enforce policy checks for an action.

    Raises:
        HttpError: With status 400, 403, or 503 depending on the policy outcome.
    """
    try:
        run_async(enforce_policy, action, prompt, metadata)
    except SomaContextError as exc:
        raise HttpError(400, get_message("ERR_POLICY_INVALID", error=str(exc))) from exc
    except SomaPolicyDenied as exc:
        raise HttpError(
            403,
            exc.details or {"reason": get_message("ERR_POLICY_DENIED")},  # type: ignore[arg-type]
        ) from exc
    except SomaPolicyUnavailable as exc:
        raise HttpError(503, get_message("ERR_POLICY_UNAVAILABLE", error=str(exc))) from exc
