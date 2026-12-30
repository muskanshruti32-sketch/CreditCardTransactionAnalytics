import pandas as pd

from src.clean import clean_data


def make_row(**changes):
    row = {"transaction_id": "T1", "customer_id": "C1", "transaction_date": "2024-05-01",
           "amount": "100", "category": "Dining", "merchant": "Swiggy",
           "city": "Pune", "transaction_type": "purchase"}
    row.update(changes)
    return row


def run(*rows):
    return clean_data(pd.DataFrame(list(rows)))


def test_valid_row_is_kept_and_standardised():
    clean, rejected, _ = run(make_row(category=" dining ", transaction_type="PURCHASE"))
    assert len(clean) == 1 and len(rejected) == 0
    assert clean.loc[0, "category"] == "Dining"
    assert clean.loc[0, "signed_amount"] == 100


def test_refund_is_negative():
    clean, _, _ = run(make_row(transaction_type="refund"))
    assert clean.loc[0, "signed_amount"] == -100


def test_invalid_values_are_rejected_with_reason():
    cases = [({"amount": "-5"}, "amount not positive"),
             ({"amount": "abc"}, "missing or non-numeric amount"),
             ({"amount": "99999999"}, "amount too large"),
             ({"customer_id": None}, "missing customer_id"),
             ({"transaction_date": "2025-02-30"}, "missing or invalid date"),
             ({"transaction_date": "2030-01-01"}, "date outside range"),
             ({"category": "xyz"}, "unknown category"),
             ({"transaction_type": "transfer"}, "unknown transaction_type")]
    for changes, reason in cases:
        clean, rejected, _ = run(make_row(**changes))
        assert len(clean) == 0, changes
        assert reason in rejected["reason"].iloc[0]


def test_duplicate_is_rejected_once():
    clean, rejected, _ = run(make_row(), make_row())
    assert len(clean) == 1
    assert rejected["reason"].tolist() == ["duplicate transaction_id"]


def test_good_copy_survives_when_first_copy_is_bad():
    clean, rejected, _ = run(make_row(amount="-1"), make_row())
    assert len(clean) == 1 and len(rejected) == 1


def test_missing_city_is_filled_and_counts_add_up():
    clean, _, report = run(make_row(city=None))
    assert clean.loc[0, "city"] == "Unknown"
    assert report["raw_rows"] == report["clean_rows"] + report["rejected_rows"]
