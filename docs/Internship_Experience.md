# Internship Experience Report

> **Draft for you to personalise.** The project description, tools and challenges below are taken from the work in this repository. Everything in `[brackets]` (name, organisation, dates, mentor) is yours to fill in. Delete or edit any sentence that does not match what you actually did or experienced.

**Intern:** [Your Name]   **Organisation:** [Organisation]   **Domain:** Transportation Analytics
**Duration:** [Start date] to [End date]   **Mentor / Supervisor:** [Mentor name]
**Project:** Ferry Capacity Utilization & Operational Efficiency Analytics System

## 1. Overview
During my internship at [Organisation] I worked on a transportation analytics project based on the Toronto Island Ferry ticket data from the City of Toronto. Ferries operating from the Jack Layton Ferry Terminal have fixed vessel capacity and staffing, yet demand changes sharply by season, weekday and hour. The organisation had detailed ticket data but no structured way to measure utilization, find over- and under-used periods, or support resource-allocation decisions. My task was to build that framework end to end: analysis, a research paper, an interactive dashboard and an executive summary.

## 2. Objectives
- Quantify ferry capacity utilization from ticket activity
- Identify congestion-prone and idle-capacity periods
- Compare efficiency across weekdays/weekends, seasons and years (2015-2025)
- Deliver a Streamlit dashboard and recommendations for non-technical stakeholders

## 3. My responsibilities and work
- **Data engineering:** loaded and structured about 261,000 fifteen-minute records; converted interval-end timestamps to interval-start; aggregated to 15-minute, hourly and daily resolution.
- **Data quality:** ran completeness and anomaly checks; discovered the file omits all-zero intervals (about 30% of the grid) and rebuilt a complete time grid; detected and smoothed 66 isolated extreme spikes with a rolling-median (Hampel) filter.
- **Feature engineering:** built Total Activity Load, Redemption Pressure Ratio, Operational Load Index and an Idle Capacity Indicator.
- **Analysis:** segmented by weekday/weekend, season and time of day; compared peak and idle periods; analysed trends and the pandemic recovery; ran a Mann-Whitney test and a threshold-sensitivity check.
- **KPIs:** defined and computed Capacity Utilization Ratio, Congestion Pressure Index, Idle Capacity %, Peak Strain Duration and Operational Variability Score.
- **Dashboard:** built and deployed a Streamlit app with date/season filters, a granularity toggle, heatmaps, KPI cards and threshold-based alerts.
- **Communication:** wrote the research paper and an executive summary, and recorded a walkthrough video.

## 4. Tools and technologies
Python, pandas, NumPy, SciPy, Matplotlib, Plotly, Streamlit, Jupyter, Git/GitHub, Streamlit Community Cloud.

## 5. Challenges and how I handled them
| Challenge | What I did |
|---|---|
| No capacity column in the data | Defined utilization as a proxy relative to a data-driven reference capacity (99th percentile of service-hour activity) and made it adjustable in the dashboard. |
| Hidden missing data: all-zero rows never stored | Re-indexed to a full 15-minute grid so idle time is measured instead of disappearing. |
| Extreme one-interval spikes with sales almost equal to redemptions | Flagged with a rolling-median/MAD rule applied only above 1,500 tickets, replaced with local medians, and reported how little volume was affected (0.9%). |
| Arbitrary-looking thresholds | Made them user-adjustable and tested sensitivity so conclusions rest on patterns, not one cut-off. |
| Overclaiming from proxy data | Framed candidate low-utilization windows as items for review and listed the data needed to confirm them. |

## 6. Key results
- About 64% of tickets are sold June-August; the busiest 10% of days carry about 43% of all activity.
- Congestion is concentrated on summer weekends, roughly 10:00-16:00 (24% of summer-weekend service intervals congested; average congested spell about 4 hours).
- Off-season service hours are about 95% idle by the project's definition.
- 2025 volume is about 20% above 2019 after the 2017 and 2020 dips.

## 7. Skills gained
**Technical:** time-series cleaning and resampling, robust outlier handling, KPI design, interactive dashboard development, deployment.
**Professional:** translating ambiguous requirements into measurable definitions, documenting assumptions and limitations honestly, communicating findings to non-technical decision-makers, working with feedback from [Mentor name].

## 8. Learnings
- Always check what a dataset does *not* contain (here: zero rows, capacity, schedule, cost) before trusting an average.
- A clear KPI definition matters as much as the code.
- Recommendations are stronger when paired with the evidence gaps that would confirm them.

## 9. Future scope
Add vessel capacity, sailings per hour, cost and island-destination data; forecast demand using weather and holidays; turn dashboard alerts into automated early warnings.

## 10. Acknowledgements
I thank [Mentor name] and the team at [Organisation] for guidance, and the City of Toronto for publishing the open data.
