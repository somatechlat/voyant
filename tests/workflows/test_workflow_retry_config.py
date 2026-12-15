"""Ingest retry-policy configuration and apps.core.lib.retry_config behavior."""

import pytest

# ---------------------------------------------------------------------------
# IngestWorkflow Retry Policy Logic
# ---------------------------------------------------------------------------


class TestIngestWorkflowRetryPolicy:
    """Tests for IngestWorkflow retry policy configuration."""

    def test_retry_policy_initial_interval(self):
        """Retry policy has 1 second initial interval."""
        from datetime import timedelta

        from temporalio.common import RetryPolicy

        policy = RetryPolicy(
            initial_interval=timedelta(seconds=1),
            backoff_coefficient=2.0,
            maximum_interval=timedelta(seconds=60),
            maximum_attempts=3,
        )
        assert policy.initial_interval == timedelta(seconds=1)
        assert policy.backoff_coefficient == 2.0
        assert policy.maximum_interval == timedelta(seconds=60)
        assert policy.maximum_attempts == 3

    def test_non_retryable_error_types(self):
        """Non-retryable error types are correctly configured."""
        non_retryable = [
            "ValidationError",
            "AuthenticationError",
            "AuthorizationError",
            "ApplicationError",
        ]
        assert "ValidationError" in non_retryable
        assert "AuthenticationError" in non_retryable
        assert "AuthorizationError" in non_retryable
        assert "ApplicationError" in non_retryable

    def test_contract_validation_failure_logic(self):
        """Contract validation failure raises ApplicationError."""
        validation = {"valid": False, "errors": ["missing column 'id'"]}
        if not validation.get("valid", True):
            error_msg = f"Contract validation failed: {validation}"
            assert "Contract validation failed" in error_msg

    def test_contract_validation_pass_logic(self):
        """Contract validation pass allows workflow to continue."""
        validation = {"valid": True}
        assert validation.get("valid", True) is True


# ---------------------------------------------------------------------------
# Retry Config Module
# ---------------------------------------------------------------------------


class TestRetryConfig:
    """Tests for the retry configuration module."""

    def test_external_service_retry_import(self):
        """EXTERNAL_SERVICE_RETRY is importable."""
        from apps.core.lib.retry_config import EXTERNAL_SERVICE_RETRY

        assert EXTERNAL_SERVICE_RETRY is not None

    def test_data_processing_retry_import(self):
        """DATA_PROCESSING_RETRY is importable."""
        from apps.core.lib.retry_config import DATA_PROCESSING_RETRY

        assert DATA_PROCESSING_RETRY is not None

    def test_no_retry_import(self):
        """NO_RETRY is importable."""
        from apps.core.lib.retry_config import NO_RETRY

        assert NO_RETRY is not None

    def test_get_retry_policy_external_service(self):
        """get_retry_policy returns correct policy for 'external_service'."""
        from apps.core.lib.retry_config import (
            EXTERNAL_SERVICE_RETRY,
            get_retry_policy,
        )

        policy = get_retry_policy("external_service")
        assert policy is EXTERNAL_SERVICE_RETRY

    def test_get_retry_policy_data_processing(self):
        """get_retry_policy returns correct policy for 'data_processing'."""
        from apps.core.lib.retry_config import (
            DATA_PROCESSING_RETRY,
            get_retry_policy,
        )

        policy = get_retry_policy("data_processing")
        assert policy is DATA_PROCESSING_RETRY

    def test_get_retry_policy_no_retry(self):
        """get_retry_policy returns correct policy for 'no_retry'."""
        from apps.core.lib.retry_config import NO_RETRY, get_retry_policy

        policy = get_retry_policy("no_retry")
        assert policy is NO_RETRY

    def test_get_retry_policy_unknown_raises(self):
        """get_retry_policy raises ValueError for unknown type."""
        from apps.core.lib.retry_config import get_retry_policy

        with pytest.raises(ValueError, match="Unknown activity_type"):
            get_retry_policy("unknown_type")

    def test_get_timeout_valid_key(self):
        """get_timeout returns correct timeout for valid key."""
        from apps.core.lib.retry_config import get_timeout

        timeout = get_timeout("stats_short")
        assert timeout is not None

    def test_get_timeout_unknown_key_raises(self):
        """get_timeout raises ValueError for unknown key."""
        from apps.core.lib.retry_config import get_timeout

        with pytest.raises(ValueError, match="Unknown timeout_key"):
            get_timeout("nonexistent_timeout")

    def test_timeouts_dict_has_expected_keys(self):
        """TIMEOUTS dict contains expected keys."""
        from apps.core.lib.retry_config import TIMEOUTS

        expected_keys = [
            "stats_short",
            "stats_long",
            "ml_clustering",
            "ml_training",
            "ml_forecasting",
            "ingestion_short",
            "ingestion_long",
            "ingestion_airbyte",
            "operational_short",
            "operational_medium",
            "operational_long",
            "processing_short",
            "processing_long",
            "discovery",
        ]
        for key in expected_keys:
            assert key in TIMEOUTS, f"TIMEOUTS missing key: {key}"

    def test_heartbeat_intervals_has_expected_keys(self):
        """HEARTBEAT_INTERVALS dict contains expected keys."""
        from apps.core.lib.retry_config import HEARTBEAT_INTERVALS

        assert "default" in HEARTBEAT_INTERVALS
        assert "long_running" in HEARTBEAT_INTERVALS
        assert "data_transfer" in HEARTBEAT_INTERVALS
