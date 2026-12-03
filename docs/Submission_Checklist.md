# Submission Checklist

| Required deliverable | Where it is | What you still need to do |
|---|---|---|
| **Research paper** | Claude Doc created in this chat ("Research Paper") | Open it, replace `[Your Name]` / organisation, then **Export as PDF** (and Word if asked). Save the PDF as `reports/Research_Paper.pdf`. |
| **Executive summary** (for government stakeholders) | Claude Doc created in this chat ("Executive Summary") | Same: add your name, export as PDF, save as `reports/Executive_Summary.pdf`. |
| **Deployed project link** | Code is ready: `app.py` + `requirements.txt` | Follow `docs/Deployment_Guide.md`; paste the `.streamlit.app` URL in `README.md`. |
| **Project explanation video** | Script + shot list in `docs/Video_Script.md` | Record 5-7 minutes, upload to YouTube (Unlisted) or Google Drive, paste the link in `README.md`. |
| **Internship experience** | Draft in `docs/Internship_Experience.md` | Fill every `[bracket]`, delete anything that did not happen to you, export to PDF if the portal wants a file. |
| **GitHub repository** | The whole `ferry-analytics/` folder | Upload per `docs/Deployment_Guide.md` and submit the repo URL. |

## Placeholders to replace before submitting
Search the project for these:
- `YOUR-USERNAME`, `YOUR-APP-NAME`, `YOUR-VIDEO-ID`, `YOUR NAME`, `YOUR-EMAIL`, `YOUR-PROFILE` (README)
- `[Your Name]`, `[Organisation]`, `[Mentor]`, `[Dates]` (paper, summary, internship write-up)

## Be ready to explain (interview / viva questions)
1. Why is "utilization" a proxy, and how was reference capacity chosen? (99th percentile of service-hour activity = 952 tickets / 15 min)
2. Why were missing intervals filled with zero? (the file never stores all-zero rows; ~30% of the grid is absent)
3. What are the 66 spikes and why were they smoothed rather than deleted? (isolated bulk postings with sales ~ redemptions; rolling median keeps the time series intact)
4. Which findings would change if the thresholds changed? (magnitudes yes, the *where* - summer weekends 10:00-16:00 - no; see sensitivity table)
5. What data would you ask the operator for next? (vessel capacity, sailings per hour, costs, destination island, weather)
