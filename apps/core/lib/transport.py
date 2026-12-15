"""Client-side transport security builders (mTLS / TLS + internal CA).

Every outbound connection in the standalone stack is encrypted and verified
against the internal CA (GDPR art.32 / LOPDP — encryption in transit):

- Kafka: ALL listeners are ``SSL`` with REQUIRED client certificates (mTLS).
- MinIO: the S3 API is served over TLS from the internal-CA certificates.
- Milvus: gRPC 19530 runs ``tlsMode=1`` (server TLS).

This module turns the ``apps.core.config.Settings`` knobs into the
provider-specific client configuration, fail-closed:

- a configured certificate path that is missing or unreadable RAISES —
  there is no "connect anyway" branch;
- a TLS transport without its CA bundle RAISES — connections are never
  verified against whatever public roots the host happens to trust;
- plaintext is an explicit, per-client opt-out (``KAFKA_SECURITY_PROTOCOL=
  PLAINTEXT``, ``MINIO_SECURE=false``), never a silent downgrade.
"""

from __future__ import annotations

import os
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover - typing only
    import urllib3


def _require_file(path: str, label: str) -> str:
    """Return *path* if it points at a readable non-empty file, else raise."""
    if not path:
        raise RuntimeError(
            f"{label} is not configured — point it at the PEM/PKCS12 material "
            "issued by the internal CA (single point: apps/core/config.py)."
        )
    if not os.path.isfile(path):
        raise RuntimeError(f"{label} points at a missing file: {path!r}")
    if os.path.getsize(path) == 0:
        raise RuntimeError(f"{label} points at an empty file: {path!r}")
    return path


def kafka_security_config() -> dict[str, str]:
    """Return the librdkafka security settings for Kafka clients.

    ``SSL`` (the deployed stack: mTLS, ``ssl.client.auth=required``) needs the
    internal CA plus the client certificate/key. ``PLAINTEXT`` is an explicit
    opt-out for local brokers without TLS — it is never chosen automatically.
    """
    from apps.core.config import get_settings

    s = get_settings()
    protocol = (s.kafka_security_protocol or "").strip().upper()
    if protocol == "PLAINTEXT":
        return {"security.protocol": "PLAINTEXT"}
    if protocol != "SSL":
        raise RuntimeError(
            f"Unsupported KAFKA_SECURITY_PROTOCOL {protocol!r} — use SSL or PLAINTEXT"
        )
    return {
        "security.protocol": "SSL",
        "ssl.ca.location": _require_file(s.kafka_ssl_ca_cert, "KAFKA_SSL_CA_CERT"),
        "ssl.certificate.location": _require_file(
            s.kafka_ssl_client_cert, "KAFKA_SSL_CLIENT_CERT"
        ),
        "ssl.key.location": _require_file(s.kafka_ssl_client_key, "KAFKA_SSL_CLIENT_KEY"),
        # Verify the broker hostname against its certificate SAN (the certs
        # cover voyant-kafka / voyant_kafka / localhost).
        "ssl.endpoint.identification.algorithm": "https",
    }


def minio_secure_http_client() -> urllib3.PoolManager:
    """Return an urllib3 PoolManager that verifies MinIO against the internal CA.

    Used as ``Minio(..., secure=True, http_client=minio_secure_http_client())``.
    """
    import urllib3

    from apps.core.config import get_settings

    s = get_settings()
    if not s.minio_secure:
        raise RuntimeError(
            "minio_secure_http_client() requires MINIO_SECURE=true — plaintext "
            "MinIO is an explicit opt-out and must not silently take this path"
        )
    return urllib3.PoolManager(
        cert_reqs="CERT_REQUIRED",
        ca_certs=_require_file(s.minio_ca_cert, "MINIO_CA_CERT"),
    )


def minio_client_kwargs() -> dict[str, object]:
    """Return the transport kwargs for ``Minio(endpoint, **minio_client_kwargs())``.

    ``MINIO_SECURE=false`` is the explicit plaintext opt-out; with TLS on, the
    server certificate is verified against the internal CA (fail-closed).
    """
    from apps.core.config import get_settings

    if not get_settings().minio_secure:
        return {"secure": False}
    return {"secure": True, "http_client": minio_secure_http_client()}


def milvus_tls_kwargs(uri: str) -> dict[str, str]:
    """Return the pymilvus TLS kwargs (``server_pem_path`` etc.) for MilvusClient.

    The scheme of ``MILVUS_URI`` decides the transport (``https://`` = TLS);
    the CA bundle verifies the server and the server name checked against the
    certificate SAN is ``MILVUS_SERVER_NAME`` (or, when unset, the URI host).
    """
    from urllib.parse import urlparse

    from apps.core.config import get_settings

    s = get_settings()
    server_name = (s.milvus_server_name or "").strip() or (urlparse(uri).hostname or "")
    if not server_name:
        raise RuntimeError(
            "Cannot derive a Milvus TLS server name — set MILVUS_SERVER_NAME "
            "or use a MILVUS_URI with a hostname"
        )
    return {
        "server_pem_path": _require_file(s.milvus_ca_cert, "MILVUS_CA_CERT"),
        "server_name": server_name,
    }
