"""RFM = Recency, Frequency, Monetary customer segmentation."""
import numpy as np
import pandas as pd


def score(values, higher_is_better=True):
    """Score 1 to 5 by percentile rank. Equal values always get the same score."""
    pct = values.rank(pct=True, ascending=higher_is_better, method="average")
    return np.ceil(pct * 5).clip(1, 5).astype(int)


def segment(r, f, m):
    """Turn the three scores into a named segment."""
    fm = (f + m) / 2
    if r >= 4 and fm >= 4:
        return "Champions"
    if r >= 3 and fm >= 3:
        return "Loyal Customers"
    if r >= 4:
        return "New or Promising"
    if r <= 2 and fm >= 3:
        return "At Risk"
    if r <= 2:
        return "Hibernating"
    return "Needs Attention"


def compute_rfm(clean, snapshot_date=None):
    """One row per customer who has made at least one purchase."""
    if snapshot_date is None:
        snapshot_date = clean["transaction_date"].max() + pd.Timedelta(days=1)
    purchases = clean[clean["transaction_type"] == "purchase"]

    rfm = purchases.groupby("customer_id").agg(
        last_purchase=("transaction_date", "max"),
        frequency=("transaction_id", "count"),
    )
    # Monetary is net spend: purchases minus refunds.
    rfm["monetary"] = clean.groupby("customer_id")["signed_amount"].sum().round(2)
    rfm["recency_days"] = (snapshot_date - rfm["last_purchase"]).dt.days

    rfm["r_score"] = score(rfm["recency_days"], higher_is_better=False)
    rfm["f_score"] = score(rfm["frequency"])
    rfm["m_score"] = score(rfm["monetary"])
    rfm["segment"] = [segment(r, f, m) for r, f, m in
                      zip(rfm["r_score"], rfm["f_score"], rfm["m_score"])]
    return rfm.drop(columns="last_purchase").reset_index()
