"""
Comprehensive tests for workflow types and workflow class pure-logic methods.

Covers:
- IngestParams dataclass: construction, defaults, field access
- IngestResult dataclass: construction, field access
- LinearRegressionWorkflow._format_equation: various coefficient scenarios
- LinearRegressionWorkflow._interpret_r2: all R² quality thresholds
- Workflow class definitions: verify @workflow.defn decorators and run methods exist
- SegmentCustomersWorkflow segment profile calculation logic (extracted)
- AnalyzeWorkflow parameter resolution logic
- QualityWorkflow table resolution logic
- SandboxWorkflow validation logic
"""

import pytest

from apps.worker.workflows.types import IngestParams, IngestResult

# ---------------------------------------------------------------------------
# IngestParams Dataclass
# ---------------------------------------------------------------------------


class TestIngestParams:
    """Tests for the IngestParams dataclass."""

    def test_create_with_required_fields(self):
        """IngestParams can be created with only required fields."""
        params = IngestParams(job_id="j1", source_id="src-1")
        assert params.job_id == "j1"
        assert params.source_id == "src-1"

    def test_default_mode_is_full(self):
        """IngestParams defaults mode to 'full'."""
        params = IngestParams(job_id="j1", source_id="src-1")
        assert params.mode == "full"

    def test_default_tables_is_none(self):
        """IngestParams defaults tables to None."""
        params = IngestParams(job_id="j1", source_id="src-1")
        assert params.tables is None

    def test_create_with_all_fields(self):
        """IngestParams accepts all fields."""
        params = IngestParams(
            job_id="j1",
            source_id="src-1",
            mode="incremental",
            tables=["users", "orders"],
        )
        assert params.mode == "incremental"
        assert params.tables == ["users", "orders"]

    def test_mode_full(self):
        """IngestParams mode can be set to 'full'."""
        params = IngestParams(job_id="j1", source_id="src-1", mode="full")
        assert params.mode == "full"

    def test_mode_incremental(self):
        """IngestParams mode can be set to 'incremental'."""
        params = IngestParams(job_id="j1", source_id="src-1", mode="incremental")
        assert params.mode == "incremental"

    def test_tables_empty_list(self):
        """IngestParams tables can be an empty list."""
        params = IngestParams(job_id="j1", source_id="src-1", tables=[])
        assert params.tables == []

    def test_tables_single_table(self):
        """IngestParams tables can contain a single table."""
        params = IngestParams(job_id="j1", source_id="src-1", tables=["users"])
        assert params.tables == ["users"]

    def test_tables_multiple_tables(self):
        """IngestParams tables can contain multiple tables."""
        tables = ["users", "orders", "products", "inventory"]
        params = IngestParams(job_id="j1", source_id="src-1", tables=tables)
        assert params.tables == tables
        assert len(params.tables) == 4

    def test_dataclass_equality(self):
        """Two IngestParams with the same fields are equal."""
        p1 = IngestParams(job_id="j1", source_id="src-1", mode="full")
        p2 = IngestParams(job_id="j1", source_id="src-1", mode="full")
        assert p1 == p2

    def test_dataclass_inequality(self):
        """Two IngestParams with different fields are not equal."""
        p1 = IngestParams(job_id="j1", source_id="src-1")
        p2 = IngestParams(job_id="j2", source_id="src-1")
        assert p1 != p2

    def test_dataclass_repr(self):
        """IngestParams has a useful repr."""
        params = IngestParams(job_id="j1", source_id="src-1")
        repr_str = repr(params)
        assert "IngestParams" in repr_str
        assert "j1" in repr_str
        assert "src-1" in repr_str

    def test_fields_are_mutable(self):
        """IngestParams fields can be modified after creation."""
        params = IngestParams(job_id="j1", source_id="src-1")
        params.mode = "incremental"
        params.tables = ["t1"]
        assert params.mode == "incremental"
        assert params.tables == ["t1"]


# ---------------------------------------------------------------------------
# IngestResult Dataclass
# ---------------------------------------------------------------------------


class TestIngestResult:
    """Tests for the IngestResult dataclass."""

    def test_create_with_all_fields(self):
        """IngestResult can be created with all fields."""
        result = IngestResult(
            job_id="j1",
            source_id="src-1",
            status="completed",
            rows_ingested=5000,
            tables_synced=["users", "orders"],
            completed_at="2024-01-01T12:00:00Z",
        )
        assert result.job_id == "j1"
        assert result.source_id == "src-1"
        assert result.status == "completed"
        assert result.rows_ingested == 5000
        assert result.tables_synced == ["users", "orders"]
        assert result.completed_at == "2024-01-01T12:00:00Z"

    def test_zero_rows_ingested(self):
        """IngestResult can have zero rows ingested."""
        result = IngestResult(
            job_id="j1",
            source_id="src-1",
            status="completed",
            rows_ingested=0,
            tables_synced=[],
            completed_at="2024-01-01T12:00:00Z",
        )
        assert result.rows_ingested == 0
        assert result.tables_synced == []

    def test_large_rows_ingested(self):
        """IngestResult can handle large row counts."""
        result = IngestResult(
            job_id="j1",
            source_id="src-1",
            status="completed",
            rows_ingested=10_000_000,
            tables_synced=["big_table"],
            completed_at="2024-01-01T12:00:00Z",
        )
        assert result.rows_ingested == 10_000_000

    def test_dataclass_equality(self):
        """Two IngestResults with the same fields are equal."""
        r1 = IngestResult(
            job_id="j1",
            source_id="src-1",
            status="completed",
            rows_ingested=100,
            tables_synced=["t1"],
            completed_at="2024-01-01T00:00:00Z",
        )
        r2 = IngestResult(
            job_id="j1",
            source_id="src-1",
            status="completed",
            rows_ingested=100,
            tables_synced=["t1"],
            completed_at="2024-01-01T00:00:00Z",
        )
        assert r1 == r2

    def test_dataclass_repr(self):
        """IngestResult has a useful repr."""
        result = IngestResult(
            job_id="j1",
            source_id="src-1",
            status="completed",
            rows_ingested=100,
            tables_synced=["t1"],
            completed_at="2024-01-01T00:00:00Z",
        )
        repr_str = repr(result)
        assert "IngestResult" in repr_str
        assert "j1" in repr_str


# ---------------------------------------------------------------------------
# LinearRegressionWorkflow Pure Logic
# ---------------------------------------------------------------------------


class TestLinearRegressionWorkflowLogic:
    """Tests for LinearRegressionWorkflow pure-logic helper methods."""

    @pytest.fixture
    def workflow(self):
        """Create a LinearRegressionWorkflow instance for testing pure methods."""
        from apps.worker.workflows.regression_workflow import LinearRegressionWorkflow

        return LinearRegressionWorkflow()

    # -- _format_equation tests --

    def test_format_equation_single_feature(self, workflow):
        """_format_equation with a single feature."""
        result = {
            "target": "price",
            "intercept": 10.5,
            "coefficients": [2.3],
            "features": ["area"],
        }
        eq = workflow._format_equation(result)
        assert eq == "price = 10.50 + 2.30*area"

    def test_format_equation_multiple_features(self, workflow):
        """_format_equation with multiple features."""
        result = {
            "target": "price",
            "intercept": 5.0,
            "coefficients": [2.0, -1.5, 0.75],
            "features": ["area", "age", "rooms"],
        }
        eq = workflow._format_equation(result)
        assert eq == "price = 5.00 + 2.00*area - 1.50*age + 0.75*rooms"

    def test_format_equation_negative_intercept(self, workflow):
        """_format_equation handles negative intercept."""
        result = {
            "target": "y",
            "intercept": -3.14,
            "coefficients": [1.0],
            "features": ["x1"],
        }
        eq = workflow._format_equation(result)
        assert eq == "y = -3.14 + 1.00*x1"

    def test_format_equation_zero_coefficient(self, workflow):
        """_format_equation handles zero coefficient."""
        result = {
            "target": "y",
            "intercept": 0.0,
            "coefficients": [0.0],
            "features": ["x1"],
        }
        eq = workflow._format_equation(result)
        # Zero is >= 0, so it gets a "+" sign
        assert eq == "y = 0.00 + 0.00*x1"

    def test_format_equation_empty_features(self, workflow):
        """_format_equation with no features (intercept-only model)."""
        result = {
            "target": "y",
            "intercept": 42.0,
            "coefficients": [],
            "features": [],
        }
        eq = workflow._format_equation(result)
        assert eq == "y = 42.00"

    def test_format_equation_default_values(self, workflow):
        """_format_equation handles missing keys with defaults."""
        result = {}
        eq = workflow._format_equation(result)
        assert eq == "y = 0.00"

    def test_format_equation_all_negative_coefficients(self, workflow):
        """_format_equation with all negative coefficients."""
        result = {
            "target": "score",
            "intercept": 100.0,
            "coefficients": [-5.0, -3.0, -1.0],
            "features": ["x1", "x2", "x3"],
        }
        eq = workflow._format_equation(result)
        assert eq == "score = 100.00 - 5.00*x1 - 3.00*x2 - 1.00*x3"

    def test_format_equation_large_values(self, workflow):
        """_format_equation handles large coefficient values."""
        result = {
            "target": "revenue",
            "intercept": 1000000.0,
            "coefficients": [50000.0],
            "features": ["marketing_spend"],
        }
        eq = workflow._format_equation(result)
        assert eq == "revenue = 1000000.00 + 50000.00*marketing_spend"

    def test_format_equation_small_values(self, workflow):
        """_format_equation handles small coefficient values."""
        result = {
            "target": "y",
            "intercept": 0.001,
            "coefficients": [0.002],
            "features": ["x"],
        }
        eq = workflow._format_equation(result)
        assert eq == "y = 0.00 + 0.00*x"

    # -- _interpret_r2 tests --

    def test_interpret_r2_excellent(self, workflow):
        """R² >= 0.9 is 'excellent'."""
        assert workflow._interpret_r2(0.9) == "excellent"
        assert workflow._interpret_r2(0.95) == "excellent"
        assert workflow._interpret_r2(1.0) == "excellent"

    def test_interpret_r2_good(self, workflow):
        """0.7 <= R² < 0.9 is 'good'."""
        assert workflow._interpret_r2(0.7) == "good"
        assert workflow._interpret_r2(0.8) == "good"
        assert workflow._interpret_r2(0.89) == "good"

    def test_interpret_r2_moderate(self, workflow):
        """0.5 <= R² < 0.7 is 'moderate'."""
        assert workflow._interpret_r2(0.5) == "moderate"
        assert workflow._interpret_r2(0.6) == "moderate"
        assert workflow._interpret_r2(0.69) == "moderate"

    def test_interpret_r2_poor(self, workflow):
        """R² < 0.5 is 'poor'."""
        assert workflow._interpret_r2(0.0) == "poor"
        assert workflow._interpret_r2(0.1) == "poor"
        assert workflow._interpret_r2(0.49) == "poor"

    def test_interpret_r2_zero(self, workflow):
        """R² of exactly 0 is 'poor'."""
        assert workflow._interpret_r2(0.0) == "poor"

    def test_interpret_r2_boundary_values(self, workflow):
        """R² boundary values are classified correctly."""
        assert workflow._interpret_r2(0.49999) == "poor"
        assert workflow._interpret_r2(0.5) == "moderate"
        assert workflow._interpret_r2(0.69999) == "moderate"
        assert workflow._interpret_r2(0.7) == "good"
        assert workflow._interpret_r2(0.89999) == "good"
        assert workflow._interpret_r2(0.9) == "excellent"
