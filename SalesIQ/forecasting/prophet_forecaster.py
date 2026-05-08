from __future__ import annotations

from datetime import date

import pandas as pd
from prophet import Prophet


class ProphetForecaster:
    """
    Reusable Prophet forecaster for monthly revenue series.

    Input history is a list of (month_start_date, revenue).
    """

    def __init__(self) -> None:
        self.model = Prophet(
            yearly_seasonality=True,
            weekly_seasonality=False,
            daily_seasonality=False,
            interval_width=0.9,
            changepoint_prior_scale=0.15,
        )

    def fit_predict(self, history: list[tuple[date, float]], periods: int = 12) -> dict:
        if not history:
            return {"history": [], "forecast": [], "components": None}

        df = pd.DataFrame(history, columns=["ds", "y"])
        df["ds"] = pd.to_datetime(df["ds"])
        df["y"] = pd.to_numeric(df["y"], errors="coerce").fillna(0.0)

        # Prophet expects enough datapoints; keep it stable for smaller datasets.
        if len(df) < 3:
            out_hist = [{"ds": d.date(), "y": float(y)} for d, y in zip(df["ds"], df["y"])]
            return {"history": out_hist, "forecast": [], "components": None}

        self.model.fit(df)
        future = self.model.make_future_dataframe(periods=periods, freq="MS", include_history=True)
        fcst = self.model.predict(future)

        # Only return points that are beyond the last history month as "forecast"
        last_hist = df["ds"].max()
        fcst_hist = fcst[fcst["ds"] <= last_hist].copy()
        fcst_future = fcst[fcst["ds"] > last_hist].copy()

        history_out = [{"ds": r.ds.date(), "y": float(r.y)} for r in df.itertuples(index=False)]
        forecast_out = [
            {
                "ds": r.ds.date(),
                "yhat": float(r.yhat),
                "yhat_lower": float(r.yhat_lower),
                "yhat_upper": float(r.yhat_upper),
            }
            for r in fcst_future.itertuples(index=False)
        ]

        components = {
            "trend": [
                {"ds": r.ds.date(), "value": float(r.trend)}
                for r in fcst.itertuples(index=False)
                if "trend" in fcst.columns
            ],
            "yearly": [
                {"ds": r.ds.date(), "value": float(getattr(r, "yearly", 0.0))}
                for r in fcst.itertuples(index=False)
                if "yearly" in fcst.columns
            ],
        }

        return {"history": history_out, "forecast": forecast_out, "components": components}

