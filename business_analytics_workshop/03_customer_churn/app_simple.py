"""
Customer Churn Explorer (Beginner-Friendly Version)
===================================================
A simplified Streamlit dashboard for exploring customer churn across
contract types, regions, tenure, and satisfaction scores.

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
st.set_page_config(page_title="Customer Churn Explorer", page_icon=":bar_chart:", layout="wide")

# Add a main title and a short description at the top of the page
st.title("Customer Churn Explorer")
st.caption("Business Analytics Workshop | Currency: INR")
st.write(
    "Explore customer churn across contract types, regions, tenure, and satisfaction scores. "
    "Use the sidebar on the left to filter customer groups and see how KPIs and charts update."
)

# -----------------------------------------------------------------------------
# STEP 2: Load the CSV dataset
# -----------------------------------------------------------------------------
# Find 'customer_churn.csv' in the same folder as this Python script
DATA_FILE = Path(__file__).resolve().with_name("customer_churn.csv")

# Read the CSV file into a pandas DataFrame
df = pd.read_csv(DATA_FILE)

# Map 0 and 1 into readable labels so charts and legends are easy to understand
df["status"] = df["churned"].map({0: "Retained", 1: "Churned"})

# -----------------------------------------------------------------------------
# STEP 3: Create sidebar filters
# -----------------------------------------------------------------------------
st.sidebar.header("Filter the Data")

# Get sorted lists of all unique regions and contract types
all_regions = sorted(df["region"].unique())
all_contracts = sorted(df["contract"].unique())

# Multiselect widgets (all options selected by default)
selected_regions = st.sidebar.multiselect("Regions", options=all_regions, default=all_regions)
selected_contracts = st.sidebar.multiselect("Contracts", options=all_contracts, default=all_contracts)

# Apply both filters to create a filtered DataFrame
filtered = df[
    (df["region"].isin(selected_regions))
    & (df["contract"].isin(selected_contracts))
].copy()

# Show how many customers match the current filters
st.sidebar.caption(f"Showing {len(filtered):,} of {len(df):,} customers")

# Stop gracefully if no rows match the selected filters
if filtered.empty:
    st.warning("No customers match your current filters. Try selecting more options.")
    st.stop()

# -----------------------------------------------------------------------------
# STEP 4: Calculate churn KPIs & show KPI cards
# -----------------------------------------------------------------------------
total_customers = len(filtered)
churn_rate = filtered["churned"].mean()                  # Since churned is 0 or 1, the mean is the churn rate
avg_satisfaction = filtered["satisfaction_score"].mean()
churned_fees = filtered.loc[filtered["churned"] == 1, "monthly_fee"].sum()

# Display 4 KPI cards side by side
col1, col2, col3, col4 = st.columns(4)
col1.metric("Customers", f"{total_customers:,}")
col2.metric("Churn Rate", f"{churn_rate:.1%}")
col3.metric("Avg Satisfaction", f"{avg_satisfaction:.1f} / 10")
col4.metric("Churned Monthly Fees (INR)", f"{churned_fees:,.0f}")

st.caption("Note: One row represents one customer in a single snapshot. Churned = 1, Retained = 0.")

# -----------------------------------------------------------------------------
# STEP 5: Build charts organized into 3 clean tabs
# -----------------------------------------------------------------------------
tab_dashboard, tab_explore, tab_data = st.tabs(["Dashboard", "Explore Distributions", "Data Table"])

# --- TAB 1: Main interactive Plotly charts & contract summary table ---
with tab_dashboard:
    # 1) Churn Rate by Contract bar chart
    contracts = (
        filtered.groupby("contract", as_index=False)
        .agg(customers=("churned", "count"), churn_rate=("churned", "mean"))
    )
    contracts["churn_pct"] = (contracts["churn_rate"] * 100).round(1)

    fig_contract = px.bar(
        contracts,
        x="contract",
        y="churn_pct",
        color="contract",
        hover_data=["customers"],
        title="Churn Rate (%) by Contract Type",
        labels={"contract": "Contract", "churn_pct": "Churned Customers (%)"},
    )
    st.plotly_chart(fig_contract, use_container_width=True)

    # 2) Tenure vs. Monthly Fee scatter plot colored by churn status
    fig_scatter = px.scatter(
        filtered,
        x="tenure_months",
        y="monthly_fee",
        color="status",
        hover_data=["customer_id", "contract", "satisfaction_score"],
        opacity=0.65,
        title="Customer Tenure vs. Monthly Fee",
        labels={"tenure_months": "Tenure (Months)", "monthly_fee": "Monthly Fee (INR)", "status": "Status"},
    )
    st.plotly_chart(fig_scatter, use_container_width=True)

    # 3) Contract summary table
    st.subheader("Contract Summary")
    st.dataframe(contracts[["contract", "customers", "churn_pct"]], hide_index=True, use_container_width=True)

# --- TAB 2: Statistical plots with Matplotlib & Seaborn ---
with tab_explore:
    left_col, right_col = st.columns(2)

    # 1) Overlaid Histogram: Tenure distribution for Retained vs. Churned customers
    fig_hist, ax_hist = plt.subplots(figsize=(7, 4))
    for status_label, group in filtered.groupby("status"):
        ax_hist.hist(group["tenure_months"], bins=12, range=(0, 60), alpha=0.6, label=status_label)
    ax_hist.set_title("Customer Tenure Distribution by Status")
    ax_hist.set_xlabel("Tenure (Months)")
    ax_hist.set_ylabel("Number of Customers")
    ax_hist.legend()
    left_col.pyplot(fig_hist)
    plt.close(fig_hist)

    # 2) Boxplot: Satisfaction score comparison between Retained and Churned
    fig_box, ax_box = plt.subplots(figsize=(7, 4))
    sns.boxplot(data=filtered, x="status", y="satisfaction_score", ax=ax_box, color="#a5f3fc")
    ax_box.set_title("Satisfaction Score by Churn Status")
    ax_box.set_xlabel("Status")
    ax_box.set_ylabel("Satisfaction Score (1-10)")
    right_col.pyplot(fig_box)
    plt.close(fig_box)

    # 3) Heatmap: Churn percentage across Contract x Region
    segments = filtered.pivot_table(index="contract", columns="region", values="churned", aggfunc="mean") * 100
    fig_heat, ax_heat = plt.subplots(figsize=(9, 4))
    sns.heatmap(segments, annot=True, fmt=".1f", cmap="YlOrRd", vmin=0, vmax=100, ax=ax_heat)
    ax_heat.set_title("Churn Percentage (%) by Contract and Region")
    st.pyplot(fig_heat)
    plt.close(fig_heat)

# --- TAB 3: Inspect & download the filtered data ---
with tab_data:
    st.subheader("Filtered Customer Records")
    st.dataframe(filtered, hide_index=True, use_container_width=True)

    # Let the user download the filtered table as a CSV file
    csv_bytes = filtered.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Download Filtered CSV",
        data=csv_bytes,
        file_name="filtered_customer_churn.csv",
        mime="text/csv",
    )

    st.subheader("Numeric Summary Statistics")
    st.dataframe(filtered.select_dtypes(include="number").describe().round(2), use_container_width=True)
