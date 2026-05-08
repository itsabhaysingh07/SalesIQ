from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import numpy as np


@dataclass(frozen=True)
class InsightItem:
    category: str
    message: str
    severity: str = "info"  # info|watch|risk|opportunity


def _pct(v: float) -> str:
    return f"{v*100:.1f}%"


def _money(v: float) -> str:
    if abs(v) >= 1_000_000:
        return f"${v/1_000_000:.2f}M"
    if abs(v) >= 1_000:
        return f"${v/1_000:.2f}K"
    return f"${v:.2f}"


def generate_insights(
    *,
    monthly_series: list[tuple[date, float]],
    total_revenue: float,
    total_profit: float,
    category_mix: list[dict],
    region_mix: list[dict],
    top_customers: list[dict],
) -> list[InsightItem]:
    insights: list[InsightItem] = []

    # MoM trend insight
    if len(monthly_series) >= 2:
        cur_m, cur = monthly_series[-1]
        prev_m, prev = monthly_series[-2]
        if prev > 0:
            mom = (cur - prev) / prev
            sev = "risk" if mom <= -0.10 else "opportunity" if mom >= 0.10 else "info"
            direction = "declined" if mom < 0 else "grew"
            insights.append(
                InsightItem(
                    category="Trend",
                    severity=sev,
                    message=f"Monthly revenue {direction} {_pct(abs(mom))} month-over-month (latest: {cur_m.isoformat()}).",
                )
            )

    # Profit contribution: top category share
    if category_mix:
        total_profit_abs = sum(float(r.get("profit", 0) or 0) for r in category_mix) or total_profit
        top = max(category_mix, key=lambda r: float(r.get("profit", 0) or 0))
        share = (float(top.get("profit", 0) or 0) / total_profit_abs) if total_profit_abs else 0.0
        insights.append(
            InsightItem(
                category="Mix",
                severity="info",
                message=f"{top['label']} contributes {_pct(share)} of total profit.",
            )
        )

    # Region watchlist: worst margin among top regions (by revenue list)
    if region_mix:
        worst = min(region_mix, key=lambda r: float(r.get("margin", 0) or 0))
        worst_margin = float(worst.get("margin", 0) or 0)
        sev = "watch" if worst_margin < 0.08 else "info"
        insights.append(
            InsightItem(
                category="Regional",
                severity=sev,
                message=f"{worst['label']} has the lowest profit margin among top regions at {_pct(worst_margin)}.",
            )
        )

    # Customer concentration (top 10 revenue share)
    if top_customers:
        top10 = top_customers[:10]
        top10_rev = sum(float(r.get("lifetime_revenue", 0) or 0) for r in top10)
        share = top10_rev / total_revenue if total_revenue else 0.0
        sev = "watch" if share >= 0.45 else "info"
        insights.append(
            InsightItem(
                category="Customer",
                severity=sev,
                message=f"Top 10 customers drive {_pct(share)} of revenue, indicating {'high' if share>=0.45 else 'moderate'} concentration.",
            )
        )

    # Simple anomaly detection: last 12 months z-score on MoM deltas
    if len(monthly_series) >= 8:
        ys = np.array([y for _, y in monthly_series], dtype=float)
        deltas = np.diff(ys)
        window = deltas[-12:] if deltas.size >= 12 else deltas
        if window.size >= 6 and np.std(window) > 0:
            z = (window[-1] - np.mean(window)) / np.std(window)
            if abs(z) >= 2.0:
                sev = "risk" if z < 0 else "opportunity"
                insights.append(
                    InsightItem(
                        category="Anomaly",
                        severity=sev,
                        message=f"Latest month revenue change is statistically unusual (z-score {z:.2f}); validate drivers (pricing, discounting, region/category mix).",
                    )
                )

    # Executive profitability summary
    if total_revenue:
        margin = total_profit / total_revenue
        insights.append(
            InsightItem(
                category="Executive",
                severity="info",
                message=f"Overall profitability is {_pct(margin)} on {_money(total_revenue)} revenue.",
            )
        )

    return insights

