# Budget vs Actual Dashboard: Complete Project Guide

**Project:** Budget vs Actual Finance MIS Dashboard in Power BI
**Built by:** Ragavan K
**What this guide covers:** a simple explanation, how to explain it in an interview, the tools used, how to run the whole project step by step, and a detailed explanation of every part.

---

## Part 1. The project in simple words

### 1.1 The one-minute explanation

Every company plans how much it expects to sell. That plan is the **budget**. Every month it compares the plan with what it really sold, the **actual**. The difference is the **variance**.

My project is a Power BI dashboard that does this comparison for a retail company that sells electronics in 8 countries and online. It shows:

- **How far ahead or behind the budget we are**, for the month and for the year so far.
- **Where the gap comes from**: which region, which country, which product category.
- **Why it happened**: did we plan too high, or did sales really fall compared with last year?

Each regional manager can see **only their own region**. This is called **row-level security**.

I also proved the numbers are right. I calculated the same figures separately with Python and SQL, and all **300 of 300 values matched** the dashboard.

### 1.2 An everyday example

Imagine you plan to spend ₹10,000 on food this month (your budget). You actually spend ₹12,000 (your actual). You overspent by ₹2,000, which is 20% over budget (the variance).

Next, you ask *where* it went: restaurants or groceries? Then you ask *why*: did prices go up, or did you simply eat out more than last month?

My dashboard asks the same questions about a company's sales: by region, by product and by month.

### 1.3 What I found (the story the dashboard tells)

| # | Finding | In simple words |
|---|---|---|
| 1 | FY 2024-25 missed budget by **34.5%** ($30.0M actual vs $45.8M budget) | The plan was built on a record year. Then sales fell 29.1%, so this was a real drop, not just a bad plan. |
| 2 | FY 2025-26 so far (Apr–Dec 2025) is **7.3% below** budget ($21.4M vs $23.1M) | This year is closer to plan, but still short. |
| 3 | Almost all of this year's gap is **Online** (−20.5%, −$3.0M) | Europe (+35.7%) and Asia-Pacific (+27.8%) are doing better than planned. North America is on plan. |
| 4 | Inside Online, **TV and Video, Computers and Home Appliances** cause $2.5M of the $3.0M gap | We now know exactly which products to look at. |

> **Be honest about the data.** The data is a free public **sample dataset** (Contoso, made by SQLBI). It is **synthetic**: computer-generated, not a real company. I **built the budget myself** using a clear rule. Always say this in interviews. It shows honesty and understanding.

---

## Part 2. How to explain it in an interview

### 2.1 The 30-second version

> "I built a Budget vs Actual MIS dashboard in Power BI for a retail company with 8 countries and an online store. It answers three questions a CFO asks after every month-end: are we on budget, where is the gap, and is it a planning problem or a real sales decline. I modelled it as a star schema with two fact tables, wrote the DAX measures for variance, year-to-date and last-year comparisons, added row-level security so each regional manager sees only their own region, and verified 300 numbers against an independent SQL calculation. They all matched."

### 2.2 The 2-minute walk-through (follow the pages)

1. **Cover:** "This is the business question and the three key findings."
2. **Executive Summary:** "The four cards show actual, budget, variance and growth for the year so far. The chart shows each month: columns are actual, the lines are budget and last year. On the right, you can see Online is the only region well below budget."
3. **Variance Analysis:** "This matrix lets me drill from region to country to category. Red means more than 5% below budget, amber means up to 5% below, green means on or above budget. The waterfall chart shows how each region adds to or takes away from the total."
4. **Product Drill-down:** "The scatter chart separates two problems. A category that is growing but still below budget means we planned too high. A category that is shrinking is a real decline. TV and Video is clearly a real decline."
5. **Monthly Trend:** "This shows each region month by month, and the heat map shows which months were worst."
6. **Security:** "If I log in as the Europe manager, I see only Europe's numbers."

### 2.3 Questions you may be asked, and simple answers

**Q: Why did you need two fact tables?**
A: Sales are recorded per order line, every day, for each product. The budget is set per month, per country and per product category. They are at different levels of detail (different **grains**), so they can't sit in one table. I connected both to shared tables for Date, Category and Geography, so one slicer filters both.

**Q: What happens if someone looks at one product? There is no budget for a single product.**
A: That's the trickiest part of the project. If you just add up the budget, Power BI would show the whole category's budget next to one product's sales, which is wrong. I wrote a check measure called `_Budget Grain OK`. It returns blank for the budget whenever the view is more detailed than month, country and category. So at product level you see only actual sales, which is correct.

**Q: Why April to March?**
A: That's the Indian financial year, which most Indian finance and MIS teams use. In DAX, I used `DATESYTD('Date'[Date], "3-31")` so that year-to-date resets every 1 April.

**Q: How did you make the budget?**
A: I used only information that would be known before the year starts: last year's actual sales, plus a growth rate per region and category, split across months using the normal seasonal pattern. For example, April is always about 3% of the year and February about 13%.

**Q: How do you know your numbers are correct?**
A: I calculated the same numbers separately with Python and SQL, then compared them with Power BI automatically. All 300 values matched. I also wrote 9 tests for tricky cases, such as year-to-date resetting on 1 April, and tested that every security role sees only its own region.

**Q: What is row-level security?**
A: It's a rule inside the data model that filters rows depending on who is looking. The Europe manager's role has the filter `Geography[Region] = "Europe"`. Because the Geography table is connected to both sales and budget, one rule protects both.

**Q: What would you do differently with real company data?**
A: I'd connect to the company's finance system or database instead of CSV files, schedule a refresh after month-end close, load the real approved budget instead of building one, and publish to the Power BI service so managers can sign in with their own accounts.

**Q: What was the hardest part?**
A: Getting the budget to behave correctly at different levels of detail (the grain problem), and making sure year-to-date works with an April-to-March year.

---

## Part 3. Tools used

| Tool | What I used it for | Why this tool |
|---|---|---|
| **Power BI Desktop** (free) | The data model, the dashboard pages, security roles, and the PDF export | The main BI tool asked for in Data Analyst and MIS jobs |
| **DAX** (Power BI's formula language) | 23 measures: Actual, Budget, Variance, Variance %, YTD, MTD, last year, YoY % and more | Calculations that respond to every filter and slicer |
| **Power Query (M)** | Reading the CSV files into Power BI and setting column types | Power BI's built-in data loading tool |
| **Python 3.10** (standard library only, nothing to install) | Loading data, building the budget, data-quality checks, generating the Power BI files, comparing results | Repeatable and automatic. Run one command, get the same result every time |
| **SQLite + SQL** (built into Python) | Calculating the budget, and calculating the expected answers to check Power BI | SQL is the most important data skill. It also gives an independent check |
| **PowerShell** | Running DAX queries against the open Power BI report, for testing | Built into Windows |
| **PBIP / TMDL / PBIR** (Power BI Project format) | Saving the model and report as text files instead of one binary `.pbix` file | Changes can be tracked in Git, like code |
| **Git and GitHub** | Version control and sharing the project | Standard for any portfolio |
| **Windows `tar`** | Unzipping the `.7z` data file | Built into Windows, nothing extra to install |

**Dataset:** Contoso Data Generator V2 by SQLBI (free, MIT licence). About 224,000 sales lines from May 2016 to December 2025, with 74 stores in 8 countries plus an online store, 8 product categories, 32 subcategories and 2,517 products.

---

## Part 4. How the whole project works (the flow)

```
 1. DOWNLOAD          2. PYTHON + SQL               3. POWER BI                  4. CHECK & SHARE
 ------------         -----------------             ------------                 ----------------
 Contoso CSV   --->   load into SQLite        --->  data model (star schema) --> compare with SQL (300/300)
 (sales,              build the budget              23 DAX measures              behaviour tests (9/9)
  products,           7 data-quality checks         6 report pages               security tests (4/4)
  stores)             expected answers (SQL)        4 security roles             PDF + screenshots
```

In words:

1. **Get the data.** Download the Contoso sample (sales, products, stores).
2. **Prepare it with Python and SQL.** Load it into a small database, build the budget and check data quality.
3. **Build the Power BI model.** Tables, relationships, measures and security roles.
4. **Build the report pages.** Six pages of charts, tables and slicers.
5. **Verify.** Compare Power BI's numbers with SQL's numbers, run tests, and test security.
6. **Share.** Export a PDF, take screenshots and write the documentation.

---

## Part 5. How to run the whole project, step by step

### 5.1 What you need

- A Windows 10 or 11 PC
- **Power BI Desktop**: free from the Microsoft Store. Search "Power BI Desktop" and click Install. No account needed.
- **Python 3.10 or newer**: from python.org. During setup, tick "Add Python to PATH". No extra packages are needed.
- The project folder: unzip `BudgetVsActual_PowerBI_Project.zip`. In the steps below, the folder is `D:\Ragavan\Projects\02_Budget_vs_Actual_PowerBI`. If you put it somewhere else, use your own path.

### 5.2 Open PowerShell in the project folder

Open the project folder in File Explorer, click the address bar, type `powershell` and press Enter. Or open PowerShell and run:

```powershell
cd D:\Ragavan\Projects\02_Budget_vs_Actual_PowerBI
```

Check that Python works:

```powershell
py --version
```

### 5.3 Step 1: Download the data (about 10 MB)

1. Open <https://github.com/sql-bi/Contoso-Data-Generator-V2-Data/releases/tag/ready-to-use-data> in a browser.
2. Under **Assets**, download **`csv-100k.7z`** (9.79 MB).
3. Save it in the project's `data\raw\` folder. Create the folder if it doesn't exist.
4. Unzip it:

```powershell
tar -xf data\raw\csv-100k.7z -C data\raw
```

You should now see `sales.csv`, `product.csv`, `store.csv` and a few others in `data\raw\`.

### 5.4 Step 2: Build the database and the budget

```powershell
py scripts\build_budget.py
```

This loads the data, builds the budget and runs 7 checks. Every line should say **`[PASS]`**. It creates:

- `data\work\contoso.sqlite`: the working database
- `data\processed\budget.csv`: the budget, 6,912 rows
- `data\processed\category.csv`: the list of 8 categories

### 5.5 Step 3: Calculate the expected answers with SQL

```powershell
py scripts\verify.py
```

This writes `data\processed\expected_results.csv` and prints a table of actual vs budget by year and region. These are the "answer key" numbers.

### 5.6 Step 4: Open the report in Power BI Desktop

1. Double-click **`powerbi\BudgetVsActual.pbip`**. It opens in Power BI Desktop.
2. **Only if your project folder is NOT `D:\Ragavan\Projects\02_Budget_vs_Actual_PowerBI`:**
   - Go to **Home → Transform data (click the small arrow) → Edit parameters**.
   - Change **DataFolder** to *your* project's `data\` folder, for example `C:\Users\You\Projects\02_Budget_vs_Actual_PowerBI\data\`. Keep the `\` at the end.
   - Click **OK**, then click **Apply changes** in the yellow bar.
3. Click **Home → Refresh**. Wait until the data loads.
4. The report opens on **Executive Summary** for **FY 2025-26**. Click the page tabs at the bottom to move between pages.

### 5.7 Step 5: Explore the dashboard

- Use the three dropdowns at the top right (**Fiscal year, Region, Category**). They filter every page.
- On **Variance Analysis**, click the **+** next to a region, or right-click it and choose **Expand**, to drill down to country and category.
- Hover over any bar or cell to see the exact numbers.

### 5.8 Step 6: Test the security (row-level security)

1. Go to **Modeling → View as**.
2. Tick **RM_Europe** and click **OK**.
3. Every page now shows **only Europe**. A yellow bar says "Now viewing as: RM_Europe".
4. Click **Stop viewing** to go back to the full view.

### 5.9 Step 7: Check the numbers automatically (optional)

Keep the report open in Power BI Desktop, with no other report open, and run:

```powershell
.\scripts\query_model.ps1 -File sql\verify_queries.dax -OutCsv data\processed\pbi_results.csv
```

```powershell
py scripts\compare_results.py
```

Expected result: **`Compared 50 rows x 6 figures = 300 values: ALL MATCH`**

Run the 9 behaviour tests. Every column should say **True**:

```powershell
.\scripts\query_model.ps1 -File sql\behaviour_tests.dax
```

Test one security role. Only Europe should appear:

```powershell
.\scripts\query_model.ps1 -File sql\rls_test.dax -Role RM_Europe
```

If PowerShell refuses to run the `.ps1` script, run this once in the same window, then try again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### 5.10 Step 8: Export the PDF

1. Make sure **View as** is off.
2. Go to **File → Export → Export to PDF**.
3. Power BI creates the PDF and opens it. Save it as `docs\BudgetVsActual_Dashboard.pdf`.

### 5.11 If something goes wrong

| Problem | What to do |
|---|---|
| `py` is not recognised | Install Python from python.org and tick "Add Python to PATH" |
| `build_budget.py` says a file is missing | Step 1 wasn't finished. Check that `data\raw\sales.csv` exists |
| Power BI refresh fails: "could not find file" | Fix the **DataFolder** parameter (step 4.2) |
| Budget numbers are blank everywhere | Run step 2 again, then refresh in Power BI |
| `query_model.ps1` says no model was found | Open the report in Power BI Desktop first |
| Numbers look like `$2,14,35,284` | That's the Indian digit grouping from your Windows region setting. It's normal |

---

## Part 6. Detailed explanation of each part

### 6.1 The business problem

After every month-end close, Finance prepares a **Budget vs Actual** report. This is the core monthly **MIS** (Management Information System) report in almost every industry.

| Who | What they want to see |
|---|---|
| CFO / Finance Controller | Company total: are we on budget for the year? Which region is worst? |
| FP&A analyst (planning) | Which numbers explain the variance |
| Regional manager | Only their own region: which category or month is behind |
| MIS analyst (the role I'm targeting) | Refreshes the data, maintains the report, answers "why" questions |

### 6.2 The data

| Table | One row is… | Rows | Important columns |
|---|---|---:|---|
| Sales | one product line on one order | 223,974 | OrderDate, StoreKey, ProductKey, Quantity, NetPrice, UnitCost |
| Product | one product | 2,517 | Product, Brand, Subcategory, CategoryKey |
| Store | one store | 74 | Store, CountryCode, State, Status |

**Revenue** = Quantity × NetPrice. NetPrice is the price after discount. All amounts are in US dollars.

I added two small tables of my own:

- **Geography** maps each country to a region:
  - North America = US, Canada
  - Europe = UK, Germany, France, Italy, Netherlands
  - Asia-Pacific = Australia
  - Online = the online store
- **Budget assumptions** set the growth rate per region and category.

### 6.3 How the budget is built

**The rule:** use only information you would have *before* the year starts. Real companies can't plan using next year's sales.

**The formula:**

```
Budget for a month = Last year's sales  ×  (1 + growth %)  ×  that month's share of the year
```

| Part | Meaning | Values used |
|---|---|---|
| Last year's sales | Actual sales of the previous fiscal year, per country and category | From the data |
| Growth % | Region growth + category adjustment | North America +5%, Europe +3%, Asia-Pacific +6%, Online +10%. Computers +1%, Cell phones +2%, Music/Movies/Audio Books −4% |
| Month's share | How much of a normal year's sales fall in that month (seasonality), averaged over all earlier full years | April ≈ 3.3%, December ≈ 10.2%, February ≈ 12.7% |

**Worked example: Germany, Computers, FY 2025-26**

| Step | Calculation | Result |
|---|---|---:|
| Last year's sales (FY 2024-25) | from the data | $626,029.35 |
| Growth | Europe 3% + Computers 1% | 4% |
| Budget for the full year | 626,029.35 × 1.04 | $651,070.52 |
| April budget | 651,070.52 × 3.34% | **$21,769.80** |
| February budget | 651,070.52 × 12.66% | **$82,426.66** |

The budget has one row per **month × country × category**: 8 years × 12 months × 9 countries × 8 categories = **6,912 rows**.

### 6.4 The data model (star schema)

A **star schema** has **fact tables** in the middle (numbers that are added up) and **dimension tables** around them (the things you filter and group by).

```
                       Date
                  (Apr–Mar fiscal year)
                 /                    \
        Sales (fact)               Budget (fact)
   one row per order line     one row per month × country × category
        |        |                  |            |
     Product   Store                |            |
        |        |                  |            |
     Category  Geography  <---------+------------+
   (shared by both facts:  Category and Geography)
```

- **Fact tables:** Sales and Budget.
- **Dimension tables:** Date, Product, Store, Category, Geography.
- **Shared dimensions:** Category and Geography connect to *both* facts, so one slicer filters both sales and budget.
- **8 relationships**, all one-to-many, filtering in one direction.
- **Date** is a table calculated in DAX. It covers full April-to-March years and has a flag, **Is Closed Month**, so unfinished months are never shown.

### 6.5 The grain problem, and how I solved it

**Grain** means "what one row represents".

- Sales grain: one product on one order on one day.
- Budget grain: one month, one country, one category.

If a user drills down to a single product, there is no budget for that product. A plain sum would wrongly show the *whole category's* budget next to one product's sales.

**Solution:** a hidden measure, `_Budget Grain OK`, answers one question: "Does this cell cover whole months, and is it not split by product or store?" If not, the **Budget** measure returns blank. So the report shows the budget only where it makes sense.

```DAX
Budget = IF ( [_Budget Grain OK], [Budget Raw] )
```

### 6.6 The DAX measures, in plain English

| Measure | What it means |
|---|---|
| **Actual Sales** | Total revenue: quantity × net price, added up |
| **Budget** | Planned sales (blank below month × country × category) |
| **Variance** | Actual − Budget. Positive means we sold more than planned |
| **Variance %** | Variance ÷ Budget. For example, −7.3% means 7.3% below plan |
| **Achievement %** | Actual ÷ Budget. For example, 92.7% of plan achieved |
| **Variance Colour** | Green if on or above budget, amber if up to 5% below, red if more than 5% below |
| **Actual YTD / Budget YTD** | Year-to-date: from 1 April up to the selected month |
| **Variance YTD / Variance YTD %** | Year-to-date variance |
| **Actual MTD** | Month-to-date: from the 1st of the month up to the selected day |
| **Budget MTD (pro-rated)** | The month's budget × days passed ÷ days in the month |
| **Actual SPLY** | Same Period Last Year: sales in the same months one year earlier |
| **YoY %** | Year-over-Year growth: (this year − last year) ÷ last year |
| **Actual PY YTD / YoY YTD %** | Last year's year-to-date, and growth versus it |
| **Gross Margin %** | (Sales − Cost) ÷ Sales |
| **Orders** | Number of distinct orders |
| **Report Title / Data Note** | The dynamic page title and the "data as of" line |

Key DAX ideas used: `SUMX`, `CALCULATE`, `DATESYTD` with a 31 March year end, `DATESMTD`, `SAMEPERIODLASTYEAR`, `DIVIDE`, `ISFILTERED`, `SELECTEDVALUE`, `SWITCH`.

### 6.7 The report pages

| Page | Visuals | Question it answers |
|---|---|---|
| Cover | Title, question, key findings | What is this report and what did we learn? |
| Executive Summary | 4 KPI cards, monthly combo chart, variance by region | Are we on budget this year? |
| Variance Analysis | Drill-down matrix with colours, waterfall chart, variance by category | Where is the gap? |
| Product Drill-down | Matrix down to product, growth-vs-variance scatter, sales by subcategory | Is it a planning problem or a real decline? |
| Monthly Trend | Actual vs budget per region (small multiples), month × region heat map | Which months and regions are getting worse? |
| About | Data source, method, colours, security | How should I read this report? |

Every page has a dynamic title, a "data as of" note, and synced slicers for Fiscal year, Region and Category.

### 6.8 Row-level security (RLS)

| Role | Filter | Sees |
|---|---|---|
| RM_NorthAmerica | `[Region] = "North America"` | US and Canada |
| RM_Europe | `[Region] = "Europe"` | UK, Germany, France, Italy, Netherlands |
| RM_AsiaPacific | `[Region] = "Asia-Pacific"` | Australia |
| RM_Online | `[Region] = "Online"` | Online store |

The filter sits on the **Geography** table, which connects to both Sales (through Store) and Budget. So one rule secures both.

### 6.9 Verification (proving the numbers are right)

| Test | How | Result |
|---|---|---|
| Power BI vs SQL | The same 6 figures for 10 years × (company + 4 regions), calculated in SQL and in Power BI, then compared by a script | **300 / 300 match** |
| Behaviour tests | 9 DAX tests: budget blank for a product, store or single day; YTD resets on 1 April; last year; MTD; pro-rated budget | **9 / 9 pass** |
| Security tests | Each role queried separately | **4 / 4 roles see only their own region** |
| Data checks | Unknown stores or products, bad quantities or prices, missing assumptions, seasonality adds up to 100%, budget formula | **7 / 7 pass** |

---

## Part 7. What each file does

| File or folder | What it is |
|---|---|
| `README.md` | The project's front page on GitHub |
| `docs/PROJECT_GUIDE.md` (this file) | Full explanation, steps and interview help |
| `docs/BudgetVsActual_Dashboard.pdf` | The finished dashboard, 6 pages |
| `docs/screenshots/` | Images of every page, the drill-down and the security test |
| `docs/BUILD_GUIDE.md` | Short technical rebuild steps |
| `docs/VERIFICATION.md` | Full test results |
| `PROJECT_PLAN.md` | The original plan and design decisions |
| `NOTICE.md` | The data licence (SQLBI, MIT) |
| `scripts/load_raw.py` | Loads the raw CSV files into the SQLite database |
| `scripts/build_budget.py` | Builds the budget and runs the 7 data checks (also runs `load_raw.py`) |
| `scripts/verify.py` | Calculates the expected answers with SQL |
| `scripts/generate_model.py` | Writes the Power BI data model as text (tables, relationships, measures, roles) |
| `scripts/generate_report.py` | Writes the Power BI report pages as text |
| `scripts/query_model.ps1` | Runs a DAX query on the report open in Power BI Desktop |
| `scripts/compare_results.py` | Compares the Power BI results with the SQL results |
| `sql/budget.sql` | The SQL that builds the budget |
| `sql/expected_results.sql` | The SQL for the expected answers |
| `sql/verify_queries.dax` | The DAX query used for the comparison |
| `sql/behaviour_tests.dax` | The 9 behaviour tests |
| `sql/rls_test.dax` | The security test |
| `data/assumptions/` | `geography.csv` (country → region) and `budget_assumptions.csv` (growth rates) |
| `data/processed/` | The built budget, the category list, and the expected and Power BI results |
| `powerbi/BudgetVsActual.pbip` | **Open this in Power BI Desktop** |
| `powerbi/BudgetVsActual.SemanticModel/` | The data model as text (TMDL) |
| `powerbi/BudgetVsActual.Report/` | The report pages as text (PBIR) |

---

## Part 8. Words to know (glossary)

| Word | Simple meaning |
|---|---|
| **Budget** | The sales the company planned before the year started |
| **Actual** | The sales that really happened |
| **Variance** | Actual minus budget |
| **Favourable / unfavourable** | For sales: above budget is favourable (good), below is unfavourable |
| **FY (fiscal year)** | The company's financial year. Here April to March, so FY 2025-26 = Apr 2025 to Mar 2026 |
| **YTD** | Year-to-date: from the start of the fiscal year until now |
| **MTD** | Month-to-date: from the 1st of the month until now |
| **SPLY** | Same Period Last Year |
| **YoY** | Year-over-Year growth |
| **Closed month** | A month that is finished and whose numbers are final |
| **MIS** | Management Information System: regular reports for managers |
| **Fact table** | A table of events with numbers (sales lines, budget amounts) |
| **Dimension table** | A table you filter or group by (date, product, region) |
| **Star schema** | Facts in the middle, dimensions around them |
| **Grain** | What one row of a table represents |
| **DAX** | Power BI's formula language for measures |
| **Measure** | A calculation that changes with the filters (e.g. Variance %) |
| **RLS** | Row-level security: each user sees only their allowed rows |
| **Drill down** | Going from a summary (region) to more detail (country, category) |
| **Waterfall chart** | Shows how each part adds to or takes away from a total |
| **Seasonality** | The normal pattern of sales across months |
| **PBIP / TMDL / PBIR** | Power BI's text-based project format: model (TMDL) and report (PBIR) |

---

## Part 9. Limits (say these honestly)

- The data is **synthetic** sample data, and the **budget is built by me**. The findings describe the sample, not a real company.
- The sample data swings a lot from year to year. I did **not** adjust the budget to hide that, so some years show very large variances.
- There is **no live online link**. Publishing to the Power BI service needs a work or school account, and public web links don't support security roles. That's why the PDF and screenshots are the shareable versions.
- Matrix numbers follow the Windows region setting, so on an Indian-English PC they show Indian digit grouping.

---

*Data: Contoso Data Generator V2 by SQLBI, MIT licence. Built by Ragavan K.*
