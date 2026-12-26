"""Marking lattice algebra (ADR-006 decision 1) — pure functions, no I/O.

A marking is a pair ``m = (L, C)``: a security level from a configured total
chain (default ``UNCLASSIFIED < CONFIDENTIAL < SECRET``) and a set of
compartments (for example ``EU-PERSONAL``).

Order: ``(L1,C1) ⊑ (L2,C2) ⟺ L1 ≤ L2 ∧ C1 ⊆ C2`` (L2 dominates).
Join (propagation operator): ``(L1,C1) ⊔ (L2,C2) = (max(L1,L2), C1 ∪ C2)`` —
most restrictive, associative, commutative, idempotent.
Access is granted only when ``marking ⊑ clearance``.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

__all__ = [
    "DEFAULT_COMPARTMENTS",
    "DEFAULT_LEVELS",
    "Marking",
    "MarkingError",
    "MarkingLattice",
    "default_lattice",
]

DEFAULT_LEVELS: tuple[str, ...] = ("UNCLASSIFIED", "CONFIDENTIAL", "SECRET")
DEFAULT_COMPARTMENTS: tuple[str, ...] = ("EU-PERSONAL",)


class MarkingError(ValueError):
    """A marking is malformed, unknown, or invalid against the lattice."""


@dataclass(frozen=True)
class Marking:
    level: str
    compartments: frozenset[str]

    def as_dict(self) -> dict:
        return {"level": self.level, "compartments": sorted(self.compartments)}


class MarkingLattice:
    """Configured level chain + compartment universe; algebra is fixed."""

    def __init__(
        self,
        levels: Iterable[str] = DEFAULT_LEVELS,
        compartments: Iterable[str] = DEFAULT_COMPARTMENTS,
    ) -> None:
        chain = tuple(levels)
        if len(chain) < 1 or len(set(chain)) != len(chain):
            raise MarkingError("level chain must be a non-empty list of unique levels")
        self.levels = chain
        self.compartments = frozenset(compartments)
        self._rank = {name: i for i, name in enumerate(chain)}

    def parse(self, level: str, compartments: Iterable[str] | None = None) -> Marking:
        """Validate a marking; unknown level or compartment raises."""
        if level not in self._rank:
            raise MarkingError(f"unknown marking level: {level!r}")
        given = frozenset(compartments or ())
        unknown = given - self.compartments
        if unknown:
            raise MarkingError(f"unknown marking compartment(s): {sorted(unknown)}")
        return Marking(level=level, compartments=given)

    def parse_dict(self, data: dict | None) -> Marking:
        data = data or {}
        return self.parse(data.get("level", ""), data.get("compartments") or ())

    def least(self) -> Marking:
        return Marking(level=self.levels[0], compartments=frozenset())

    def greatest(self) -> Marking:
        return Marking(level=self.levels[-1], compartments=frozenset(self.compartments))

    def dominates(self, higher: Marking, lower: Marking) -> bool:
        """True when ``lower ⊑ higher`` (``higher`` is at least as restrictive)."""
        return (
            self._rank[higher.level] >= self._rank[lower.level]
            and lower.compartments <= higher.compartments
        )

    def join(self, a: Marking, b: Marking) -> Marking:
        """Most-restrictive join: max level, union of compartments."""
        level = a.level if self._rank[a.level] >= self._rank[b.level] else b.level
        return Marking(level=level, compartments=a.compartments | b.compartments)

    def join_all(self, markings: Iterable[Marking]) -> Marking:
        result = self.least()
        for marking in markings:
            result = self.join(result, marking)
        return result

    def allows(self, clearance: Marking, marking: Marking) -> bool:
        """Access is granted only when the marking is dominated by clearance."""
        return self.dominates(clearance, marking)

    def validate_narrowing(self, parent: Marking, child: Marking) -> None:
        """An override may narrow (be more restrictive), never widen."""
        if not self.dominates(child, parent):
            raise MarkingError(
                f"marking override widens: {child.as_dict()} does not dominate "
                f"inherited {parent.as_dict()}"
            )


_DEFAULT = MarkingLattice()


def default_lattice() -> MarkingLattice:
    return _DEFAULT
