# Build guide: rebuild the data and open the report

This guide takes a fresh copy of the repository to a working Power BI report. It takes about 15 minutes. Run every command from the project folder in PowerShell.

## What you need

| Item | Notes |
|---|---|
| Windows 10 or 11 | `tar` is built into Windows and opens the `.7z` file |
| [Power BI Desktop](https://apps.microsoft.com/detail/9ntxr16hnw1t) | Free, from the Microsoft Store. No sign-in needed. Built and tested with version 2.160 |
| Python 3.10 or later | Standard library only, no `pip install` |

## 1. Download the data (9.79 MB)

The raw data is not in git. Download **`csv-100k.7z`** from the SQLBI release page:
<https://github.com/sql-bi/Contoso-Data-Generator-V2-Data/releases/tag/ready-to-use-data>

Save it in `data\raw\`, then extract it there:

```powershell
tar -xf data\raw\csv-100k.7z -C data\raw
```

`data\raw\` should now contain `sales.csv`, `product.csv`, `store.csv` and a few files this project doesn't use.

## 2. Build the working database and the budget

```powershell
py scripts\build_budget.py
```

This step:

1. loads `sales.csv`, `product.csv` and `store.csv` into `data\work\contoso.sqlite`;
2. runs `sql\budget.sql` to build the budget;
3. writes `data\processed\budget.csv` (6,912 rows) and `data\processed\category.csv`;
4. runs 7 data checks and stops if any fails.

To change the budget, edit `data\assumptions\budget_assumptions.csv` (growth rate per region and category) or `data\assumptions\geography.csv` (which country belongs to which region), then run it again.

## 3. Compute the expected results (for verification)

```powershell
py scripts\verify.py
```

This writes `data\processed\expected_results.csv` and prints the company and region tables.

## 4. Open the report in Power BI Desktop

1. Open `powerbi\BudgetVsActual.pbip` (double-click, or **File → Open** in Power BI Desktop).
2. **Point the report at your data folder.** The model reads CSVs from the `DataFolder` parameter, which is set to `D:\Ragavan\Projects\02_Budget_vs_Actual_PowerBI\data\`. If your copy is somewhere else:
   - **Home → Transform data (arrow) → Edit parameters**
   - Set **DataFolder** to your project's `data\` folder. Keep the trailing `\`.
   - Click **OK**, then **Apply changes**.
3. **Home → Refresh.** This loads about 224,000 sales rows and the budget.
4. The report opens on **Executive Summary** for **FY 2025-26**.

The `.pbip` format stores the model and the report as text files, so every change shows up in a git diff. The data cache (`.pbi\cache.abf`) is not in git, which is why the first open needs a refresh.

## 5. Verify the numbers (optional)

Keep the report open in Power BI Desktop (and no other report), then run:

```powershell
.\scripts\query_model.ps1 -File sql\verify_queries.dax -OutCsv data\processed\pbi_results.csv
```

```powershell
py scripts\compare_results.py
```

Expected output: `Compared 50 rows x 6 figures = 300 values: ALL MATCH`. The behaviour and RLS tests are in [VERIFICATION.md](VERIFICATION.md).

## 6. Test row-level security in Desktop

**Modeling → View as →** tick **RM_Europe → OK**. Every page now shows only Europe. Click **Stop viewing** to return to the full view.

## 7. Export the PDF

1. Make sure **View as** is off and the slicers show the view you want (the report opens on FY 2025-26, all regions).
2. **File → Export → Export to PDF.** Desktop builds the PDF and opens it.
3. Save it as `docs\BudgetVsActual_Dashboard.pdf`.

The PDF has one page per report page (6 pages) and needs no sign-in.

---

## Regenerating the model and report from scripts (advanced)

The semantic model and report were written as text by two scripts. You only need them to change the model or the layout in code.

```powershell
py scripts\generate_model.py
```

```powershell
py scripts\generate_report.py
```

- **Close the report in Power BI Desktop first**, or use the **Apply external changes** banner that Desktop shows when the files change on disk.
- `generate_model.py` **deletes and rewrites** `powerbi\BudgetVsActual.SemanticModel\definition\`. Desktop adds a few files of its own on save (for example `cultures\en-US.tmdl` and `diagramLayout.json`), and it recreates them the next time you save.
- `generate_report.py` rewrites `powerbi\BudgetVsActual.Report\`. Any visual change made by hand in Desktop is lost, so make lasting layout changes in the script.
- After regenerating the model, refresh the data again (step 4).

## Troubleshooting

| Problem | Fix |
|---|---|
| Refresh fails with "could not find file … sales.csv" | `DataFolder` points to the wrong place (step 4.2), or step 1 was skipped |
| Budget visuals are empty | `data\processed\budget.csv` is missing. Run step 2 |
| `query_model.ps1` says no model was found | Open the report in Power BI Desktop first |
| `query_model.ps1` returns another report's numbers | It connects to the most recently opened report. Close the other one |
| Numbers show as `$2,14,35,284` | That's Windows' English (India) digit grouping. Change the region format in Windows settings to see `$21,435,284` |
