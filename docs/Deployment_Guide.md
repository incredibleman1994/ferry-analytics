# Deployment Guide: GitHub + Streamlit Community Cloud

This gets you the **"Deployed Project Link"** deliverable. It takes about 10 minutes and is free.

## Part A - Put the project on GitHub

You need a free account at <https://github.com>.

### Option 1: upload in the browser (no Git needed)
1. Click **+ > New repository**. Name it `ferry-analytics`, set it to **Public**, and **do not** tick "Add a README" (the project already has one). Click **Create repository**.
2. Unzip `ferry-analytics.zip` on your computer.
3. On the new empty repo page click **uploading an existing file**.
4. Drag in the **contents** of the unzipped folder (`app.py`, `src/`, `data/`, `notebooks/` and so on - not the outer folder itself). GitHub keeps the sub-folders when you drag folders in.
5. Scroll down, write a commit message such as `Initial commit`, and click **Commit changes**.
6. Check that `app.py` and `requirements.txt` sit at the **top level** of the repo, and that `.streamlit/config.toml` was uploaded (hidden folders are sometimes skipped by drag-and-drop; if it is missing, use **Add file > Create new file**, type `.streamlit/config.toml` and paste the 5-line content. The app also runs fine without it).

### Option 2: command line
```bash
cd ferry-analytics
git init
git add .
git commit -m "Initial commit: ferry capacity analytics"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/ferry-analytics.git
git push -u origin main
```

> The raw CSV is 8.6 MB, well under GitHub's 100 MB file limit.

## Part B - Deploy the dashboard on Streamlit Community Cloud

1. Go to <https://share.streamlit.io> and sign in with GitHub.
2. Click **Create app** (or **New app**) and choose **Deploy a public app from GitHub**.
3. Fill in:
   - **Repository:** `YOUR-USERNAME/ferry-analytics`
   - **Branch:** `main`
   - **Main file path:** `app.py`
   - **App URL:** pick something short, e.g. `toronto-ferry-analytics`
4. Click **Deploy**. The first build installs `requirements.txt` and takes a few minutes. The first page load then spends a few seconds cleaning the data; after that it is cached.
5. When it is live, copy the URL (for example `https://toronto-ferry-analytics.streamlit.app`).
6. Paste that URL into the **Live dashboard** row at the top of `README.md` (edit the file on GitHub with the pencil icon) and into your submission form.

### If something goes wrong
| Symptom | Fix |
|---|---|
| `ModuleNotFoundError: src` | `src/` and `src/__init__.py` must be in the repo root next to `app.py`. |
| `FileNotFoundError ... Toronto_Island_Ferry_Tickets.csv` | The CSV must be at `data/raw/Toronto_Island_Ferry_Tickets.csv` (case-sensitive). |
| Build fails on a package | Open **Manage app > Logs** and read the last error; the four packages in `requirements.txt` are all that is needed. |
| App sleeps after inactivity | Normal on the free tier. Open the link before a demo or interview so it is awake. |

## Part C - Final check before you submit
- Open the live link in a private/incognito window and click every tab.
- Switch Granularity to 15-min and Hourly (these show the most recent 10 / 90 days of your date range by design).
- Confirm the README shows your live link and video link.
