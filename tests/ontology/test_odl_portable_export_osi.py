"""OSI bundle tests — round-trip, determinism and tamper detection.

DB-free companion to ``test_odl_portable_export.py`` (which holds the OWL,
JSON-LD and type-mapping tests): proves the OSI zip bundle round-trips —
every member verifies against the manifest's real sha256/size, the ODL member
re-parses to the exact package, the OWL/JSON-LD members equal the standalone
exports — that bundles are byte-deterministic under a pinned export time, and
that every tampering path fails closed (corrupted, truncated, missing, extra
members; corrupt or lying manifests; non-zip input).
"""

from __future__ import annotations

import hashlib
import io
import json
import zipfile
from datetime import UTC, datetime

import pytest

from apps.ontology.odl import parse_odl
from apps.ontology.odl.export_portable import (
    OSI_FORMAT,
    OSI_FORMAT_VERSION,
    OSI_MANIFEST_NAME,
    OSI_MEMBERS,
    OsiBundleError,
    export_jsonld,
    export_osi_bundle,
    export_owl,
    verify_osi_bundle,
)
from tests.ontology.test_odl_portable_export import package

FIXED_EXPORT_TIME = datetime(2026, 12, 15, 12, 0, 0, tzinfo=UTC)

# ---------------------------------------------------------------------------
# OSI bundle round-trip, determinism and tamper detection
# ---------------------------------------------------------------------------


class TestOsiBundle:
    def bundle(self) -> bytes:
        return export_osi_bundle(package(), exported_at=FIXED_EXPORT_TIME)

    def rebuild(
        self,
        *,
        replace: dict[str, bytes] | None = None,
        drop: str | None = None,
        extra: dict[str, bytes] | None = None,
        manifest_override: bytes | None = None,
    ) -> bytes:
        """Rebuild the bundle with one member tampered/dropped/added."""
        source = zipfile.ZipFile(io.BytesIO(self.bundle()))
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as out:
            for name in source.namelist():
                if name == drop:
                    continue
                if name == OSI_MANIFEST_NAME and manifest_override is not None:
                    data = manifest_override
                else:
                    data = (replace or {}).get(name, source.read(name))
                out.writestr(name, data)
            for name, data in (extra or {}).items():
                out.writestr(name, data)
        return buffer.getvalue()

    def test_round_trip_layout_and_manifest_hashes(self):
        blob = self.bundle()
        with zipfile.ZipFile(io.BytesIO(blob)) as zf:
            assert set(zf.namelist()) == set(OSI_MEMBERS) | {OSI_MANIFEST_NAME}
            manifest = json.loads(zf.read(OSI_MANIFEST_NAME))
            assert manifest["format"] == OSI_FORMAT
            assert manifest["format_version"] == OSI_FORMAT_VERSION
            assert manifest["odl_version"] == "1"
            assert manifest["package"] == {"id": "fleet", "version": "1.2.0"}
            assert manifest["exported_at"] == "2026-12-15T12:00:00Z"
            assert [entry["name"] for entry in manifest["members"]] == sorted(OSI_MEMBERS)
            for entry in manifest["members"]:
                payload = zf.read(entry["name"])
                assert entry["size"] == len(payload)
                assert entry["sha256"] == hashlib.sha256(payload).hexdigest()

    def test_members_are_the_real_export_artifacts(self):
        pkg = package()
        with zipfile.ZipFile(io.BytesIO(self.bundle())) as zf:
            assert zf.read("ontology.owl.rdf") == export_owl(pkg)
            assert zf.read("ontology.jsonld") == export_jsonld(pkg)
            assert parse_odl(zf.read("ontology.odl.yaml").decode("utf-8")) == pkg

    def test_verify_accepts_and_returns_manifest(self):
        manifest = verify_osi_bundle(self.bundle())
        assert manifest["package"] == {"id": "fleet", "version": "1.2.0"}

    def test_bundle_is_deterministic_with_pinned_export_time(self):
        assert self.bundle() == self.bundle()

    def test_naive_exported_at_is_rejected(self):
        with pytest.raises(OsiBundleError) as excinfo:
            export_osi_bundle(package(), exported_at=datetime(2026, 12, 15, 12, 0, 0))
        assert "timezone-aware" in str(excinfo.value)

    def test_tampered_member_fails_verification(self):
        corrupted = self.rebuild(replace={"ontology.owl.rdf": b"<rdf:RDF tampered/>"})
        with pytest.raises(OsiBundleError) as excinfo:
            verify_osi_bundle(corrupted)
        assert "does not match manifest" in str(excinfo.value)

    def test_truncated_member_fails_verification(self):
        truncated = self.rebuild(replace={"ontology.jsonld": b"{}"})
        with pytest.raises(OsiBundleError) as excinfo:
            verify_osi_bundle(truncated)
        assert "size" in str(excinfo.value)

    def test_missing_member_fails_verification(self):
        missing = self.rebuild(drop="ontology.odl.yaml")
        with pytest.raises(OsiBundleError) as excinfo:
            verify_osi_bundle(missing)
        assert "layout" in str(excinfo.value)

    def test_extra_member_fails_verification(self):
        extra = self.rebuild(extra={"malware.bin": b"x"})
        with pytest.raises(OsiBundleError) as excinfo:
            verify_osi_bundle(extra)
        assert "layout" in str(excinfo.value)

    def test_not_a_zip_fails_verification(self):
        with pytest.raises(OsiBundleError) as excinfo:
            verify_osi_bundle(b"this is not a zip archive")
        assert "not a readable ZIP" in str(excinfo.value)

    def test_corrupt_manifest_fails_verification(self):
        corrupt = self.rebuild(manifest_override=b"{not json")
        with pytest.raises(OsiBundleError) as excinfo:
            verify_osi_bundle(corrupt)
        assert "manifest.json is not valid JSON" in str(excinfo.value)

    def test_manifest_with_unknown_key_fails_verification(self):
        with zipfile.ZipFile(io.BytesIO(self.bundle())) as zf:
            manifest = json.loads(zf.read(OSI_MANIFEST_NAME))
        manifest["surprise"] = 1
        tampered = self.rebuild(
            manifest_override=json.dumps(manifest).encode("utf-8")
        )
        with pytest.raises(OsiBundleError) as excinfo:
            verify_osi_bundle(tampered)
        assert "key set is wrong" in str(excinfo.value)

    def test_manifest_with_bad_hash_fails_verification(self):
        with zipfile.ZipFile(io.BytesIO(self.bundle())) as zf:
            manifest = json.loads(zf.read(OSI_MANIFEST_NAME))
        manifest["members"][0]["sha256"] = "z" * 64
        tampered = self.rebuild(
            manifest_override=json.dumps(manifest).encode("utf-8")
        )
        with pytest.raises(OsiBundleError) as excinfo:
            verify_osi_bundle(tampered)
        assert "sha256 is not 64 hex" in str(excinfo.value)

    def test_manifest_not_covering_payload_fails_verification(self):
        with zipfile.ZipFile(io.BytesIO(self.bundle())) as zf:
            manifest = json.loads(zf.read(OSI_MANIFEST_NAME))
        manifest["members"] = manifest["members"][:1]
        tampered = self.rebuild(
            manifest_override=json.dumps(manifest).encode("utf-8")
        )
        with pytest.raises(OsiBundleError) as excinfo:
            verify_osi_bundle(tampered)
        assert "do not cover" in str(excinfo.value)
