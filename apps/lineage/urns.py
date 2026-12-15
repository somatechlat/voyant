"""URN identity for computed lineage nodes.

Every lineage node is identified by a URN of the form ``<kind>:<identifier>``
where ``<kind>`` is one of :data:`NODE_KINDS` (dataset, object, action, app —
the four Palantir lineage surfaces from V4.1 deep-dive Part D) and
``<identifier>`` is a path-safe, non-empty token. The kind prefix is
authoritative: node type is always derived from the URN, never declared
separately, so identity and type can never drift apart.

Examples::

    dataset:postgres:crm/public.orders   ->  kind "dataset"
    object:Order                          ->  kind "object"
    action:order_enrichment               ->  kind "action"
    app:sales-dashboard                   ->  kind "app"

This module is dependency-free (no Django imports) so URN validation can run
anywhere, including inside model ``save()`` without circular imports.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from apps.lineage.errors import InvalidLineageRequest, InvalidLineageUrn

#: The four supported node kinds. Must stay identical to the values of
#: ``apps.lineage.models.LineageNode.NodeType`` (asserted by unit tests).
NODE_KINDS: tuple[str, ...] = ("dataset", "object", "action", "app")

MAX_URN_LENGTH = 512
MAX_NAME_LENGTH = 512

# Path-safe identifier: letters, digits, underscore, dot, colon, dash. No
# slashes or whitespace so a URN is always usable as a single URL path segment.
_IDENTIFIER_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9._:-]*$")


def parse_urn(urn: str) -> tuple[str, str]:
    """Parse ``urn`` into its ``(kind, identifier)`` pair.

    Args:
        urn: Candidate URN such as ``"dataset:crm.orders"``.

    Returns:
        The ``(kind, identifier)`` pair.

    Raises:
        InvalidLineageUrn: If the URN is not a string, empty, too long, has no
            kind prefix, uses an unknown kind, or has a non path-safe identifier.
    """
    if not isinstance(urn, str) or not urn:
        raise InvalidLineageUrn("lineage URN must be a non-empty string")
    if len(urn) > MAX_URN_LENGTH:
        raise InvalidLineageUrn(
            f"lineage URN exceeds {MAX_URN_LENGTH} characters: {urn[:64]!r}..."
        )
    kind, sep, identifier = urn.partition(":")
    if not sep:
        raise InvalidLineageUrn(
            f"lineage URN {urn!r} must have the form '<kind>:<identifier>' "
            f"with kind one of {NODE_KINDS}"
        )
    if kind not in NODE_KINDS:
        raise InvalidLineageUrn(
            f"lineage URN {urn!r} has unknown kind {kind!r}; expected one of {NODE_KINDS}"
        )
    if not _IDENTIFIER_RE.match(identifier):
        raise InvalidLineageUrn(
            f"lineage URN {urn!r} has an invalid identifier {identifier!r}: use letters, "
            "digits, '_', '.', ':' and '-' only (no slashes or whitespace)"
        )
    return kind, identifier


def urn_kind(urn: str) -> str:
    """Return the node kind of ``urn`` (see :func:`parse_urn`)."""
    kind, _ = parse_urn(urn)
    return kind


@dataclass(frozen=True)
class NodeSpec:
    """A node identity plus optional descriptive fields used when upserting.

    ``urn`` is the identity (see :func:`parse_urn`); ``name``, ``description``
    and ``metadata`` describe it. A missing ``name`` means "derive it from the
    URN identifier"; a missing/empty ``description`` means "leave unchanged".
    """

    urn: str
    name: str | None = None
    description: str = ""
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        parse_urn(self.urn)
        if self.name is not None:
            if not isinstance(self.name, str) or not self.name:
                raise InvalidLineageRequest(
                    f"node spec name for {self.urn!r} must be a non-empty string or None"
                )
            if len(self.name) > MAX_NAME_LENGTH:
                raise InvalidLineageRequest(
                    f"node spec name for {self.urn!r} exceeds {MAX_NAME_LENGTH} characters"
                )
        if not isinstance(self.description, str):
            raise InvalidLineageRequest(
                f"node spec description for {self.urn!r} must be a string"
            )
        if not isinstance(self.metadata, Mapping):
            raise InvalidLineageRequest(
                f"node spec metadata for {self.urn!r} must be a mapping"
            )

    @property
    def kind(self) -> str:
        """Node kind parsed from the URN."""
        return urn_kind(self.urn)

    @property
    def identifier(self) -> str:
        """Identifier part of the URN (after the kind prefix)."""
        return parse_urn(self.urn)[1]

    @classmethod
    def coerce(cls, value: NodeSpec | str) -> NodeSpec:
        """Normalize a bare URN string or an existing spec into a ``NodeSpec``.

        Raises:
            InvalidLineageRequest: If ``value`` is neither a URN string nor a NodeSpec.
        """
        if isinstance(value, NodeSpec):
            return value
        if isinstance(value, str):
            return cls(urn=value)
        raise InvalidLineageRequest(
            f"lineage node references must be URN strings or NodeSpec, got {type(value).__name__}"
        )

    @classmethod
    def coerce_many(cls, values: NodeSpec | str | Sequence[NodeSpec | str]) -> list[NodeSpec]:
        """Normalize one-or-many node references into a list of NodeSpec."""
        if isinstance(values, (str, NodeSpec)):
            return [cls.coerce(values)]
        if isinstance(values, Sequence):
            return [cls.coerce(value) for value in values]
        raise InvalidLineageRequest(
            "lineage node collections must be a sequence of URN strings/NodeSpec, "
            f"got {type(values).__name__}"
        )
