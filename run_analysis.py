"""
Reproduce every figure and table used in the research paper.

    python run_analysis.py

Outputs
    reports/figures/*.png          figures for the paper
    data/processed/*.csv           small summary tables (safe to commit)
    reports/results.json           headline numbers quoted in the paper
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from src import plots
from src.features import aggregate, build_features
from src.kpis import compute_kpis, kpi_table, low_utilisation_windows, yearly_summary
from src.pipeline import load_clean, load_raw, build_full_grid, smooth_spikes

ROOT = Path(__file__).parent
RAW = ROOT / "data" / "raw" / "Toronto_Island_Ferry_Tickets.csv"
FIG = ROOT / "reports" / "figures"
PROC = ROOT / "data" / "processed"


def main() -> dict:
    FIG.mkdir(parents=True, exist_ok=True)
    PROC.mkdir(parents=True, exist_ok=True)

    grid, quality = load_clean(RAW)
    df = build_features(grid)
    ref = df.attrs["ref_capacity"]
    sw = df[df["in_service"]]

    # ---------------- figures ----------------
    plots.fig_timeline(df, FIG / "fig3_timeline.png")
    plots.fig_hourly_profile(df, FIG / "fig4_hourly_profile.png")
    plots.fig_spike_example(grid, "2023-08-15", FIG / "fig1_spike_example.png")
    plots.fig_heatmaps(df, FIG / "fig6_heatmaps.png")
    plots.fig_seasonal_kpis(df, FIG / "fig5_seasonal_kpis.png")
    plots.fig_yearly(df, FIG / "fig8_yearly_trend.png")
    plots.fig_strain_hist(df, FIG / "fig7_strain_duration.png")
    plots.fig_load_duration(df, FIG / "fig2_load_duration.png")

    # ---------------- tables ----------------
    aggregate(df, "Daily").round(4).to_csv(PROC / "daily_summary.csv")
    aggregate(df, "Hourly").groupby(lambda t: t.hour)[["sales", "redemptions", "utilisation"]].mean().round(4).to_csv(
        PROC / "hourly_profile.csv")
    yearly = yearly_summary(df).round(3)
    yearly.to_csv(PROC / "kpi_by_year.csv", index=False)
    by_season_day = kpi_table(df, ["season", "daytype"]).round(3)
    by_season_day.to_csv(PROC / "kpi_by_season_daytype.csv", index=False)
    by_band = kpi_table(df[df["in_service"]], "day_band").round(3)
    by_band.to_csv(PROC / "kpi_by_day_band.csv", index=False)
    windows = low_utilisation_windows(df).round(3)
    windows.to_csv(PROC / "low_utilisation_windows.csv", index=False)

    # ---------------- sensitivity ----------------
    sens = []
    for it in (0.05, 0.10, 0.15):
        for ct in (0.5, 0.6, 0.7):
            k = compute_kpis(build_features(grid, idle_threshold=it, congestion_threshold=ct).pipe(lambda d: d[d["season"] == "Summer"]))
            sens.append({"idle_threshold": it, "congestion_threshold": ct, "summer_idle_pct": k["idle_pct"],
                         "summer_cpi_pct": k["cpi_pct"], "summer_strain_mean_min": k["strain_mean_min"]})
    pd.DataFrame(sens).round(2).to_csv(PROC / "threshold_sensitivity.csv", index=False)

    # ---------------- headline numbers ----------------
    daily = df.groupby("date")["total_load"].sum().sort_values(ascending=False)
    summer_daily = (
        df[(df["season"] == "Summer") & df["in_service"]].groupby(["date", "daytype"])["total_load"].sum().reset_index()
    )
    wk = summer_daily.loc[summer_daily["daytype"] == "Weekday", "total_load"]
    we = summer_daily.loc[summer_daily["daytype"] == "Weekend", "total_load"]
    sw_sorted = sw["total_load"].sort_values(ascending=False)
    cong_hours = lambda dt: (
        df[(df["season"] == "Summer") & (df["daytype"] == dt) & df["in_service"]].groupby("date")["congested"].sum() * 0.25
    )

    results = {
        "quality": {k: (v if not isinstance(v, (pd.Timestamp,)) else str(v)) for k, v in quality.items() if k != "gap_distribution_min"},
        "reference_capacity_per_15min": ref,
        "overall_kpis": {k: float(v) for k, v in compute_kpis(df).items()},
        "top10pct_days_share_of_load": float(daily.head(int(len(daily) * 0.1)).sum() / daily.sum()),
        "summer_share_of_tickets": float(df.loc[df["season"] == "Summer", "total_load"].sum() / df["total_load"].sum()),
        "top5pct_intervals_share_of_load": float(sw_sorted.head(int(len(sw_sorted) * 0.05)).sum() / sw_sorted.sum()),
        "summer_daily_median_weekday": float(wk.median()),
        "summer_daily_median_weekend": float(we.median()),
        "summer_weekend_to_weekday_ratio": float(we.median() / wk.median()),
        "mannwhitney_p": float(stats.mannwhitneyu(we, wk).pvalue),
        "summer_weekend_congested_hours_mean": float(cong_hours("Weekend").mean()),
        "summer_weekday_congested_hours_mean": float(cong_hours("Weekday").mean()),
        "busiest_days": {str(k.date()): float(v) for k, v in daily.head(5).items()},
        "low_util_windows_total": int(len(windows)),
        "low_util_windows_by_season": windows.groupby("season", observed=True).size().to_dict(),
    }
    (ROOT / "reports" / "results.json").write_text(json.dumps(results, indent=2, default=str))
    return results


if __name__ == "__main__":
    res = main()
    print("Done. Reference capacity:", round(res["reference_capacity_per_15min"], 1))
    print(json.dumps({k: v for k, v in res.items() if k not in ("quality",)}, indent=2, default=str)[:3000])
