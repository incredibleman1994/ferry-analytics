"""
Capacity-utilisation feature engineering and temporal segmentation.

Base features (do not depend on user thresholds)
    total_load      Sales + Redemptions                          (Total Activity Load)
    rpr             Redemptions / (Sales + 1)                    (Redemption Pressure Ratio)
    cur             total_load / reference_capacity              (Capacity Utilisation Ratio, uncapped)
    oli             min(cur, 1)                                  (Operational Load Index, 0-1)

Threshold features (depend on idle / congestion thresholds)
    idle_low        OLI below the idle threshold inside the service window
    idle_sustained  idle_low for >= `idle_min_run` consecutive intervals (Idle Capacity Indicator)
    congested       OLI at/above the congestion threshold inside the service window
    strain_run_len  length (in intervals) of the congestion run an interval belongs to
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .pipeline import SERVICE_END_HOUR, SERVICE_START_HOUR

DAY_ORDER = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
SEASON_ORDER = ["Summer", "Shoulder", "Off-season"]
BAND_ORDER = ["Morning", "Afternoon", "Evening", "Night"]

# Defaults used throughout the project (all adjustable in the dashboard)
DEFAULT_IDLE_THRESHOLD = 0.10     # OLI < 10 % of reference capacity
DEFAULT_CONGESTION_THRESHOLD = 0.60  # OLI >= 60 % of reference capacity
DEFAULT_IDLE_MIN_RUN = 4          # 4 x 15 min = 1 hour of sustained low activity
DEFAULT_STRAIN_MIN_RUN = 2        # 2 x 15 min = 30 min of sustained high pressure


# --------------------------------------------------------------------------- #
def season_of(month: pd.Series) -> pd.Series:
    """Summer = Jun-Aug, Shoulder = May & Sep-Oct, Off-season = Nov-Apr."""
    return pd.Series(
        np.select(
            [month.isin([6, 7, 8]), month.isin([5, 9, 10])],
            ["Summer", "Shoulder"],
            default="Off-season",
        ),
        index=month.index,
    )


def day_band_of(hour: pd.Series) -> pd.Series:
    """Morning 06-11, Afternoon 12-16, Evening 17-22, Night 23-05 (interval start hour)."""
    return pd.Series(
        np.select(
            [hour.between(6, 11), hour.between(12, 16), hour.between(17, 22)],
            ["Morning", "Afternoon", "Evening"],
            default="Night",
        ),
        index=hour.index,
    )


def reference_capacity(df: pd.DataFrame, pct: float = 99.0) -> float:
    """Data-driven 'practical peak' = 99th percentile of 15-min load in the service window.

    The raw data has no vessel-capacity column, so utilisation is expressed relative to the
    busiest sustained load the system actually handles. Replace with an operator-supplied
    figure when one is available.
    """
    sw = df[df["in_service"]]["total_load"]
    return float(np.percentile(sw, pct))


def add_base_features(grid: pd.DataFrame, ref_capacity: float | None = None) -> pd.DataFrame:
    df = grid.copy()
    idx = df.index

    df["total_load"] = df["sales_clean"] + df["redemptions_clean"]
    df["rpr"] = df["redemptions_clean"] / (df["sales_clean"] + 1)

    # calendar / temporal segments
    df["date"] = idx.normalize()
    df["year"] = idx.year
    df["month"] = idx.month
    df["hour"] = idx.hour
    df["dow"] = idx.dayofweek
    df["day_name"] = pd.Categorical(idx.day_name().str[:3], categories=DAY_ORDER, ordered=True)
    df["is_weekend"] = df["dow"] >= 5
    df["daytype"] = np.where(df["is_weekend"], "Weekend", "Weekday")
    df["season"] = pd.Categorical(
        season_of(pd.Series(idx.month, index=idx)), categories=SEASON_ORDER, ordered=True
    )
    df["day_band"] = pd.Categorical(
        day_band_of(pd.Series(idx.hour, index=idx)), categories=BAND_ORDER, ordered=True
    )
    df["in_service"] = (df["hour"] >= SERVICE_START_HOUR) & (df["hour"] < SERVICE_END_HOUR)

    ref = ref_capacity if ref_capacity is not None else reference_capacity(df)
    df["cur"] = df["total_load"] / ref
    df["oli"] = df["cur"].clip(upper=1.0)
    df.attrs["ref_capacity"] = ref
    return df


# --------------------------------------------------------------------------- #
def run_lengths(mask: np.ndarray) -> np.ndarray:
    """For each True element return the length of the consecutive-True run it sits in (0 for False)."""
    mask = np.asarray(mask, dtype=bool)
    if mask.size == 0:
        return np.zeros(0, dtype=int)
    change = np.r_[True, mask[1:] != mask[:-1]]
    run_id = np.cumsum(change) - 1
    sizes = np.bincount(run_id)
    return np.where(mask, sizes[run_id], 0)


def run_ids(mask: np.ndarray) -> np.ndarray:
    """Unique id per consecutive-True run (-1 for False)."""
    mask = np.asarray(mask, dtype=bool)
    if mask.size == 0:
        return np.zeros(0, dtype=int)
    change = np.r_[True, mask[1:] != mask[:-1]]
    rid = np.cumsum(change) - 1
    return np.where(mask, rid, -1)


def add_threshold_features(
    df: pd.DataFrame,
    idle_threshold: float = DEFAULT_IDLE_THRESHOLD,
    congestion_threshold: float = DEFAULT_CONGESTION_THRESHOLD,
    idle_min_run: int = DEFAULT_IDLE_MIN_RUN,
    strain_min_run: int = DEFAULT_STRAIN_MIN_RUN,
) -> pd.DataFrame:
    """Add idle / congestion flags and run-length features for the given thresholds."""
    out = df.copy()
    in_sw = out["in_service"].to_numpy()

    idle_low = in_sw & (out["oli"].to_numpy() < idle_threshold)
    idle_len = run_lengths(idle_low)
    out["idle_low"] = idle_low
    out["idle_sustained"] = idle_low & (idle_len >= idle_min_run)

    cong = in_sw & (out["oli"].to_numpy() >= congestion_threshold)
    c_len = run_lengths(cong)
    sustained = cong & (c_len >= strain_min_run)
    out["congested"] = cong
    out["strain_run_len"] = np.where(sustained, c_len, 0)
    rid = run_ids(sustained)
    out["strain_run_id"] = rid
    return out


def build_features(
    grid: pd.DataFrame,
    idle_threshold: float = DEFAULT_IDLE_THRESHOLD,
    congestion_threshold: float = DEFAULT_CONGESTION_THRESHOLD,
    idle_min_run: int = DEFAULT_IDLE_MIN_RUN,
    strain_min_run: int = DEFAULT_STRAIN_MIN_RUN,
    ref_capacity: float | None = None,
) -> pd.DataFrame:
    base = add_base_features(grid, ref_capacity)
    out = add_threshold_features(base, idle_threshold, congestion_threshold, idle_min_run, strain_min_run)
    out.attrs["ref_capacity"] = base.attrs["ref_capacity"]
    return out


# --------------------------------------------------------------------------- #
GRANULARITY_RULES = {"15-min": None, "Hourly": "h", "Daily": "D"}


def aggregate(df: pd.DataFrame, granularity: str = "Hourly") -> pd.DataFrame:
    """Roll the 15-minute frame up to 15-min / hourly / daily resolution.

    Volumes are summed; utilisation metrics are averaged over *service-window* intervals only
    (NaN when a bucket has none), so they stay comparable across resolutions.
    """
    work = df.assign(
        cur_sw=df["cur"].where(df["in_service"]),
        oli_sw=df["oli"].where(df["in_service"]),
        idle_sw=df["idle_sustained"].where(df["in_service"]).astype(float),
        cong_sw=df["congested"].where(df["in_service"]).astype(float),
    )
    cols = ["sales_clean", "redemptions_clean", "total_load", "cur_sw", "oli_sw", "idle_sw", "cong_sw"]
    rule = GRANULARITY_RULES[granularity]
    if rule is None:
        out = work[cols].copy()
    else:
        g = work[cols].resample(rule)
        out = pd.concat(
            [
                g[["sales_clean", "redemptions_clean", "total_load"]].sum(),
                g[["cur_sw", "oli_sw", "idle_sw", "cong_sw"]].mean(),
                work["total_load"].where(work["in_service"]).resample(rule).max().rename("peak_interval_load"),
            ],
            axis=1,
        )
    out = out.rename(
        columns={
            "sales_clean": "sales",
            "redemptions_clean": "redemptions",
            "cur_sw": "utilisation",
            "oli_sw": "oli",
            "idle_sw": "idle_share",
            "cong_sw": "congested_share",
        }
    )
    out["rpr"] = out["redemptions"] / (out["sales"] + 1)
    return out
