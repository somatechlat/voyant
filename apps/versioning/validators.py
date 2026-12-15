"""Pure-Python value validators shared by models, specs and the store.

Dependency-free (no Django imports) so ``store.py`` / ``specs.py`` can validate
identically to the ORM models. Every validator raises
:class:`apps.versioning.errors.InvalidVersioningRequest` on bad input — there
are no "best effort" normalization paths.
"""

from __future__ import annotations

import re

from apps.versioning.errors import InvalidVersioningRequest

#: Dataset names must form a valid lineage URN identifier (``dataset:<name>``,
#: ``apps.lineage.urns`` identifier grammar) and a usable DuckDB table name.
DATASET_NAME_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9._:-]*$")

#: Ref names are single path-safe tokens (no slashes, no whitespace): they are
#: URL path segments on the REST API and columns on the ref catalog.
REF_NAME_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9._-]*$")

#: Hash-style refs and snapshot content hashes are sha256 hex digests.
SHA256_HEX_RE = re.compile(r"^[0-9a-f]{64}$")

#: A recorded git SHA is a real (possibly abbreviated) hex object name.
GIT_SHA_RE = re.compile(r"^[0-9a-fA-F]{7,64}$")

#: Transform paths are ``module:function`` import specs.
TRANSFORM_PATH_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_.]*:[A-Za-z_][A-Za-z0-9_.]*$")

MAX_DATASET_NAME_LENGTH = 128
MAX_REF_NAME_LENGTH = 256


def _require_str(value: object, what: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise InvalidVersioningRequest(f"{what} must be a non-empty string")
    return value


def validate_dataset_name(value: object) -> str:
    """Return ``value`` if it is a valid dataset name, else raise."""
    name = _require_str(value, "dataset name")
    if len(name) > MAX_DATASET_NAME_LENGTH:
        raise InvalidVersioningRequest(
            f"dataset name {name[:64]!r}... exceeds {MAX_DATASET_NAME_LENGTH} characters"
        )
    if not DATASET_NAME_RE.match(name):
        raise InvalidVersioningRequest(
            f"dataset name {name!r} is invalid: use letters, digits, '_', '.', ':' and '-' "
            "only, starting with a letter, digit or underscore"
        )
    return name


def validate_ref_name(value: object) -> str:
    """Return ``value`` if it is a valid ref name (single path-safe token)."""
    name = _require_str(value, "ref name")
    if len(name) > MAX_REF_NAME_LENGTH:
        raise InvalidVersioningRequest(
            f"ref name {name[:64]!r}... exceeds {MAX_REF_NAME_LENGTH} characters"
        )
    if not REF_NAME_RE.match(name):
        raise InvalidVersioningRequest(
            f"ref name {name!r} is invalid: use letters, digits, '_', '.' and '-' only, "
            "starting with a letter, digit or underscore (no slashes)"
        )
    return name


def validate_sha256_hex(value: object, what: str = "content hash") -> str:
    """Return ``value`` if it is a lowercase sha256 hex digest, else raise."""
    digest = _require_str(value, what)
    if not SHA256_HEX_RE.match(digest):
        raise InvalidVersioningRequest(
            f"{what} {digest[:80]!r} must be a 64-character lowercase sha256 hex digest"
        )
    return digest


def validate_git_sha(value: object) -> str:
    """Return a valid git SHA, or ``""`` for "not recorded" (never invented)."""
    if value is None or value == "":
        return ""
    sha = _require_str(value, "git SHA").strip()
    if not GIT_SHA_RE.match(sha):
        raise InvalidVersioningRequest(
            f"git SHA {sha[:80]!r} must be a 7-64 character hex object name; leave it "
            "unset instead of recording a fake value"
        )
    return sha


def validate_transform_path(value: object) -> str:
    """Return ``value`` if it is a ``module:function`` transform path."""
    path = _require_str(value, "transform path")
    if not TRANSFORM_PATH_RE.match(path):
        raise InvalidVersioningRequest(
            f"transform path {path!r} must have the form 'module.sub:function'"
        )
    return path
