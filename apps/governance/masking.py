"""Masking vocabulary shared by policy decisions and query engines.

A :class:`MaskSpec` is the single redaction spec carried by AEGIS policy
decisions (``apps.governance.enforcement``) and applied by the governed query
engines (``apps.core.lib.duckdb_governance``).  Keeping one implementation
guarantees that "MASK" means exactly the same transformation no matter which
engine enforces it.

Fail-closed contract: an unknown ``mask_type`` or a malformed ``mask_config``
raises :class:`ValueError` — a value is never returned unmasked because a mask
could not be understood.

GOV-F-004 / GOV-F-007 / GOV-F-011
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

__all__ = [
    "MASK_REDACTED",
    "MASK_TYPES",
    "MaskSpec",
    "redact_value",
]

#: Placeholder returned by the ``redact`` mask type.
MASK_REDACTED = "[REDACTED]"

#: Every mask type understood by :func:`redact_value`.
MASK_TYPES = frozenset({"null", "redact", "hash", "full", "partial", "custom"})


@dataclass(frozen=True)
class MaskSpec:
    """A redaction specification: a mask type plus its configuration.

    Parameters
    ----------
    mask_type:
        One of :data:`MASK_TYPES`.
    mask_config:
        Type-specific configuration, e.g. ``{"show_first": 2, "show_last": 4,
        "mask_char": "*"}`` for ``partial`` or ``{"template": "***"}`` for
        ``custom``.
    """

    mask_type: str = "redact"
    mask_config: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.mask_type not in MASK_TYPES:
            raise ValueError(
                f"Unknown mask_type {self.mask_type!r}; expected one of "
                f"{sorted(MASK_TYPES)}. Refusing to guess a redaction strategy."
            )

    @classmethod
    def from_policy(cls, mask_type: str, mask_config: Mapping[str, Any] | None) -> MaskSpec:
        """Build a spec from a governance policy's ``mask_type``/``mask_config``."""
        return cls(mask_type=mask_type, mask_config=dict(mask_config or {}))

    @classmethod
    def literal(cls, value: str) -> MaskSpec:
        """Build a spec that replaces the value with *value* (cell-policy masks)."""
        return cls(mask_type="custom", mask_config={"template": value})

    def apply(self, value: Any) -> Any:
        """Apply this spec to a single cell value."""
        return redact_value(value, self)


def redact_value(value: Any, spec: MaskSpec) -> Any:
    """Apply *spec* to *value*.

    ``None`` always stays ``None`` (there is nothing to redact).  Unknown mask
    types cannot occur — :class:`MaskSpec` validates at construction — but if a
    spec is forged without validation the value raises instead of leaking.
    """
    if value is None:
        return None

    mask_type = spec.mask_type
    config = dict(spec.mask_config)
    str_val = str(value)

    if mask_type == "null":
        return None
    if mask_type == "redact":
        return MASK_REDACTED
    if mask_type == "hash":
        return hashlib.sha256(str_val.encode()).hexdigest()[:16]
    if mask_type == "full":
        mask_char = _single_char(config.get("mask_char", "*"), "mask_char")
        return mask_char * min(len(str_val), 8)
    if mask_type == "partial":
        show_first = _non_negative_int(config.get("show_first", 2), "show_first")
        show_last = _non_negative_int(config.get("show_last", 4), "show_last")
        mask_char = _single_char(config.get("mask_char", "*"), "mask_char")
        if len(str_val) <= show_first + show_last:
            return mask_char * len(str_val)
        prefix = str_val[:show_first]
        suffix = str_val[-show_last:] if show_last > 0 else ""
        masked_len = len(str_val) - show_first - show_last
        return f"{prefix}{mask_char * masked_len}{suffix}"
    if mask_type == "custom":
        template = config.get("template", "***")
        if not isinstance(template, str):
            raise ValueError(
                f"custom mask template must be a string, got {type(template).__name__}"
            )
        return template

    raise ValueError(f"Unknown mask_type {mask_type!r}; refusing to return the raw value.")


def _non_negative_int(value: Any, name: str) -> int:
    """Validate that a mask config counter is a non-negative int (no coercion)."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"mask config {name!r} must be a non-negative int, got {value!r}")
    return value


def _single_char(value: Any, name: str) -> str:
    """Validate that a mask character config is exactly one character."""
    if not isinstance(value, str) or len(value) != 1:
        raise ValueError(f"mask config {name!r} must be a single character, got {value!r}")
    return value
