"""
Restaurant Operations Dashboard (Beginner-Friendly Version)
===========================================================
A simplified Streamlit dashboard for monitoring restaurant sales, food-cost
contribution, wait times, and customer ratings across branches and meal periods.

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
st.set_page_config(page_title="Restaurant Operations Dashboard", page_icon=":bar_chart:", layout="wide")

# Add a main title and a short description at the top of the page
st.title("Restaurant Operations Dashboard")
st.caption("Business Analytics Workshop | Currency: INR")
st.write(
    "Analyze order sales, food-cost contribution, service wait times, and customer ratings across branches and meal periods. "
    "Use the sidebar on the left to filter orders and see how KPIs and charts update."
)

# -----------------------------------------------------------------------------
# STEP 2: Load the CSV dataset
# -----------------------------------------------------------------------------
# Find 'restaurant_orders.csv' in the same folder as this Python script
DATA_FILE = Path(__file__).resolve().with_name("restaurant_orders.csv")

# Read the CSV file into a pandas DataFrame (one row = one order)
df = pd.read_csv(DATA_FILE)

# Convert the 'date' column from plain text into real dates for date filtering
df["date"] = pd.to_datetime(df["date"])

# -----------------------------------------------------------------------------
# STEP 3: Create sidebar filters
# -----------------------------------------------------------------------------
st.sidebar.header("Filter the Data")

# Get sorted lists of all unique branches and meal periods
all_branches = sorted(df["branch"].unique())
all_meals = sorted(df["meal_period"].unique())

# Multiselect widgets (all options selected by default)
selected_branches = st.sidebar.multiselect("Branches", options=all_branches, default=all_branches)
selected_meals = st.sidebar.multiselect("Meal Periods", options=all_meals, default=all_meals)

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
    (df["branch"].isin(selected_branches))
    & (df["meal_period"].isin(selected_meals))
    & (df["date"].dt.date.between(start_date, end_date))
].copy()

# Show how many orders match the current filters
st.sidebar.caption(f"Showing {len(filtered):,} of {len(df):,} orders")

# Stop gracefully if no rows match the selected filters
if filtered.empty:
    st.warning("No orders match your current filters. Try selecting more options.")
    st.stop()

# -----------------------------------------------------------------------------
# STEP 4: Calculate operational metrics & show KPI cards
# -----------------------------------------------------------------------------
# Food-cost contribution = bill_amount - food_cost (excludes staffing, rent, delivery fees, tax)
filtered["contribution"] = filtered["bill_amount"] - filtered["food_cost"]

total_sales = filtered["bill_amount"].sum()
avg_bill = filtered["bill_amount"].mean()
avg_wait = filtered["wait_minutes"].mean()
avg_rating = filtered["rating"].mean()

# Display 4 KPI cards side by side
col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Sales (INR)", f"{total_sales:,.0f}")
col2.metric("Average Bill (INR)", f"{avg_bill:,.0f}")
col3.metric("Average Wait", f"{avg_wait:.1f} min")
col4.metric("Average Rating", f"{avg_rating:.2f} / 5")

st.caption("Note: One row = one order. Food-cost contribution = Bill Amount - Food Cost.")

# -----------------------------------------------------------------------------
# STEP 5: Build charts organized into 3 clean tabs
# -----------------------------------------------------------------------------
tab_dashboard, tab_explore, tab_data = st.tabs(["Dashboard", "Explore Distributions", "Data Table"])

# --- TAB 1: Main interactive Plotly charts & branch summary table ---
with tab_dashboard:
    # 1) Daily Sales by Branch line chart
    daily = filtered.groupby(["date", "branch"], as_index=False)["bill_amount"].sum()
    fig_daily = px.line(
        daily,
        x="date",
        y="bill_amount",
        color="branch",
        title="Daily Sales by Branch",
        labels={"bill_amount": "Sales (INR)", "date": "Date", "branch": "Branch"},
    )
    st.plotly_chart(fig_daily, use_container_width=True)

    # 2) Wait Time vs. Customer Rating scatter plot (bubble size = guests)
    fig_scatter = px.scatter(
        filtered,
        x="wait_minutes",
        y="rating",
        color="channel",
        size="guests",
        hover_data=["order_id", "branch", "bill_amount"],
        opacity=0.6,
        title="Service Wait Time vs. Customer Rating (Bubble Size = Guests)",
        labels={"wait_minutes": "Wait Time (Minutes)", "rating": "Rating (1-5)", "channel": "Channel"},
    )
    st.plotly_chart(fig_scatter, use_container_width=True)

    # 3) Branch summary table
    st.subheader("Branch Summary")
    branch_summary = (
        filtered.groupby("branch")
        .agg(
            orders=("order_id", "count"),
            sales=("bill_amount", "sum"),
            contribution=("contribution", "sum"),
            avg_wait_min=("wait_minutes", "mean"),
            avg_rating=("rating", "mean"),
        )
        .round(2)
    )
    st.dataframe(branch_summary, use_container_width=True)

# --- TAB 2: Statistical plots with Matplotlib & Seaborn ---
with tab_explore:
    left_col, right_col = st.columns(2)

    # 1) Histogram: Order bill amount distribution
    fig_hist, ax_hist = plt.subplots(figsize=(7, 4))
    ax_hist.hist(filtered["bill_amount"], bins=20, color="#e11d48", edgecolor="white")
    ax_hist.set_title("Order Bill Value Distribution")
    ax_hist.set_xlabel("Bill Amount (INR)")
    ax_hist.set_ylabel("Number of Orders")
    left_col.pyplot(fig_hist)
    plt.close(fig_hist)

    # 2) Boxplot: Wait time distribution across meal periods
    fig_box, ax_box = plt.subplots(figsize=(7, 4))
    sns.boxplot(data=filtered, x="meal_period", y="wait_minutes", ax=ax_box, color="#fecdd3")
    ax_box.set_title("Service Wait Time by Meal Period")
    ax_box.set_xlabel("Meal Period")
    ax_box.set_ylabel("Wait Time (Minutes)")
    right_col.pyplot(fig_box)
    plt.close(fig_box)

    # 3) Heatmap: Average customer rating by Branch x Meal Period
    rating_grid = filtered.pivot_table(index="branch", columns="meal_period", values="rating", aggfunc="mean")
    fig_heat, ax_heat = plt.subplots(figsize=(9, 4))
    sns.heatmap(rating_grid, annot=True, fmt=".2f", vmin=1, vmax=5, cmap="YlGnBu", ax=ax_heat)
    ax_heat.set_title("Average Rating (1-5) by Branch and Meal Period")
    st.pyplot(fig_heat)
    plt.close(fig_heat)

# --- TAB 3: Inspect & download the filtered data ---
with tab_data:
    st.subheader("Filtered Restaurant Orders")
    st.dataframe(filtered, hide_index=True, use_container_width=True)

    # Let the user download the filtered table as a CSV file
    csv_bytes = filtered.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Download Filtered CSV",
        data=csv_bytes,
        file_name="filtered_restaurant_orders.csv",
        mime="text/csv",
    )

    st.subheader("Numeric Summary Statistics")
    st.dataframe(filtered.select_dtypes(include="number").describe().round(2), use_container_width=True)
