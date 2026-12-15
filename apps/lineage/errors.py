"""Fail-closed exception hierarchy for the computed lineage subsystem.

Every failure mode in apps.lineage raises one of these exceptions; nothing is
swallowed, masked, or degraded to a silent no-op. Callers decide how to react
(the REST layer maps them to HTTP statuses); the domain never guesses.
"""

from __future__ import annotations


class LineageError(Exception):
    """Base class for every computed-lineage failure."""


class InvalidLineageUrn(LineageError, ValueError):
    """A lineage URN is malformed or uses an unknown node kind."""


class InvalidLineageRequest(LineageError, ValueError):
    """A lineage operation was called with invalid parameters.

    Raised for empty input/output sets, self-edges, unknown edge types,
    unresolvable tenant identifiers and out-of-range traversal depths.
    """


class LineageNodeNotFound(LineageError, LookupError):
    """The requested node does not exist within the caller's tenant scope."""


class CrossTenantLineage(LineageError, PermissionError):
    """An edge was attempted between nodes belonging to different tenants."""


class LineageGraphTooLarge(LineageError):
    """A traversal exceeded the node budget and was aborted (fail-closed).

    Narrow the request with ``max_depth``; the budget protects the database
    from unbounded graph walks instead of returning a silently truncated graph.
    """
