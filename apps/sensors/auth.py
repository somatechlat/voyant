"""Device-token authentication for the sensor ingest path.

Devices authenticate their reading pushes with a per-device bearer token.
Only the hash of the token is persisted (Django password hashers, PBKDF2);
the plaintext token is returned exactly once at registration or rotation.
"""

from __future__ import annotations

import secrets

from django.contrib.auth.hashers import check_password, make_password
from django.http import HttpRequest
from ninja.errors import HttpError

from apps.sensors.models import Sensor

DEVICE_TOKEN_PREFIX = "vdt_"


def generate_device_token() -> str:
    """
    Generate a new plaintext device ingest token.

    Returns:
        A high-entropy URL-safe token. Stored nowhere: the caller must hash
        it before persisting and return it to the device exactly once.
    """
    return DEVICE_TOKEN_PREFIX + secrets.token_urlsafe(32)


def hash_device_token(token: str) -> str:
    """
    Hash a plaintext device token for storage.

    Args:
        token: The plaintext device token.

    Returns:
        The Django password hasher representation of the token.
    """
    return make_password(token)


def verify_device_token(token: str, token_hash: str) -> bool:
    """
    Verify a plaintext device token against its stored hash.

    Args:
        token: The plaintext token presented by the device.
        token_hash: The stored hash from ``Sensor.auth_token_hash``.

    Returns:
        True if the token matches the stored hash, False otherwise.
    """
    if not token or not token_hash:
        return False
    try:
        return check_password(token, token_hash)
    except ValueError:
        # Unparseable stored hash: fail closed.
        return False


def _extract_bearer_token(request: HttpRequest) -> str | None:
    """Extract the bearer token from the Authorization header, if any."""
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return None
    token = auth_header.split(" ", 1)[1].strip()
    return token or None


def authenticate_device(request: HttpRequest, sensor: Sensor) -> None:
    """
    Authenticate an ingest request against a specific device.

    Args:
        request: The incoming HTTP request carrying ``Authorization: Bearer``.
        sensor: The device the request claims to act for.

    Raises:
        HttpError 401: If the token is missing or does not match the device.
    """
    token = _extract_bearer_token(request)
    if token is None:
        raise HttpError(
            401, "Device authentication required: no Bearer token provided."
        )
    if not verify_device_token(token, sensor.auth_token_hash):
        raise HttpError(401, "Device authentication failed: invalid device token.")
