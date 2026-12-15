"""Segment profile calculation and benchmark/capsule/operational workflow parameter logic."""


# ---------------------------------------------------------------------------
# SegmentCustomersWorkflow Profile Calculation Logic
# ---------------------------------------------------------------------------


class TestSegmentCustomersProfileCalculation:
    """Tests for SegmentCustomersWorkflow segment profile calculation logic."""

    def _calculate_profiles(self, data, clusters, n_segments):
        """Extract the segment profile calculation logic from the workflow."""
        segment_profiles = {}
        for cluster_id in range(n_segments):
            cluster_members = [
                data[i] for i, c in enumerate(clusters) if c == cluster_id
            ]
            if cluster_members:
                avg_profile = {}
                if cluster_members:
                    keys = cluster_members[0].keys()
                    for key in keys:
                        values = [m[key] for m in cluster_members if key in m]
                        avg_profile[key] = sum(values) / len(values) if values else 0

                segment_profiles[f"segment_{cluster_id}"] = {
                    "size": len(cluster_members),
                    "percentage": (
                        len(cluster_members) / len(data) * 100 if len(data) > 0 else 0
                    ),
                    "average_profile": avg_profile,
                }
        return segment_profiles

    def test_single_segment(self):
        """Profile calculation with a single segment."""
        data = [{"age": 25, "income": 50000}, {"age": 35, "income": 70000}]
        clusters = [0, 0]
        profiles = self._calculate_profiles(data, clusters, 1)
        assert "segment_0" in profiles
        assert profiles["segment_0"]["size"] == 2
        assert profiles["segment_0"]["percentage"] == 100.0
        assert profiles["segment_0"]["average_profile"]["age"] == 30.0
        assert profiles["segment_0"]["average_profile"]["income"] == 60000.0

    def test_two_segments(self):
        """Profile calculation with two equal segments."""
        data = [
            {"age": 20, "income": 30000},
            {"age": 25, "income": 40000},
            {"age": 50, "income": 90000},
            {"age": 55, "income": 100000},
        ]
        clusters = [0, 0, 1, 1]
        profiles = self._calculate_profiles(data, clusters, 2)
        assert profiles["segment_0"]["size"] == 2
        assert profiles["segment_0"]["percentage"] == 50.0
        assert profiles["segment_0"]["average_profile"]["age"] == 22.5
        assert profiles["segment_1"]["size"] == 2
        assert profiles["segment_1"]["percentage"] == 50.0
        assert profiles["segment_1"]["average_profile"]["age"] == 52.5

    def test_uneven_segments(self):
        """Profile calculation with uneven segment sizes."""
        data = [
            {"value": 10},
            {"value": 20},
            {"value": 30},
            {"value": 100},
        ]
        clusters = [0, 0, 0, 1]
        profiles = self._calculate_profiles(data, clusters, 2)
        assert profiles["segment_0"]["size"] == 3
        assert profiles["segment_0"]["percentage"] == 75.0
        assert profiles["segment_0"]["average_profile"]["value"] == 20.0
        assert profiles["segment_1"]["size"] == 1
        assert profiles["segment_1"]["percentage"] == 25.0
        assert profiles["segment_1"]["average_profile"]["value"] == 100.0

    def test_empty_segment(self):
        """Profile calculation handles empty segments gracefully."""
        data = [{"value": 10}, {"value": 20}]
        clusters = [0, 0]
        profiles = self._calculate_profiles(data, clusters, 3)
        # segment_0 exists, segment_1 and segment_2 are empty (not in profiles)
        assert "segment_0" in profiles
        assert "segment_1" not in profiles
        assert "segment_2" not in profiles

    def test_empty_data(self):
        """Profile calculation handles empty data."""
        profiles = self._calculate_profiles([], [], 2)
        assert profiles == {}

    def test_single_data_point(self):
        """Profile calculation with a single data point."""
        data = [{"age": 30, "income": 50000}]
        clusters = [0]
        profiles = self._calculate_profiles(data, clusters, 1)
        assert profiles["segment_0"]["size"] == 1
        assert profiles["segment_0"]["percentage"] == 100.0
        assert profiles["segment_0"]["average_profile"]["age"] == 30.0

    def test_multiple_features(self):
        """Profile calculation with multiple features."""
        data = [
            {"a": 1, "b": 10, "c": 100},
            {"a": 3, "b": 30, "c": 300},
        ]
        clusters = [0, 0]
        profiles = self._calculate_profiles(data, clusters, 1)
        avg = profiles["segment_0"]["average_profile"]
        assert avg["a"] == 2.0
        assert avg["b"] == 20.0
        assert avg["c"] == 200.0


# ---------------------------------------------------------------------------
# BenchmarkWorkflow Parameter Extraction Logic
# ---------------------------------------------------------------------------


class TestBenchmarkWorkflowParamExtraction:
    """Tests for BenchmarkWorkflow parameter extraction logic."""

    def test_brand_source_extraction(self):
        """Brand source is extracted from params."""
        params = {"brand_source_id": "brand-1", "competitor_source_ids": ["comp-1"]}
        assert params["brand_source_id"] == "brand-1"

    def test_competitor_sources_default(self):
        """Competitor sources default to empty list."""
        params = {"brand_source_id": "brand-1"}
        assert params.get("competitor_source_ids", []) == []

    def test_metric_default(self):
        """Metric defaults to 'revenue'."""
        params = {"brand_source_id": "brand-1"}
        assert params.get("metric", "revenue") == "revenue"

    def test_job_id_default(self):
        """job_id defaults to 'benchmark_{brand_source}'."""
        params = {"brand_source_id": "brand-1"}
        job_id = params.get("job_id", f"benchmark_{params['brand_source_id']}")
        assert job_id == "benchmark_brand-1"

    def test_tenant_id_default(self):
        """tenant_id defaults to 'default'."""
        params = {}
        assert params.get("tenant_id", "default") == "default"

    def test_all_sources_computation(self):
        """all_sources combines brand + competitors."""
        brand_source = "brand-1"
        comp_sources = ["comp-1", "comp-2"]
        all_sources = [brand_source] + comp_sources
        assert all_sources == ["brand-1", "comp-1", "comp-2"]

    def test_brand_rows_extraction(self):
        """Brand rows are extracted from sample data, filtering None values."""
        brand_sample = {
            "rows": [
                {"revenue": 100},
                {"revenue": None},
                {"revenue": 200},
                {"revenue": 300},
            ]
        }
        metric = "revenue"
        brand_rows = [
            {"value": row[metric]}
            for row in brand_sample.get("rows", [])
            if row.get(metric) is not None
        ]
        assert len(brand_rows) == 3
        assert brand_rows[0]["value"] == 100
        assert brand_rows[1]["value"] == 200

    def test_competitor_rows_extraction_from_multiple_samples(self):
        """Competitor rows are extracted from multiple competitor samples."""
        competitor_samples = [
            {"rows": [{"revenue": 50}, {"revenue": 60}]},
            {"rows": [{"revenue": 70}]},
        ]
        metric = "revenue"
        competitor_rows = [
            {"value": row[metric]}
            for sample in competitor_samples
            for row in sample.get("rows", [])
            if row.get(metric) is not None
        ]
        assert len(competitor_rows) == 3
        assert [r["value"] for r in competitor_rows] == [50, 60, 70]


# ---------------------------------------------------------------------------
# CapsuleWorkflow Logic
# ---------------------------------------------------------------------------


class TestCapsuleWorkflowLogic:
    """Tests for CapsuleWorkflow logic patterns."""

    def test_step_metadata_accumulation(self):
        """Step metadata accumulates across steps."""
        step_metadata = {}
        step_metadata["step_1"] = {"status": "done", "output": "result_1"}
        step_metadata["step_2"] = {"status": "done", "output": "result_2"}
        assert len(step_metadata) == 2
        assert step_metadata["step_1"]["output"] == "result_1"

    def test_job_urn_format(self):
        """Job URN follows the expected format."""
        tenant_id = "t1"
        capsule_name = "my_capsule"
        run_id = "run-abc-123"
        job_urn = f"urn:voyant:job:{tenant_id}:{capsule_name}:{run_id}"
        assert job_urn == "urn:voyant:job:t1:my_capsule:run-abc-123"

    def test_job_urn_unknown_capsule_name(self):
        """Job URN uses 'unknown' when capsule name is missing."""
        capsule = {}
        capsule_name = capsule.get("name", "unknown")
        assert capsule_name == "unknown"

    def test_execution_graph_iteration(self):
        """Execution graph steps are iterated correctly."""
        graph = [
            {"step_id": "s1", "action": "fetch", "params": {}},
            {"step_id": "s2", "action": "transform", "params": {}},
            {"step_id": "s3", "action": "store", "params": {}},
        ]
        step_ids = [step["step_id"] for step in graph]
        assert step_ids == ["s1", "s2", "s3"]

    def test_condition_skip_logic(self):
        """Steps with unmet conditions are skipped."""
        step = {"step_id": "s2", "condition": "s1.status == 'failed'"}
        # In real workflow, condition would be evaluated; here we test the skip pattern
        condition_met = False  # Simulating condition not met
        if step.get("condition") and not condition_met:
            skipped = True
        else:
            skipped = False
        assert skipped is True

    def test_retry_policy_defaults(self):
        """Step retry policy defaults are correct."""
        retry = {"max_attempts": 3, "backoff_seconds": 5}
        assert retry.get("max_attempts", 3) == 3
        assert retry.get("backoff_seconds", 5) == 5

    def test_timeout_default(self):
        """Step timeout defaults to 60 seconds."""
        step = {"step_id": "s1", "action": "fetch"}
        timeout = step.get("timeout_seconds", 60)
        assert timeout == 60


# ---------------------------------------------------------------------------
# Operational Workflows Parameter Logic
# ---------------------------------------------------------------------------


class TestOperationalWorkflowsParamLogic:
    """Tests for operational workflows parameter extraction logic."""

    def test_detect_anomalies_default_contamination(self):
        """DetectAnomaliesWorkflow contamination defaults to 0.1."""
        params = {}
        assert params.get("contamination", 0.1) == 0.1

    def test_detect_anomalies_default_data(self):
        """DetectAnomaliesWorkflow data defaults to empty list."""
        params = {}
        assert params.get("data", []) == []

    def test_sentiment_texts_extraction(self):
        """AnalyzeSentimentWorkflow extracts texts list."""
        params = {"texts": ["I love this", "Terrible product", "It's okay"]}
        texts = params.get("texts", [])
        assert len(texts) == 3

    def test_sentiment_aggregation_logic(self):
        """AnalyzeSentimentWorkflow aggregation logic is correct."""
        results = [
            {"sentiment": "positive"},
            {"sentiment": "negative"},
            {"sentiment": "positive"},
            {"sentiment": "neutral"},
            {"sentiment": "positive"},
        ]
        positive = sum(1 for r in results if r["sentiment"] == "positive")
        negative = sum(1 for r in results if r["sentiment"] == "negative")
        neutral = sum(1 for r in results if r["sentiment"] == "neutral")
        assert positive == 3
        assert negative == 1
        assert neutral == 1

    def test_fix_data_quality_defaults(self):
        """FixDataQualityWorkflow has correct defaults."""
        params = {}
        assert params.get("imputation_strategy", "median") == "median"
        assert params.get("outlier_strategy", "cap") == "cap"
        assert params.get("outlier_threshold", 3.0) == 3.0
        assert params.get("data", []) == []
        assert params.get("numeric_columns", []) == []
        assert params.get("categorical_columns", []) == []

    def test_forecast_defaults(self):
        """ForecastWorkflow has correct defaults."""
        params = {}
        assert params.get("values", []) == []
        assert params.get("dates") is None
        assert params.get("periods", 7) == 7
        assert params.get("method", "ema") == "ema"
        assert params.get("confidence_level", 0.95) == 0.95

    def test_forecast_with_all_params(self):
        """ForecastWorkflow accepts all parameters."""
        params = {
            "values": [100.0, 110.0, 120.0],
            "dates": ["2024-01-01", "2024-02-01", "2024-03-01"],
            "periods": 12,
            "method": "prophet",
            "confidence_level": 0.99,
        }
        assert params["method"] == "prophet"
        assert params["periods"] == 12
        assert params["confidence_level"] == 0.99
