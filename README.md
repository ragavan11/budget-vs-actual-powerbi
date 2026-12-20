# Budget vs Actual: Finance MIS Dashboard (Power BI)

A monthly **Budget vs Actual** management report of the kind Finance and MIS teams send after every month-end close. It answers three questions:

1. Are we ahead of or behind budget this year, and by how much?
2. Which region, country and product category caused the gap?
3. Did we plan too high, or did sales really fall versus last year?

Each regional manager sees only their own region (row-level security).

**Deliverable:** [`docs/BudgetVsActual_Dashboard.pdf`](docs/BudgetVsActual_Dashboard.pdf) (6 pages, exported from Power BI Desktop), plus the full Power BI project in [`powerbi/`](powerbi/).

**New here?** Read [`docs/PROJECT_GUIDE.md`](docs/PROJECT_GUIDE.md) ([PDF](docs/PROJECT_GUIDE.pdf)). It has a plain-English explanation, interview answers, the tools used, and every step to run the project.

> **About the data.** The sales data is the **Contoso Data Generator V2** sample by SQLBI. It is **synthetic** (generated, not real company transactions) and MIT-licensed. The **budget was constructed for this project** from prior-year actuals using a documented rule (see [Budget method](#budget-method)). No real company's figures are shown.

![Executive Summary](docs/screenshots/02_executive_summary.jpg)

---

## Key findings

All figures are in USD and cover closed months only (data runs to 31 Dec 2025). Each one was checked against an independent SQL calculation (see [Verification](#verification)).

1. **FY 2024-25 missed budget by 34.5%.** Actual was $30.0M against a budget of $45.8M. The budget was built on FY 2023-24, a record year (+38.7% on the year before). Sales then fell 29.1%, so the miss is mostly a **real decline**, not just an over-ambitious plan. Every region missed, and North America missed by the most (−42.5%).
2. **FY 2025-26 to date (Apr–Dec 2025) is 7.3% below budget.** Actual is $21.4M against $23.1M, and 3.2% below the same months last year.
3. **The FY 2025-26 gap is concentrated in Online** (−20.5%, −$3.0M against budget). Europe (+35.7%) and Asia-Pacific (+27.8%) are ahead of budget, and North America is on plan (+1.3%).
4. **Inside Online, three categories explain most of the gap:** TV and Video (−50.0%, −$0.94M), Computers (−17.5%, −$0.89M) and Home Appliances (−27.0%, −$0.68M). Together they account for $2.5M of the $3.0M shortfall.
5. **Across all regions, TV and Video is both below budget (−41.8%) and shrinking versus last year.** On the "planned too high, or a real decline?" scatter chart it is the clear outlier in the real-decline corner.

---

## Report pages

| Page | What it shows |
|---|---|
| **Cover** | The business question and the key findings |
| **Executive Summary** | KPI cards (Actual YTD, Budget YTD, Variance %, YoY %), a monthly combo chart (actual columns, budget and last-year lines), and variance by region |
| **Variance Analysis** | Matrix Region → Country → Category with colour-coded Variance %, a waterfall chart of where the gap comes from, and Variance % by category |
| **Product Drill-down** | Matrix Region → Category → Subcategory → Product, a growth-vs-variance scatter chart, and actual sales by subcategory |
| **Monthly Trend** | Small multiples of actual vs budget per region, and a Region × Month variance heat map |
| **About** | Data source, budget method, fiscal year, colour rules and security |

Every page has a dynamic title, a "data as of" note, and synced slicers for **Fiscal year, Region and Category**. The report opens on FY 2025-26. Colours: **green** = on or above budget, **amber** = up to 5% below, **red** = more than 5% below.

| | |
|---|---|
| ![Variance Analysis](docs/screenshots/03_variance_analysis.jpg) | ![Drill-down into Online](docs/screenshots/07_drilldown_online.jpg) |
| Variance Analysis | Drilled down: Online → categories |
| ![Product Drill-down](docs/screenshots/04_product_drilldown.jpg) | ![Monthly Trend](docs/screenshots/05_monthly_trend.jpg) |
| Product Drill-down | Monthly Trend |

---

## Data model

A star schema with two fact tables at **different grains**:

- **Sales** has one row per order line (223,974 rows, 18 May 2016 – 31 Dec 2025).
- **Budget** has one row per **month × country × category** (6,912 rows, FY 2018-19 to FY 2025-26).

```
             Date (calculated, Apr–Mar fiscal year)
             /                     \
   Sales[OrderDate]           Budget[MonthStart]
        |                            |
  Product ── Category ──────── Budget[CategoryKey]
        |
  Store ──── Geography ─────── Budget[CountryCode]
```

**Category** and **Geography** are *shared dimensions*. They sit at the budget's grain, so one slicer filters both fact tables. Product and Store link to them, so Sales can still be cut by subcategory, product or store.

Eight relationships, all single-direction one-to-many. Tables: Sales, Budget, Date, Product, Store, Category, Geography, plus a `_Measures` table.

### The grain problem, and how it is handled

The budget only exists per month, country and category. If a user drills to a single product, store or day, there is no budget to compare with. A naive `SUM(Budget)` would repeat the category's whole budget against one product's sales and show nonsense variances.

The hidden measure `_Budget Grain OK` checks whether the current cell covers **whole months** and is **not split by product or store**. `Budget` returns blank when it isn't, so the matrix shows actuals at product level and leaves budget and variance empty, which is correct by design.

```DAX
_Budget Grain OK =
VAR DaysInContext = COUNTROWS ( 'Date' )
VAR DaysInSelectedMonths =
    CALCULATE ( COUNTROWS ( 'Date' ), ALL ( 'Date' ), VALUES ( 'Date'[Year Month No] ) )
RETURN
    DaysInContext = DaysInSelectedMonths
        && NOT ISFILTERED ( 'Product' )
        && NOT ISFILTERED ( 'Store' )

Budget = IF ( [_Budget Grain OK], [Budget Raw] )
```

---

## DAX measures

| Group | Measures |
|---|---|
| Base | `Actual Sales` = `SUMX ( Sales, Sales[Quantity] * Sales[NetPrice] )`, `Budget` (blank below its grain) |
| Variance | `Variance`, `Variance %`, `Achievement %`, `Variance Colour` (drives the green, amber and red formatting) |
| Time intelligence | `Actual YTD` and `Budget YTD` (fiscal year ends 31 March: `DATESYTD ( 'Date'[Date], "3-31" )`), `Variance YTD`, `Variance YTD %`, `Actual MTD`, `Budget MTD (pro-rated)`, `Actual SPLY` (same period last year), `YoY %`, `Actual PY YTD`, `YoY YTD %` |
| Other | `Gross Margin %`, `Orders`, `Last Sales Date`, `Report Title` (dynamic), `Data Note` |

Only **closed months** are shown: a report-level filter keeps `Date[Is Closed Month] = TRUE`, so a half-finished month never looks like a miss.

The full definitions, with a description of each, are in [`scripts/generate_model.py`](scripts/generate_model.py) and in the TMDL files under [`powerbi/BudgetVsActual.SemanticModel/definition/`](powerbi/BudgetVsActual.SemanticModel/definition/).

---

## Row-level security

Four static roles filter `Geography[Region]`. The filter flows to Store → Sales **and** to Budget, so a single rule protects both fact tables.

| Role | Sees |
|---|---|
| `RM_NorthAmerica` | North America (US, Canada) |
| `RM_Europe` | Europe (UK, Germany, France, Italy, Netherlands) |
| `RM_AsiaPacific` | Asia-Pacific (Australia) |
| `RM_Online` | Online store |

![Viewing as RM_Europe](docs/screenshots/08_rls_view_as_europe.jpg)

*Power BI Desktop → Modeling → View as → RM_Europe: only Europe appears, and the KPI cards show Europe's own +35.7% against budget.*

---

## Budget method

The budget follows one rule: **use only information available before the year starts.**

```
Budget (month, country, category) =
    prior fiscal year's actual for that country and category
  × (1 + region growth + category adjustment)
  × average share of the year that the month represents (seasonality, from all earlier complete years)
```

- **Region growth:** North America +5%, Europe +3%, Asia-Pacific +6%, Online +10%.
- **Category adjustments:** Computers +1%, Cell phones +2%, Music, Movies and Audio Books −4%, all others 0%.
- **Seasonality:** April is always the quietest month (~3% of the year) and February the busiest (~13%).

The assumptions are in [`data/assumptions/budget_assumptions.csv`](data/assumptions/budget_assumptions.csv) and the SQL is in [`sql/budget.sql`](sql/budget.sql).

The sample data swings sharply from year to year (for example −58% in FY 2020-21 and +66% in FY 2022-23). The assumptions were **deliberately not tuned** to hide those swings, so some years show very large variances.

---

## Verification

The Power BI numbers were checked against an independent SQL calculation (Python + SQLite) on the same data. Details are in [`docs/VERIFICATION.md`](docs/VERIFICATION.md).

| Check | Result |
|---|---|
| Actual, Budget, Variance, Variance %, Last year and YoY % for every fiscal year, by company and by region (50 rows × 6 figures) | **300 of 300 values match** |
| Behaviour tests: budget blank below its grain, fiscal YTD resets on 1 April, same-period-last-year, MTD and pro-rated budget | **9 of 9 pass** |
| Row-level security: each role sees only its own region, in both Sales and Budget | **4 of 4 roles pass** |

---

## How it was built

| Step | Tool | Files |
|---|---|---|
| Load raw CSVs into SQLite, build the budget and run 7 data checks | Python 3.10 (standard library only), SQL | `scripts/load_raw.py`, `scripts/build_budget.py`, `sql/budget.sql` |
| Expected results for verification | Python, SQL | `scripts/verify.py`, `sql/expected_results.sql` |
| Semantic model as text: tables, Power Query, relationships, measures, roles | TMDL (Power BI Project format) | `scripts/generate_model.py` → `powerbi/BudgetVsActual.SemanticModel/` |
| Report pages and visuals | PBIR (Power BI Project report format) | `scripts/generate_report.py` → `powerbi/BudgetVsActual.Report/` |
| Refresh, review, RLS test, PDF export | Power BI Desktop | `docs/` |
| Query the open model from PowerShell to compare with SQL | DAX, ADOMD.NET | `scripts/query_model.ps1`, `scripts/compare_results.py`, `sql/*.dax` |

To rebuild from scratch, see [`docs/BUILD_GUIDE.md`](docs/BUILD_GUIDE.md).

---

## Repository layout

```
README.md                     this file
NOTICE.md                     data licence (SQLBI, MIT)
PROJECT_PLAN.md               the original plan and design decisions
docs/
  BudgetVsActual_Dashboard.pdf   the dashboard, 6 pages
  PROJECT_GUIDE.md / .pdf         plain-English guide: explanation, interview prep, tools, run steps
  screenshots/                    page images used above
  VERIFICATION.md                 how the numbers were checked
  BUILD_GUIDE.md                  how to rebuild and open the report
powerbi/
  BudgetVsActual.pbip             open this in Power BI Desktop
  BudgetVsActual.SemanticModel/   model (TMDL)
  BudgetVsActual.Report/          report (PBIR)
data/
  assumptions/                    region mapping and budget growth rates
  processed/                      budget.csv, category.csv, expected and Power BI results
  raw/, work/                     not in git (download and rebuild, see BUILD_GUIDE)
scripts/                          Python and PowerShell
sql/                              budget SQL, verification SQL and DAX tests
```

---

## Limitations

- **Synthetic data, constructed budget.** The findings describe the sample data, not a real company.
- **Number format follows the Windows locale.** On a PC set to English (India), matrix values use Indian digit grouping, e.g. `$2,14,35,284`.
- **No live link.** Publishing to the Power BI service needs a work or school account, and *Publish to web* does not support reports with row-level security. The PDF and screenshots are the shareable versions.

---

## Credits

- Data: [Contoso Data Generator V2](https://github.com/sql-bi/Contoso-Data-Generator-V2-Data) by SQLBI, MIT licence (see [`NOTICE.md`](NOTICE.md)).
- Built by **Ragavan K**.

## Portable data folder setup

Complete steps 1–3 in [the build guide](docs/BUILD_GUIDE.md). Close Power BI Desktop. In PowerShell, from this project folder run the following.

~~~powershell
py configure_data.py --check
py configure_data.py
py scripts/compare_results.py
~~~

The first command checks the expected files. The second sets DataFolder to this checkout's data directory. Use **--folder "D:\My Reports\data"** for an alternative location. Reopen the PBIP and refresh. Keep local path changes out of commits. The last command compares the saved Power BI output against SQL. It does not perform a Desktop refresh. To check a newly refreshed report, first regenerate its output following the build guide.

[Architecture](ARCHITECTURE.md) · [Demo](DEMO.md) · [Checks](TEST_RESULTS.md) · [Changes](CHANGELOG.md)
