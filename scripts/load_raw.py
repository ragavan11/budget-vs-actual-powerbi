"""Load the Contoso V2 CSV files into a local SQLite database.

Usage:  py scripts/load_raw.py
Reads:  data/raw/{sales,product,store}.csv
Writes: data/work/contoso.sqlite (a working copy; not committed to Git)

Only Python's standard library is used (csv + sqlite3), so nothing extra
needs to be installed.
"""
import csv
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
DB = ROOT / "data" / "work" / "contoso.sqlite"

# table name -> (csv file, {column: SQLite type}); columns not listed are TEXT
TABLES = {
    "sales": ("sales.csv", {
        "OrderKey": "INTEGER", "LineNumber": "INTEGER", "CustomerKey": "INTEGER",
        "StoreKey": "INTEGER", "ProductKey": "INTEGER", "Quantity": "INTEGER",
        "UnitPrice": "REAL", "NetPrice": "REAL", "UnitCost": "REAL", "ExchangeRate": "REAL",
    }),
    "product": ("product.csv", {
        "ProductKey": "INTEGER", "Weight": "REAL", "Cost": "REAL", "Price": "REAL",
        "CategoryKey": "INTEGER", "SubCategoryKey": "INTEGER",
    }),
    "store": ("store.csv", {
        "StoreKey": "INTEGER", "StoreCode": "INTEGER", "GeoAreaKey": "INTEGER",
        "SquareMeters": "REAL",
    }),
}


def convert(value, sql_type):
    if value == "":
        return None
    if sql_type == "INTEGER":
        return int(value)
    if sql_type == "REAL":
        return float(value)
    return value


def main():
    DB.parent.mkdir(parents=True, exist_ok=True)
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    for table, (file_name, types) in TABLES.items():
        with open(RAW / file_name, newline="", encoding="utf-8") as f:
            reader = csv.reader(f)
            header = next(reader)
            col_types = [types.get(c, "TEXT") for c in header]
            cols_sql = ", ".join(f'"{c}" {t}' for c, t in zip(header, col_types))
            con.execute(f'CREATE TABLE "{table}" ({cols_sql})')
            placeholders = ", ".join("?" for _ in header)
            rows = ([convert(v, t) for v, t in zip(row, col_types)] for row in reader)
            con.executemany(f'INSERT INTO "{table}" VALUES ({placeholders})', rows)
        count = con.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
        print(f"{table:8s} {count:>8,} rows")
    con.commit()
    con.close()
    print(f"Saved {DB}")


if __name__ == "__main__":
    main()
