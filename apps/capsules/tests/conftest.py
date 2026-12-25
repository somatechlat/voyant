# apps/capsules/tests/conftest.py
"""ADJUDICATION 4 (VOY-ARCH-LAW-00 wave P0) — the env contract, unconditionally.

Running ``apps/capsules/tests/**`` in isolation used to fail on database
credentials: the host-to-Docker env contract (real secret files, verified TLS
with the internal CA — never ``SSL_REQUIRE=false``) lives at module level in
the root ``tests/conftest.py``, and pytest only auto-loads conftests along the
collected path — which never crosses ``tests/`` when this tree is scoped
alone.

This conftest applies that contract **unconditionally** for this tree by
importing the root conftest: the single source of truth for every env override
and secret read stays in ``tests/conftest.py`` (read there once, never
duplicated here), and importing it is exactly "running its env block" — same
values, same fail-closed TLS, same one real credential source.

The root conftest's *fixtures* are deliberately not re-exported; only the env
contract is consumed. If this tree ever needs those fixtures, re-export them
here explicitly.
"""

from tests import conftest as _env_contract  # noqa: F401  (import = apply the env contract)
