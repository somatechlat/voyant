"""Rserve bridge for R statistical engine.

R-backed computation is DESIGNED-FORWARD and pyRserve is deliberately NOT a
required dependency (absent from requirements.txt on purpose): every released
pyRserve is numpy-1.x-only — its ``rtypes.py`` builds ``STRING_TYPES`` with
``numpy.string_``, which the NumPy 2.0 release removed, so ``import pyRserve``
crashes with AttributeError against the repo's deliberate NumPy 2 ABI anchor
(numpy>=2.0,<3.0, requirements.txt — PLAN-VV-07). Measured 2026-12-17 on
numpy 2.5.5. pyRserve's wheel metadata declares plain ``numpy`` so pip resolves
it, but the code is NumPy-1-only — a fresh install yields an import-crashing
"required" dependency. No screen spec claims an R/Rserve surface either
(docs/design/screens/ has no R/Rserve/ANOVA/Kruskal row; only
PROJECT_STRUCTURE.md lists this bridge).

Per VOY-ARCH-LAW-00 §7 this capability probe is an HONEST state, never a
fallback: pyRserve is imported at USE time and, when the import fails FOR ANY
REASON (package absent, the NumPy-2 AttributeError crash, or any other load
failure), every REngine use raises the named SystemError VYNT-6010 — no silent
degradation, no substitute engine, never a pretended connection.
"""

from __future__ import annotations

import logging
from typing import Any

import pandas as pd

from apps.core.config import get_settings
from apps.core.lib.errors import ExternalServiceError, SystemError

logger = logging.getLogger(__name__)


def _require_pyrserve() -> Any:
    """Import pyRserve at use time or raise the named honest unavailable state.

    The import is attempted FOR REAL on every use: ImportError (package
    absent), AttributeError (numpy-1.x-only pyRserve crashing on the NumPy 2
    ``np.string_`` removal), or any other load failure all produce the same
    named VYNT-6010 (VOY-ARCH-LAW-00 §7) — designed-forward capability, never
    a silent degradation and never a substitute engine.
    """
    try:
        # Deliberate use-time capability probe — see module docstring.
        import pyRserve
    except Exception as exc:
        raise SystemError(
            "VYNT-6010",
            message=(
                "R engine unavailable — pyRserve is incompatible with NumPy 2.x; "
                "R-backed computation is designed-forward"
            ),
            details={"cause": f"{type(exc).__name__}: {exc}"},
        ) from exc
    return pyRserve


class REngine:
    def __init__(self):
        self.settings = get_settings()
        self.host = self.settings.r_engine_host
        self.port = self.settings.r_engine_port
        self.conn = None

    def connect(self):
        """Establish connection to Rserve.

        Probes the capability at USE time first: without a loadable pyRserve
        this raises the named VYNT-6010 honest unavailable state — it never
        pretends to connect (VOY-ARCH-LAW-00 §7).
        """
        pyRserve = _require_pyrserve()
        if self.conn and not self.conn.is_closed:
            return

        try:
            self.conn = pyRserve.connect(host=self.host, port=self.port)
            logger.info(f"Connected to Rserve at {self.host}:{self.port}")
        except Exception as e:
            raise ExternalServiceError(
                "VYNT-6011",
                message=f"Failed to connect to R Engine: {str(e)}",
                details={"host": self.host, "port": self.port},
                resolution="Ensure voyant-r-engine container is running",
            )

    def disconnect(self):
        """Close the Rserve connection.

        Probes the capability first: without a loadable pyRserve there is
        nothing to disconnect and this raises the named VYNT-6010 rather than
        pretending a clean close (VOY-ARCH-LAW-00 §7).
        """
        _require_pyrserve()
        if self.conn:
            self.conn.close()
            self.conn = None

    def eval(self, expression: str) -> Any:
        """
        Evaluate R expression.

        Performance Engineer: Circuit breaker adds <1ms overhead
        """
        # Named capability probe BEFORE the circuit breaker: VYNT-6010 must
        # never be reclassified as a transient R failure (breaker state) or
        # ServiceUnavailableError (VOY-ARCH-LAW-00 §7).
        _require_pyrserve()

        from apps.core.lib.circuit_breaker import (
            CircuitBreakerConfig,
            CircuitBreakerOpenError,
            get_circuit_breaker,
        )
        from apps.core.lib.errors import ServiceUnavailableError

        # Get circuit breaker for Rserve
        cb = get_circuit_breaker(
            "rserve", CircuitBreakerConfig(failure_threshold=3, recovery_timeout=60)
        )

        def _eval():
            """Inner function for circuit breaker."""
            self.connect()
            assert self.conn is not None
            try:
                return self.conn.eval(expression)
            except Exception as e:
                logger.error(f"R eval error: {e}")
                raise ExternalServiceError(
                    "VYNT-6002",
                    f"R evaluation failed: {e}",
                    resolution="Check R syntax and Rserve connection",
                )

        try:
            return cb.call(_eval)
        except CircuitBreakerOpenError:
            raise ServiceUnavailableError("R-Engine")

    def assign(self, name: str, value: Any):
        """
        Assign value to R variable.
        Automatically converts Pandas DataFrames to R DataFrames.

        Probes the capability at USE time first (named VYNT-6010, never a
        pretended assignment — VOY-ARCH-LAW-00 §7).
        """
        _require_pyrserve()
        if not self.conn or self.conn.is_closed:
            self.connect()

        assert self.conn is not None
        try:
            if isinstance(value, pd.DataFrame):
                # Convert DataFrame to dict of lists (column-oriented)
                # pyRserve usually handles basic types well
                data_dict = value.to_dict(orient="list")
                self.conn.r[name] = data_dict
                # Convert list-structure to proper data.frame in R
                self.conn.eval(f"{name} <- as.data.frame({name})")
            else:
                self.conn.r[name] = value
        except Exception as e:
            raise ExternalServiceError(
                "VYNT-6013", message=f"Failed to assign R variable '{name}': {str(e)}"
            )

    def is_healthy(self) -> bool:
        """Check if R engine is responsive.

        Returns False only for a genuine reachability answer (engine down).
        The named VYNT-6010 capability state PROPAGATES — an unloadable
        pyRserve is "unavailable", never a pretended "unhealthy" (VOY-ARCH-LAW-00 §7).
        """
        _require_pyrserve()
        try:
            res = self.eval("1+1")
            return int(res) == 2
        except Exception:
            return False
