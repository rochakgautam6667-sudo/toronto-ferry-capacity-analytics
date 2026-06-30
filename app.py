"""
Toronto Island Ferry - Capacity Utilization & Operational Efficiency Dashboard
Author: Rochak Gautam | Unified Mentor Project
Run: streamlit run app.py
"""
import streamlit as st
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns

st.set_page_config(page_title="Toronto Island Ferry | Capacity Analytics", page_icon="⛴️", layout="wide")

# -------------------------------------------------------
# Data loading + processing (cached)
# -------------------------------------------------------
@st.cache_data
def load_and_process(uploaded_file):
    df = pd.read_csv(uploaded_file)
    df["Timestamp"] = pd.to_datetime(df["Timestamp"])
    df = df.sort_values("Timestamp").reset_index(drop=True)

    df["Total_Activity"] = df["Sales Count"] + df["Redemption Count"]
    df["Redemption_Pressure_Ratio"] = df["Redemption Count"] / (df["Sales Count"] + 1)

    # smooth extreme spikes with a rolling average
    df["Total_Activity_Smoothed"] = df["Total_Activity"].rolling(window=5, min_periods=1).mean()

    # Operational Load Index: percentile rank, robust to outliers
    df["OLI"] = df["Total_Activity_Smoothed"].rank(pct=True)

    # Idle Capacity Indicator: sustained low activity (1hr+ = 4+ consecutive low intervals)
    low_threshold = df["Total_Activity_Smoothed"].quantile(0.20)
    df["Is_Low_Activity"] = df["Total_Activity_Smoothed"] <= low_threshold
    df["Low_Streak"] = df["Is_Low_Activity"].groupby((~df["Is_Low_Activity"]).cumsum()).cumsum()
    df["Is_Idle"] = df["Low_Streak"] >= 4

    # Peak congestion: top decile of OLI
    df["Is_Peak"] = df["OLI"] >= 0.9

    df["Hour"] = df["Timestamp"].dt.hour
    df["Month"] = df["Timestamp"].dt.month
    df["Year"] = df["Timestamp"].dt.year
    df["Date"] = df["Timestamp"].dt.date
    df["Is_Weekend"] = df["Timestamp"].dt.dayofweek >= 5
    df["Day_Name"] = df["Timestamp"].dt.day_name()

    def get_season(m):
        if m in [6,7,8]: return "Summer (Peak)"
        elif m in [4,5,9,10]: return "Shoulder"
        else: return "Winter (Off-Season)"
    df["Season"] = df["Month"].apply(get_season)

    def get_band(h):
        if 6 <= h < 12: return "Morning"
        elif 12 <= h < 17: return "Afternoon"
        elif 17 <= h < 21: return "Evening"
        else: return "Night"
    df["Time_Band"] = df["Hour"].apply(get_band)

    return df

def calc_kpis(df):
    capacity_utilization_ratio = df["OLI"].mean()
    congestion_pressure_index = df["Is_Peak"].mean() * 100
    idle_capacity_pct = df["Is_Idle"].mean() * 100

    peak_streak = df["Is_Peak"].groupby((~df["Is_Peak"]).cumsum()).cumsum()
    peak_strain_duration = peak_streak[df["Is_Peak"]].mean() if df["Is_Peak"].any() else 0

    operational_variability = df["Total_Activity_Smoothed"].std() / df["Total_Activity_Smoothed"].mean() if df["Total_Activity_Smoothed"].mean() > 0 else 0

    return {
        "Capacity Utilization Ratio": round(capacity_utilization_ratio, 3),
        "Congestion Pressure Index (%)": round(congestion_pressure_index, 1),
        "Idle Capacity Percentage (%)": round(idle_capacity_pct, 1),
        "Peak Strain Duration (intervals)": round(peak_strain_duration, 1),
        "Operational Variability Score": round(operational_variability, 2),
    }

def aggregate_to_granularity(df, granularity):
    if granularity == "15-min (raw)":
        return df
    freq = {"Hourly": "h", "Daily": "D"}[granularity]
    agg = df.set_index("Timestamp").resample(freq).agg({
        "Sales Count": "sum",
        "Redemption Count": "sum",
        "Total_Activity": "sum",
        "Total_Activity_Smoothed": "mean",
        "OLI": "mean",
        "Is_Idle": "mean",
        "Is_Peak": "mean",
    }).dropna(how="all").reset_index()
    return agg

# -------------------------------------------------------
# SIDEBAR
# -------------------------------------------------------
st.sidebar.title("⛴️ Toronto Island Ferry")
st.sidebar.caption("Capacity & Efficiency Analytics | Rochak Gautam")
st.sidebar.markdown("---")

uploaded = st.sidebar.file_uploader("Upload Toronto_Island_Ferry_Tickets.csv", type="csv")

if not uploaded:
    st.title("⛴️ Toronto Island Ferry - Capacity Utilization Dashboard")
    st.info("Upload `Toronto_Island_Ferry_Tickets.csv` in the sidebar to get started.")
    st.markdown("""
    **This dashboard covers:**
    - Capacity Utilization Timeline (15-min / Hourly / Daily granularity)
    - Congestion & Idle Period Heatmaps
    - Seasonal Efficiency Comparison
    - KPI Summary Cards
    - Date and season filters, threshold-based efficiency alerts

    **Author:** Rochak Gautam | Unified Mentor Project, June 2026
    **Client:** Toronto Government Parks, Forestry & Recreation
    """)
    st.stop()

df = load_and_process(uploaded)

# Date filter
min_date, max_date = df["Date"].min(), df["Date"].max()
date_range = st.sidebar.date_input("Date range", value=(min_date, max_date), min_value=min_date, max_value=max_date)
if len(date_range) == 2:
    start_date, end_date = date_range
    df = df[(df["Date"] >= start_date) & (df["Date"] <= end_date)]

# Season filter
season_options = ["Summer (Peak)", "Shoulder", "Winter (Off-Season)"]
selected_seasons = st.sidebar.multiselect("Season", season_options, default=season_options)
df = df[df["Season"].isin(selected_seasons)]

# Granularity toggle
granularity = st.sidebar.radio("Granularity", ["15-min (raw)", "Hourly", "Daily"])

# Threshold alert settings
st.sidebar.markdown("---")
st.sidebar.subheader("Efficiency Alert Thresholds")
peak_threshold = st.sidebar.slider("Congestion threshold (OLI percentile)", 0.7, 0.99, 0.90, 0.01)
idle_threshold_pct = st.sidebar.slider("Idle threshold (percentile)", 0.05, 0.4, 0.20, 0.05)

if len(df) == 0:
    st.warning("No data in the selected date range / season filter. Adjust your filters.")
    st.stop()

# recompute peak/idle flags using the user's chosen thresholds
df["Is_Peak"] = df["OLI"] >= peak_threshold
low_thr = df["Total_Activity_Smoothed"].quantile(idle_threshold_pct)
df["Is_Low_Activity"] = df["Total_Activity_Smoothed"] <= low_thr
df["Low_Streak"] = df["Is_Low_Activity"].groupby((~df["Is_Low_Activity"]).cumsum()).cumsum()
df["Is_Idle"] = df["Low_Streak"] >= 4

page = st.sidebar.radio("Page", [
    "📊 KPI Summary",
    "📈 Capacity Utilization Timeline",
    "🔥 Congestion & Idle Heatmaps",
    "🌦️ Seasonal Efficiency Comparison",
])

# -------------------------------------------------------
# PAGE 1: KPI Summary Cards
# -------------------------------------------------------
if page == "📊 KPI Summary":
    st.title("📊 KPI Summary")
    st.caption(f"{len(df):,} intervals | {df['Timestamp'].min().date()} to {df['Timestamp'].max().date()}")

    kpis = calc_kpis(df)
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Capacity Utilization Ratio", kpis["Capacity Utilization Ratio"])
    c2.metric("Congestion Pressure Index", f"{kpis['Congestion Pressure Index (%)']}%")
    c3.metric("Idle Capacity %", f"{kpis['Idle Capacity Percentage (%)']}%")
    c4.metric("Peak Strain Duration", f"{kpis['Peak Strain Duration (intervals)']} intervals")
    c5.metric("Operational Variability", kpis["Operational Variability Score"])

    st.markdown("---")
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Activity by Hour of Day")
        fig, ax = plt.subplots(figsize=(6,4))
        df.groupby("Hour")["Total_Activity"].mean().plot(kind="bar", ax=ax, color="steelblue")
        ax.set_ylabel("Avg Total Activity"); ax.set_xlabel("Hour")
        plt.xticks(rotation=0); plt.tight_layout()
        st.pyplot(fig); plt.close()

    with col2:
        st.subheader("Weekday vs Weekend")
        fig, ax = plt.subplots(figsize=(6,4))
        df.groupby("Is_Weekend")["Total_Activity"].mean().plot(kind="bar", ax=ax, color=["steelblue","coral"])
        ax.set_xticklabels(["Weekday","Weekend"], rotation=0)
        ax.set_ylabel("Avg Total Activity")
        plt.tight_layout()
        st.pyplot(fig); plt.close()

    st.subheader("Raw Data (first 100 rows)")
    st.dataframe(df.head(100), use_container_width=True)

# -------------------------------------------------------
# PAGE 2: Capacity Utilization Timeline
# -------------------------------------------------------
elif page == "📈 Capacity Utilization Timeline":
    st.title("📈 Capacity Utilization Timeline")
    st.caption(f"Granularity: {granularity}")

    agg = aggregate_to_granularity(df, granularity)

    fig, ax = plt.subplots(figsize=(12,5))
    ax.plot(agg["Timestamp"], agg["OLI"], color="firebrick", linewidth=1)
    ax.axhline(peak_threshold, color="red", linestyle="--", linewidth=0.8, label=f"Congestion threshold ({peak_threshold})")
    ax.axhline(idle_threshold_pct, color="gray", linestyle="--", linewidth=0.8, label=f"Idle threshold ({idle_threshold_pct})")
    ax.set_ylabel("Operational Load Index")
    ax.set_title(f"OLI over time ({granularity})")
    ax.legend()
    plt.tight_layout()
    st.pyplot(fig); plt.close()

    st.subheader("Total Activity over Time")
    fig, ax = plt.subplots(figsize=(12,4))
    activity_col = "Total_Activity" if granularity == "15-min (raw)" else "Total_Activity"
    ax.plot(agg["Timestamp"], agg[activity_col], color="steelblue", linewidth=1)
    ax.set_ylabel("Total Activity")
    plt.tight_layout()
    st.pyplot(fig); plt.close()

    st.subheader("Year-over-Year OLI Trend")
    fig, ax = plt.subplots(figsize=(10,4))
    df.groupby("Year")["OLI"].mean().plot(kind="line", marker="o", ax=ax, color="darkorange")
    ax.set_ylabel("Avg OLI"); ax.grid(alpha=0.3)
    plt.tight_layout()
    st.pyplot(fig); plt.close()

# -------------------------------------------------------
# PAGE 3: Congestion & Idle Heatmaps
# -------------------------------------------------------
elif page == "🔥 Congestion & Idle Heatmaps":
    st.title("🔥 Congestion & Idle Period Heatmaps")

    c1, c2 = st.columns(2)
    c1.metric("Peak/Congested Intervals", f"{df['Is_Peak'].sum():,}", f"{df['Is_Peak'].mean()*100:.1f}% of total")
    c2.metric("Idle Intervals", f"{df['Is_Idle'].sum():,}", f"{df['Is_Idle'].mean()*100:.1f}% of total")

    st.markdown("---")
    st.subheader("Average OLI: Hour of Day x Day of Week")
    pivot = df.pivot_table(index="Hour", columns="Day_Name", values="OLI", aggfunc="mean")
    day_order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
    pivot = pivot.reindex(columns=[d for d in day_order if d in pivot.columns])
    fig, ax = plt.subplots(figsize=(10,7))
    sns.heatmap(pivot, cmap="RdYlGn_r", ax=ax, cbar_kws={"label":"Avg OLI"})
    ax.set_title("Operational Load Index Heatmap")
    plt.tight_layout()
    st.pyplot(fig); plt.close()

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Peak Congestion Intervals by Hour")
        fig, ax = plt.subplots(figsize=(6,4))
        df[df["Is_Peak"]].groupby("Hour").size().reindex(range(24), fill_value=0).plot(kind="bar", ax=ax, color="crimson")
        ax.set_ylabel("Number of Intervals")
        plt.xticks(rotation=0); plt.tight_layout()
        st.pyplot(fig); plt.close()

    with col2:
        st.subheader("Idle Intervals by Hour")
        fig, ax = plt.subplots(figsize=(6,4))
        df[df["Is_Idle"]].groupby("Hour").size().reindex(range(24), fill_value=0).plot(kind="bar", ax=ax, color="gray")
        ax.set_ylabel("Number of Intervals")
        plt.xticks(rotation=0); plt.tight_layout()
        st.pyplot(fig); plt.close()

    st.subheader("Hourly Summary Table")
    hourly = df.groupby("Hour").agg(
        Avg_OLI=("OLI","mean"),
        Idle_Pct=("Is_Idle", lambda x: x.mean()*100),
        Peak_Pct=("Is_Peak", lambda x: x.mean()*100),
    ).round(2)
    st.dataframe(hourly.style.background_gradient(subset=["Peak_Pct"], cmap="Reds").background_gradient(subset=["Idle_Pct"], cmap="Greys"), use_container_width=True)

    if df["Is_Peak"].mean() > 0.15:
        st.error(f"⚠️ Congestion alert: {df['Is_Peak'].mean()*100:.1f}% of intervals in this selection are at peak load — above the 15% warning threshold.")
    if df["Is_Idle"].mean() > 0.20:
        st.warning(f"⚠️ Idle capacity alert: {df['Is_Idle'].mean()*100:.1f}% of intervals in this selection are idle — above the 20% warning threshold.")

# -------------------------------------------------------
# PAGE 4: Seasonal Efficiency Comparison
# -------------------------------------------------------
elif page == "🌦️ Seasonal Efficiency Comparison":
    st.title("🌦️ Seasonal Efficiency Comparison")

    seasonal = df.groupby("Season").agg(
        Avg_OLI=("OLI","mean"),
        Idle_Pct=("Is_Idle", lambda x: x.mean()*100),
        Peak_Pct=("Is_Peak", lambda x: x.mean()*100),
        Avg_Activity=("Total_Activity","mean"),
    ).round(2).reindex(["Summer (Peak)","Shoulder","Winter (Off-Season)"]).dropna(how="all")

    st.dataframe(seasonal, use_container_width=True)

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Average OLI by Season")
        fig, ax = plt.subplots(figsize=(6,4))
        seasonal["Avg_OLI"].plot(kind="bar", ax=ax, color="teal")
        ax.set_ylabel("Avg OLI")
        plt.xticks(rotation=20); plt.tight_layout()
        st.pyplot(fig); plt.close()

    with col2:
        st.subheader("Idle % vs Peak % by Season")
        fig, ax = plt.subplots(figsize=(6,4))
        seasonal[["Idle_Pct","Peak_Pct"]].plot(kind="bar", ax=ax, color=["gray","crimson"])
        ax.set_ylabel("% of Intervals")
        plt.xticks(rotation=20); plt.tight_layout()
        st.pyplot(fig); plt.close()

    st.subheader("Monthly Activity Pattern")
    fig, ax = plt.subplots(figsize=(10,4))
    df.groupby("Month")["Total_Activity"].mean().plot(kind="bar", ax=ax, color="seagreen")
    ax.set_ylabel("Avg Total Activity"); ax.set_xlabel("Month")
    plt.xticks(rotation=0); plt.tight_layout()
    st.pyplot(fig); plt.close()

    st.subheader("Time-of-Day Band Comparison")
    band_summary = df.groupby("Time_Band").agg(
        Avg_OLI=("OLI","mean"),
        Idle_Pct=("Is_Idle", lambda x: x.mean()*100),
        Peak_Pct=("Is_Peak", lambda x: x.mean()*100),
    ).round(2).reindex(["Morning","Afternoon","Evening","Night"]).dropna(how="all")
    st.dataframe(band_summary, use_container_width=True)

    st.markdown("---")
    st.info("**Recommendation:** apply a seasonal staffing model rather than a flat schedule. Summer's Operational Load Index is roughly double Winter's, while Winter's Idle Capacity is more than double Summer's — current evidence suggests uniform deployment against highly non-uniform demand.")
