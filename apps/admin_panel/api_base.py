"""
Shared Ninja router wiring, boot timestamp and internal health checks for the
admin panel API modules.
"""

from __future__ import annotations

import time

from ninja import Router

from apps.core.config import get_settings
from apps.core.security.auth import require_role

settings = get_settings()


admin_router = Router(tags=["admin"], auth=require_role("voyant-admin"))

_BOOT_TIME = time.time()


# ── Health Checks (internal) ─────────────────────────────────────────────────


def _check_postgres() -> tuple[bool, str]:
    from django.db import connection

    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
    return True, "Connected"


def _check_redis() -> tuple[bool, str]:
    from django.core.cache import cache

    cache.set("_health_check", "ok", 10)
    val = cache.get("_health_check")
    return val == "ok", "Connected"


def _check_vault() -> tuple[bool, str]:
    import httpx

    resp = httpx.get(f"{settings.secrets_vault_url}/v1/sys/health", timeout=5.0)
    return resp.status_code == 200, f"Status {resp.status_code}"


def _check_temporal() -> tuple[bool, str]:
    if not settings.temporal_host:
        return False, "Not configured"
    import socket

    host, port = settings.temporal_host.rsplit(":", 1)
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(3)
    try:
        sock.connect((host, int(port)))
        return True, "Connected"
    except Exception:
        return False, "Unreachable"
    finally:
        sock.close()


def _check_minio() -> tuple[bool, str]:
    import httpx

    resp = httpx.get(f"http://{settings.minio_endpoint}/minio/health/live", timeout=5.0)
    return resp.status_code == 200, f"Status {resp.status_code}"


def _check_kafka() -> tuple[bool, str]:
    if not settings.kafka_bootstrap_servers:
        return False, "Not configured"
    import socket

    host, port = settings.kafka_bootstrap_servers.split(",")[0].rsplit(":", 1)
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(3)
    try:
        sock.connect((host, int(port)))
        return True, "Connected"
    except Exception:
        return False, "Unreachable"
    finally:
        sock.close()


def _check_milvus() -> tuple[bool, str]:
    import httpx

    uri = settings.milvus_uri or f"http://{settings.milvus_host}:{settings.milvus_port}"
    try:
        resp = httpx.get(f"{uri}/healthz", timeout=3.0)
        return resp.status_code == 200, f"Status {resp.status_code}"
    except Exception:
        return False, "Unreachable"


def _check_trino() -> tuple[bool, str]:
    if not settings.trino_host:
        return False, "Not configured"
    import socket

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(3)
    try:
        sock.connect((settings.trino_host, settings.trino_port))
        return True, "Connected"
    except Exception:
        return False, "Unreachable"
    finally:
        sock.close()
