"""Compare Power BI results (pbi_results.csv) with the SQL expected results.

Usage:  py scripts/compare_results.py
Inputs: data/processed/expected_results.csv  (from verify.py, SQL)
        data/processed/pbi_results.csv       (from query_model.ps1 + sql/verify_queries.dax)
Passes when every Company and Region row matches to within $1 (amounts)
and 0.0001 (percentages).
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"


def num(v):
    return None if v in ("", None) else float(v)


def main():
    expected = {}
    with open(P / "expected_results.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["Level"] in ("Company", "Region"):
                region = "All" if r["Level"] == "Company" else r["Region"]
                expected[(r["FiscalYear"], region)] = r
    actual = {}
    with open(P / "pbi_results.csv", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            region = "All" if r["IsCompanyTotal"] == "True" else r["Region"]
            actual[(r["Fiscal Year"], region)] = r

    checks = [("Actual", "Actual", 1.0), ("Budget", "Budget", 1.0), ("Variance", "Variance", 1.0),
              ("VariancePct", "VariancePct", 1e-4), ("ActualPY", "ActualPY", 1.0), ("YoYPct", "YoYPct", 1e-4)]
    failures = 0
    for key in sorted(expected):
        if key not in actual:
            print(f"MISSING in Power BI: {key}")
            failures += 1
            continue
        for e_col, a_col, tol in checks:
            e, a = num(expected[key][e_col]), num(actual[key][a_col])
            if (e is None) != (a is None) or (e is not None and abs(e - a) > tol):
                print(f"MISMATCH {key} {e_col}: SQL={e} PowerBI={a}")
                failures += 1
    extra = set(actual) - set(expected)
    for key in sorted(extra):
        print(f"EXTRA in Power BI: {key}")
        failures += 1
    total = len(expected) * len(checks)
    print(f"Compared {len(expected)} rows x {len(checks)} figures = {total} values: "
          f"{'ALL MATCH' if failures == 0 else str(failures) + ' problems'}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
