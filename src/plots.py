"""Static (matplotlib) figures used in the research paper and the notebook."""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt  # backend: Agg when headless, inline in notebooks
import numpy as np
import pandas as pd

from .features import DAY_ORDER
from .kpis import heat_table, kpi_table, yearly_summary

NAVY, TEAL, AMBER, RED, GREY = "#1F3A5F", "#2A9D8F", "#E9A23B", "#D1495B", "#8A94A6"
SEASON_COLORS = {"Summer": AMBER, "Shoulder": TEAL, "Off-season": NAVY}

plt.rcParams.update({
    "figure.dpi": 110, "savefig.dpi": 200, "font.size": 10, "axes.titlesize": 12,
    "axes.titleweight": "bold", "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": 0.25, "legend.frameon": False,
})


def _save(fig, out: Path | None):
    fig.tight_layout()
    if out is not None:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(out, bbox_inches="tight")
    return fig


def fig_timeline(df, out=None):
    daily = df.groupby("date")["total_load"].sum()
    fig, ax = plt.subplots(figsize=(11, 4))
    ax.plot(daily.index, daily.values, color=GREY, lw=0.4, alpha=0.6, label="Daily activity")
    ax.plot(daily.index, daily.rolling(14, center=True, min_periods=7).mean(), color=NAVY, lw=1.6, label="14-day rolling mean")
    for label, a, b in [("2017 high-water closures*", "2017-04-15", "2017-08-31"), ("COVID-19", "2020-03-15", "2021-06-30")]:
        ax.axvspan(pd.Timestamp(a), pd.Timestamp(b), color=RED, alpha=0.08)
        ax.text(pd.Timestamp(a), ax.get_ylim()[1] * 0.93, label, color=RED, fontsize=8)
    ax.set_title("Total ticket activity per day, 2015-2025 (sales + redemptions, spikes smoothed)")
    ax.set_ylabel("Tickets per day")
    ax.legend(loc="upper left", bbox_to_anchor=(0.0, 0.88))
    return _save(fig, out)


def fig_hourly_profile(df, out=None):
    sw = df[df["in_service"]]
    prof = sw.groupby("hour").agg(sales=("sales_clean", "mean"), redemptions=("redemptions_clean", "mean"))
    fig, ax = plt.subplots(figsize=(9, 4))
    w = 0.4
    ax.bar(prof.index - w / 2, prof["sales"], w, color=AMBER, label="Sales")
    ax.bar(prof.index + w / 2, prof["redemptions"], w, color=NAVY, label="Redemptions")
    ax.set_xticks(prof.index)
    ax.set_xlabel("Hour of day (interval start)")
    ax.set_ylabel("Mean tickets per 15 min")
    ax.set_title("Average ticket sales vs redemptions by hour (06:00-23:00)")
    ax.legend()
    return _save(fig, out)


def fig_spike_example(grid_raw_clean, day="2023-08-15", out=None):
    d = grid_raw_clean.loc[day]
    d = d[(d.index.hour >= 14) & (d.index.hour < 23)]
    raw = d["sales"] + d["redemptions"]
    clean = d["sales_clean"] + d["redemptions_clean"]
    fig, ax = plt.subplots(figsize=(9, 3.8))
    ax.plot(raw.index, raw, color=RED, marker="o", ms=3, lw=1, label="Raw (sales + redemptions)")
    ax.plot(clean.index, clean, color=NAVY, marker="o", ms=3, lw=1, label="After rolling-median smoothing")
    ax.set_title(f"Spike handling example - {day}")
    ax.set_ylabel("Tickets per 15 min")
    ax.legend()
    return _save(fig, out)


def fig_heatmaps(df, out=None):
    panels = [
        ("Summer", "congested", "Congested share - Summer", "Reds"),
        ("Summer", "idle_sustained", "Sustained-idle share - Summer", "Blues"),
        ("Off-season", "idle_sustained", "Sustained-idle share - Off-season", "Blues"),
    ]
    fig, axes = plt.subplots(1, 3, figsize=(14, 5.2), sharey=True)
    for ax, (season, metric, title, cmap) in zip(axes, panels):
        part = df[df["season"] == season]
        pt = heat_table(part, metric).reindex(columns=DAY_ORDER)
        im = ax.imshow(pt.values, aspect="auto", cmap=cmap, vmin=0, vmax=1, origin="upper")
        ax.set_xticks(range(7), DAY_ORDER)
        ax.set_yticks(range(len(pt.index)), [f"{h:02d}:00" for h in pt.index])
        ax.set_title(title, fontsize=10)
        ax.grid(False)
        fig.colorbar(im, ax=ax, fraction=0.046, pad=0.03, format="{x:.0%}")
    fig.suptitle("Where congestion and idle capacity concentrate (hour x weekday)", fontweight="bold", y=1.02)
    return _save(fig, out)


def fig_seasonal_kpis(df, out=None):
    t = kpi_table(df, ["season", "daytype"])
    t["label"] = t["season"].astype(str) + "\n" + t["daytype"]
    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    for ax, (col, title) in zip(axes, [("cur_pct", "Capacity Utilization Ratio (%)"),
                                       ("cpi_pct", "Congestion Pressure Index (%)"),
                                       ("idle_pct", "Idle Capacity (%)")]):
        ax.bar(t["label"], t[col], color=[SEASON_COLORS[s] for s in t["season"]])
        ax.set_title(title, fontsize=10)
        ax.tick_params(axis="x", labelsize=8)
        for i, v in enumerate(t[col]):
            ax.text(i, v + 0.5, f"{v:.1f}", ha="center", fontsize=8)
    return _save(fig, out)


def fig_yearly(df, out=None):
    y = yearly_summary(df)
    fig, ax = plt.subplots(figsize=(10, 4.2))
    bars = ax.bar(y["year"].astype(str), y["total_tickets"] / 1e6, color=TEAL, alpha=0.85, label="Total tickets (millions, left axis)")
    ax.set_ylabel("Total tickets (millions)")
    ax2 = ax.twinx()
    l1, = ax2.plot(y["year"].astype(str), y["idle_pct"], color=NAVY, marker="o", label="Idle capacity % (right axis)")
    l2, = ax2.plot(y["year"].astype(str), y["cpi_pct"], color=RED, marker="s", label="Congestion pressure % (right axis)")
    ax2.set_ylabel("% of service intervals")
    ax2.set_ylim(0, 100)
    ax2.grid(False)
    ax.legend(handles=[bars, l1, l2], loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=3)
    ax.set_title("Yearly volume and efficiency KPIs (2015 = May-Dec only)")
    return _save(fig, out)


def fig_strain_hist(df, out=None):
    sw = df[df["in_service"] & (df["strain_run_id"] >= 0)]
    runs = sw.groupby("strain_run_id").agg(len=("strain_run_len", "first"), daytype=("daytype", "first"))
    fig, ax = plt.subplots(figsize=(8, 3.8))
    bins = np.arange(1, 42, 2)
    for dt, color in [("Weekday", TEAL), ("Weekend", AMBER)]:
        ax.hist(runs.loc[runs["daytype"] == dt, "len"] * 15 / 60, bins=bins * 15 / 60, alpha=0.7, color=color, label=dt)
    ax.set_xlabel("Duration of sustained high-pressure run (hours)")
    ax.set_ylabel("Number of runs (2015-2025)")
    ax.set_title("Peak strain duration: weekday vs weekend")
    ax.legend()
    return _save(fig, out)


def fig_load_duration(df, out=None):
    sw = df[df["in_service"]]
    s = np.sort(sw["oli"].to_numpy())[::-1]
    x = np.arange(1, len(s) + 1) / len(s) * 100
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(x, s, color=NAVY, lw=2)
    ax.axhline(0.6, color=RED, ls="--", lw=1)
    ax.text(60, 0.62, "congestion threshold (OLI 0.60)", color=RED, fontsize=8)
    ax.axhline(0.1, color=GREY, ls="--", lw=1)
    ax.text(60, 0.12, "idle threshold (OLI 0.10)", color=GREY, fontsize=8)
    ax.set_xlabel("% of service-window intervals (ranked busiest to quietest)")
    ax.set_ylabel("Operational Load Index")
    ax.set_title("Load-duration curve: a few intervals do most of the work")
    return _save(fig, out)
