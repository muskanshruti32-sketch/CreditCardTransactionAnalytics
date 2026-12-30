"""Dashboard for the project.  Run with:  python -m streamlit run app.py"""
import subprocess
import sys

import pandas as pd
import streamlit as st

from src import config

st.set_page_config(page_title="Card Transaction Analytics", layout="wide")
st.title("Credit card transaction analytics")
st.caption("All data is synthetic.")

CLEAN_FILE = config.DATA_DIR / "clean_transactions.csv"

# Button to re-run the pipeline (without MySQL).
if st.sidebar.button("Run pipeline again"):
    with st.spinner("Running..."):
        run = subprocess.run([sys.executable, str(config.ROOT / "main.py"), "--skip-db"],
                             capture_output=True, text=True)
    if run.returncode == 0:
        st.sidebar.success("Results updated.")
    else:
        st.sidebar.error(run.stderr)

if not CLEAN_FILE.exists():
    st.info("No results yet. Click 'Run pipeline again' in the sidebar.")
    st.stop()

data = pd.read_csv(CLEAN_FILE)
rfm = pd.read_csv(config.OUTPUT_DIR / "rfm_segments.csv")

# Filters for the Spending tab and the numbers at the top.
st.sidebar.header("Filter spending")
months = sorted(data["txn_month"].unique())
start, end = st.sidebar.select_slider("Months", options=months, value=(months[0], months[-1]))
cities = st.sidebar.multiselect("Cities (empty = all)", sorted(data["city"].unique()))

view = data[data["txn_month"].between(start, end)]
if cities:
    view = view[view["city"].isin(cities)]
if view.empty:
    st.warning("No transactions match these filters. Choose other months or cities.")
    st.stop()


def spend_by(column):
    return view.groupby(column)["signed_amount"].sum()


a, b, c = st.columns(3)
a.metric("Net spend (INR)", f"{view['signed_amount'].sum():,.0f}")
b.metric("Transactions", f"{len(view):,}")
c.metric("Customers", f"{view['customer_id'].nunique():,}")

spending, festivals, customers, quality = st.tabs(
    ["Spending", "Festivals", "Customers", "Data quality"])

with spending:
    st.subheader("Net spend by month")
    st.bar_chart(spend_by("txn_month"))
    left, right = st.columns(2)
    left.subheader("By category")
    left.bar_chart(spend_by("category"), horizontal=True)
    right.subheader("Top 10 merchants")
    right.bar_chart(spend_by("merchant").nlargest(10), horizontal=True)

with festivals:
    st.write("Average daily spend. This tab uses all months and cities.")
    table = pd.read_csv(config.OUTPUT_DIR / "festival_comparison.csv")
    st.bar_chart(table.set_index("period")["avg_daily_spend"], horizontal=True)
    st.dataframe(table, hide_index=True)

with customers:
    st.write("RFM segments use all months and cities.")
    st.bar_chart(rfm["segment"].value_counts())
    choice = st.selectbox("Segment", ["All"] + sorted(rfm["segment"].unique()))
    selected = rfm if choice == "All" else rfm[rfm["segment"] == choice]
    search = st.text_input("Find a customer ID, for example C0001")
    if search:
        selected = selected[selected["customer_id"].str.contains(
            search.strip(), case=False, regex=False)]
    st.dataframe(selected, hide_index=True)
    st.download_button("Download this list", selected.to_csv(index=False),
                       "customers.csv", "text/csv")

with quality:
    st.markdown((config.OUTPUT_DIR / "data_quality_report.md").read_text(encoding="utf-8"))
    st.subheader("Rejected rows")
    st.dataframe(pd.read_csv(config.DATA_DIR / "rejected_rows.csv"), hide_index=True)
