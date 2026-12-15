"""Fail-closed transport-security builders (apps/core/lib/transport.py).

Real files on disk are used for the certificate material (tmp paths), real
Settings-shaped stubs for configuration — no mocks of the TLS logic itself.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from apps.core.lib import transport


def _stub(**overrides):
    base = {
        "kafka_security_protocol": "SSL",
        "kafka_ssl_ca_cert": "",
        "kafka_ssl_client_cert": "",
        "kafka_ssl_client_key": "",
        "minio_secure": False,
        "minio_ca_cert": "",
        "milvus_ca_cert": "",
        "milvus_server_name": "",
    }
    base.update(overrides)
    return SimpleNamespace(**base)


@pytest.fixture
def use_settings(monkeypatch):
    def _apply(**overrides):
        monkeypatch.setattr(
            "apps.core.config.get_settings", lambda: _stub(**overrides)
        )

    return _apply


@pytest.fixture
def cert_material(tmp_path):
    ca = tmp_path / "ca.crt"
    ca.write_text("-----BEGIN CERTIFICATE-----\nCA\n-----END CERTIFICATE-----\n")
    crt = tmp_path / "client.crt"
    crt.write_text("-----BEGIN CERTIFICATE-----\nCLIENT\n-----END CERTIFICATE-----\n")
    key = tmp_path / "client.key"
    key.write_text("-----BEGIN PRIVATE KEY-----\nKEY\n-----END PRIVATE KEY-----\n")
    return {"ca": str(ca), "crt": str(crt), "key": str(key)}


class TestKafkaSecurityConfig:
    def test_ssl_builds_mtls_config(self, use_settings, cert_material):
        use_settings(
            kafka_ssl_ca_cert=cert_material["ca"],
            kafka_ssl_client_cert=cert_material["crt"],
            kafka_ssl_client_key=cert_material["key"],
        )
        cfg = transport.kafka_security_config()
        assert cfg["security.protocol"] == "SSL"
        assert cfg["ssl.ca.location"] == cert_material["ca"]
        assert cfg["ssl.certificate.location"] == cert_material["crt"]
        assert cfg["ssl.key.location"] == cert_material["key"]
        assert cfg["ssl.endpoint.identification.algorithm"] == "https"

    def test_plaintext_is_explicit_opt_out(self, use_settings):
        use_settings(kafka_security_protocol="PLAINTEXT")
        assert transport.kafka_security_config() == {"security.protocol": "PLAINTEXT"}

    def test_unknown_protocol_raises(self, use_settings):
        use_settings(kafka_security_protocol="SASL")
        with pytest.raises(RuntimeError, match="KAFKA_SECURITY_PROTOCOL"):
            transport.kafka_security_config()

    def test_missing_ca_file_raises(self, use_settings, cert_material):
        use_settings(
            kafka_ssl_ca_cert="/nonexistent/ca.crt",
            kafka_ssl_client_cert=cert_material["crt"],
            kafka_ssl_client_key=cert_material["key"],
        )
        with pytest.raises(RuntimeError, match="KAFKA_SSL_CA_CERT"):
            transport.kafka_security_config()

    def test_unset_client_key_raises(self, use_settings, cert_material):
        use_settings(
            kafka_ssl_ca_cert=cert_material["ca"],
            kafka_ssl_client_cert=cert_material["crt"],
        )
        with pytest.raises(RuntimeError, match="KAFKA_SSL_CLIENT_KEY"):
            transport.kafka_security_config()

    def test_empty_file_raises(self, use_settings, cert_material, tmp_path):
        empty = tmp_path / "empty.pem"
        empty.write_text("")
        use_settings(
            kafka_ssl_ca_cert=str(empty),
            kafka_ssl_client_cert=cert_material["crt"],
            kafka_ssl_client_key=cert_material["key"],
        )
        with pytest.raises(RuntimeError, match="empty"):
            transport.kafka_security_config()


class TestMinioClientKwargs:
    def test_plaintext_is_explicit_opt_out(self, use_settings):
        use_settings(minio_secure=False)
        assert transport.minio_client_kwargs() == {"secure": False}

    def test_tls_verifies_against_internal_ca(self, use_settings, cert_material):
        use_settings(minio_secure=True, minio_ca_cert=cert_material["ca"])
        kwargs = transport.minio_client_kwargs()
        assert kwargs["secure"] is True
        pool = kwargs["http_client"]
        assert pool.connection_pool_kw["ca_certs"] == cert_material["ca"]
        assert pool.connection_pool_kw["cert_reqs"] == "CERT_REQUIRED"

    def test_tls_without_ca_raises(self, use_settings):
        use_settings(minio_secure=True, minio_ca_cert="")
        with pytest.raises(RuntimeError, match="MINIO_CA_CERT"):
            transport.minio_client_kwargs()

    def test_secure_http_client_refuses_plaintext_mode(self, use_settings):
        use_settings(minio_secure=False)
        with pytest.raises(RuntimeError, match="MINIO_SECURE"):
            transport.minio_secure_http_client()


class TestMilvusTlsKwargs:
    def test_server_name_falls_back_to_uri_host(self, use_settings, cert_material):
        use_settings(milvus_ca_cert=cert_material["ca"])
        kwargs = transport.milvus_tls_kwargs("https://voyant-milvus:19530")
        assert kwargs == {
            "server_pem_path": cert_material["ca"],
            "server_name": "voyant-milvus",
        }

    def test_explicit_server_name_wins(self, use_settings, cert_material):
        use_settings(milvus_ca_cert=cert_material["ca"], milvus_server_name="localhost")
        kwargs = transport.milvus_tls_kwargs("https://voyant-milvus:19530")
        assert kwargs["server_name"] == "localhost"

    def test_missing_ca_raises(self, use_settings):
        use_settings(milvus_ca_cert="")
        with pytest.raises(RuntimeError, match="MILVUS_CA_CERT"):
            transport.milvus_tls_kwargs("https://voyant-milvus:19530")

    def test_unresolvable_server_name_raises(self, use_settings, cert_material):
        use_settings(milvus_ca_cert=cert_material["ca"])
        with pytest.raises(RuntimeError, match="server name"):
            transport.milvus_tls_kwargs("https://")
