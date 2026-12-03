"""
Toronto Island Ferry - Capacity Utilization & Operational Efficiency Analytics
Streamlit dashboard.   Run locally:  streamlit run app.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.features import DAY_ORDER, SEASON_ORDER, add_base_features, aggregate, build_features
from src.kpis import compute_kpis, heat_table, kpi_table, low_utilisation_windows
from src.pipeline import load_clean

DATA_PATH = Path(__file__).parent / "data" / "raw" / "Toronto_Island_Ferry_Tickets.csv"
NAVY, TEAL, AMBER, RED, GREY = "#1F3A5F", "#2A9D8F", "#E9A23B", "#D1495B", "#8A94A6"
SEASON_COLORS = {"Summer": AMBER, "Shoulder": TEAL, "Off-season": NAVY}
MAX_SPAN_DAYS = {"15-min": 10, "Hourly": 90, "Daily": 10_000}

st.set_page_config(page_title="Ferry Capacity Analytics", page_icon="⛴️", layout="wide")


# --------------------------------------------------------------------------- #
# Data (cached; frames are treated as read-only)
# --------------------------------------------------------------------------- #
@st.cache_resource(show_spinner="Loading and cleaning ferry ticket data...")
def get_grid():
    return load_clean(DATA_PATH)


@st.cache_resource(show_spinner="Computing utilisation features...")
def get_features(ref_capacity, idle_thr, cong_thr, idle_run, strain_run):
    grid, _ = get_grid()
    return build_features(grid, idle_thr, cong_thr, idle_run, strain_run, ref_capacity)


@st.cache_resource
def get_default_ref():
    g, _ = get_grid()
    return float(add_base_features(g).attrs["ref_capacity"])


grid, quality = get_grid()
default_ref = get_default_ref()


# --------------------------------------------------------------------------- #
# Sidebar controls
# --------------------------------------------------------------------------- #
st.sidebar.title("Filters")
dmin, dmax = grid.index.min().date(), grid.index.max().date()
date_sel = st.sidebar.date_input("Date range", value=(dmin, dmax), min_value=dmin, max_value=dmax)
start, end = (date_sel if isinstance(date_sel, (tuple, list)) and len(date_sel) == 2 else (dmin, dmax))

seasons = st.sidebar.multiselect("Season", SEASON_ORDER, default=SEASON_ORDER,
                                 help="Summer = Jun-Aug, Shoulder = May & Sep-Oct, Off-season = Nov-Apr")
daytypes = st.sidebar.multiselect("Day type", ["Weekday", "Weekend"], default=["Weekday", "Weekend"])
granularity = st.sidebar.radio("Granularity", ["15-min", "Hourly", "Daily"], index=2, horizontal=True)

with st.sidebar.expander("Efficiency thresholds", expanded=False):
    ref_capacity = st.number_input(
        "Reference capacity (tickets per 15 min)", min_value=50.0, max_value=5000.0, value=float(round(default_ref)),
        step=25.0, help="Default = 99th percentile of 15-min activity in service hours. "
                        "Replace with an operator-supplied capacity figure if available.")
    idle_thr = st.slider("Idle if utilisation below", 0.02, 0.30, 0.10, 0.01,
                         help="Operational Load Index (OLI) below this value counts as low activity.")
    idle_run = st.slider("...for at least (15-min intervals)", 1, 12, 4,
                         help="4 intervals = 1 hour of sustained low activity.")
    cong_thr = st.slider("Congested if utilisation at/above", 0.30, 0.95, 0.60, 0.05)
    strain_run = st.slider("Sustained congestion = at least (intervals)", 1, 8, 2)

with st.sidebar.expander("Alert levels (visual)", expanded=False):
    alert_cpi = st.slider("Congestion alert: CPI above (%)", 1, 40, 10)
    alert_idle = st.slider("Idle alert: idle capacity above (%)", 10, 95, 60)

feats = get_features(float(ref_capacity), idle_thr, cong_thr, int(idle_run), int(strain_run))
ref = feats.attrs["ref_capacity"]

# --- apply filters -----------------------------------------------------------
view = feats.loc[str(start): str(end)]
view = view[view["season"].isin(seasons) & view["daytype"].isin(daytypes)]

st.title("⛴️ Ferry Capacity Utilization & Operational Efficiency")
st.caption(
    "Jack Layton Ferry Terminal ticket activity, May 2015 - Dec 2025 - City of Toronto Open Data. "
    "Utilisation is a ticket-activity proxy relative to a reference capacity of "
    f"**{ref:,.0f} tickets per 15 min** (sidebar to change)."
)
if view[view["in_service"]].empty:
    st.warning("No service-window data for the current filters. Widen the date range or add seasons/day types.")
    st.stop()

# --------------------------------------------------------------------------- #
# KPI summary cards
# --------------------------------------------------------------------------- #
k = compute_kpis(view)
base = compute_kpis(feats)

if k["cpi_pct"] > alert_cpi:
    st.error(f"Congestion alert - {k['cpi_pct']:.1f}% of service intervals are at or above {cong_thr:.0%} utilisation "
             f"(alert level {alert_cpi}%).")
else:
    st.success(f"Congestion within limits - {k['cpi_pct']:.1f}% of service intervals congested (alert level {alert_cpi}%).")
if k["idle_pct"] > alert_idle:
    st.warning(f"Idle-capacity alert - {k['idle_pct']:.1f}% of service intervals are in sustained low-activity runs "
               f"(alert level {alert_idle}%).")

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Capacity Utilization Ratio", f"{k['cur_pct']:.1f}%", f"{k['cur_pct'] - base['cur_pct']:+.1f} pts vs all data",
          help="Mean 15-min activity during service hours as % of reference capacity.")
c2.metric("Congestion Pressure Index", f"{k['cpi_pct']:.1f}%", f"{k['cpi_pct'] - base['cpi_pct']:+.1f} pts", delta_color="inverse",
          help="% of service-hour intervals at or above the congestion threshold.")
c3.metric("Idle Capacity", f"{k['idle_pct']:.1f}%", f"{k['idle_pct'] - base['idle_pct']:+.1f} pts", delta_color="inverse",
          help="% of service-hour intervals inside a sustained low-activity run.")
c4.metric("Peak Strain Duration", f"{k['strain_mean_min'] / 60:.1f} h avg", f"longest {k['strain_max_min'] / 60:.1f} h",
          delta_color="off", delta_arrow="off", help="Average length of sustained high-pressure runs (consecutive congested intervals).")
c5.metric("Operational Variability", f"{k['ovs']:.2f}" if pd.notna(k["ovs"]) else "n/a",
          f"{k['ovs'] - base['ovs']:+.2f}" if pd.notna(k["ovs"]) else None, delta_color="inverse",
          help="Coefficient of variation of daily activity. Higher = less predictable demand on capacity.")

tab_time, tab_heat, tab_season, tab_alert, tab_about = st.tabs(
    ["Utilization timeline", "Congestion & idle heatmaps", "Seasonal efficiency", "Alerts & opportunities", "Method & data quality"]
)

# --------------------------------------------------------------------------- #
# 1. Timeline
# --------------------------------------------------------------------------- #
with tab_time:
    t_end = pd.Timestamp(end)
    t_start = max(pd.Timestamp(start), t_end - pd.Timedelta(days=MAX_SPAN_DAYS[granularity]))
    if t_start > pd.Timestamp(start):
        st.info(f"{granularity} view is limited to {MAX_SPAN_DAYS[granularity]} days for readability - showing "
                f"{t_start.date()} to {t_end.date()}. Switch to Daily to see the whole range.")
    seg = view.loc[str(t_start.date()): str(t_end.date())]
    agg = aggregate(seg, granularity) if not seg.empty else pd.DataFrame()
    if agg.empty or agg["utilisation"].notna().sum() == 0:
        st.info("No service-hour data in this window.")
    else:
        smooth = st.slider("Rolling smoothing (buckets)", 1, 30 if granularity == "Daily" else 12, 1,
                           help="Centered rolling mean applied to the utilisation line.")
        util = agg["utilisation"] * 100
        util_s = util.rolling(smooth, center=True, min_periods=1).mean() if smooth > 1 else util
        has_peak = "peak_interval_load" in agg
        peak = (agg["peak_interval_load"] / ref * 100) if has_peak else util

        fig = go.Figure()
        fig.add_hrect(y0=cong_thr * 100, y1=max(120, float(np.nanmax(util_s)) + 5), fillcolor=RED, opacity=0.08, line_width=0)
        fig.add_hrect(y0=0, y1=idle_thr * 100, fillcolor=NAVY, opacity=0.07, line_width=0)
        fig.add_trace(go.Scatter(x=agg.index, y=util_s, name="Mean utilisation", mode="lines", line=dict(color=NAVY, width=2),
                                 connectgaps=False))
        if has_peak:
            fig.add_trace(go.Scatter(x=agg.index, y=peak.clip(upper=100), name="Peak 15-min interval", mode="lines",
                                     line=dict(color=GREY, width=1, dash="dot"), connectgaps=False))
        hot = peak[peak >= cong_thr * 100]
        fig.add_trace(go.Scatter(x=hot.index, y=hot.clip(upper=100), name="Congestion alert", mode="markers",
                                 marker=dict(color=RED, size=5)))
        fig.add_hline(y=cong_thr * 100, line=dict(color=RED, dash="dash", width=1), annotation_text="congestion threshold")
        fig.add_hline(y=idle_thr * 100, line=dict(color=NAVY, dash="dash", width=1), annotation_text="idle threshold")
        fig.update_layout(height=440, margin=dict(l=10, r=10, t=30, b=10), yaxis_title="Utilisation (% of reference capacity)",
                          yaxis_range=[0, 105], hovermode="x unified", legend=dict(orientation="h", y=1.08))
        st.plotly_chart(fig, width="stretch")
        st.caption("Red shading/markers = intervals at or above the congestion threshold; blue shading = idle zone. "
                   "Overnight hours (23:00-06:00) are excluded from utilisation.")

        vol = go.Figure()
        vol.add_bar(x=agg.index, y=agg["sales"], name="Sales", marker_color=AMBER)
        vol.add_bar(x=agg.index, y=agg["redemptions"], name="Redemptions", marker_color=NAVY)
        vol.update_layout(barmode="group", height=280, margin=dict(l=10, r=10, t=10, b=10), yaxis_title="Tickets",
                          legend=dict(orientation="h", y=1.15))
        st.plotly_chart(vol, width="stretch")

# --------------------------------------------------------------------------- #
# 2. Heatmaps
# --------------------------------------------------------------------------- #
with tab_heat:
    layout = st.radio("Layout", ["Hour x weekday", "Hour x month"], horizontal=True)
    cols_key, order = ("day_name", DAY_ORDER) if layout == "Hour x weekday" else ("month", list(range(1, 13)))
    h1, h2 = st.columns(2)
    for col, metric, title, scale in [(h1, "congested", "Congested share of intervals", "Reds"),
                                      (h2, "idle_sustained", "Sustained-idle share of intervals", "Blues")]:
        pt = heat_table(view, metric, "hour", cols_key)
        pt = pt.reindex(columns=[c for c in order if c in pt.columns])
        if cols_key == "month":
            pt = pt.rename(columns={m: pd.Timestamp(2000, int(m), 1).strftime("%b") for m in pt.columns})
        fig = px.imshow(pt.values, x=list(pt.columns), y=[f"{h:02d}:00" for h in pt.index], color_continuous_scale=scale,
                        zmin=0, zmax=1, aspect="auto", labels=dict(color="share"))
        fig.update_layout(title=title, height=520, margin=dict(l=10, r=10, t=50, b=10), coloraxis_colorbar=dict(tickformat=".0%"))
        col.plotly_chart(fig, width="stretch")
    st.caption("Each cell is the share of 15-minute intervals (in the current filter) that were congested or part of a sustained idle run.")

# --------------------------------------------------------------------------- #
# 3. Seasonal comparison
# --------------------------------------------------------------------------- #
with tab_season:
    metric_labels = {"cur_pct": "Capacity Utilization Ratio (%)", "cpi_pct": "Congestion Pressure Index (%)",
                     "idle_pct": "Idle Capacity (%)", "strain_mean_min": "Mean peak strain duration (min)",
                     "ovs": "Operational Variability Score"}
    metric = st.selectbox("KPI", list(metric_labels), format_func=metric_labels.get)
    kt = kpi_table(view, ["season", "daytype"])
    fig = px.bar(kt, x="season", y=metric, color="daytype", barmode="group", text_auto=".1f",
                 category_orders={"season": SEASON_ORDER}, color_discrete_map={"Weekday": TEAL, "Weekend": AMBER},
                 labels={metric: metric_labels[metric], "season": ""})
    fig.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10), legend_title_text="")
    st.plotly_chart(fig, width="stretch")

    yt = kpi_table(view, "year")
    ya = go.Figure()
    ya.add_bar(x=yt["year"], y=yt["total_tickets"] / 1e6, name="Tickets (M)", marker_color=TEAL, opacity=0.8)
    ya.add_trace(go.Scatter(x=yt["year"], y=yt["idle_pct"], name="Idle %", yaxis="y2", line=dict(color=NAVY), mode="lines+markers"))
    ya.add_trace(go.Scatter(x=yt["year"], y=yt["cpi_pct"], name="Congestion %", yaxis="y2", line=dict(color=RED), mode="lines+markers"))
    ya.update_layout(height=360, margin=dict(l=10, r=10, t=30, b=10), title="Trend across years (current filters)",
                     yaxis=dict(title="Tickets (millions)"), yaxis2=dict(title="% of service intervals", overlaying="y", side="right"),
                     xaxis=dict(dtick=1), legend=dict(orientation="h", y=1.12))
    st.plotly_chart(ya, width="stretch")
    with st.expander("Show KPI table"):
        st.dataframe(kt.round(2), width="stretch", hide_index=True)

# --------------------------------------------------------------------------- #
# 4. Alerts & opportunities
# --------------------------------------------------------------------------- #
with tab_alert:
    a1, a2 = st.columns(2)
    with a1:
        st.subheader("Longest sustained high-pressure periods")
        sv = view[view["strain_run_id"] >= 0]
        if sv.empty:
            st.info("No sustained congestion in the current filters.")
        else:
            runs = sv.groupby("strain_run_id").agg(start=("total_load", lambda s: s.index.min()),
                                                   hours=("strain_run_len", lambda s: s.iloc[0] * 0.25),
                                                   peak_utilisation=("oli", "max"), peak_tickets_15min=("total_load", "max"))
            runs = runs.sort_values("hours", ascending=False).head(12)
            runs["start"] = runs["start"].dt.strftime("%Y-%m-%d %H:%M")
            runs["peak_utilisation"] = (runs["peak_utilisation"] * 100).round(0).astype(int).astype(str) + "%"
            st.dataframe(runs.reset_index(drop=True), width="stretch", hide_index=True)
    with a2:
        st.subheader("Candidate low-utilisation windows")
        w = low_utilisation_windows(view)
        if w.empty:
            st.info("No window meets the criteria in the current filters.")
        else:
            w = w.assign(window=w["season"].astype(str) + " / " + w["daytype"] + " / " + w["hour"].map("{:02d}:00".format))
            st.dataframe(w[["window", "mean_load", "mean_cur_pct", "idle_share"]].head(15).rename(columns={
                "mean_load": "avg tickets/15 min", "mean_cur_pct": "utilisation %", "idle_share": "idle share"}).round(2),
                width="stretch", hide_index=True)
    st.caption("Low-utilisation windows are *candidates for review*: activity is recorded (service appears to be running) "
               "but load stays in sustained-idle territory. Ticket data contains no timetable or cost figures, so confirm against "
               "the operating schedule before acting.")

# --------------------------------------------------------------------------- #
# 5. Method & data quality
# --------------------------------------------------------------------------- #
with tab_about:
    sp = quality["spikes"]
    st.markdown(f"""
**Data.** {quality['rows']:,} 15-minute records ({quality['start']:%Y-%m-%d} to {quality['end']:%Y-%m-%d}).
The source file holds only intervals with ticket activity, so **{quality['missing_pct']:.0f}% of the 15-minute grid is absent**
(mostly overnight). Absent intervals are treated as zero activity.

**Spike smoothing.** {sp['spikes_flagged']} isolated extreme intervals ({sp['pct_of_volume']:.2f}% of total volume) were replaced with a
rolling-median value (Hampel filter, 3 h 15 min window). In every flagged case sales and redemptions were almost identical,
which suggests a bulk or system artefact rather than real passenger flow.

**Definitions.**
- *Total Activity Load* = sales + redemptions. *Redemption Pressure Ratio* = redemptions / (sales + 1).
- *Operational Load Index (OLI)* = min(load / reference capacity, 1). Reference capacity = 99th percentile of service-hour load.
- *Idle* = OLI below the idle threshold for a sustained run. *Congested* = OLI at or above the congestion threshold.
- *Service window* = 06:00-23:00 (interval start). *Seasons*: Summer Jun-Aug, Shoulder May & Sep-Oct, Off-season Nov-Apr.

**Limits.** Ticket activity is a proxy for load: there is no vessel capacity, timetable, cost or weather data, and sales can
be advance/online purchases made long before boarding. Treat results as evidence for operational review, not as a schedule.
""")
    with st.expander("Raw data-quality diagnostics"):
        st.json({k: v for k, v in quality.items() if k not in ("missing_days", "gaps_over_24h", "gap_distribution_min", "spikes")})
