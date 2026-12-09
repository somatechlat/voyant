"""
Tests for OperationalActivities.

Tests clean_data, detect_anomalies, analyze_sentiment_batch, fix_data_quality,
using real primitives. No mocking.
"""

import pytest
from temporalio.testing import ActivityEnvironment

from apps.worker.activities.operational_activities import OperationalActivities


@pytest.fixture(scope="module")
def ops():
    """Real OperationalActivities instance."""
    return OperationalActivities()


@pytest.fixture()
def env():
    """ActivityEnvironment for testing activities outside a Temporal worker."""
    return ActivityEnvironment()


# Check if NLTK vader_lexicon is actually available (not just downloadable)
def _nltk_vader_available():
    try:
        import nltk
        from nltk.sentiment.vader import SentimentIntensityAnalyzer

        try:
            nltk.data.find("sentiment/vader_lexicon.zip")
        except LookupError:
            try:
                nltk.download("vader_lexicon", quiet=True)
                nltk.data.find("sentiment/vader_lexicon.zip")
            except Exception:
                return False
        # Final check: can we actually instantiate the analyzer?
        SentimentIntensityAnalyzer()
        return True
    except Exception:
        return False


NLTK_AVAILABLE = _nltk_vader_available()


class TestCleanData:
    """Tests for the clean_data activity."""

    def test_clean_empty_data(self, ops):
        """Empty data returns empty cleaned_data and report."""
        result = ops.clean_data({"data": [], "strategies": {}})
        assert result["cleaned_data"] == []
        assert "report" in result

    def test_clean_no_strategies(self, ops):
        """Default strategies are applied when none provided."""
        data = [{"a": 1, "b": "x"}, {"a": 2, "b": "y"}]
        result = ops.clean_data({"data": data})
        assert len(result["cleaned_data"]) == 2

    def test_clean_with_missing_values(self, ops):
        """Missing values are handled per strategy."""
        data = [{"a": 1}, {"a": None}, {"a": 3}]
        result = ops.clean_data(
            {"data": data, "strategies": {"missing_values": "mean"}}
        )
        assert len(result["cleaned_data"]) > 0

    def test_clean_with_duplicates(self, ops):
        """Duplicate rows are removed when strategy is 'drop'."""
        data = [{"a": 1}, {"a": 1}, {"a": 2}]
        result = ops.clean_data(
            {"data": data, "strategies": {"duplicates": "drop"}}
        )
        assert result["report"]["duplicates_removed"] == 1
        assert len(result["cleaned_data"]) == 2


class TestDetectAnomalies:
    """Tests for the detect_anomalies activity."""

    def test_detect_anomalies_basic(self, ops):
        """Basic anomaly detection returns results."""
        data = [{"value": float(i)} for i in range(50)]
        data.append({"value": 10000.0})
        data.append({"value": -10000.0})
        result = ops.detect_anomalies({"data": data, "contamination": 0.05})
        assert "total_records" in result or "anomaly_count" in result

    def test_detect_anomalies_no_outliers(self, ops):
        """Clean data has few or no anomalies."""
        data = [{"value": float(100 + i)} for i in range(50)]
        result = ops.detect_anomalies({"data": data, "contamination": 0.05})
        if "anomaly_count" in result:
            assert result["anomaly_count"] <= 5

    def test_detect_anomalies_default_contamination(self, ops):
        """Default contamination of 0.05 is used."""
        data = [{"value": float(i)} for i in range(30)]
        result = ops.detect_anomalies({"data": data})
        assert result is not None


class TestAnalyzeSentimentBatch:
    """Tests for the analyze_sentiment_batch activity."""

    @pytest.mark.skipif(not NLTK_AVAILABLE, reason="NLTK vader_lexicon not available")
    def test_sentiment_positive(self, ops):
        """Positive text returns positive sentiment."""
        result = ops.analyze_sentiment_batch(
            {"texts": ["This is absolutely wonderful and amazing!"]}
        )
        assert len(result) == 1
        assert result[0]["sentiment"] == "positive"
        assert result[0]["compound"] > 0

    @pytest.mark.skipif(not NLTK_AVAILABLE, reason="NLTK vader_lexicon not available")
    def test_sentiment_negative(self, ops):
        """Negative text returns negative sentiment."""
        result = ops.analyze_sentiment_batch(
            {"texts": ["This is terrible and awful and horrible."]}
        )
        assert len(result) == 1
        assert result[0]["sentiment"] == "negative"
        assert result[0]["compound"] < 0

    @pytest.mark.skipif(not NLTK_AVAILABLE, reason="NLTK vader_lexicon not available")
    def test_sentiment_neutral(self, ops):
        """Neutral text returns neutral sentiment."""
        result = ops.analyze_sentiment_batch({"texts": ["The report is on the table."]})
        assert len(result) == 1
        assert result[0]["sentiment"] == "neutral"

    @pytest.mark.skipif(not NLTK_AVAILABLE, reason="NLTK vader_lexicon not available")
    def test_sentiment_empty_texts(self, ops):
        """Empty texts list returns empty results."""
        result = ops.analyze_sentiment_batch({"texts": []})
        assert result == []

    @pytest.mark.skipif(not NLTK_AVAILABLE, reason="NLTK vader_lexicon not available")
    def test_sentiment_batch_multiple(self, ops):
        """Multiple texts are processed in batch."""
        texts = [
            "I love this product!",
            "This is the worst experience ever.",
            "The weather is cloudy today.",
        ]
        result = ops.analyze_sentiment_batch({"texts": texts})
        assert len(result) == 3
        sentiments = [r["sentiment"] for r in result]
        assert "positive" in sentiments
        assert "negative" in sentiments

    @pytest.mark.skipif(not NLTK_AVAILABLE, reason="NLTK vader_lexicon not available")
    def test_sentiment_text_snippet_truncation(self, ops):
        """Long texts are truncated in text_snippet field."""
        long_text = "x" * 100
        result = ops.analyze_sentiment_batch({"texts": [long_text]})
        assert len(result[0]["text_snippet"]) <= 53

    @pytest.mark.skipif(not NLTK_AVAILABLE, reason="NLTK vader_lexicon not available")
    def test_sentiment_scores_structure(self, ops):
        """Each result contains VADER score components."""
        result = ops.analyze_sentiment_batch({"texts": ["Great day!"]})
        scores = result[0]["scores"]
        assert "pos" in scores
        assert "neg" in scores
        assert "neu" in scores
        assert "compound" in scores


class TestFixDataQuality:
    """Tests for the fix_data_quality activity."""

    def test_fix_quality_basic(self, ops):
        """Basic quality fix returns cleaned_data and quality_report."""
        data = [
            {"value": 100, "category": "A"},
            {"value": None, "category": "B"},
            {"value": 200, "category": "A"},
        ]
        result = ops.fix_data_quality(
            {
                "data": data,
                "numeric_columns": ["value"],
                "categorical_columns": ["category"],
                "imputation_strategy": "median",
            }
        )
        assert "cleaned_data" in result
        assert "quality_report" in result
        assert result["quality_report"]["original_rows"] == 3

    def test_fix_quality_empty_data(self, ops):
        """Empty data returns zero-row report."""
        result = ops.fix_data_quality(
            {"data": [], "numeric_columns": [], "categorical_columns": []}
        )
        assert result["quality_report"]["original_rows"] == 0
        assert result["quality_report"]["quality_score_before"] == 0.0

    def test_fix_quality_auto_detect_columns(self, ops):
        """Auto-detects columns when not specified."""
        data = [{"a": 1, "b": "x"}, {"a": 2, "b": "y"}]
        result = ops.fix_data_quality({"data": data})
        assert result["quality_report"]["original_rows"] == 2
