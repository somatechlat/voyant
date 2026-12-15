"""ODL error types — fail-closed diagnostics with JSON-pointer locations.

Every ODL failure surfaces as an exception carrying actionable context:
a JSON-pointer-like location within the document, the source line/column
when available, a human message and a remediation hint. Nothing is ever
swallowed or downgraded to a warning.

Error hierarchy:

* :class:`OdlError`             — base class for every ODL failure.
* :class:`OdlParseError`        — the source is not valid ODL YAML syntax.
* :class:`OdlValidationError`   — the document is syntactically fine but
  violates the ODL v1 schema; carries **all** violations, not just the first.
* :class:`OdlApplyError`        — the runtime store is in a state that makes
  applying a (valid) package impossible or ambiguous.
* :class:`OdlExportError`       — runtime rows cannot be represented as ODL.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

_PREFIX = "ODL"


@dataclass(frozen=True)
class ErrorDetail:
    """A single schema violation with its exact location in the document.

    ``pointer`` is a JSON-pointer-style path into the document (for example
    ``/object_types/2/properties/0/type``). ``line``/``column`` are 1-based
    source coordinates resolved from the YAML node marks, when the offending
    node exists in the source.
    """

    pointer: str
    message: str
    remediation: str = ""
    line: int | None = None
    column: int | None = None

    def format(self) -> str:
        """Render one violation as a single actionable line."""
        loc = f"line {self.line}" if self.line is not None else "unknown line"
        if self.column is not None:
            loc += f", col {self.column}"
        text = f"[{loc}] {self.pointer}: {self.message}"
        if self.remediation:
            text += f" — remediation: {self.remediation}"
        return text


class OdlError(Exception):
    """Base class for every ODL failure."""


class OdlParseError(OdlError):
    """Raised when ODL source is not a single valid YAML mapping document."""

    def __init__(
        self,
        message: str,
        *,
        filename: str = "<string>",
        line: int | None = None,
        column: int | None = None,
        context: str = "",
        remediation: str = "",
    ) -> None:
        self.message = message
        self.filename = filename
        self.line = line
        self.column = column
        self.context = context
        self.remediation = remediation
        loc = f"line {line}" if line is not None else "unknown line"
        if column is not None:
            loc += f", col {column}"
        text = f"{_PREFIX} parse error in {filename} ({loc}): {message}"
        if context:
            text += f"\n  context: {context}"
        if remediation:
            text += f"\n  remediation: {remediation}"
        super().__init__(text)


class OdlValidationError(OdlError):
    """Raised when a parsed document violates the ODL v1 schema.

    Carries **all** violations so authors can fix a document in one pass.
    """

    def __init__(
        self,
        errors: Sequence[ErrorDetail],
        *,
        filename: str = "<string>",
    ) -> None:
        self.errors: tuple[ErrorDetail, ...] = tuple(errors)
        self.filename = filename
        if not self.errors:
            raise ValueError("OdlValidationError requires at least one error")
        rendered = "\n  ".join(detail.format() for detail in self.errors)
        super().__init__(
            f"{_PREFIX} validation failed in {filename} "
            f"with {len(self.errors)} error(s):\n  {rendered}"
        )


class OdlApplyError(OdlError):
    """Raised when a valid package cannot be applied to the runtime store."""


class OdlExportError(OdlError):
    """Raised when runtime rows cannot be represented losslessly as ODL."""

    def __init__(
        self,
        message: str,
        *,
        pointer: str = "",
        remediation: str = "",
    ) -> None:
        self.message = message
        self.pointer = pointer
        self.remediation = remediation
        text = f"{_PREFIX} export error"
        if pointer:
            text += f" at {pointer}"
        text += f": {message}"
        if remediation:
            text += f" — remediation: {remediation}"
        super().__init__(text)


# Convenience alias used by schema validation code that accumulates details.
ErrorList = list[ErrorDetail]

__all__ = [
    "ErrorDetail",
    "ErrorList",
    "OdlApplyError",
    "OdlError",
    "OdlExportError",
    "OdlParseError",
    "OdlValidationError",
]
