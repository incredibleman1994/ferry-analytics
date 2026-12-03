"""
Key Performance Indicators and comparative-efficiency tables.

All KPIs are computed on service-window intervals (06:00-23:00) of the *cleaned* series.

Capacity Utilization Ratio (CUR)     mean 15-min load / reference capacity (%)
Congestion Pressure Index (CPI)      % of service intervals at/above the congestion threshold
Idle Capacity Percentage             % of service intervals inside a sustained idle run
Peak Strain Duration                 mean length (minutes) of sustained congestion runs
Operational Variability Score (OVS)  coefficient of variation of daily total activity
"""
from __future__ import annotations

import numpy as np
import pandas as pd

INTERVAL_MIN = 15


def compute_kpis(df: pd.DataFrame) -> dict:
    """KPIs for any slice of the feature frame (must contain threshold features)."""
    sw = df[df["in_service"]]
    if sw.empty:
        return {k: np.nan for k in (
            "cur_pct", "cpi_pct", "idle_pct", "strain_mean_min", "strain_max_min",
            "strain_runs", "ovs", "mean_daily_load", "peak_oli", "service_intervals")}

    cur = 100 * sw["cur"].mean()  # cur = total_load / reference capacity (per interval)

    # one row per sustained-congestion run
    runs = sw[sw["strain_run_id"] >= 0].groupby("strain_run_id")["strain_run_len"].first()
    daily = sw.groupby("date")["total_load"].sum()
    daily = daily[daily > 0]
    ovs = daily.std(ddof=0) / daily.mean() if len(daily) > 1 and daily.mean() > 0 else np.nan

    return {
        "cur_pct": cur,
        "cpi_pct": 100 * sw["congested"].mean(),
        "idle_pct": 100 * sw["idle_sustained"].mean(),
        "strain_mean_min": runs.mean() * INTERVAL_MIN if len(runs) else 0.0,
        "strain_max_min": runs.max() * INTERVAL_MIN if len(runs) else 0.0,
        "strain_runs": int(len(runs)),
        "ovs": ovs,
        "mean_daily_load": daily.mean() if len(daily) else np.nan,
        "peak_oli": sw["oli"].max(),
        "service_intervals": int(len(sw)),
    }


def kpi_table(df: pd.DataFrame, by: str | list[str]) -> pd.DataFrame:
    """KPIs for every group of ``by`` (e.g. 'year', ['season', 'daytype'])."""
    rows = []
    for key, part in df.groupby(by, observed=True):
        k = compute_kpis(part)
        k.update(dict(zip([by] if isinstance(by, str) else by, key if isinstance(key, tuple) else (key,))))
        k["total_tickets"] = int(part["sales_clean"].sum() + part["redemptions_clean"].sum())
        rows.append(k)
    cols = ([by] if isinstance(by, str) else list(by))
    out = pd.DataFrame(rows)
    return out[cols + [c for c in out.columns if c not in cols]]


def heat_table(df: pd.DataFrame, value: str, index: str = "hour", columns: str = "day_name") -> pd.DataFrame:
    """Pivot a service-window metric into an index x columns matrix (mean of the metric)."""
    sw = df[df["in_service"]].copy()
    sw[value] = sw[value].astype(float)
    return sw.pivot_table(index=index, columns=columns, values=value, aggfunc="mean", observed=True)


def low_utilisation_windows(
    df: pd.DataFrame,
    min_activity_share: float = 0.5,
    idle_share_min: float = 0.5,
) -> pd.DataFrame:
    """Find (season, daytype, hour) cells that look like 'service is running but little is using it'.

    The data contains no timetable or cost figures, so a cell is a *candidate* high-cost /
    low-utilisation window when
      * redemptions are recorded in at least `min_activity_share` of its intervals
        (evidence that ferries are operating and being scanned), yet
      * at least `idle_share_min` of its intervals are in a sustained-idle run.
    """
    sw = df[df["in_service"]]
    g = sw.groupby(["season", "daytype", "hour"], observed=True)
    out = g.agg(
        mean_load=("total_load", "mean"),
        mean_cur_pct=("cur", lambda s: 100 * s.mean()),
        idle_share=("idle_sustained", "mean"),
        activity_share=("redemptions_clean", lambda s: (s > 0).mean()),
        intervals=("total_load", "size"),
    ).reset_index()
    flag = (out["activity_share"] >= min_activity_share) & (out["idle_share"] >= idle_share_min)
    return out[flag].sort_values(["idle_share", "mean_load"], ascending=[False, True]).reset_index(drop=True)


def yearly_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Yearly volumes + KPIs; adds % change versus the 2019 pre-pandemic baseline."""
    k = kpi_table(df, "year")
    vol = df.groupby("year").agg(sales=("sales_clean", "sum"), redemptions=("redemptions_clean", "sum"))
    k = k.merge(vol, left_on="year", right_index=True)
    base = k.loc[k["year"] == 2019, "total_tickets"]
    if len(base):
        k["vs_2019_pct"] = 100 * (k["total_tickets"] / base.iloc[0] - 1)
    return k
