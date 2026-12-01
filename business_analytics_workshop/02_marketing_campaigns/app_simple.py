"""
Marketing Campaign Lab (Beginner-Friendly Version)
==================================================
A simplified Streamlit dashboard for analyzing ad spend, conversions, ROAS, and CPA.

How to run this app from your terminal:
    streamlit run app_simple.py
"""

# -----------------------------------------------------------------------------
# STEP 1: Import the libraries we need
# -----------------------------------------------------------------------------
from pathlib import Path          # Helps locate the CSV file reliably
import pandas as pd               # For loading and analyzing table data
import streamlit as st            # For building the interactive web app
import plotly.express as px       # For interactive charts (hover, zoom)
import matplotlib.pyplot as plt   # For basic static charts (histograms)
import seaborn as sns             # For statistical charts (boxplots)

# Configure the browser tab title and use a wide page layout
st.set_page_config(page_title="Marketing Campaign Lab", page_icon=":bar_chart:", layout="wide")

# Add a main title and a short description at the top of the page
st.title("Marketing Campaign Lab")
st.caption("Business Analytics Workshop | Currency: INR")
st.write(
    "Compare ad spend, clicks, conversions, and attributed revenue across marketing channels and campaigns. "
    "Use the sidebar on the left to filter the data and see how KPIs and charts update."
)

# -----------------------------------------------------------------------------
# STEP 2: Load the CSV dataset
# -----------------------------------------------------------------------------
# Find 'marketing_campaigns.csv' in the same folder as this Python script
DATA_FILE = Path(__file__).resolve().with_name("marketing_campaigns.csv")

# Read the CSV file into a pandas DataFrame
df = pd.read_csv(DATA_FILE)

# Convert the 'date' column from plain text into real dates for date filtering
df["date"] = pd.to_datetime(df["date"])

# -----------------------------------------------------------------------------
# STEP 3: Create sidebar filters
# -----------------------------------------------------------------------------
st.sidebar.header("Filter the Data")

# Get sorted lists of all unique channels and campaigns
all_channels = sorted(df["channel"].unique())
all_campaigns = sorted(df["campaign"].unique())

# Multiselect widgets (all options selected by default)
selected_channels = st.sidebar.multiselect("Channels", options=all_channels, default=all_channels)
selected_campaigns = st.sidebar.multiselect("Campaigns", options=all_campaigns, default=all_campaigns)

# Date range picker using the earliest and latest dates in the dataset
min_date = df["date"].min().date()
max_date = df["date"].max().date()
date_range = st.sidebar.date_input("Date range", value=(min_date, max_date), min_value=min_date, max_value=max_date)

# Make sure the user has picked BOTH a start date and an end date
if len(date_range) != 2:
    st.info("Please select both a start date and an end date in the sidebar.")
    st.stop()

start_date, end_date = date_range

# Apply all three filters to create a filtered DataFrame
filtered = df[
    (df["channel"].isin(selected_channels))
    & (df["campaign"].isin(selected_campaigns))
    & (df["date"].dt.date.between(start_date, end_date))
].copy()

# Show how many rows match the current filters
st.sidebar.caption(f"Showing {len(filtered):,} of {len(df):,} records")

# Stop gracefully if no rows match the selected filters
if filtered.empty:
    st.warning("No records match your current filters. Try selecting more options.")
    st.stop()

# -----------------------------------------------------------------------------
# STEP 4: Calculate marketing KPIs & show KPI cards
# -----------------------------------------------------------------------------
# Always sum totals BEFORE dividing so rates are properly weighted
total_spend = filtered["spend"].sum()
total_revenue = filtered["revenue"].sum()
total_impressions = filtered["impressions"].sum()
total_clicks = filtered["clicks"].sum()
total_conversions = filtered["conversions"].sum()

# Return on Ad Spend (ROAS) = Total Revenue / Total Spend
roas = (total_revenue / total_spend) if total_spend > 0 else 0.0

# Cost Per Acquisition (CPA) = Total Spend / Total Conversions
cpa = (total_spend / total_conversions) if total_conversions > 0 else None

# Click-to-Conversion Rate = Total Conversions / Total Clicks
conversion_rate = (total_conversions / total_clicks) if total_clicks > 0 else 0.0

# Display 4 KPI cards side by side
col1, col2, col3, col4 = st.columns(4)
col1.metric("Ad Spend (INR)", f"{total_spend:,.0f}")
col2.metric("ROAS", f"{roas:.2f}x")
col3.metric("Cost per Acquisition (INR)", f"{cpa:,.0f}" if cpa is not None else "N/A")
col4.metric("Conversion Rate", f"{conversion_rate:.1%}")

st.caption("Note: ROAS = Revenue / Spend. Conversion Rate = Conversions / Clicks (calculated from totals, not row averages).")

# -----------------------------------------------------------------------------
# STEP 5: Build charts organized into 3 clean tabs
# -----------------------------------------------------------------------------
tab_dashboard, tab_explore, tab_data = st.tabs(["Dashboard", "Explore Distributions", "Data Table"])

# --- TAB 1: Main interactive Plotly charts & channel summary table ---
with tab_dashboard:
    # 1) Daily Spend vs. Revenue line chart
    daily = filtered.groupby("date", as_index=False)[["spend", "revenue"]].sum()
    fig_daily = px.line(
        daily,
        x="date",
        y=["spend", "revenue"],
        title="Daily Ad Spend and Attributed Revenue",
        labels={"value": "INR", "date": "Date", "variable": "Metric"},
    )
    st.plotly_chart(fig_daily, use_container_width=True)

    # 2) Channel ROAS bar chart
    # Group totals by channel, then compute weighted ROAS and CTR (%)
    channels = filtered.groupby("channel", as_index=False)[
        ["impressions", "clicks", "conversions", "spend", "revenue"]
    ].sum()
    channels["ROAS"] = (channels["revenue"] / channels["spend"]).round(2)
    channels["CTR_%"] = (channels["clicks"] / channels["impressions"] * 100).round(2)
    channels["Conv_Rate_%"] = (channels["conversions"] / channels["clicks"] * 100).round(2)

    fig_roas = px.bar(
        channels,
        x="channel",
        y="ROAS",
        color="channel",
        title="Return on Ad Spend (ROAS) by Channel",
        hover_data=["spend", "conversions", "CTR_%"],
        labels={"channel": "Channel", "ROAS": "ROAS (Revenue / Spend)"},
    )
    st.plotly_chart(fig_roas, use_container_width=True)

    # 3) Channel summary table
    st.subheader("Channel Summary")
    st.dataframe(channels.round(2), hide_index=True, use_container_width=True)

# --- TAB 2: Statistical plots with Matplotlib, Seaborn & Plotly ---
with tab_explore:
    left_col, right_col = st.columns(2)

    # 1) Histogram: How is daily ad spend distributed?
    fig_hist, ax_hist = plt.subplots(figsize=(7, 4))
    ax_hist.hist(filtered["spend"], bins=20, color="#7c3aed", edgecolor="white")
    ax_hist.set_title("Daily Observation Spend Distribution")
    ax_hist.set_xlabel("Spend (INR)")
    ax_hist.set_ylabel("Number of Observations")
    left_col.pyplot(fig_hist)
    plt.close(fig_hist)

    # 2) Boxplot: How do daily conversions vary by channel?
    fig_box, ax_box = plt.subplots(figsize=(7, 4))
    sns.boxplot(data=filtered, x="channel", y="conversions", ax=ax_box, color="#ddd6fe")
    ax_box.set_title("Conversions Distribution by Channel")
    ax_box.set_xlabel("Channel")
    ax_box.set_ylabel("Daily Conversions")
    right_col.pyplot(fig_box)
    plt.close(fig_box)

    # 3) Scatter Plot: Spend vs. Revenue (bubble size = conversions)
    fig_scatter = px.scatter(
        filtered,
        x="spend",
        y="revenue",
        color="channel",
        size="conversions",
        hover_data=["campaign", "date"],
        title="Ad Spend vs. Revenue (Bubble Size = Conversions)",
        labels={"spend": "Spend (INR)", "revenue": "Revenue (INR)", "channel": "Channel"},
    )
    st.plotly_chart(fig_scatter, use_container_width=True)

# --- TAB 3: Inspect & download the filtered data ---
with tab_data:
    st.subheader("Filtered Campaign Records")
    st.dataframe(filtered, hide_index=True, use_container_width=True)

    # Let the user download the filtered table as a CSV file
    csv_bytes = filtered.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Download Filtered CSV",
        data=csv_bytes,
        file_name="filtered_marketing_campaigns.csv",
        mime="text/csv",
    )

    st.subheader("Numeric Summary Statistics")
    st.dataframe(filtered.select_dtypes(include="number").describe().round(2), use_container_width=True)
