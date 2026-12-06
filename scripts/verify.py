"""Compute the expected report numbers in SQL, independently of Power BI.

Usage:  py scripts/verify.py        (run build_budget.py first)
Writes: data/processed/expected_results.csv
Prints: the company and region tables to compare against the Power BI visuals.

Fiscal year label: FiscalYearNo 2025 -> "FY 2024-25" (Apr 2024 - Mar 2025).
Only CLOSED months are counted, the same as the report pages.
"""
import csv
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "work" / "contoso.sqlite"
OUT = ROOT / "data" / "processed" / "expected_results.csv"


def fy_label(n):
    return f"FY {n - 1}-{str(n)[-2:]}"


def pct(a, b):
    return None if not b else (a - b) / b


def main():
    con = sqlite3.connect(DB)
    con.executescript((ROOT / "sql" / "expected_results.sql").read_text(encoding="utf-8"))
    closed_to = con.execute("SELECT MAX(MonthStart) FROM closed_facts WHERE Actual > 0").fetchone()[0]

    levels = {
        "Company":           ("'All'", "'All'"),
        "Region":            ("Region", "'All'"),
        "Region x Category": ("Region", "Category"),
    }
    out_rows = []
    for level, (reg, cat) in levels.items():
        sql = f"""SELECT FiscalYearNo, {reg}, {cat},
                         SUM(Actual), SUM(Budget), SUM(ActualPY)
                  FROM closed_facts
                  GROUP BY 1, 2, 3
                  HAVING SUM(Actual) > 0
                  ORDER BY 1, 2, 3"""
        for fy, region, category, actual, budget, py in con.execute(sql):
            out_rows.append({
                "Level": level, "FiscalYear": fy_label(fy), "Region": region, "Category": category,
                "Actual": round(actual, 2),
                "Budget": round(budget, 2) if budget else "",
                "Variance": round(actual - budget, 2) if budget else "",
                "VariancePct": round(pct(actual, budget), 4) if budget else "",
                "ActualPY": round(py, 2) if py else "",
                "YoYPct": round(pct(actual, py), 4) if py else "",
            })
    con.close()

    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out_rows[0]))
        w.writeheader()
        w.writerows(out_rows)

    def show(level, fy=None):
        print(f"\n{level}" + (f" - {fy}" if fy else "") + f"  (closed months to {closed_to[:7]})")
        print(f"{'FY':10} {'Region':14} {'Actual':>14} {'Budget':>14} {'Variance':>14} {'Var %':>7} {'YoY %':>7}")
        for r in out_rows:
            if r["Level"] == level and (fy is None or r["FiscalYear"] == fy):
                vp = f"{r['VariancePct']:.1%}" if r["VariancePct"] != "" else ""
                yp = f"{r['YoYPct']:.1%}" if r["YoYPct"] != "" else ""
                b = f"{r['Budget']:,.0f}" if r["Budget"] != "" else ""
                v = f"{r['Variance']:,.0f}" if r["Variance"] != "" else ""
                print(f"{r['FiscalYear']:10} {r['Region']:14} {r['Actual']:>14,.0f} {b:>14} {v:>14} {vp:>7} {yp:>7}")

    show("Company")
    latest = out_rows[-1]["FiscalYear"]
    for fy in sorted({r["FiscalYear"] for r in out_rows})[-2:]:
        show("Region", fy)
    print(f"\nSaved {OUT} ({len(out_rows)} rows)")


if __name__ == "__main__":
    main()
