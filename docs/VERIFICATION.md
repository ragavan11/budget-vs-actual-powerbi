# Verification: how the numbers were checked

The report's figures were checked three ways:

1. **Against an independent SQL calculation.** Every headline number was compared with the same figure computed in SQLite from the raw CSVs, without Power BI.
2. **With behaviour tests.** Nine DAX tests cover the cases where a measure is most likely to be wrong.
3. **With row-level security tests.** Each regional role was checked on both fact tables.

The tests were last run on **6 Dec 2026**, against the model open in Power BI Desktop 2.160 after the final refresh. All of them passed.

---

## 1. Power BI vs SQL: 300 of 300 values match

**How it works**

| Step | File | What it does |
|---|---|---|
| 1 | `scripts/verify.py` + `sql/expected_results.sql` | Computes Actual, Budget, Variance, Variance %, Last-year actual and YoY % per fiscal year, at company, region and region × category level, from SQLite. Closed months only. Writes `data/processed/expected_results.csv` (370 rows). |
| 2 | `sql/verify_queries.dax` | Runs the same figures through the report's own DAX measures, per fiscal year, by region and with a company total. |
| 3 | `scripts/query_model.ps1` | Sends the DAX query to the model open in Power BI Desktop, using the ADOMD.NET client that ships with Desktop. Saves `data/processed/pbi_results.csv`. |
| 4 | `scripts/compare_results.py` | Compares the two files. Amounts must match to within $1, percentages to within 0.0001. |

**Result**

```
Saved 50 rows to data\processed\pbi_results.csv
Compared 50 rows x 6 figures = 300 values: ALL MATCH
```

50 rows = 10 fiscal years × (company total + 4 regions). The two earliest years have no budget, and the first has no last-year figure. Blank must match blank, and it does.

**Company-level figures (from SQL)**

| Fiscal year | Actual | Budget | Variance % | YoY % |
|---|---:|---:|---:|---:|
| FY 2016-17 (from 18 May 2016) | $8.10M | – | – | – |
| FY 2017-18 | $10.83M | – | – | +33.7% |
| FY 2018-19 | $16.51M | $11.45M | +44.1% | +52.5% |
| FY 2019-20 | $28.70M | $17.50M | +64.0% | +73.9% |
| FY 2020-21 | $12.07M | $30.46M | −60.4% | −58.0% |
| FY 2021-22 | $18.35M | $12.83M | +43.1% | +52.1% |
| FY 2022-23 | $30.51M | $19.58M | +55.8% | +66.2% |
| FY 2023-24 | $42.32M | $32.77M | +29.2% | +38.7% |
| FY 2024-25 | $29.99M | $45.77M | −34.5% | −29.1% |
| FY 2025-26 (Apr–Dec 2025) | $21.44M | $23.13M | −7.3% | −3.2% |

The large swings come from the synthetic sample data. The budget assumptions were not tuned to hide them (see the README, *Budget method*).

---

## 2. Behaviour tests: 9 of 9 pass

File: `sql/behaviour_tests.dax`. Each `Pass_…` column must be TRUE.

| # | Test | Why it matters | Result |
|---|---|---|---|
| 1 | Budget is blank for a single **subcategory** (Desktops) | The budget only exists per category, so a subcategory must not inherit the whole category budget | True |
| 2 | Budget is blank for a single **store** | The budget only exists per country | True |
| 3 | Budget is blank for a single **day** (15 Apr 2025) | The budget only exists per month | True |
| 4 | Budget **is shown** for Computers in Apr 2025 | Check that the grain guard doesn't blank valid cells | True |
| 5 | Actual YTD on 30 Apr 2025 = April 2025 actual | The fiscal year starts on 1 April | True |
| 6 | Actual YTD on 31 Mar 2025 = full FY 2024-25 actual | The fiscal year ends on 31 March | True |
| 7 | Actual SPLY for Apr 2025 = Apr 2024 actual | Same period last year | True |
| 8 | Actual MTD on 15 Dec 2025 = 1–15 Dec 2025 actual | Month-to-date | True |
| 9 | Budget MTD (pro-rated) on 15 Dec 2025 = Dec 2025 budget × 15 / 31 | Pro-rating of a monthly budget | True |

---

## 3. Row-level security: 4 of 4 roles pass

File: `sql/rls_test.dax`, run once per role with `query_model.ps1 -Role <role>`. Each role must return **only its own region**, and the total must equal that region's figures. This proves the filter reaches both Sales and Budget. Figures are for FY 2024-25.

| Role | Regions returned | Actual | Budget | Variance % | Matches SQL region row |
|---|---|---:|---:|---:|---|
| RM_NorthAmerica | North America only | $6,958,582 | $12,106,438 | −42.5% | Yes |
| RM_Europe | Europe only | $3,916,500 | $5,405,931 | −27.6% | Yes |
| RM_AsiaPacific | Asia-Pacific only | $784,800 | $1,302,514 | −39.7% | Yes |
| RM_Online | Online only | $18,327,529 | $26,957,987 | −32.0% | Yes |

It was also checked visually in Power BI Desktop: **Modeling → View as → RM_Europe** shows only Europe, with KPI cards of +35.7% against budget for FY 2025-26 (`docs/screenshots/08_rls_view_as_europe.jpg`).

---

## 4. Data checks when the budget is built

`scripts/build_budget.py` stops if any of these fail. All 7 pass:

- every sale has a known store
- every sale has a known product
- every store's country is in `geography.csv`
- no zero or negative quantity or net price
- every region and category has a growth assumption
- the seasonality shares add up to 100% in every budget year
- annual budget = base × (1 + growth) for every country × category

---

## How to re-run

With `powerbi/BudgetVsActual.pbip` open in Power BI Desktop and refreshed, run these from the project folder in PowerShell:

```powershell
py scripts\verify.py
```

```powershell
.\scripts\query_model.ps1 -File sql\verify_queries.dax -OutCsv data\processed\pbi_results.csv
```

```powershell
py scripts\compare_results.py
```

```powershell
.\scripts\query_model.ps1 -File sql\behaviour_tests.dax
```

```powershell
.\scripts\query_model.ps1 -File sql\rls_test.dax -Role RM_Europe
```

`query_model.ps1` connects to the most recently opened Power BI Desktop model, so keep only this report open.
