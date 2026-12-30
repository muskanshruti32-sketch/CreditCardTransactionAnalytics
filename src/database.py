"""MySQL loading and querying with SQLAlchemy.

SQLAlchemy is imported inside functions so --skip-db works without it.
"""
import os
import re

import pandas as pd

from src import config


def connection_settings():
    """Read credentials from .env (never hardcoded)."""
    from dotenv import load_dotenv
    load_dotenv(config.ROOT / ".env")
    names = ["DB_HOST", "DB_PORT", "DB_USER", "DB_PASSWORD", "DB_NAME"]
    missing = [n for n in names if not os.getenv(n)]
    if missing:
        raise RuntimeError(f"Missing in .env: {', '.join(missing)}. See .env.example, "
                           "or run with --skip-db.")
    settings = {n: os.getenv(n) for n in names}
    # The name goes into CREATE DATABASE, so allow only safe characters.
    if not re.fullmatch(r"[A-Za-z0-9_]+", settings["DB_NAME"]):
        raise RuntimeError("DB_NAME may contain only letters, numbers and underscores.")
    return settings


def make_engine():
    from sqlalchemy import create_engine, text
    from sqlalchemy.engine import URL

    s = connection_settings()
    url = URL.create("mysql+pymysql", username=s["DB_USER"], password=s["DB_PASSWORD"],
                     host=s["DB_HOST"], port=int(s["DB_PORT"]))
    # First connect without a database so we can create it.
    server = create_engine(url)
    with server.begin() as conn:
        conn.execute(text(f"CREATE DATABASE IF NOT EXISTS `{s['DB_NAME']}`"))
    server.dispose()
    return create_engine(url.set(database=s["DB_NAME"]))


def split_statements(sql):
    """Remove comments and split a script on semicolons."""
    no_comments = re.sub(r"--[^\n]*", "", sql)
    return [part.strip() for part in no_comments.split(";") if part.strip()]


def named_queries(sql):
    """Return {name: query} from blocks that start with '-- name: x'."""
    blocks = re.split(r"^-- name:\s*", sql, flags=re.MULTILINE)[1:]
    result = {}
    for block in blocks:
        name, body = block.split("\n", 1)
        result[name.strip()] = split_statements(body)[0]
    return result


def upsert_sql(table, columns, key):
    """INSERT that updates the existing row when the primary key already exists."""
    names = ", ".join(columns)
    params = ", ".join(f":{c}" for c in columns)
    updates = ", ".join(f"{c} = new_row.{c}" for c in columns if c != key) or f"{key} = new_row.{key}"
    return (f"INSERT INTO {table} ({names}) VALUES ({params}) AS new_row "
            f"ON DUPLICATE KEY UPDATE {updates}")


def upsert(conn, table, df, key, chunk=5000):
    from sqlalchemy import text
    statement = text(upsert_sql(table, list(df.columns), key))
    records = df.astype(object).to_dict("records")
    for start in range(0, len(records), chunk):
        conn.execute(statement, records[start:start + chunk])


def load_and_query(clean, rfm):
    """Create tables, load data, run the queries and save their results."""
    from sqlalchemy import text

    engine = make_engine()
    schema = (config.SQL_DIR / "schema.sql").read_text(encoding="utf-8")
    with engine.begin() as conn:
        for statement in split_statements(schema):
            conn.execute(text(statement))

    transactions = clean.copy()
    transactions["transaction_date"] = transactions["transaction_date"].dt.date
    customers = pd.DataFrame({"customer_id": sorted(clean["customer_id"].unique())})

    with engine.begin() as conn:   # one transaction: all or nothing
        upsert(conn, "customers", customers, "customer_id")
        upsert(conn, "transactions", transactions, "transaction_id")
        conn.execute(text("DELETE FROM customer_rfm"))   # fully derived, so rebuild
        upsert(conn, "customer_rfm", rfm, "customer_id")

    results_dir = config.OUTPUT_DIR / "sql_results"
    results_dir.mkdir(parents=True, exist_ok=True)
    queries = named_queries((config.SQL_DIR / "queries.sql").read_text(encoding="utf-8"))
    with engine.connect() as conn:
        for name, query in queries.items():
            pd.read_sql(text(query), conn).to_csv(results_dir / f"{name}.csv", index=False)
        count = conn.execute(text("SELECT COUNT(*) FROM transactions")).scalar()
    engine.dispose()
    print(f"      MySQL transactions table has {count:,} rows; {len(queries)} query results saved.")
