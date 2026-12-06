"""Build the budget and the small dimension files used by Power BI.

Usage:  py scripts/build_budget.py
Steps:
  1. (Re)load the raw Contoso CSVs into SQLite      -> data/work/contoso.sqlite
  2. Load geography.csv and budget_assumptions.csv  (data/assumptions/)
  3. Run sql/budget.sql                             -> data/processed/budget.csv
  4. Write the Category dimension                   -> data/processed/category.csv
  5. Run data-quality checks (stops with an error if any check fails)
"""
import csv
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import load_raw  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ASSUMPTIONS = ROOT / "data" / "assumptions"
PROCESSED = ROOT / "data" / "processed"
SQL = ROOT / "sql"


def load_csv(con, table, path, numeric=()):
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        cols = reader.fieldnames
        con.execute(f'DROP TABLE IF EXISTS "{table}"')
        con.execute(f'CREATE TABLE "{table}" ({", ".join(f"{c!r}" for c in cols)})'.replace("'", '"'))
        rows = [[float(r[c]) if c in numeric else r[c] for c in cols] for r in reader]
        con.executemany(f'INSERT INTO "{table}" VALUES ({", ".join("?" for _ in cols)})', rows)


def write_query(con, sql, path):
    cur = con.execute(sql)
    header = [d[0] for d in cur.description]
    rows = cur.fetchall()
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    return header, rows


def check(name, ok, detail=""):
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}{(' - ' + detail) if detail else ''}")
    return ok


def main():
    load_raw.main()
    con = sqlite3.connect(load_raw.DB)
    load_csv(con, "geography", ASSUMPTIONS / "geography.csv", numeric=("RegionSort",))
    load_csv(con, "assumptions", ASSUMPTIONS / "budget_assumptions.csv", numeric=("GrowthPct",))
    PROCESSED.mkdir(parents=True, exist_ok=True)

    # Budget
    budget_sql = (SQL / "budget.sql").read_text(encoding="utf-8")
    header, rows = write_query(con, budget_sql, PROCESSED / "budget.csv")
    con.execute("DROP TABLE IF EXISTS budget")
    con.execute(f"CREATE TABLE budget ({', '.join(header)})")
    con.executemany(f"INSERT INTO budget VALUES ({', '.join('?' for _ in header)})", rows)
    print(f"budget.csv: {len(rows):,} rows")

    # Category dimension (distinct list from Product)
    write_query(con, """SELECT DISTINCT CategoryKey, CategoryName AS Category
                        FROM product ORDER BY CategoryKey""", PROCESSED / "category.csv")

    # Data-quality checks
    print("Checks:")
    q = lambda s: con.execute(s).fetchone()
    results = [
        check("every sale has a known store",
              q("SELECT COUNT(*) FROM sales WHERE StoreKey NOT IN (SELECT StoreKey FROM store)")[0] == 0),
        check("every sale has a known product",
              q("SELECT COUNT(*) FROM sales WHERE ProductKey NOT IN (SELECT ProductKey FROM product)")[0] == 0),
        check("every store country is in geography.csv",
              q("SELECT COUNT(*) FROM store WHERE CountryCode NOT IN (SELECT CountryCode FROM geography)")[0] == 0),
        check("no zero/negative quantity or net price",
              q("SELECT COUNT(*) FROM sales WHERE Quantity <= 0 OR NetPrice <= 0")[0] == 0),
        check("every region and category has an assumption",
              q("""SELECT (SELECT COUNT(DISTINCT Region) FROM geography
                           WHERE Region NOT IN (SELECT Name FROM assumptions WHERE AssumptionType='Region'))
                        + (SELECT COUNT(DISTINCT CategoryName) FROM product
                           WHERE CategoryName NOT IN (SELECT Name FROM assumptions WHERE AssumptionType='Category'))""")[0] == 0),
    ]
    worst = q("""SELECT MAX(ABS(s - 1)) FROM (
                   SELECT SUM(SeasonalityPct) s FROM (
                     SELECT DISTINCT FiscalYearNo, FiscalMonthNo, SeasonalityPct FROM budget)
                   GROUP BY FiscalYearNo)""")[0]
    results.append(check("seasonality shares sum to 100% in every budget year", worst < 1e-5,
                         f"max deviation {worst:.7f}"))
    worst = q("""SELECT MAX(ABS(total - BaseAmount * (1 + GrowthPct))) FROM (
                   SELECT FiscalYearNo, CountryCode, CategoryKey, BaseAmount, GrowthPct,
                          SUM(BudgetAmount) total
                   FROM budget GROUP BY 1, 2, 3, 4, 5)""")[0]
    results.append(check("annual budget = base x (1 + growth) for every country x category",
                         worst < 1.0, f"max difference ${worst:.2f} (rounding)"))
    years = q("SELECT MIN(FiscalYearNo), MAX(FiscalYearNo), COUNT(DISTINCT FiscalYearNo) FROM budget")
    print(f"Budget years: FY{years[0]} .. FY{years[1]} ({years[2]} years)")
    con.commit()   # keep geography, assumptions and budget tables for verify.py
    con.close()
    if not all(results):
        sys.exit("One or more checks failed.")


if __name__ == "__main__":
    main()
