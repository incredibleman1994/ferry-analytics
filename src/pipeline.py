"""
Data ingestion, quality checks and cleaning for the Toronto Island Ferry ticket data.

Pipeline
--------
1. load_raw()          read the CSV, parse timestamps, convert interval-END to interval-START
2. quality_report()    missing intervals, zero/negative counts, long gaps
3. build_full_grid()   re-index to a complete 15-minute grid (absent rows = zero activity)
4. smooth_spikes()     Hampel-style rolling-median filter for isolated extreme spikes
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

INTERVAL = pd.Timedelta(minutes=15)

# Core public service window used for utilisation analysis (interval START hour).
# 06:00 <= start < 23:00. Overnight rows exist in the data (mostly advance sales)
# but are not treated as "capacity" periods.
SERVICE_START_HOUR = 6
SERVICE_END_HOUR = 23

COLUMN_MAP = {
    "_id": "id",
    "Sales Count": "sales",
    "Redemption Count": "redemptions",
}


# --------------------------------------------------------------------------- #
# 1. Load
# --------------------------------------------------------------------------- #
def load_raw(path: str | Path) -> pd.DataFrame:
    """Read the raw CSV and return a tidy, time-sorted frame.

    The source ``Timestamp`` is the *end* of each 15-minute interval. We subtract 15
    minutes so every row is labelled with the interval it actually covers
    (``interval_start``). This keeps hourly/daily roll-ups correct.
    """
    df = pd.read_csv(path).rename(columns=COLUMN_MAP)
    df["timestamp_end"] = pd.to_datetime(df["Timestamp"])
    df["interval_start"] = df["timestamp_end"] - INTERVAL
    df = (
        df.drop(columns=["Timestamp"])
        .sort_values("interval_start")
        .reset_index(drop=True)
    )
    return df[["id", "interval_start", "timestamp_end", "sales", "redemptions"]]


# --------------------------------------------------------------------------- #
# 2. Quality report
# --------------------------------------------------------------------------- #
def quality_report(raw: pd.DataFrame) -> dict:
    """Summarise completeness and consistency of the raw records."""
    ts = raw["interval_start"]
    gaps_min = (ts.diff().dt.total_seconds() / 60).dropna()

    full_days = pd.date_range(ts.min().normalize(), ts.max().normalize(), freq="D")
    present_days = pd.DatetimeIndex(ts.dt.normalize().unique())
    missing_days = full_days.difference(present_days)

    expected = int((ts.max() - ts.min()) / INTERVAL) + 1
    long_gaps = raw.assign(gap_hours=ts.diff().dt.total_seconds() / 3600)
    long_gaps = long_gaps[long_gaps["gap_hours"] > 24][["interval_start", "gap_hours"]]

    return {
        "rows": int(len(raw)),
        "start": ts.min(),
        "end": ts.max(),
        "duplicate_timestamps": int(ts.duplicated().sum()),
        "null_cells": int(raw[["sales", "redemptions"]].isna().sum().sum()),
        "negative_sales": int((raw["sales"] < 0).sum()),
        "negative_redemptions": int((raw["redemptions"] < 0).sum()),
        "zero_sales_rows": int((raw["sales"] == 0).sum()),
        "zero_redemption_rows": int((raw["redemptions"] == 0).sum()),
        "both_zero_rows": int(((raw["sales"] == 0) & (raw["redemptions"] == 0)).sum()),
        "expected_intervals": expected,
        "missing_intervals": expected - int(len(raw)),
        "missing_pct": 100 * (expected - len(raw)) / expected,
        "calendar_days": int(len(full_days)),
        "days_without_any_record": int(len(missing_days)),
        "missing_days": [d.date().isoformat() for d in missing_days],
        "gap_distribution_min": gaps_min.value_counts().sort_index().head(12).to_dict(),
        "gaps_over_24h": long_gaps.assign(
            interval_start=long_gaps["interval_start"].dt.strftime("%Y-%m-%d %H:%M")
        ).to_dict("records"),
    }


# --------------------------------------------------------------------------- #
# 3. Full grid
# --------------------------------------------------------------------------- #
def build_full_grid(raw: pd.DataFrame) -> pd.DataFrame:
    """Re-index to a complete 15-minute grid.

    The source file only contains intervals with at least one ticket event (there are
    no all-zero rows), so an absent interval means zero sales *and* zero redemptions.
    Filling those with 0 is essential - otherwise idle time simply disappears and
    average utilisation is overstated.
    """
    idx = pd.date_range(raw["interval_start"].min(), raw["interval_start"].max(), freq="15min")
    grid = raw.set_index("interval_start")[["sales", "redemptions"]].reindex(idx)
    grid["observed"] = grid["sales"].notna()  # True = row existed in the source file
    grid[["sales", "redemptions"]] = grid[["sales", "redemptions"]].fillna(0).astype("int64")
    grid.index.name = "interval_start"
    return grid


# --------------------------------------------------------------------------- #
# 4. Spike smoothing
# --------------------------------------------------------------------------- #
def smooth_spikes(
    grid: pd.DataFrame,
    window: int = 13,
    k: float = 6.0,
    abs_floor: int = 1500,
) -> pd.DataFrame:
    """Replace isolated extreme spikes with the local rolling median (Hampel filter).

    An interval is flagged when its total activity (sales + redemptions)

    * is at least ``abs_floor`` (so ordinary busy periods are never touched), and
    * exceeds the centred rolling median by more than ``k`` robust standard deviations
      (1.4826 x MAD) over a ``window``-interval neighbourhood (13 x 15 min = 3 h 15 min).

    Flagged sales / redemption values are replaced by their own rolling median.
    Raw columns are preserved; cleaned values go to ``sales_clean`` / ``redemptions_clean``.
    """
    out = grid.copy()
    total = (out["sales"] + out["redemptions"]).to_numpy(dtype=float)
    sales = out["sales"].to_numpy(dtype=float)
    reds = out["redemptions"].to_numpy(dtype=float)
    n, half = len(out), window // 2

    s_clean, r_clean = sales.copy(), reds.copy()
    flag = np.zeros(n, dtype=bool)

    # Only intervals above the absolute floor can be spikes - evaluate those alone.
    for i in np.flatnonzero(total >= abs_floor):
        lo, hi = max(0, i - half), min(n, i + half + 1)
        w = total[lo:hi]
        med = np.median(w)
        mad = np.median(np.abs(w - med))
        if total[i] - med > k * 1.4826 * mad:
            flag[i] = True
            s_clean[i] = np.median(sales[lo:hi])
            r_clean[i] = np.median(reds[lo:hi])

    out["sales_clean"] = s_clean
    out["redemptions_clean"] = r_clean
    out["is_spike"] = flag
    return out


def spike_summary(df: pd.DataFrame) -> dict:
    """How much data did the smoothing touch?"""
    raw_total = float((df["sales"] + df["redemptions"]).sum())
    clean_total = float((df["sales_clean"] + df["redemptions_clean"]).sum())
    return {
        "spikes_flagged": int(df["is_spike"].sum()),
        "pct_of_intervals": 100 * float(df["is_spike"].mean()),
        "volume_removed": raw_total - clean_total,
        "pct_of_volume": 100 * (raw_total - clean_total) / raw_total,
    }


def load_clean(path: str | Path) -> tuple[pd.DataFrame, dict]:
    """Convenience: raw file -> cleaned full grid + a dict of quality diagnostics."""
    raw = load_raw(path)
    report = quality_report(raw)
    grid = smooth_spikes(build_full_grid(raw))
    report["spikes"] = spike_summary(grid)
    return grid, report
