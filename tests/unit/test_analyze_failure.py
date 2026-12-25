"""
Tests for Analysis Job Failure Scenarios.

This module contains tests that verify the application's behavior when
analysis jobs are initiated with invalid or missing parameters, ensuring
robust input validation and error handling.

Auth posture (VOY-ARCH-LAW-00): requests authenticate with real RS256 tokens
(tests/auth_support.py) — there is no bypass to ride.
"""

import json


def test_analyze_requires_table_or_source(client, signed_token_env):
    """
    Verifies that the `/v1/analyze` endpoint returns a 400 Bad Request
    when neither `table` nor `source_id` is provided in the request body.
    """
    response = client.post(
        "/v1/analyze",
        data=json.dumps({}),
        content_type="application/json",
        headers=signed_token_env.headers(tenant="tenant-analyze"),
    )
    assert response.status_code == 400


def test_analyze_without_identity_is_refused(client):
    """
    The failure FAILS (VOY-ARCH-LAW-00): an unauthenticated, unscoped request
    never reaches the analyze surface — the named refusal comes first.

    Seam FIXED at the wave gate (lead): the named refusal is RECEIPTED as
    JSON at the governance middleware seam (400 + verbatim reason) — no
    raw-escape 500 at the WSGI boundary. The refusal value is unchanged.
    """
    resp = client.post(
        "/v1/analyze",
        data=json.dumps({}),
        content_type="application/json",
    )
    assert resp.status_code == 400
    detail = resp.json().get("detail", "")
    assert "Tenant identity required" in detail
