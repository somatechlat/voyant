"""ODL YAML loader — strict, position-aware, fail-closed.

YAML is only the *syntax* of ODL; this loader enforces a strict subset so
that no source construct can silently change meaning or blow up memory:

* exactly one YAML document whose root is a mapping;
* mapping keys must be strings and must be unique (PyYAML silently keeps
  the last duplicate — ODL rejects the document instead);
* anchors/aliases are rejected outright (no alias-expansion bombs, no
  merged-in surprise content);
* every scalar must resolve to a JSON type (``str``/``int``/``float``/
  ``bool``/``None``) — a bare ``2026-01-01`` resolving to a ``datetime.date``
  is a parse error, not a silently weird value;
* the source has a hard size cap.

The loader also builds a :class:`SourceMap` from document paths to 1-based
``(line, column)`` source coordinates (from the YAML node marks) so schema
validation errors can point at the exact offending line.
"""

from __future__ import annotations

from typing import Any

import yaml
from yaml.nodes import MappingNode, Node, ScalarNode, SequenceNode

from apps.ontology.odl.errors import OdlParseError

#: Hard cap on ODL source size (bytes). Ontology packages are reviewable
#: documents; anything larger is a packaging mistake or an attack.
MAX_SOURCE_BYTES = 2 * 1024 * 1024

_JSON_SCALARS = (str, int, float, bool, type(None))

Path = tuple[str | int, ...]


class SourceMap:
    """Maps document paths to 1-based source coordinates.

    A path addresses a node like ``("object_types", 2, "properties", 0,
    "type")``. :meth:`locate` falls back to the closest known ancestor so a
    path pointing into still yields a useful line.
    """

    def __init__(self) -> None:
        self._locations: dict[Path, tuple[int, int]] = {}

    def add(self, path: Path, node: Node) -> None:
        mark = node.start_mark
        self._locations[path] = (mark.line + 1, mark.column + 1)

    def locate(self, path: Path) -> tuple[int, int] | None:
        current: Path = path
        while current:
            if current in self._locations:
                return self._locations[current]
            current = current[:-1]
        return self._locations.get((),)

    @staticmethod
    def pointer(path: Path) -> str:
        """Render a path as a JSON-pointer-style string."""
        if not path:
            return "/"
        return "/" + "/".join(str(part) for part in path)


class _NodeWalk:
    """Single-pass strict conversion of a YAML node tree to JSON-safe data."""

    def __init__(self, filename: str, source: str) -> None:
        self.filename = filename
        self.source = source
        self.sourcemap = SourceMap()
        # A safe loader used purely for scalar type resolution.
        self._loader = yaml.SafeLoader(source)

    def close(self) -> None:
        self._loader.dispose()

    def _scalar(self, node: Node, path: Path) -> Any:
        if not isinstance(node, ScalarNode):
            self.fail("expected a scalar value", node, path)
        value = self._loader.construct_object(node, deep=True)
        if not isinstance(value, _JSON_SCALARS):
            self.fail(
                f"scalar resolved to non-JSON type {type(value).__name__!r}",
                node,
                path,
                remediation=(
                    "Quote the value to keep it a string (for example "
                    '"2026-01-01"); ODL values must be JSON scalars.'
                ),
            )
        return value

    def fail(
        self,
        message: str,
        node: Node,
        path: Path,
        *,
        remediation: str = "",
    ) -> None:
        mark = node.start_mark
        line_text = _context_line(self.source, mark)
        raise OdlParseError(
            message,
            filename=self.filename,
            line=mark.line + 1,
            column=mark.column + 1,
            context=line_text.strip(),
            remediation=remediation,
        )

    def convert(self, node: Node, path: Path) -> Any:
        self.sourcemap.add(path, node)
        if isinstance(node, ScalarNode):
            return self._scalar(node, path)
        if isinstance(node, SequenceNode):
            return [
                self.convert(item, (*path, index))
                for index, item in enumerate(node.value)
            ]
        if isinstance(node, MappingNode):
            return self._convert_mapping(node, path)
        self.fail(
            f"unsupported YAML node {type(node).__name__} (aliases are not supported)",
            node,
            path,
            remediation="Replace aliases/merge keys with inline values.",
        )
        raise AssertionError("unreachable")

    def _convert_mapping(self, node: MappingNode, path: Path) -> dict[str, Any]:
        result: dict[str, Any] = {}
        key_marks: dict[str, Node] = {}
        for key_node, value_node in node.value:
            key = self._scalar(key_node, path)
            if not isinstance(key, str):
                self.fail(
                    f"mapping keys must be strings, got {type(key).__name__}",
                    key_node,
                    path,
                    remediation='Quote the key if it is meant literally ("on:", "1:").',
                )
            if key in result:
                mark = key_node.start_mark
                first = key_marks[key].start_mark
                raise OdlParseError(
                    f"duplicate mapping key {key!r} "
                    f"(first defined at line {first.line + 1})",
                    filename=self.filename,
                    line=mark.line + 1,
                    column=mark.column + 1,
                    context=key,
                    remediation="Remove the duplicate key; ODL documents must be unambiguous.",
                )
            result[key] = self.convert(value_node, (*path, key))
            key_marks[key] = key_node
        return result


def _context_line(source: str, mark: Any) -> str:
    """Best-effort source line for a parser mark (falls back to the last line).

    Marks at ``<stream end>`` point past the last line; the last real line
    is the most useful context there.
    """
    if not source or mark is None:
        return ""
    lines = source.splitlines()
    index = min(mark.line, len(lines) - 1)
    return lines[index].strip() if index >= 0 else ""


def _reject_stream_constructs(source: str, filename: str) -> None:
    """Reject YAML anchors and aliases on the event stream (fail-closed).

    Anchors/aliases are how alias-expansion bombs work, and they make
    documents hard to review; ODL documents must be literal. Anchor
    definitions and alias references both carry an ``anchor`` name on their
    parse event, so one check covers both.
    """
    try:
        for event in yaml.parse(source, Loader=yaml.SafeLoader):
            anchor = getattr(event, "anchor", None)
            if anchor is not None:
                mark = event.start_mark
                raise OdlParseError(
                    f"YAML anchors/aliases are not supported in ODL (anchor {anchor!r})",
                    filename=filename,
                    line=mark.line + 1,
                    column=mark.column + 1,
                    context=_context_line(source, mark),
                    remediation="Inline the value instead of using &anchors/*aliases.",
                )
    except yaml.YAMLError as exc:
        mark = getattr(exc, "problem_mark", None)
        problem = getattr(exc, "problem", None) or str(exc)
        raise OdlParseError(
            problem,
            filename=filename,
            line=(mark.line + 1) if mark is not None else None,
            column=(mark.column + 1) if mark is not None else None,
            context=_context_line(source, mark),
            remediation="Fix the YAML syntax; ODL is a strict YAML 1.2 subset.",
        ) from exc


def load_yaml_document(source: str, *, filename: str = "<string>") -> tuple[Any, SourceMap]:
    """Load *source* as one strict ODL YAML document.

    Returns ``(data, sourcemap)`` where *data* is JSON-safe Python data and
    *sourcemap* resolves document paths to source coordinates.

    Raises:
        OdlParseError: on any syntax, structure or strictness violation.
    """
    if len(source.encode("utf-8")) > MAX_SOURCE_BYTES:
        raise OdlParseError(
            f"source exceeds the {MAX_SOURCE_BYTES}-byte limit",
            filename=filename,
            remediation="Split the ontology into smaller packages.",
        )
    _reject_stream_constructs(source, filename)
    try:
        root = yaml.compose(source, Loader=yaml.SafeLoader)
    except yaml.YAMLError as exc:
        mark = getattr(exc, "problem_mark", None)
        problem = getattr(exc, "problem", None) or str(exc)
        raise OdlParseError(
            problem,
            filename=filename,
            line=(mark.line + 1) if mark is not None else None,
            column=(mark.column + 1) if mark is not None else None,
            context=_context_line(source, mark),
            remediation="Fix the YAML syntax; ODL is a strict YAML 1.2 subset.",
        ) from exc
    if root is None:
        raise OdlParseError(
            "document is empty",
            filename=filename,
            remediation="An ODL document needs at least an 'ontology:' header.",
        )
    walk = _NodeWalk(filename, source)
    try:
        if not isinstance(root, MappingNode):
            walk.fail(
                "root of an ODL document must be a mapping",
                root,
                (),
                remediation="Wrap the document in top-level keys ('ontology: ...').",
            )
        data = walk.convert(root, ())
    finally:
        walk.close()
    return data, walk.sourcemap


__all__ = ["MAX_SOURCE_BYTES", "Path", "SourceMap", "load_yaml_document"]
