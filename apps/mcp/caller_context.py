"""Current MCP caller context for tools that run behind the polyglot gate.

The gateway binds the resolved :class:`apps.mcp.gateway_identity.Caller` for
the duration of one tool handler. A tool that needs the caller's roles and
subject (for example an export tool that must run the shared export gate) reads
the bound caller here. Outside the gateway the value is ``None`` and callers
must fail closed.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any

__all__ = ["current_caller", "use_caller"]

_CURRENT_CALLER: ContextVar[Any] = ContextVar("voyant_mcp_caller", default=None)


@contextmanager
def use_caller(caller: Any) -> Iterator[None]:
    """Bind one resolved caller for the duration of a tool handler."""
    token = _CURRENT_CALLER.set(caller)
    try:
        yield
    finally:
        _CURRENT_CALLER.reset(token)


def current_caller() -> Any:
    """The caller bound for the running tool handler, or ``None``."""
    return _CURRENT_CALLER.get()
