# Toronto Island Ferry — Capacity Utilization & Operational Efficiency Analytics

> **Unified Mentor Project**
> **Author:** Rochak Gautam ([rochakgautam6667@gmail.com](mailto:rochakgautam6667@gmail.com))
> **Client:** Toronto Government Parks, Forestry & Recreation
> **Domain:** Transportation / Operational Analytics

---

## What This Project Does

Ferries from the Jack Layton Ferry Terminal run year-round to Centre Island, Hanlan's Point, and Ward's Island, with fixed vessel capacity and staffing. Despite detailed ticket sales and redemption data being available, there was no structured way to measure how efficiently that capacity is actually being used.

This project builds that system: it measures capacity utilization from raw ticket activity, flags over-utilized (congested) and under-utilized (idle) time windows, and turns that into concrete scheduling recommendations — without using any demand forecasting, purely from observed operational data.

---

## Results

| Metric | Value |
|---|---|
| **Capacity Utilization Ratio** | 0.50 |
| **Congestion Pressure Index** | 10.0% of intervals |
| **Idle Capacity Percentage** | 12.4% of intervals |
| **Peak Strain Duration** | 15.7 intervals (~3.9 hours) |
| **Operational Variability Score** | 1.85 |

**Idle window:** 2 AM – 6 AM, up to 85% idle (5 AM is the single most idle hour).
**Congestion window:** 11 AM – 3 PM, consistently 20–23% of intervals at peak load.
**Seasonal gap:** Summer's Operational Load Index (0.66) is almost double Winter's (0.34).

---

## Repository Structure

```
├── Toronto_Ferry_Capacity_Analytics.ipynb            ← main notebook (clean, unexecuted)
├── Toronto_Ferry_Capacity_Analytics_executed.ipynb    ← same notebook, pre-run with all outputs
├── Toronto_Island_Ferry_Tickets.csv                   ← input dataset (2015–2025)
├── processed_ferry_data.csv       ← cleaned data + all engineered features
├── kpi_summary.csv                ← the 5 required KPIs
├── hourly_summary.csv             ← OLI / idle% / peak% by hour
├── seasonal_summary.csv           ← OLI / idle% / peak% by season
├── app.py                         ← Streamlit dashboard
├── requirements.txt               ← Python dependencies
├── Toronto_Ferry_Research_Paper_Rochak_Gautam.docx
└── README.md
```

---

## How to Run the Notebook

1. Clone the repo
2. Put `Toronto_Island_Ferry_Tickets.csv` in the same folder as the notebook
3. Open `Toronto_Ferry_Capacity_Analytics.ipynb` in Jupyter and run all cells top to bottom

**Dependencies** — standard packages only:
```
pip install pandas numpy matplotlib seaborn
```

---

## How to Run the Streamlit Dashboard

```bash
pip install -r requirements.txt
streamlit run app.py
```
Upload `Toronto_Island_Ferry_Tickets.csv` via the sidebar when the app loads.

---

## Notebook Walkthrough (9 Sections)

| Section | What it does |
|---|---|
| 1. Import data | Load CSV, check shape/types/nulls/duplicates, parse Timestamp |
| 2. Data quality checks | Negative-value check, irregular interval gaps, extreme spike investigation |
| 3. EDA | Activity by hour, by month, weekday vs weekend, year-over-year trend |
| 4. Feature engineering | Total Activity Load, Redemption Pressure Ratio, rolling-smoothed Operational Load Index (percentile-based), streak-based Idle Capacity Indicator |
| 5. Temporal segmentation | Season buckets (Summer/Shoulder/Winter), time-of-day bands (Morning/Afternoon/Evening/Night) |
| 6. Comparative efficiency | Peak vs idle intervals by hour, year-over-year OLI trend |
| 7. KPIs | All 5 required KPIs calculated |
| 8. Recommendations | Which hours/seasons to scale ferry frequency up or down |
| 9. Save results | Export CSVs for reuse in the dashboard and report |

---

## Why the Operational Load Index Uses Percentile Rank, Not Min-Max Scaling

The dataset contains one extreme interval — 7,229 ticket sales in 15 minutes (a bulk scan event, confirmed real, not a data error). Simple min-max scaling would let that single spike compress every other interval's score down near zero, making the index useless. Percentile rank avoids this: an interval at the 90th percentile of historical load always scores 0.90, regardless of how extreme the single highest interval in the dataset happens to be.

## Why Idle Capacity Requires a 1-Hour Streak, Not a Single Quiet Interval

The project brief specifically defines idle capacity as "low activity sustained over multiple intervals." A single quiet 15-minute window isn't operationally meaningful — ferries naturally have lulls between bursts of arrivals. The notebook only flags an interval as Idle if it's part of a run of 4+ consecutive low-activity intervals (one hour or more).

---

## Key Finding

Ferry capacity is being deployed roughly uniformly across hours and seasons, while actual demand is sharply non-uniform: a predictable midday congestion block (11 AM–3 PM) sits right next to a near-empty overnight window (2 AM–6 AM), and summer runs at nearly double winter's load. This is the core evidence supporting a move toward season-aware, time-of-day-aware scheduling instead of a fixed year-round timetable.

---

## Links

| Resource | Link |
|---|---|
| 📓 Notebook | This repository |
| 📄 Research Paper |  https://zenodo.org/records/21065618 |
| 🌐 Streamlit App | https://toronto-ferry-capacity-analytics-4eyr3c6kewxfogzvibib2r.streamlit.app/ |
| 🎥 Project Video | https://drive.google.com/file/d/1EvFCw89HVvJI-VzeGOhC7K5fjhVZCGWg/view?usp=sharing |
