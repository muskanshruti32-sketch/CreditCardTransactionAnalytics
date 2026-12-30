"""Create synthetic (fake) credit card data, including some bad rows on purpose."""
import numpy as np
import pandas as pd

from src import config


def generate_data(n_rows=config.N_TRANSACTIONS, n_customers=config.N_CUSTOMERS,
                  seed=config.SEED):
    rng = np.random.default_rng(seed)   # fixed seed = same data every run

    # Customers differ in how often they spend, and some stop using the card.
    ids = np.array([f"C{i:04d}" for i in range(1, n_customers + 1)])
    home_city = rng.choice(config.CITIES, n_customers)
    activity = rng.gamma(shape=1.5, scale=1.0, size=n_customers)
    days = pd.date_range(config.START_DATE, config.END_DATE)
    last_active = np.where(rng.random(n_customers) < 0.2,
                           rng.integers(120, len(days), n_customers), len(days))

    # Planted patterns: busier weekends and a busier October-November.
    day_weight = np.ones(len(days))
    day_weight[days.dayofweek >= 5] *= 1.3
    day_weight[days.month.isin([10, 11])] *= 1.4

    cust = rng.choice(n_customers, n_rows, p=activity / activity.sum())
    # Pick each date only from the period in which that customer is active.
    cumulative = day_weight.cumsum()
    limit = cumulative[last_active[cust] - 1]
    day_index = np.searchsorted(cumulative, rng.random(n_rows) * limit, side="right")

    names = list(config.CATEGORIES)
    category = rng.choice(names, n_rows,
                          p=[0.24, 0.20, 0.12, 0.18, 0.06, 0.04, 0.08, 0.08])
    merchant = [rng.choice(config.CATEGORIES[c][0]) for c in category]
    typical = np.array([config.CATEGORIES[c][1] for c in category])
    amount = np.round(typical * rng.lognormal(0, 0.5, n_rows), 2)

    df = pd.DataFrame({
        "transaction_id": [f"T{i:07d}" for i in range(1, n_rows + 1)],
        "customer_id": ids[cust],
        "transaction_date": days[day_index].strftime("%Y-%m-%d"),
        "amount": amount.astype(object),   # object so we can insert bad text
        "category": category,
        "merchant": merchant,
        "city": home_city[cust],
        "transaction_type": rng.choice(config.TYPES, n_rows, p=[0.96, 0.04]),
    })
    return add_bad_rows(df, rng)


def add_bad_rows(df, rng):
    """Damage a small share of rows, then append duplicate rows."""
    n = len(df)
    bad = rng.choice(n, size=int(n * 0.03), replace=False)
    problems = [
        ("customer_id", None), ("amount", None), ("transaction_date", None),
        ("city", None), ("merchant", None),
        ("amount", -500), ("amount", "abc"), ("amount", 99_999_999),
        ("transaction_date", "2025-02-30"), ("transaction_date", "2030-01-01"),
        ("category", "Unknown??"), ("transaction_type", "transfer"),
    ]
    for (column, value), rows in zip(problems, np.array_split(bad, len(problems))):
        df.loc[rows, column] = value

    duplicates = df.iloc[rng.choice(n, size=int(n * 0.01), replace=False)]
    df = pd.concat([df, duplicates], ignore_index=True)
    return df.iloc[rng.permutation(len(df))].reset_index(drop=True)
