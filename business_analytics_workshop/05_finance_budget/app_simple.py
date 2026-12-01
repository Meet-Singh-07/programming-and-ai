"""
Budget versus Actuals (Beginner-Friendly Version)
=================================================
A simplified Streamlit dashboard for tracking department budgets, actual
expenses, budget utilization, and overspending across the year.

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
st.set_page_config(page_title="Budget versus Actuals", page_icon=":bar_chart:", layout="wide")

# Add a main title and a short description at the top of the page
st.title("Budget versus Actuals")
st.caption("Business Analytics Workshop | Currency: INR")
st.write(
    "Track planned budgets against actual expenses across departments and expense categories. "
    "Use the sidebar on the left to filter the data and spot where overspending happens."
)

# -----------------------------------------------------------------------------
# STEP 2: Load the CSV dataset
# -----------------------------------------------------------------------------
# Find 'department_budget.csv' in the same folder as this Python script
DATA_FILE = Path(__file__).resolve().with_name("department_budget.csv")

# Read the CSV file into a pandas DataFrame
df = pd.read_csv(DATA_FILE)

# Convert 'month' from plain text (e.g. '2025-01-01') into real dates
df["month"] = pd.to_datetime(df["month"])

# -----------------------------------------------------------------------------
# STEP 3: Create sidebar filters
# -----------------------------------------------------------------------------
st.sidebar.header("Filter the Data")

# Get sorted lists of all unique departments and expense categories
all_departments = sorted(df["department"].unique())
all_categories = sorted(df["expense_category"].unique())

# Multiselect widgets (all options selected by default)
selected_departments = st.sidebar.multiselect("Departments", options=all_departments, default=all_departments)
selected_categories = st.sidebar.multiselect("Expense Categories", options=all_categories, default=all_categories)

# Date range picker using the earliest and latest months in the dataset
min_date = df["month"].min().date()
max_date = df["month"].max().date()
date_range = st.sidebar.date_input("Date range", value=(min_date, max_date), min_value=min_date, max_value=max_date)

# Make sure the user has picked BOTH a start date and an end date
if len(date_range) != 2:
    st.info("Please select both a start date and an end date in the sidebar.")
    st.stop()

start_date, end_date = date_range

# Apply all three filters to create a filtered DataFrame
filtered = df[
    (df["department"].isin(selected_departments))
    & (df["expense_category"].isin(selected_categories))
    & (df["month"].dt.date.between(start_date, end_date))
].copy()

# Show how many budget lines match the current filters
st.sidebar.caption(f"Showing {len(filtered):,} of {len(df):,} budget lines")

# Stop gracefully if no rows match the selected filters
if filtered.empty:
    st.warning("No budget lines match your current filters. Try selecting more options.")
    st.stop()

# -----------------------------------------------------------------------------
# STEP 4: Calculate variance & utilization KPIs and show KPI cards
# -----------------------------------------------------------------------------
# Variance = Budget - Actual (Positive = under budget, Negative = overspent)
filtered["variance"] = filtered["budget"] - filtered["actual"]

total_budget = filtered["budget"].sum()
total_actual = filtered["actual"].sum()
total_variance = total_budget - total_actual
utilization = (total_actual / total_budget) if total_budget > 0 else 0.0

# Display 4 KPI cards side by side
col1, col2, col3, col4 = st.columns(4)
col1.metric("Budget (INR)", f"{total_budget:,.0f}")
col2.metric("Actual Spend (INR)", f"{total_actual:,.0f}")
col3.metric("Variance / Unspent (INR)", f"{total_variance:,.0f}")
col4.metric("Budget Utilization", f"{utilization:.1%}")

st.caption("Note: Variance = Budget - Actual. Positive means under budget; negative means overspend.")

# -----------------------------------------------------------------------------
# STEP 5: Build charts organized into 3 clean tabs
# -----------------------------------------------------------------------------
tab_dashboard, tab_explore, tab_data = st.tabs(["Dashboard", "Explore Distributions", "Data Table"])

# --- TAB 1: Main interactive Plotly charts & department summary table ---
with tab_dashboard:
    # 1) Monthly Budget vs. Actual line chart
    monthly = filtered.groupby("month", as_index=False)[["budget", "actual"]].sum()
    fig_monthly = px.line(
        monthly,
        x="month",
        y=["budget", "actual"],
        markers=True,
        title="Monthly Planned Budget vs. Actual Spend",
        labels={"value": "INR", "month": "Month", "variable": "Metric"},
    )
    st.plotly_chart(fig_monthly, use_container_width=True)

    # 2) Department Variance bar chart (green = under budget, red = overspent)
    departments = filtered.groupby("department", as_index=False)[["budget", "actual", "variance"]].sum()
    departments["utilization_%"] = (departments["actual"] / departments["budget"] * 100).round(1)

    fig_dept = px.bar(
        departments,
        x="department",
        y="variance",
        color="variance",
        color_continuous_scale="RdYlGn",
        color_continuous_midpoint=0,
        title="Budget Variance by Department (Positive = Under Budget)",
        labels={"department": "Department", "variance": "Budget Minus Actual (INR)"},
    )
    st.plotly_chart(fig_dept, use_container_width=True)

    # 3) Department summary table
    st.subheader("Department Summary")
    st.dataframe(departments.round(2), hide_index=True, use_container_width=True)

# --- TAB 2: Statistical plots with Matplotlib & Seaborn ---
with tab_explore:
    left_col, right_col = st.columns(2)

    # 1) Histogram: Distribution of line-level variances (with dashed zero line)
    fig_hist, ax_hist = plt.subplots(figsize=(7, 4))
    ax_hist.hist(filtered["variance"], bins=20, color="#ea580c", edgecolor="white")
    ax_hist.axvline(0, color="black", linestyle="--")  # Zero line separates overspend (left) from under-budget (right)
    ax_hist.set_title("Budget Line Variance Distribution")
    ax_hist.set_xlabel("Budget Minus Actual (INR)")
    ax_hist.set_ylabel("Number of Budget Lines")
    left_col.pyplot(fig_hist)
    plt.close(fig_hist)

    # 2) Boxplot: Actual spend spread by expense category
    fig_box, ax_box = plt.subplots(figsize=(7, 4))
    sns.boxplot(data=filtered, x="expense_category", y="actual", ax=ax_box, color="#fed7aa")
    ax_box.set_title("Actual Expense Distribution by Category")
    ax_box.set_xlabel("Expense Category")
    ax_box.set_ylabel("Actual Expense (INR)")
    right_col.pyplot(fig_box)
    plt.close(fig_box)

    # 3) Heatmap: Total variance across Department x Expense Category
    variance_grid = filtered.pivot_table(
        index="department", columns="expense_category", values="variance", aggfunc="sum"
    )
    fig_heat, ax_heat = plt.subplots(figsize=(9, 4))
    sns.heatmap(variance_grid, annot=True, fmt=".0f", cmap="RdYlGn", center=0, ax=ax_heat)
    ax_heat.set_title("Total Variance (INR) by Department and Expense Category")
    st.pyplot(fig_heat)
    plt.close(fig_heat)

# --- TAB 3: Inspect & download the filtered data ---
with tab_data:
    st.subheader("Filtered Budget Lines")
    st.dataframe(filtered, hide_index=True, use_container_width=True)

    # Let the user download the filtered table as a CSV file
    csv_bytes = filtered.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Download Filtered CSV",
        data=csv_bytes,
        file_name="filtered_department_budget.csv",
        mime="text/csv",
    )

    st.subheader("Numeric Summary Statistics")
    st.dataframe(filtered.select_dtypes(include="number").describe().round(2), use_container_width=True)
