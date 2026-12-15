"""Isolated sqlite runner for the versioning test suite — never the shared DB.

This is the **only** supported way to run the DB-backed versioning tests
(``test_models``, ``test_refs``, ``test_runner``, ``test_lineage_bridge``,
``test_api``): it points Django at a throwaway sqlite database in a fresh temp
directory, applies every migration programmatically and then runs the suite
with ``unittest``. ``pytest`` must never be used for this suite (shared test
database collisions with the lead's runs).

Usage (from the repo root):

    scripts/host-secrets.sh .venv/bin/python tests/versioning/run_isolated.py

The DB-free modules (``test_store``, ``test_specs``) additionally run directly:

    .venv/bin/python -m unittest tests.versioning.test_store tests.versioning.test_specs
"""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

TEST_MODULES = [
    "tests.versioning.test_store",
    "tests.versioning.test_specs",
    "tests.versioning.test_models",
    "tests.versioning.test_refs",
    "tests.versioning.test_runner",
    "tests.versioning.test_lineage_bridge",
    "tests.versioning.test_api",
]


def main() -> int:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "voyant_project.settings")
    os.environ.setdefault("VOYANT_ENV", "local")
    os.environ.pop("GIT_SHA", None)
    os.environ.pop("VOYANT_VERSIONING_SPECS_DIR", None)

    tmp = Path(tempfile.mkdtemp(prefix="voyant-versioning-tests-"))
    store_root = tmp / "store"
    store_root.mkdir()
    os.environ["VOYANT_VERSIONING_STORE_ROOT"] = str(store_root)

    import voyant_project.settings as project_settings

    project_settings.DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": str(tmp / "versioning.sqlite3"),
            "OPTIONS": {"timeout": 30},
        }
    }
    if "apps.versioning" not in project_settings.INSTALLED_APPS:
        project_settings.INSTALLED_APPS = [
            *project_settings.INSTALLED_APPS,
            "apps.versioning",
        ]

    import django

    django.setup()
    from django.core.management import call_command

    call_command("migrate", verbosity=0, interactive=False)

    loader = unittest.TestLoader()
    suite = loader.loadTestsFromNames(TEST_MODULES)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    print(f"\nIsolated sqlite DB: {tmp / 'versioning.sqlite3'}")
    print(f"Isolated store root: {store_root}")
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
