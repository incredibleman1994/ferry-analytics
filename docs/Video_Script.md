# Project Explanation Video: Script & Shot List
**Target length: 6 to 7 minutes.** Record the screen with your voice (Loom, OBS Studio, Zoom "record to computer", or Windows Clipchamp). A face camera in the corner is optional but nice.

**Before you press record**
- Open the live dashboard, the notebook (`notebooks/01_ferry_capacity_analysis.ipynb`), and the GitHub repo in separate tabs.
- Set the dashboard to the full date range, Daily granularity, all seasons.
- Read the script out loud once. Say it in your own words; the lines below are a guide, not something to recite.

---

## 1. Introduction (0:00 - 0:30)
**On screen:** Title slide or the README header.
**Say:** "Hi, I'm [Your Name]. For my internship project I analysed how efficiently the Toronto Island ferries use their capacity. Ferries have fixed capacity and staff, but demand swings hugely by season and by hour. My goal was to find when the system is overloaded and when it sits idle, so that resources can be allocated using evidence instead of a fixed schedule."

## 2. The data and the objective (0:30 - 1:15)
**On screen:** Notebook section 2 (`raw.head()`), then the objectives from the README.
**Say:** "The data is the City of Toronto's open ticket data: every 15 minutes, how many tickets were sold and how many were redeemed, from May 2015 to December 2025. That's about 261,000 rows. The objectives were to quantify capacity utilization, detect congestion and idle periods, and compare efficiency across weekdays, seasons and years."
**Point out:** the data has *no* capacity column, so I had to define utilization carefully.

## 3. Data quality: the surprises (1:15 - 2:15)
**On screen:** Notebook section 3 and the spike plot in section 4.
**Say:**
- "First surprise: the file never contains an all-zero interval. About 30% of the 15-minute grid was missing, mostly overnight. If I had averaged only the rows that exist, idle time would vanish and utilization would look much higher. So I rebuilt the complete grid and treated missing intervals as zero activity."
- "Second: the timestamp is the interval *end*, so I shifted it back 15 minutes before grouping by hour or day."
- "Third: 66 single intervals had thousands of tickets while their neighbours had dozens, for example 7,229 sales and 7,216 redemptions in the 8:00-8:15 pm interval on 15 August 2023. Sales and redemptions were almost identical every time, which looks like a bulk system posting, not real passengers. I smoothed them with a rolling-median Hampel filter. That touched under 1% of total volume."

## 4. Features and KPIs (2:15 - 3:15)
**On screen:** Notebook section 5 table, or the KPI table in the README.
**Say:** "I engineered a Total Activity Load, a Redemption Pressure Ratio, and an Operational Load Index from 0 to 1, where 1 means the busiest sustained load the system handles, the 99th percentile, 952 tickets per 15 minutes. From that: an interval is congested at 0.6 or above, and idle if it stays under 0.1 for at least an hour. Those feed five KPIs: Capacity Utilization Ratio, Congestion Pressure Index, Idle Capacity Percentage, Peak Strain Duration and an Operational Variability Score."
**Say:** "These thresholds are judgement calls, so the dashboard lets you change them, and I ran a sensitivity check."

## 5. Live dashboard demo (3:15 - 5:15)
**On screen:** The deployed Streamlit app. Move slowly.
1. **KPI cards and alerts** (3:15): "These cards update with every filter. The banner turns red when congestion goes above the alert level I set."
2. **Timeline** (3:35): "Daily view of ten years. You can see the summer peaks, the 2017 dip and the 2020 pandemic collapse. Now I'll switch to Hourly and zoom to one summer week to see the daily rhythm." Toggle Granularity.
3. **Heatmaps** (4:05): "Left: congestion. It's almost entirely Saturday and Sunday, 10 am to 4 pm. Right: idle share. Early morning and evenings are idle even in summer."
4. **Seasonal efficiency** (4:35): "Summer weekends run at about 36% utilization with a quarter of intervals congested. Off-season is about 2% utilization and 95% idle."
5. **Alerts and opportunities** (4:55): "The longest congestion run was nearly ten hours. And this table lists candidate low-utilization windows, hours where the ferry is clearly operating but load stays in idle territory."

## 6. Findings and recommendations (5:15 - 6:15)
**On screen:** Research paper recommendations page or a simple slide.
**Say:**
- "Demand is extremely concentrated: summer is about 64% of tickets and the busiest 10% of days carry about 43% of activity."
- "Congestion is a summer-weekend, late-morning-to-afternoon problem, so that's where surge capacity and queue management pay off."
- "Idle capacity dominates early mornings, evenings and the off-season, so those are the windows to review for right-sizing, subject to essential-service obligations that ticket data cannot show."
- "Post-pandemic recovery is complete; 2025 volume is about 20% above 2019."

## 7. Limitations and next steps (6:15 - 6:45)
**On screen:** README "Limitations" section.
**Say:** "This is a proxy built from ticket data. To turn it into schedule decisions I'd need actual vessel capacity, sailings per hour, costs and which island each ticket is for. A next step is forecasting demand with weather and holidays so the alerts become early warnings. Thanks for watching; the code, paper and live dashboard are linked in the repository."

---

## After recording
1. Trim dead air at the start and end.
2. Upload to **YouTube as "Unlisted"** (or Google Drive with "Anyone with the link can view").
3. Test the link in a private window.
4. Paste the URL into the **Explainer video** row of `README.md`.
