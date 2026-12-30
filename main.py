"""Run the whole pipeline:  python main.py  [--skip-db]"""
import argparse
import sys

import pandas as pd

from src import config
from src.analysis import analyse, load_festivals
from src.charts import make_charts
from src.clean import clean_data, write_report
from src.generate import generate_data
from src.insights import build_insights
from src.rfm import compute_rfm


def main():
    parser = argparse.ArgumentParser(description="Credit card transaction analytics")
    parser.add_argument("--skip-db", action="store_true", help="run without MySQL")
    args = parser.parse_args()
    config.OUTPUT_DIR.mkdir(exist_ok=True)

    print("1/6 Generating synthetic data")
    raw_file = config.DATA_DIR / "raw_transactions.csv"
    generate_data().to_csv(raw_file, index=False)

    print("2/6 Cleaning")
    raw = pd.read_csv(raw_file, dtype=str)
    clean, rejected, report = clean_data(raw)
    clean.to_csv(config.DATA_DIR / "clean_transactions.csv", index=False)
    rejected.to_csv(config.DATA_DIR / "rejected_rows.csv", index=False)
    write_report(report, config.OUTPUT_DIR / "data_quality_report.md")

    print("3/6 RFM segmentation")
    rfm = compute_rfm(clean)
    rfm.to_csv(config.OUTPUT_DIR / "rfm_segments.csv", index=False)

    print("4/6 Category, merchant and festival analysis")
    tables = analyse(clean, load_festivals())
    for name, table in tables.items():
        table.to_csv(config.OUTPUT_DIR / f"{name}.csv", index=False)

    print("5/6 Charts and insights")
    make_charts(tables, rfm)
    insights = build_insights(tables, rfm, report)
    (config.OUTPUT_DIR / "insights.md").write_text(
        "# Insights (synthetic data)\n\n" + "".join(f"- {line}\n" for line in insights),
        encoding="utf-8")

    if args.skip_db:
        print("6/6 MySQL skipped (--skip-db)")
    else:
        print("6/6 Loading MySQL and running queries")
        try:
            from src.database import load_and_query
            load_and_query(clean, rfm)
        except Exception as error:
            sys.exit(f"MySQL step failed: {error}\nFix the problem or run: python main.py --skip-db")
    print("Done. See the outputs/ folder.")


if __name__ == "__main__":
    main()
