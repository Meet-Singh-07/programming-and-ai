"""
Inventory Planning Desk (Beginner-Friendly Version)
===================================================
A simplified Streamlit dashboard for monitoring stock cover, identifying
replenishment needs, and testing a safety-buffer scenario across warehouses.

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
st.set_page_config(page_title="Inventory Planning Desk", page_icon=":bar_chart:", layout="wide")

# Add a main title and a short description at the top of the page
st.title("Inventory Planning Desk")
st.caption("Business Analytics Workshop | Currency: INR")
st.write(
    "Track stock value, days of inventory cover, and replenishment needs across warehouses. "
    "Adjust the safety buffer slider in the sidebar to see how extra buffer days affect reorder quantities and cost."
)

# -----------------------------------------------------------------------------
# STEP 2: Load the CSV dataset
# -----------------------------------------------------------------------------
# Find 'inventory.csv' in the same folder as this Python script
DATA_FILE = Path(__file__).resolve().with_name("inventory.csv")

# Read the CSV file into a pandas DataFrame (one row = one SKU at one warehouse)
df = pd.read_csv(DATA_FILE)

# -----------------------------------------------------------------------------
# STEP 3: Create sidebar filters and safety-buffer slider
# -----------------------------------------------------------------------------
st.sidebar.header("Filter & Scenario Controls")

# Get sorted lists of all unique warehouses and categories
all_warehouses = sorted(df["warehouse"].unique())
all_categories = sorted(df["category"].unique())

# Multiselect widgets (all options selected by default)
selected_warehouses = st.sidebar.multiselect("Warehouses", options=all_warehouses, default=all_warehouses)
selected_categories = st.sidebar.multiselect("Categories", options=all_categories, default=all_categories)

# Interactive slider for what-if planning: add 0 to 14 extra days of demand buffer
buffer_days = st.sidebar.slider("Extra safety buffer (days)", min_value=0, max_value=14, value=0)

# Apply warehouse and category filters
filtered = df[
    (df["warehouse"].isin(selected_warehouses))
    & (df["category"].isin(selected_categories))
].copy()

# Show how many SKU-warehouse pairs match the current filters
st.sidebar.caption(f"Showing {len(filtered):,} of {len(df):,} SKU locations")

# Stop gracefully if no rows match the selected filters
if filtered.empty:
    st.warning("No inventory records match your current filters. Try selecting more options.")
    st.stop()

# -----------------------------------------------------------------------------
# STEP 4: Calculate inventory planning metrics & show KPI cards
# -----------------------------------------------------------------------------
# Reorder point = daily_demand * (lead_time_days + buffer_days) + safety_stock
filtered["reorder_point"] = filtered["daily_demand"] * (filtered["lead_time_days"] + buffer_days) + filtered["safety_stock"]

# Suggested reorder units = gap between reorder point and current stock (never negative)
filtered["reorder_units"] = (filtered["reorder_point"] - filtered["stock_on_hand"]).clip(lower=0)

# Current stock value at cost (INR)
filtered["inventory_value"] = filtered["stock_on_hand"] * filtered["unit_cost"]

# Days of cover = stock_on_hand / daily_demand (replace 0 demand with NaN to avoid dividing by zero)
filtered["days_cover"] = filtered["stock_on_hand"] / filtered["daily_demand"].replace(0, float("nan"))

# Flag rows that need replenishment
filtered["needs_reorder"] = filtered["reorder_units"] > 0

# Aggregate totals for the 4 KPI cards
total_stock_value = filtered["inventory_value"].sum()
locations_to_reorder = int(filtered["needs_reorder"].sum())
total_suggested_units = filtered["reorder_units"].sum()
estimated_purchase_cost = (filtered["reorder_units"] * filtered["unit_cost"]).sum()

col1, col2, col3, col4 = st.columns(4)
col1.metric("Stock Value (INR)", f"{total_stock_value:,.0f}")
col2.metric("Locations Needing Reorder", f"{locations_to_reorder:,}")
col3.metric("Suggested Reorder Units", f"{total_suggested_units:,.0f}")
col4.metric("Estimated Purchase (INR)", f"{estimated_purchase_cost:,.0f}")

st.caption("Note: One row = one SKU at one warehouse. Reorder Point = Daily Demand x (Lead Time + Extra Buffer) + Safety Stock.")

# -----------------------------------------------------------------------------
# STEP 5: Build charts organized into 3 clean tabs
# -----------------------------------------------------------------------------
tab_dashboard, tab_explore, tab_data = st.tabs(["Dashboard", "Explore Distributions", "Data Table"])

# --- TAB 1: Main interactive Plotly charts & replenishment worklist ---
with tab_dashboard:
    # 1) Inventory Value by Warehouse & Category stacked bar chart
    grouped = filtered.groupby(["warehouse", "category"], as_index=False)["inventory_value"].sum()
    fig_value = px.bar(
        grouped,
        x="warehouse",
        y="inventory_value",
        color="category",
        title="Inventory Value by Warehouse and Category",
        labels={"inventory_value": "Stock Value (INR)", "warehouse": "Warehouse", "category": "Category"},
    )
    st.plotly_chart(fig_value, use_container_width=True)

    # 2) Demand vs. Stock scatter plot (bubble size = unit_cost)
    fig_scatter = px.scatter(
        filtered,
        x="daily_demand",
        y="stock_on_hand",
        color="needs_reorder",
        size="unit_cost",
        hover_data=["sku", "warehouse", "reorder_point"],
        title="Daily Demand vs. Stock on Hand (Bubble Size = Unit Cost)",
        labels={
            "daily_demand": "Daily Demand (Units/Day)",
            "stock_on_hand": "Stock on Hand (Units)",
            "needs_reorder": "Needs Reorder",
        },
    )
    st.plotly_chart(fig_scatter, use_container_width=True)

    # 3) Replenishment worklist table (only items that need reordering, largest gap first)
    st.subheader("Replenishment Worklist")
    worklist = (
        filtered.loc[
            filtered["needs_reorder"],
            ["sku", "warehouse", "category", "stock_on_hand", "reorder_point", "reorder_units", "unit_cost"],
        ]
        .sort_values("reorder_units", ascending=False)
    )
    worklist["est_cost_inr"] = worklist["reorder_units"] * worklist["unit_cost"]
    st.dataframe(worklist, hide_index=True, use_container_width=True)

# --- TAB 2: Statistical plots with Matplotlib & Seaborn ---
with tab_explore:
    left_col, right_col = st.columns(2)

    # 1) Histogram: Days of inventory cover distribution
    fig_hist, ax_hist = plt.subplots(figsize=(7, 4))
    ax_hist.hist(filtered["days_cover"].dropna(), bins=20, color="#059669", edgecolor="white")
    ax_hist.set_title("Days of Inventory Cover Distribution")
    ax_hist.set_xlabel("Days Cover (Stock / Daily Demand)")
    ax_hist.set_ylabel("Number of SKU Locations")
    left_col.pyplot(fig_hist)
    plt.close(fig_hist)

    # 2) Boxplot: Coverage spread by category
    fig_box, ax_box = plt.subplots(figsize=(7, 4))
    sns.boxplot(data=filtered, x="category", y="days_cover", ax=ax_box, color="#bbf7d0")
    ax_box.set_title("Days Cover Spread by Category")
    ax_box.set_xlabel("Category")
    ax_box.set_ylabel("Days Cover")
    right_col.pyplot(fig_box)
    plt.close(fig_box)

    # 3) Heatmap: Percentage of SKU locations needing reorder by Warehouse x Category
    reorder_pct = (
        filtered.pivot_table(index="warehouse", columns="category", values="needs_reorder", aggfunc="mean") * 100
    )
    fig_heat, ax_heat = plt.subplots(figsize=(9, 4))
    sns.heatmap(reorder_pct, annot=True, fmt=".1f", cmap="YlOrRd", vmin=0, vmax=100, ax=ax_heat)
    ax_heat.set_title("SKU Locations Needing Reorder (%) by Warehouse and Category")
    st.pyplot(fig_heat)
    plt.close(fig_heat)

# --- TAB 3: Inspect & download the filtered data ---
with tab_data:
    st.subheader("Filtered Inventory Records")
    st.dataframe(filtered, hide_index=True, use_container_width=True)

    # Let the user download the filtered table as a CSV file
    csv_bytes = filtered.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Download Filtered CSV",
        data=csv_bytes,
        file_name="filtered_inventory.csv",
        mime="text/csv",
    )

    st.subheader("Numeric Summary Statistics")
    st.dataframe(filtered.select_dtypes(include="number").describe().round(2), use_container_width=True)
