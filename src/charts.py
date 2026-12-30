"""Save Matplotlib charts as PNG files."""
import matplotlib
matplotlib.use("Agg")   # draw without opening a window
import matplotlib.pyplot as plt

from src import config


def save_bar(labels, values, title, ylabel, filename, horizontal=False):
    fig, ax = plt.subplots(figsize=(10, 5))
    if horizontal:
        ax.barh(labels, values)
        ax.invert_yaxis()       # largest at the top
        ax.set_xlabel(ylabel)
    else:
        ax.bar(labels, values)
        ax.set_ylabel(ylabel)
        ax.tick_params(axis="x", rotation=45)
    ax.set_title(title)
    fig.tight_layout()
    fig.savefig(config.CHART_DIR / filename, dpi=120)
    plt.close(fig)


def make_charts(tables, rfm):
    config.CHART_DIR.mkdir(parents=True, exist_ok=True)
    lakh = 100_000

    t = tables["monthly_spend"]
    save_bar(t["txn_month"], t["net_spend"] / lakh, "Monthly net spend",
             "INR lakh", "monthly_spend.png")
    t = tables["category_spend"]
    save_bar(t["category"], t["net_spend"] / lakh, "Net spend by category",
             "INR lakh", "category_spend.png", horizontal=True)
    t = tables["merchant_spend"].head(10)
    save_bar(t["merchant"], t["net_spend"] / lakh, "Top 10 merchants",
             "INR lakh", "top_merchants.png", horizontal=True)
    t = tables["weekday_avg_daily_spend"]
    save_bar(t["weekday"], t["avg_daily_spend"] / lakh, "Average daily spend by weekday",
             "INR lakh", "weekday_spend.png")
    t = tables["festival_comparison"]
    save_bar(t["period"], t["avg_daily_spend"] / lakh, "Average daily spend: festivals",
             "INR lakh", "festival_spend.png", horizontal=True)
    counts = rfm["segment"].value_counts()
    save_bar(counts.index, counts.values, "Customers per RFM segment",
             "Customers", "rfm_segments.png")
