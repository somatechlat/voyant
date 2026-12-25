"""
Forecasting Primitives

Wraps Prophet for Time Series Forecasting.
Implements Roadmap Tier 3 & Phase 3 Items.

prophet is DESIGNED-FORWARD, not a required dependency (absent from
requirements.txt on purpose): no screen spec claims a live Prophet forecasting
feature — the only forecast surface is the `[inferred]` AI-function catalog
placeholder ``forecast(series, horizon)`` (docs/design/screens/
27-retrieval-ai-functions.md §4 catalog rows and §10 honesty table: "AI
function catalog names/signatures — [inferred] Placeholders … pinned at
implementation", AC-27-004). Per VOY-ARCH-LAW-00 §7 this capability probe is an
HONEST state, not a fallback: when prophet is absent the feature reports its
unavailable state (named AnalysisError) and never pretends or substitutes
another engine. Promote prophet to requirements.txt only when a spec claims the
feature live.
"""

import importlib.util
import logging
from typing import Any

import pandas as pd

from apps.core.lib.errors import AnalysisError

logger = logging.getLogger(__name__)

# Honest capability probe for the designed-forward dependency (see module
# docstring + VOY-ARCH-LAW-00 §7: honest unavailable state, never a second path).
PROPHET_AVAILABLE = importlib.util.find_spec("prophet") is not None
if PROPHET_AVAILABLE:
    from prophet import Prophet  # type: ignore[reportMissingImports]


class ForecastPrimitives:
    """
    Time Series Forecasting operations.
    """

    def __init__(self):
        if not PROPHET_AVAILABLE:
            logger.warning(
                "Prophet not installed — forecasting is unavailable "
                "(spec-only · gap: designed-forward dependency, see module docstring)."
            )

    def forecast_prophet(
        self, dates: list[str], values: list[float], periods: int = 30, freq: str = "D"
    ) -> dict[str, Any]:
        """
        Generate forecast using Facebook Prophet.
        """
        if not PROPHET_AVAILABLE:
            # Honest unavailable state — the feature is not faked and no other
            # engine is substituted (VOY-ARCH-LAW-00 §7).
            raise AnalysisError("VYNT-7010", "Prophet library not installed.")

        if len(dates) != len(values):
            raise AnalysisError("VYNT-7011", "Dates and values length mismatch")

        try:
            # Prepare DataFrame for Prophet (ds, y)
            df = pd.DataFrame({"ds": dates, "y": values})
            df["ds"] = pd.to_datetime(df["ds"])

            # Configure & Fit
            m = Prophet()  # type: ignore[reportPossiblyUnbound]
            m.fit(df)

            # Forecast
            future = m.make_future_dataframe(periods=periods, freq=freq)
            forecast = m.predict(future)

            # Extract results
            result_df = forecast[["ds", "yhat", "yhat_lower", "yhat_upper"]].tail(periods)

            return {
                "method": "prophet",
                "forecast_dates": result_df["ds"].dt.strftime("%Y-%m-%d").tolist(),
                "forecast_values": result_df["yhat"].tolist(),
                "lower_bound": result_df["yhat_lower"].tolist(),
                "upper_bound": result_df["yhat_upper"].tolist(),
                "components": {
                    # Prophet components if needed subsequently
                },
            }

        except Exception as e:
            logger.error(f"Prophet forecast failed: {e}")
            raise AnalysisError("VYNT-7012", f"Forecasting Error: {e}")
