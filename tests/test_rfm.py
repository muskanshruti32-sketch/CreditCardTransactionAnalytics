import pandas as pd

from src.rfm import compute_rfm, score, segment


def test_scores_are_between_1_and_5():
    result = score(pd.Series(range(100)))
    assert result.min() == 1 and result.max() == 5
    assert result.value_counts().tolist() == [20] * 5


def test_lower_recency_gets_higher_score():
    result = score(pd.Series([1, 10, 20, 30, 40]), higher_is_better=False)
    assert result.tolist() == [5, 4, 3, 2, 1]


def test_equal_values_get_equal_scores():
    assert score(pd.Series([7, 7, 7, 7])).nunique() == 1


def test_segment_names():
    assert segment(5, 5, 5) == "Champions"
    assert segment(3, 3, 3) == "Loyal Customers"
    assert segment(5, 1, 1) == "New or Promising"
    assert segment(1, 5, 5) == "At Risk"
    assert segment(1, 1, 1) == "Hibernating"
    assert segment(3, 1, 1) == "Needs Attention"


def test_compute_rfm_values():
    data = pd.DataFrame({
        "transaction_id": ["T1", "T2", "T3"],
        "customer_id": ["C1", "C1", "C2"],
        "transaction_date": pd.to_datetime(["2024-01-01", "2024-01-10", "2024-01-05"]),
        "transaction_type": ["purchase", "refund", "purchase"],
        "signed_amount": [500.0, -200.0, 100.0],
    })
    rfm = compute_rfm(data, snapshot_date=pd.Timestamp("2024-01-11")).set_index("customer_id")
    assert rfm.loc["C1", "frequency"] == 1        # refunds are not purchases
    assert rfm.loc["C1", "monetary"] == 300       # net of refund
    assert rfm.loc["C1", "recency_days"] == 10    # since last PURCHASE
    assert rfm.loc["C2", "recency_days"] == 6
