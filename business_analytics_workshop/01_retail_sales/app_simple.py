"""
Retail Sales Explorer (Beginner-Friendly Version)
=================================================
A simplified Streamlit dashboard using fictional 2025 retail sales data (INR).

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
import seaborn as sns             # For statistical charts (boxplots, heatmaps)

# Configure the browser tab title and use a wide page layout
st.set_page_config(page_title="Retail Sales Explorer", page_icon=":bar_chart:", layout="wide")

# Add a main title and a short description at the top of the page
st.title("Retail Sales Explorer")
st.caption("Business Analytics Workshop | Fictional 2025 teaching data | Currency: INR")
st.write(
    "Explore fictional retail orders across regions and product categories. "
    "Use the sidebar on the left to filter the data and watch the KPIs and charts update."
)

# -----------------------------------------------------------------------------
# STEP 2: Load the CSV dataset
# -----------------------------------------------------------------------------
# Find 'retail_sales.csv' in the same folder as this Python script
DATA_FILE = Path(__file__).resolve().with_name("retail_sales.csv")

# Read the CSV file into a pandas DataFrame (like a spreadsheet in Python)
df = pd.read_csv(DATA_FILE)

# Convert the 'order_date' column from plain text into real dates so we can filter by date
df["order_date"] = pd.to_datetime(df["order_date"])

# -----------------------------------------------------------------------------
# STEP 3: Create sidebar filters
# -----------------------------------------------------------------------------
st.sidebar.header("Filter the Data")

# Get sorted lists of all unique regions and categories for the dropdown menus
all_regions = sorted(df["region"].unique())
all_categories = sorted(df["category"].unique())

# Multiselect widgets let the user pick one or more options (all selected by default)
selected_regions = st.sidebar.multiselect("Regions", options=all_regions, default=all_regions)
selected_categories = st.sidebar.multiselect("Categories", options=all_categories, default=all_categories)

# Date range picker using the earliest and latest dates in the dataset
min_date = df["order_date"].min().date()
max_date = df["order_date"].max().date()
date_range = st.sidebar.date_input("Date range", value=(min_date, max_date), min_value=min_date, max_value=max_date)

# Make sure the user has picked BOTH a start date and an end date
if len(date_range) != 2:
    st.info("Please select both a start date and an end date in the sidebar.")
    st.stop()

start_date, end_date = date_range

# Apply all three filters to create a new filtered DataFrame
filtered = df[
    (df["region"].isin(selected_regions))
    & (df["category"].isin(selected_categories))
    & (df["order_date"].dt.date.between(start_date, end_date))
].copy()

# Show how many rows match the current filters
st.sidebar.caption(f"Showing {len(filtered):,} of {len(df):,} orders")

# Stop gracefully if no rows match the selected filters
if filtered.empty:
    st.warning("No orders match your current filters. Try selecting more options.")
    st.stop()

# -----------------------------------------------------------------------------
# STEP 4: Calculate business metrics & show KPI cards
# -----------------------------------------------------------------------------
# Net sales (revenue) = units * unit_price * (1 - discount_pct / 100)
filtered["revenue"] = filtered["units"] * filtered["unit_price"] * (1 - filtered["discount_pct"] / 100)

# Gross profit = net sales minus product cost (units * unit_cost)
filtered["gross_profit"] = filtered["revenue"] - (filtered["units"] * filtered["unit_cost"])

# Aggregate totals for the KPI cards
total_revenue = filtered["revenue"].sum()
total_profit = filtered["gross_profit"].sum()
gross_margin = (total_profit / total_revenue) if total_revenue > 0 else 0.0
avg_order_value = filtered["revenue"].mean()

# Display 4 KPI cards side by side using Streamlit columns
col1, col2, col3, col4 = st.columns(4)
col1.metric("Net Sales (INR)", f"{total_revenue:,.0f}")
col2.metric("Gross Profit (INR)", f"{total_profit:,.0f}")
col3.metric("Gross Margin", f"{gross_margin:.1%}")
col4.metric("Average Order (INR)", f"{avg_order_value:,.0f}")

st.caption("Note: Gross margin is weighted (Total Profit / Total Sales). Gross profit excludes operating costs and taxes.")

# -----------------------------------------------------------------------------
# STEP 5: Build charts organized into 3 clean tabs
# -----------------------------------------------------------------------------
tab_dashboard, tab_explore, tab_data = st.tabs(["Dashboard", "Explore Distributions", "Data Table"])

# --- TAB 1: Main interactive Plotly charts & summary table ---
with tab_dashboard:
    # 1) Monthly Sales & Gross Profit line chart
    # Create a 'month' label like '2025-01' and sum revenue & profit per month
    monthly = (
        filtered.assign(month=filtered["order_date"].dt.to_period("M").astype(str))
        .groupby("month", as_index=False)[["revenue", "gross_profit"]]
        .sum()
    )
    fig_monthly = px.line(
        monthly,
        x="month",
        y=["revenue", "gross_profit"],
        markers=True,
        title="Monthly Net Sales and Gross Profit",
        labels={"value": "INR", "month": "Month", "variable": "Metric"},
    )
    st.plotly_chart(fig_monthly, use_container_width=True)

    # 2) Sales by Region & Category stacked bar chart
    by_region = filtered.groupby(["region", "category"], as_index=False)["revenue"].sum()
    fig_region = px.bar(
        by_region,
        x="region",
        y="revenue",
        color="category",
        title="Net Sales by Region and Category",
        labels={"revenue": "Net Sales (INR)", "region": "Region", "category": "Category"},
    )
    st.plotly_chart(fig_region, use_container_width=True)

    # 3) Category summary table
    st.subheader("Category Summary")
    category_summary = (
        filtered.groupby("category")
        .agg(
            orders=("order_id", "count"),
            units=("units", "sum"),
            net_sales=("revenue", "sum"),
            gross_profit=("gross_profit", "sum"),
        )
        .round(2)
    )
    category_summary["gross_margin_%"] = (
        category_summary["gross_profit"] / category_summary["net_sales"] * 100
    ).round(1)
    st.dataframe(category_summary, use_container_width=True)

# --- TAB 2: Statistical plots with Matplotlib & Seaborn ---
with tab_explore:
    left_col, right_col = st.columns(2)

    # 1) Histogram: How are order values distributed?
    fig_hist, ax_hist = plt.subplots(figsize=(7, 4))
    ax_hist.hist(filtered["revenue"], bins=20, color="#2563eb", edgecolor="white")
    ax_hist.set_title("Order Value Distribution")
    ax_hist.set_xlabel("Net Sales per Order (INR)")
    ax_hist.set_ylabel("Number of Orders")
    left_col.pyplot(fig_hist)
    plt.close(fig_hist)  # Close the figure to free up memory

    # 2) Boxplot: How does profit vary by category?
    fig_box, ax_box = plt.subplots(figsize=(7, 4))
    sns.boxplot(data=filtered, x="category", y="gross_profit", ax=ax_box, color="#a7f3d0")
    ax_box.set_title("Gross Profit Spread by Category")
    ax_box.set_xlabel("Category")
    ax_box.set_ylabel("Gross Profit (INR)")
    right_col.pyplot(fig_box)
    plt.close(fig_box)

    # 3) Heatmap: Which numeric measures move together?
    fig_corr, ax_corr = plt.subplots(figsize=(8, 4))
    corr_matrix = filtered[["units", "discount_pct", "revenue", "gross_profit"]].corr()
    sns.heatmap(corr_matrix, annot=True, fmt=".2f", cmap="RdBu_r", vmin=-1, vmax=1, ax=ax_corr)
    ax_corr.set_title("Correlation Between Numeric Measures")
    st.pyplot(fig_corr)
    plt.close(fig_corr)

# --- TAB 3: Inspect & download the filtered data ---
with tab_data:
    st.subheader("Filtered Orders")
    st.dataframe(filtered, hide_index=True, use_container_width=True)

    # Let the user download the filtered table as a CSV file
    csv_bytes = filtered.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Download Filtered CSV",
        data=csv_bytes,
        file_name="filtered_retail_sales.csv",
        mime="text/csv",
    )

    st.subheader("Numeric Summary Statistics")
    st.dataframe(filtered.select_dtypes(include="number").describe().round(2), use_container_width=True)
