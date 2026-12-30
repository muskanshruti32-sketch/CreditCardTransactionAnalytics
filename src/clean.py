"""Validate and transform raw data. Bad rows are kept aside with a reason."""
import pandas as pd

from src import config


def clean_data(raw):
    """Return (clean_df, rejected_df, report_dict)."""
    # Work with trimmed text; an empty string means "missing".
    df = raw.astype(object).where(raw.notna(), "").astype(str)
    df = df.apply(lambda col: col.str.strip())
    missing = (df == "").sum().to_dict()

    # Standardise spelling so that " dining " and "DINING" are accepted.
    df["category"] = df["category"].str.title()
    df["transaction_type"] = df["transaction_type"].str.lower()

    date = pd.to_datetime(df["transaction_date"], format="%Y-%m-%d", errors="coerce")
    amount = pd.to_numeric(df["amount"], errors="coerce")

    # Each rule is True for rows that FAIL it.
    rules = {
        "missing transaction_id": df["transaction_id"] == "",
        "missing customer_id": df["customer_id"] == "",
        "missing or invalid date": date.isna(),
        "date outside range": date.notna() & ~date.between(config.START_DATE, config.END_DATE),
        "missing or non-numeric amount": amount.isna(),
        "amount not positive": amount <= 0,
        "amount too large": amount > config.MAX_AMOUNT,
        "unknown category": ~df["category"].isin(list(config.CATEGORIES)),
        "unknown transaction_type": ~df["transaction_type"].isin(config.TYPES),
    }
    reason = pd.Series("", index=df.index, dtype=object)
    for name, failed in rules.items():
        reason[failed] = reason[failed] + name + "; "

    # Duplicates are checked among valid rows only: the first good copy is kept.
    valid = reason == ""
    duplicate = df.loc[valid, "transaction_id"].duplicated()
    reason[duplicate[duplicate].index] = "duplicate transaction_id; "
    valid = reason == ""

    rejected = raw[~valid].copy()
    rejected["reason"] = reason[~valid].str.rstrip("; ")

    clean = df[valid].copy()
    clean["transaction_date"] = date[valid]
    clean["amount"] = amount[valid].round(2)
    # Merchant and city are not essential, so fill them instead of rejecting.
    filled = {}
    for column in ["merchant", "city"]:
        filled[column] = int((clean[column] == "").sum())
        clean[column] = clean[column].replace("", "Unknown")
    # Refunds reduce spending.
    clean["signed_amount"] = clean["amount"].where(
        clean["transaction_type"] == "purchase", -clean["amount"])
    clean["txn_month"] = clean["transaction_date"].dt.strftime("%Y-%m")
    clean = clean.sort_values(["transaction_date", "transaction_id"]).reset_index(drop=True)

    report = {
        "raw_rows": len(raw),
        "clean_rows": len(clean),
        "rejected_rows": len(rejected),
        "missing_values": missing,
        "filled_with_unknown": filled,
        "rejection_reasons": rejected["reason"].str.split("; ").explode().value_counts().to_dict(),
    }
    return clean, rejected, report


def write_report(report, path):
    """Save the data-quality summary as a Markdown file."""
    lines = ["# Data Quality Report", "",
             f"- Raw rows: {report['raw_rows']:,}",
             f"- Clean rows: {report['clean_rows']:,}",
             f"- Rejected rows: {report['rejected_rows']:,}"]
    for title, key in [("Rejection reasons (a row can have several)", "rejection_reasons"),
                       ("Missing values in raw data", "missing_values"),
                       ("Clean rows filled with 'Unknown'", "filled_with_unknown")]:
        lines += ["", f"## {title}", "", "| Item | Rows |", "|---|---|"]
        lines += [f"| {item} | {count:,} |" for item, count in report[key].items()]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
