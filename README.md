# Ferry Capacity Utilization & Operational Efficiency Analytics

Operational analytics for the **Toronto Island Ferry** (Jack Layton Ferry Terminal), built from ten years of 15-minute ticket data (May 2015 - Dec 2025). The project measures how heavily ferry capacity is used, finds congestion-prone and idle-capacity periods, and turns that into evidence for resource-allocation decisions.

| | |
|---|---|
| **Live dashboard** | `https://Yferry-analytics.streamlit.app` *(add after deploying - see `docs/Deployment_Guide.md`)* |
| **Explainer video** | `https://youtu.be/YOUR-VIDEO-ID` *(add after recording - script in `docs/Video_Script.md`)* |
| **Research paper** | `reports/Research_Paper.pdf` |
| **Executive summary** | `reports/Executive_Summary.pdf` |
| **Analysis notebook** | `notebooks/01_ferry_capacity_analysis.ipynb` |

> **Read this first - what "utilization" means here.** The dataset contains ticket *sales* and *redemptions* only. It has no vessel capacity, timetable, cost or destination column. Utilization is therefore a **ticket-activity proxy** measured against a data-driven reference capacity (the 99th percentile of 15-minute activity during service hours, 952 tickets per 15 min). It is evidence for operational review, not a replacement for the actual schedule.

## Key findings

- **Demand is extremely concentrated.** June-August carries ~64% of all tickets, and the busiest 10% of days carry ~43% of all activity.
- **Congestion is a summer-weekend problem.** On summer weekends 24.4% of service intervals are congested (vs 7.0% on summer weekdays), with an average congested spell of ~4 hours and a longest of 9.75 hours.
- **Idle capacity dominates the rest.** Off-season service intervals are 95% idle; even in summer, early mornings (06:00-08:00) and evenings (after 20:00) sit in sustained-idle territory.
- **Weekends are about twice as busy as weekdays in summer** (median daily activity 25,550 vs 12,925; Mann-Whitney p < 0.001).
- **Recovery is complete.** 2025 volume is ~20% above 2019, after 2017 (-45% vs 2019) and 2020 (-70%).
- **Data quality matters.** The source file omits every all-zero interval (30% of the 15-minute grid) and contains 66 isolated bulk-posting spikes (0.9% of volume) that this project detects and smooths.

## Repository structure

```
ferry-analytics/
├── app.py                      # Streamlit dashboard
├── run_analysis.py             # Regenerates all figures, tables and results.json
├── requirements.txt            # Dashboard dependencies (used by Streamlit Cloud)
├── requirements-dev.txt        # + notebook / figure dependencies
├── .streamlit/config.toml      # Theme
├── data/
│   ├── raw/Toronto_Island_Ferry_Tickets.csv
│   └── processed/              # Daily summary, KPI tables, candidate low-utilisation windows
├── src/
│   ├── pipeline.py             # Ingestion, quality checks, full-grid re-indexing, spike smoothing
│   ├── features.py             # Feature engineering, temporal segmentation, aggregation
│   ├── kpis.py                 # KPI calculations and comparative tables
│   └── plots.py                # Static figures for the paper
├── notebooks/01_ferry_capacity_analysis.ipynb
├── reports/                    # Research paper, executive summary, figures, results.json
└── docs/                       # Deployment guide, video script, internship write-up, checklist
```

## Run it locally

```bash
git clone https://github.com/YOUR-USERNAME/ferry-analytics.git
cd ferry-analytics
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

streamlit run app.py          # dashboard at http://localhost:8501
python run_analysis.py        # regenerate figures + tables
jupyter notebook notebooks/   # step-by-step analysis
```

## Methodology in brief

1. **Ingest.** Parse timestamps. The source `Timestamp` is the interval *end*, so it is shifted back 15 minutes to label the interval actually covered.
2. **Quality checks.** Duplicates, nulls, negative/zero counts, irregular intervals, multi-day gaps.
3. **Complete the grid.** Re-index to every 15-minute slot; absent slots are zero activity.
4. **Smooth spikes.** Hampel filter (rolling median + MAD, 3h15m window, applied only above 1,500 tickets per interval).
5. **Engineer features.** Total Activity Load, Redemption Pressure Ratio, Operational Load Index, Idle Capacity Indicator.
6. **Segment.** Weekday/weekend, Summer/Shoulder/Off-season, morning/afternoon/evening.
7. **Compare and score.** Peak vs idle intervals, candidate low-utilisation windows, yearly trends, KPIs.

### KPIs

| KPI | Definition |
|---|---|
| Capacity Utilization Ratio | Mean 15-min activity in service hours as % of reference capacity |
| Congestion Pressure Index | % of service intervals with OLI >= 0.60 |
| Idle Capacity % | % of service intervals inside a sustained (>= 1 h) run with OLI < 0.10 |
| Peak Strain Duration | Mean length of sustained (>= 30 min) congestion runs |
| Operational Variability Score | Coefficient of variation of daily activity |

Service window = 06:00-23:00. Seasons: Summer Jun-Aug, Shoulder May and Sep-Oct, Off-season Nov-Apr. All thresholds are adjustable in the dashboard sidebar.

## Dashboard

- KPI summary cards with visual congestion / idle alerts
- Utilization timeline (15-min / hourly / daily toggle, rolling smoothing, threshold shading)
- Congestion and idle heatmaps (hour x weekday, hour x month)
- Seasonal and yearly efficiency comparison
- Longest high-pressure periods and candidate low-utilisation windows
- Date, season and day-type filters

## Limitations

No vessel capacity, timetable, cost, weather or island-destination data; sales can be advance/online purchases made well before boarding; the cause of the bulk-posting spikes is unconfirmed; weekday public holidays are treated as weekdays. See the research paper for details.

## Data source

City of Toronto Open Data - *Toronto Island Ferry Ticket Counts* (Parks, Forestry & Recreation), published under the Open Government Licence - Toronto. Please check the portal for the current licence terms.

## Author

**YOUR NAME** - YOUR-EMAIL - [LinkedIn](https://www.linkedin.com/in/YOUR-PROFILE)
