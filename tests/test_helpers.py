import pandas as pd

from src import config
from src.analysis import festival_comparison
from src.database import named_queries, split_statements, upsert_sql


def test_festival_uses_average_daily_spend():
    clean = pd.DataFrame({
        "transaction_date": pd.to_datetime(["2024-01-01", "2024-01-02", "2024-01-04"]),
        "signed_amount": [300.0, 100.0, 100.0],
    })
    festivals = pd.DataFrame({"festival": ["Test"],
                              "start_date": pd.to_datetime(["2024-01-01"]),
                              "end_date": pd.to_datetime(["2024-01-01"])})
    result = festival_comparison(clean, festivals).set_index("period")
    assert result.loc["Test", "avg_daily_spend"] == 300
    # 3 other days (one with no sales): (100 + 0 + 100) / 3
    assert result.loc["Non-festival days", "avg_daily_spend"] == 66.67


def test_sql_files_parse():
    schema = (config.SQL_DIR / "schema.sql").read_text(encoding="utf-8")
    queries = (config.SQL_DIR / "queries.sql").read_text(encoding="utf-8")
    assert len(split_statements(schema)) == 3
    assert len(named_queries(queries)) == 6


def test_upsert_statement():
    sql = upsert_sql("t", ["id", "x"], "id")
    assert "ON DUPLICATE KEY UPDATE x = new_row.x" in sql
