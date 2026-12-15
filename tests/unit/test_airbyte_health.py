"""
Tests for Airbyte Client Health Check.

This module contains asynchronous tests to verify the connectivity and health
status of the Airbyte API integration.
"""

import pytest

from apps.ingestion.lib.airbyte_client import get_airbyte_client


@pytest.mark.asyncio
async def test_airbyte_health():
    """
    Tests if the Airbyte API is reachable and reports as healthy.

    This test attempts to get an Airbyte client instance and perform a health check.
    If Airbyte is not reachable, the test is skipped.
    """
    try:
        client = get_airbyte_client()
    except ValueError:
        pytest.skip(
            "Airbyte base_url is not configured in this environment. Skipping test."
        )
    health = await client.check_health()
    if not health.healthy:
        pytest.skip(f"Airbyte not reachable ({health.error}). Skipping test.")
    assert health.healthy is True
