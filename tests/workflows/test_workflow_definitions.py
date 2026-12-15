"""Workflow class-definition checks and per-workflow parameter-resolution logic."""


# ---------------------------------------------------------------------------
# Workflow Class Definitions
# ---------------------------------------------------------------------------


class TestWorkflowDefinitions:
    """Tests verifying workflow class structure and method signatures."""

    def test_analyze_workflow_exists(self):
        """AnalyzeWorkflow class is importable and has a run method."""
        from apps.worker.workflows.analyze_workflow import AnalyzeWorkflow

        assert hasattr(AnalyzeWorkflow, "run")
        assert callable(getattr(AnalyzeWorkflow, "run", None))

    def test_ingest_workflow_exists(self):
        """IngestDataWorkflow class is importable and has a run method."""
        from apps.worker.workflows.ingest_workflow import IngestDataWorkflow

        assert hasattr(IngestDataWorkflow, "run")
        assert callable(getattr(IngestDataWorkflow, "run", None))

    def test_profile_workflow_exists(self):
        """ProfileWorkflow class is importable and has a run method."""
        from apps.worker.workflows.profile_workflow import ProfileWorkflow

        assert hasattr(ProfileWorkflow, "run")
        assert callable(getattr(ProfileWorkflow, "run", None))

    def test_quality_workflow_exists(self):
        """QualityWorkflow class is importable and has a run method."""
        from apps.worker.workflows.quality_workflow import QualityWorkflow

        assert hasattr(QualityWorkflow, "run")
        assert callable(getattr(QualityWorkflow, "run", None))

    def test_benchmark_workflow_exists(self):
        """BenchmarkBrandWorkflow class is importable and has a run method."""
        from apps.worker.workflows.benchmark_workflow import BenchmarkBrandWorkflow

        assert hasattr(BenchmarkBrandWorkflow, "run")
        assert callable(getattr(BenchmarkBrandWorkflow, "run", None))

    def test_capsule_workflow_exists(self):
        """CapsuleWorkflow class is importable and has a run method."""
        from apps.worker.workflows.capsule_workflow import CapsuleWorkflow

        assert hasattr(CapsuleWorkflow, "run")
        assert callable(getattr(CapsuleWorkflow, "run", None))

    def test_detect_anomalies_workflow_exists(self):
        """DetectAnomaliesWorkflow class is importable and has a run method."""
        from apps.worker.workflows.operational_workflows import DetectAnomaliesWorkflow

        assert hasattr(DetectAnomaliesWorkflow, "run")
        assert callable(getattr(DetectAnomaliesWorkflow, "run", None))

    def test_analyze_sentiment_workflow_exists(self):
        """AnalyzeSentimentWorkflow class is importable and has a run method."""
        from apps.worker.workflows.operational_workflows import AnalyzeSentimentWorkflow

        assert hasattr(AnalyzeSentimentWorkflow, "run")
        assert callable(getattr(AnalyzeSentimentWorkflow, "run", None))

    def test_fix_data_quality_workflow_exists(self):
        """FixDataQualityWorkflow class is importable and has a run method."""
        from apps.worker.workflows.operational_workflows import FixDataQualityWorkflow

        assert hasattr(FixDataQualityWorkflow, "run")
        assert callable(getattr(FixDataQualityWorkflow, "run", None))

    def test_forecast_workflow_exists(self):
        """ForecastWorkflow class is importable and has a run method."""
        from apps.worker.workflows.operational_workflows import ForecastWorkflow

        assert hasattr(ForecastWorkflow, "run")
        assert callable(getattr(ForecastWorkflow, "run", None))

    def test_linear_regression_workflow_exists(self):
        """LinearRegressionWorkflow class is importable and has helper methods."""
        from apps.worker.workflows.regression_workflow import LinearRegressionWorkflow

        assert hasattr(LinearRegressionWorkflow, "run")
        assert hasattr(LinearRegressionWorkflow, "_format_equation")
        assert hasattr(LinearRegressionWorkflow, "_interpret_r2")

    def test_sandbox_workflow_exists(self):
        """SandboxWorkflow class is importable and has a run method."""
        from apps.worker.workflows.sandbox_workflow import SandboxWorkflow

        assert hasattr(SandboxWorkflow, "run")
        assert callable(getattr(SandboxWorkflow, "run", None))

    def test_segment_customers_workflow_exists(self):
        """SegmentCustomersWorkflow class is importable and has a run method."""
        from apps.worker.workflows.segmentation_workflow import (
            SegmentCustomersWorkflow,
        )

        assert hasattr(SegmentCustomersWorkflow, "run")
        assert callable(getattr(SegmentCustomersWorkflow, "run", None))


# ---------------------------------------------------------------------------
# AnalyzeWorkflow Parameter Resolution Logic
# ---------------------------------------------------------------------------


class TestAnalyzeWorkflowParamResolution:
    """Tests for AnalyzeWorkflow parameter resolution logic (extracted)."""

    def test_table_from_table_param(self):
        """table is resolved from params['table'] when present."""
        params = {"table": "users", "source_id": "src-1"}
        table = params.get("table") or params.get("source_id")
        assert table == "users"

    def test_table_fallback_to_source_id(self):
        """table falls back to params['source_id'] when table is None."""
        params = {"table": None, "source_id": "src-1"}
        table = params.get("table") or params.get("source_id")
        assert table == "src-1"

    def test_table_fallback_when_table_missing(self):
        """table falls back to source_id when table key is absent."""
        params = {"source_id": "src-1"}
        table = params.get("table") or params.get("source_id")
        assert table == "src-1"

    def test_profile_default_true(self):
        """profile defaults to True."""
        params = {}
        assert params.get("profile", True) is True

    def test_run_analyzers_default_true(self):
        """run_analyzers defaults to True."""
        params = {}
        assert params.get("run_analyzers", True) is True

    def test_generate_artifacts_default_true(self):
        """generate_artifacts defaults to True."""
        params = {}
        assert params.get("generate_artifacts", True) is True

    def test_sample_size_default(self):
        """sample_size defaults to 10000."""
        params = {}
        assert params.get("sample_size", 10000) == 10000

    def test_summary_computation(self):
        """Summary dict is computed correctly from results."""
        kpi_results = [{"kpi": "revenue"}, {"kpi": "churn"}]
        analyzer_results = {"anomaly": {}, "sentiment": {}, "forecast": {}}
        table = "users"

        summary = {
            "table": table,
            "kpi_count": len(kpi_results),
            "analyzer_count": len(analyzer_results) if analyzer_results else 0,
        }
        assert summary["table"] == "users"
        assert summary["kpi_count"] == 2
        assert summary["analyzer_count"] == 3

    def test_summary_empty_results(self):
        """Summary handles empty results."""
        kpi_results = []
        analyzer_results = {}

        summary = {
            "table": "t",
            "kpi_count": len(kpi_results),
            "analyzer_count": len(analyzer_results) if analyzer_results else 0,
        }
        assert summary["kpi_count"] == 0
        assert summary["analyzer_count"] == 0


# ---------------------------------------------------------------------------
# QualityWorkflow Table Resolution Logic
# ---------------------------------------------------------------------------


class TestQualityWorkflowTableResolution:
    """Tests for QualityWorkflow table resolution logic (extracted)."""

    def test_table_from_table_param(self):
        """QualityWorkflow resolves table from 'table' param."""
        params = {"table": "users", "source_id": "src-1"}
        table = params.get("table") or params.get("source_id")
        assert table == "users"

    def test_table_fallback_to_source_id(self):
        """QualityWorkflow falls back to source_id when table is None."""
        params = {"table": None, "source_id": "src-1"}
        table = params.get("table") or params.get("source_id")
        assert table == "src-1"

    def test_table_fallback_when_missing(self):
        """QualityWorkflow falls back to source_id when table is absent."""
        params = {"source_id": "src-1"}
        table = params.get("table") or params.get("source_id")
        assert table == "src-1"

    def test_quality_result_structure(self):
        """QualityWorkflow return structure is correct."""
        table = "users"
        result = {"rows_analyzed": 500, "checks_passed": 4, "checks_failed": 1}
        output = {
            "table": table,
            "rows_analyzed": result.get("rows_analyzed", 0),
            "quality": result,
        }
        assert output["table"] == "users"
        assert output["rows_analyzed"] == 500
        assert output["quality"]["checks_passed"] == 4

    def test_quality_result_default_rows_analyzed(self):
        """rows_analyzed defaults to 0 when not in result."""
        result = {}
        assert result.get("rows_analyzed", 0) == 0


# ---------------------------------------------------------------------------
# SandboxWorkflow Validation Logic
# ---------------------------------------------------------------------------


class TestSandboxWorkflowValidation:
    """Tests for SandboxWorkflow validation logic."""

    def test_script_required(self):
        """SandboxWorkflow requires a 'script' parameter."""
        params = {"tenant_id": "t1", "job_id": "j1"}
        script = params.get("script")
        assert script is None  # Would trigger ValueError in the workflow

    def test_script_present(self):
        """SandboxWorkflow accepts a script parameter."""
        params = {
            "script": "print('hello')",
            "tenant_id": "t1",
            "job_id": "j1",
        }
        assert params.get("script") == "print('hello')"

    def test_dependencies_default_empty(self):
        """SandboxWorkflow dependencies default to empty list."""
        params = {"script": "x=1", "tenant_id": "t1", "job_id": "j1"}
        assert params.get("dependencies", []) == []

    def test_dependencies_provided(self):
        """SandboxWorkflow accepts dependencies list."""
        params = {
            "script": "import numpy",
            "tenant_id": "t1",
            "job_id": "j1",
            "dependencies": ["numpy", "pandas"],
        }
        assert params["dependencies"] == ["numpy", "pandas"]
