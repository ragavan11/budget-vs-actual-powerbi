"""Generate the Power BI semantic model as TMDL text files.

Usage:  py scripts/generate_model.py
Writes: powerbi/BudgetVsActual.SemanticModel/definition.pbism
        powerbi/BudgetVsActual.SemanticModel/definition/*.tmdl  (tables, relationships, roles)

The model: 7 tables (star schema), 8 relationships, a DAX Date table on an
April-March fiscal year, all measures (in the hidden _Measures table) and
4 regional row-level-security roles. Data is imported from the CSV files
under the folder in the DataFolder parameter.

Files are written as UTF-8 without BOM, with CRLF line endings and tab
indentation, the way Power BI Desktop writes them.
"""
import shutil
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = ROOT / "powerbi" / "BudgetVsActual.SemanticModel"
DEF_DIR = MODEL_DIR / "definition"
DATA_FOLDER = str(ROOT / "data") + "\\"
NS = uuid.UUID("6f1c6c2e-6f43-4b8e-9a59-2f0f3b0c0a01")


def tag(name):
    """Stable lineage tag, so regenerating the model doesn't change every file."""
    return str(uuid.uuid5(NS, name))


def tmdl(text):
    """Convert 4-space indentation to tabs and normalise line endings."""
    lines = []
    for line in text.strip("\n").split("\n"):
        stripped = line.lstrip(" ")
        n = (len(line) - len(stripped)) // 4
        rest = line[n * 4:]
        lines.append("\t" * n + rest)
    return "\r\n".join(lines) + "\r\n"


def write(rel_path, text):
    path = DEF_DIR / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(tmdl(text).encode("utf-8"))


# ---------------------------------------------------------------- columns
def column(table, name, data_type, source=None, hidden=False, fmt=None,
           sort_by=None, summarize="none", calculated_table=False, extra=()):
    lines = [f"    column {q(name)}",
             f"        dataType: {data_type}"]
    if fmt:
        lines.append(f"        formatString: {fmt}")
    if hidden:
        lines.append("        isHidden")
    lines.append(f"        lineageTag: {tag(table + '.' + name)}")
    lines.append(f"        summarizeBy: {summarize}")
    if calculated_table:
        lines.append("        isNameInferred")
        lines.append(f"        sourceColumn: [{name}]")
    else:
        lines.append(f"        sourceColumn: {source or name}")
    if sort_by:
        lines.append(f"        sortByColumn: {q(sort_by)}")
    lines.extend(f"        {e}" for e in extra)
    lines.append("")
    return "\n".join(lines)


def q(name):
    return f"'{name}'" if any(c in name for c in " -&,") else name


def m_csv_partition(table, file_rel, types, select=None, renames=None):
    """Power Query (M) that reads one CSV from DataFolder and sets column types."""
    type_list = ", ".join(f'{{"{c}", {t}}}' for c, t in types)
    steps = [
        f'Source = Csv.Document(File.Contents(DataFolder & "{file_rel}"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),',
        "Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),",
    ]
    last = "Promoted"
    if select:
        cols = ", ".join(f'"{c}"' for c in select)
        steps.append(f"Selected = Table.SelectColumns({last}, {{{cols}}}),")
        last = "Selected"
    steps.append(f'Typed = Table.TransformColumnTypes({last}, {{{type_list}}}, "en-US"){"," if renames else ""}')
    last = "Typed"
    if renames:
        pairs = ", ".join(f'{{"{a}", "{b}"}}' for a, b in renames)
        steps.append(f"Renamed = Table.RenameColumns({last}, {{{pairs}}})")
        last = "Renamed"
    body = "\n".join(f"                    {s}" for s in steps)
    return f"""
    partition {q(table)} = m
        mode: import
        source =
                let
{body}
                in
                    {last}

    annotation PBI_ResultType = Table
"""


def table(name, columns, partition, extra_props=(), hidden=False):
    head = [f"table {q(name)}"]
    if hidden:
        head.append("    isHidden")
    head.extend(f"    {p}" for p in extra_props)
    head.append(f"    lineageTag: {tag(name)}")
    head.append("")
    return "\n".join(head) + "\n" + "\n".join(columns) + partition


# ---------------------------------------------------------------- tables
def sales():
    T = "Sales"
    cols = [
        column(T, "OrderKey", "int64", hidden=True, fmt="0"),
        column(T, "LineNumber", "int64", hidden=True, fmt="0"),
        column(T, "OrderDate", "dateTime", hidden=True, fmt="dd mmm yyyy",
               extra=["annotation UnderlyingDateTimeDataType = Date"]),
        column(T, "StoreKey", "int64", hidden=True, fmt="0"),
        column(T, "ProductKey", "int64", hidden=True, fmt="0"),
        column(T, "Quantity", "int64", hidden=True, fmt="0"),
        column(T, "UnitPrice", "double", hidden=True),
        column(T, "NetPrice", "double", hidden=True),
        column(T, "UnitCost", "double", hidden=True),
    ]
    types = [("OrderKey", "Int64.Type"), ("LineNumber", "Int64.Type"), ("OrderDate", "type date"),
             ("StoreKey", "Int64.Type"), ("ProductKey", "Int64.Type"), ("Quantity", "Int64.Type"),
             ("UnitPrice", "type number"), ("NetPrice", "type number"), ("UnitCost", "type number")]
    part = m_csv_partition(T, "raw\\sales.csv", types, select=[c for c, _ in types])
    return table(T, cols, part)


def product():
    T = "Product"
    cols = [
        column(T, "ProductKey", "int64", hidden=True, fmt="0"),
        column(T, "Product", "string", source="Product"),
        column(T, "Brand", "string"),
        column(T, "Manufacturer", "string"),
        column(T, "Subcategory", "string"),
        column(T, "CategoryKey", "int64", hidden=True, fmt="0"),
        column(T, "CategoryName", "string", hidden=True),
    ]
    types = [("ProductKey", "Int64.Type"), ("ProductName", "type text"), ("Brand", "type text"),
             ("Manufacturer", "type text"), ("SubCategoryName", "type text"),
             ("CategoryKey", "Int64.Type"), ("CategoryName", "type text")]
    part = m_csv_partition(T, "raw\\product.csv", types, select=[c for c, _ in types],
                           renames=[("ProductName", "Product"), ("SubCategoryName", "Subcategory")])
    return table(T, cols, part)


def store():
    T = "Store"
    cols = [
        column(T, "StoreKey", "int64", hidden=True, fmt="0"),
        column(T, "Store", "string"),
        column(T, "State", "string"),
        column(T, "Status", "string"),
        column(T, "CountryCode", "string", hidden=True),
    ]
    types = [("StoreKey", "Int64.Type"), ("Description", "type text"), ("State", "type text"),
             ("Status", "type text"), ("CountryCode", "type text")]
    part = m_csv_partition(T, "raw\\store.csv", types, select=[c for c, _ in types],
                           renames=[("Description", "Store")])
    return table(T, cols, part)


def geography():
    T = "Geography"
    cols = [
        column(T, "CountryCode", "string", hidden=True),
        column(T, "Country", "string"),
        column(T, "Region", "string", sort_by="RegionSort"),
        column(T, "RegionSort", "int64", hidden=True, fmt="0"),
    ]
    types = [("CountryCode", "type text"), ("Country", "type text"), ("Region", "type text"),
             ("RegionSort", "Int64.Type")]
    part = m_csv_partition(T, "assumptions\\geography.csv", types)
    return table(T, cols, part)


def category():
    T = "Category"
    cols = [
        column(T, "CategoryKey", "int64", hidden=True, fmt="0"),
        column(T, "Category", "string", sort_by="CategoryKey"),
    ]
    types = [("CategoryKey", "Int64.Type"), ("Category", "type text")]
    part = m_csv_partition(T, "processed\\category.csv", types)
    return table(T, cols, part)


def budget():
    T = "Budget"
    cols = [
        column(T, "MonthStart", "dateTime", hidden=True, fmt="mmm yyyy",
               extra=["annotation UnderlyingDateTimeDataType = Date"]),
        column(T, "FiscalYearNo", "int64", hidden=True, fmt="0"),
        column(T, "FiscalMonthNo", "int64", hidden=True, fmt="0"),
        column(T, "CountryCode", "string", hidden=True),
        column(T, "CategoryKey", "int64", hidden=True, fmt="0"),
        column(T, "BaseAmount", "double", hidden=True),
        column(T, "GrowthPct", "double", hidden=True, fmt="0.0%"),
        column(T, "SeasonalityPct", "double", hidden=True, fmt="0.00%"),
        column(T, "BudgetAmount", "double", hidden=True),
    ]
    types = [("MonthStart", "type date"), ("FiscalYearNo", "Int64.Type"), ("FiscalMonthNo", "Int64.Type"),
             ("CountryCode", "type text"), ("CategoryKey", "Int64.Type"), ("BaseAmount", "type number"),
             ("GrowthPct", "type number"), ("SeasonalityPct", "type number"), ("BudgetAmount", "type number")]
    part = m_csv_partition(T, "processed\\budget.csv", types)
    return table(T, cols, part)


DATE_DAX = """
VAR FirstSale = MIN ( Sales[OrderDate] )
VAR LastSale = MAX ( Sales[OrderDate] )
VAR StartFY = IF ( MONTH ( FirstSale ) >= 4, YEAR ( FirstSale ), YEAR ( FirstSale ) - 1 )
VAR EndFY = IF ( MONTH ( LastSale ) >= 4, YEAR ( LastSale ), YEAR ( LastSale ) - 1 )
VAR Base =
    ADDCOLUMNS (
        CALENDAR ( DATE ( StartFY, 4, 1 ), DATE ( EndFY + 1, 3, 31 ) ),
        "Year", YEAR ( [Date] ),
        "Month No", MONTH ( [Date] ),
        "Month", FORMAT ( [Date], "MMM" ),
        "Year Month No", YEAR ( [Date] ) * 100 + MONTH ( [Date] ),
        "Year Month", FORMAT ( [Date], "MMM yyyy" ),
        "Month Start", EOMONTH ( [Date], -1 ) + 1,
        "Fiscal Year No", IF ( MONTH ( [Date] ) >= 4, YEAR ( [Date] ) + 1, YEAR ( [Date] ) ),
        "Fiscal Month No", MOD ( MONTH ( [Date] ) - 4, 12 ) + 1,
        "Is Closed Month", EOMONTH ( [Date], 0 ) <= LastSale
    )
RETURN
    ADDCOLUMNS (
        Base,
        "Fiscal Year", "FY " & ( [Fiscal Year No] - 1 ) & "-" & RIGHT ( [Fiscal Year No], 2 ),
        "Fiscal Quarter", "Q" & ROUNDUP ( [Fiscal Month No] / 3, 0 )
    )
"""


def indent_expr(expr, level):
    pad = "    " * level
    return "\n".join(pad + line if line.strip() else "" for line in expr.strip("\n").split("\n"))


def date_table():
    T = "Date"
    c = lambda *a, **k: column(T, *a, calculated_table=True, **k)
    cols = [
        c("Date", "dateTime", fmt="dd mmm yyyy", extra=["isKey"]),
        c("Year", "int64", fmt="0", hidden=True),
        c("Month No", "int64", fmt="0", hidden=True),
        c("Month", "string", sort_by="Fiscal Month No"),
        c("Year Month No", "int64", fmt="0", hidden=True),
        c("Year Month", "string", sort_by="Year Month No"),
        c("Month Start", "dateTime", fmt="mmm yyyy", hidden=True),
        c("Fiscal Year No", "int64", fmt="0", hidden=True),
        c("Fiscal Month No", "int64", fmt="0", hidden=True),
        c("Is Closed Month", "boolean"),
        c("Fiscal Year", "string", sort_by="Fiscal Year No"),
        c("Fiscal Quarter", "string"),
    ]
    part = f"""
    partition Date = calculated
        mode: import
        source =
{indent_expr(DATE_DAX, 4)}

    annotation PBI_Id = {tag('Date.partition').replace('-', '')}
"""
    return table(T, cols, part, extra_props=["dataCategory: Time"])


# ---------------------------------------------------------------- measures
MONEY = r"\$#,0;-\$#,0;\$#,0"
MONEY_SIGNED = r"+\$#,0;-\$#,0;\$#,0"
PCT = "0.0%;-0.0%;0.0%"
PCT_SIGNED = "+0.0%;-0.0%;0.0%"

MEASURES = [
    # name, folder, format, hidden, DAX, description
    ("Actual Sales", "1 Base", MONEY, False,
     "SUMX ( Sales, Sales[Quantity] * Sales[NetPrice] )",
     "Revenue after discounts: units x net price (USD)."),
    ("Budget Raw", "1 Base", MONEY, True,
     "SUM ( Budget[BudgetAmount] )",
     "Stored budget without any grain check. Used only inside other measures."),
    ("_Budget Grain OK", "1 Base", None, True, """
VAR DaysInContext = COUNTROWS ( 'Date' )
VAR DaysInSelectedMonths =
    CALCULATE ( COUNTROWS ( 'Date' ), ALL ( 'Date' ), VALUES ( 'Date'[Year Month No] ) )
RETURN
    DaysInContext = DaysInSelectedMonths
        && NOT ISFILTERED ( 'Product' )
        && NOT ISFILTERED ( 'Store' )
""", "TRUE when the cell covers whole months and is not split by product or store, i.e. the budget is meaningful."),
    ("Budget", "1 Base", MONEY, False,
     "IF ( [_Budget Grain OK], [Budget Raw] )",
     "Budget, blank below its grain (single product, store or day)."),
    ("Variance", "2 Variance", MONEY_SIGNED, False,
     "IF ( NOT ISBLANK ( [Budget] ), [Actual Sales] - [Budget] )",
     "Actual minus budget. Positive = ahead of budget (favourable for revenue)."),
    ("Variance %", "2 Variance", PCT_SIGNED, False,
     "DIVIDE ( [Variance], [Budget] )",
     "Variance as a share of budget."),
    ("Achievement %", "2 Variance", PCT, False,
     "DIVIDE ( [Actual Sales], [Budget] )",
     "Actual as a percentage of budget."),
    ("Variance Colour", "2 Variance", None, True, """
SWITCH (
    TRUE (),
    ISBLANK ( [Variance %] ), BLANK (),
    [Variance %] >= 0, "#1B7F3B",
    [Variance %] >= -0.05, "#B7791F",
    "#B42318"
)
""", "Green = on/above budget, amber = up to 5% short, red = more than 5% short."),
    ("Actual YTD", "3 Time intelligence", MONEY, False,
     "CALCULATE ( [Actual Sales], DATESYTD ( 'Date'[Date], \"3-31\" ) )",
     "Fiscal year-to-date actual (year starts 1 April)."),
    ("Budget YTD", "3 Time intelligence", MONEY, False,
     "IF ( [_Budget Grain OK], CALCULATE ( [Budget Raw], DATESYTD ( 'Date'[Date], \"3-31\" ) ) )",
     "Fiscal year-to-date budget."),
    ("Variance YTD", "3 Time intelligence", MONEY_SIGNED, False,
     "IF ( NOT ISBLANK ( [Budget YTD] ), [Actual YTD] - [Budget YTD] )",
     "Year-to-date actual minus year-to-date budget."),
    ("Variance YTD %", "3 Time intelligence", PCT_SIGNED, False,
     "DIVIDE ( [Variance YTD], [Budget YTD] )",
     "Year-to-date variance as a share of year-to-date budget."),
    ("Actual MTD", "3 Time intelligence", MONEY, False,
     "CALCULATE ( [Actual Sales], DATESMTD ( 'Date'[Date] ) )",
     "Month-to-date actual up to the last date in context."),
    ("Budget MTD (pro-rated)", "3 Time intelligence", MONEY, False, """
VAR LastDay = MAX ( 'Date'[Date] )
VAR MonthStart = EOMONTH ( LastDay, -1 ) + 1
VAR MonthBudget = CALCULATE ( [Budget Raw], 'Date'[Date] = MonthStart )
RETURN
    IF (
        NOT ISFILTERED ( 'Product' ) && NOT ISFILTERED ( 'Store' ),
        MonthBudget * DAY ( LastDay ) / DAY ( EOMONTH ( LastDay, 0 ) )
    )
""", "The month's budget x days elapsed / days in month."),
    ("Actual SPLY", "3 Time intelligence", MONEY, False,
     "CALCULATE ( [Actual Sales], SAMEPERIODLASTYEAR ( 'Date'[Date] ) )",
     "Actual for the same period last year."),
    ("YoY %", "3 Time intelligence", PCT_SIGNED, False,
     "DIVIDE ( [Actual Sales] - [Actual SPLY], [Actual SPLY] )",
     "Growth versus the same period last year."),
    ("Actual PY YTD", "3 Time intelligence", MONEY, False,
     "CALCULATE ( [Actual YTD], SAMEPERIODLASTYEAR ( 'Date'[Date] ) )",
     "Last year's year-to-date actual."),
    ("YoY YTD %", "3 Time intelligence", PCT_SIGNED, False,
     "DIVIDE ( [Actual YTD] - [Actual PY YTD], [Actual PY YTD] )",
     "Year-to-date growth versus last year's year-to-date."),
    ("Gross Margin %", "4 Other", PCT, False,
     "DIVIDE ( [Actual Sales] - SUMX ( Sales, Sales[Quantity] * Sales[UnitCost] ), [Actual Sales] )",
     "Share of sales left after product cost (actual only)."),
    ("Orders", "4 Other", "#,0", False,
     "DISTINCTCOUNT ( Sales[OrderKey] )",
     "Number of distinct orders."),
    ("Last Sales Date", "4 Other", "dd mmm yyyy", False,
     "CALCULATE ( MAX ( Sales[OrderDate] ), REMOVEFILTERS () )",
     "Data as-of date."),
    ("Report Title", "4 Other", None, False, """
"Budget vs Actual · "
    & SELECTEDVALUE ( 'Date'[Fiscal Year], "All years" )
    & " · "
    & IF (
        ISFILTERED ( Geography[Region] ),
        CONCATENATEX ( VALUES ( Geography[Region] ), Geography[Region], ", " ),
        "All regions"
    )
""", "Dynamic page title."),
    ("Data Note", "4 Other", None, False,
     "\"Data as of \" & FORMAT ( [Last Sales Date], \"d mmm yyyy\" ) & \" · closed months only · USD\"",
     "Subtitle text for each page."),
]


def measures_table():
    T = "_Measures"
    out = [f"table {T}", f"    lineageTag: {tag(T)}", ""]
    for name, folder, fmt, hidden, dax, desc in MEASURES:
        out.append(f"    /// {desc}")
        if "\n" in dax.strip():
            out.append(f"    measure {q(name)} =")
            out.append(indent_expr(dax, 3))
        else:
            out.append(f"    measure {q(name)} = {dax}")
        if fmt:
            out.append(f"        formatString: {fmt}")
        if hidden:
            out.append("        isHidden")
        out.append(f"        displayFolder: {folder}")
        out.append(f"        lineageTag: {tag('measure.' + name)}")
        out.append("")
    out.append(column(T, "Value", "int64", hidden=True, fmt="0", calculated_table=True))
    out.append(f"""
    partition {T} = calculated
        mode: import
        source = ROW ( "Value", 0 )
""")
    return "\n".join(out)


# ---------------------------------------------------------------- model files
RELATIONSHIPS = [
    ("Sales", "OrderDate", "Date", "Date"),
    ("Sales", "ProductKey", "Product", "ProductKey"),
    ("Sales", "StoreKey", "Store", "StoreKey"),
    ("Product", "CategoryKey", "Category", "CategoryKey"),
    ("Store", "CountryCode", "Geography", "CountryCode"),
    ("Budget", "MonthStart", "Date", "Date"),
    ("Budget", "CategoryKey", "Category", "CategoryKey"),
    ("Budget", "CountryCode", "Geography", "CountryCode"),
]

ROLES = {
    "RM_NorthAmerica": "North America",
    "RM_Europe": "Europe",
    "RM_AsiaPacific": "Asia-Pacific",
    "RM_Online": "Online",
}

TABLES = {
    "Sales": sales, "Budget": budget, "Date": date_table, "Product": product,
    "Store": store, "Category": category, "Geography": geography, "_Measures": measures_table,
}


def main():
    if DEF_DIR.exists():
        shutil.rmtree(DEF_DIR)
    bim = MODEL_DIR / "model.bim"
    if bim.exists():
        bim.unlink()
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    (MODEL_DIR / "definition.pbism").write_text(
        '{\r\n  "version": "4.2",\r\n  "settings": {}\r\n}\r\n', encoding="utf-8")

    write("database.tmdl", """
database
    compatibilityLevel: 1600
""")
    query_order = '["DataFolder","Sales","Budget","Product","Store","Category","Geography"]'
    write("model.tmdl", "\n".join([
        "model Model",
        "    culture: en-US",
        "    defaultPowerBIDataSourceVersion: powerBI_V3",
        "    sourceQueryCulture: en-US",
        "    dataAccessOptions",
        "        legacyRedirects",
        "        returnErrorValuesAsNull",
        "",
        f"    annotation PBI_QueryOrder = {query_order}",
        "",
        "    annotation __PBI_TimeIntelligenceEnabled = 0",
        "",
        *[f"ref table {q(t)}" for t in TABLES],
        "",
        *[f"ref role {r}" for r in ROLES],
    ]))
    write("expressions.tmdl", f"""
/// Folder that holds raw\\, processed\\ and assumptions\\ (must end with a backslash)
expression DataFolder = "{DATA_FOLDER}" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]
    lineageTag: {tag('DataFolder')}

    annotation PBI_ResultType = Text
""")
    rel_lines = []
    for f_t, f_c, t_t, t_c in RELATIONSHIPS:
        rel_lines += [f"relationship {tag(f'rel.{f_t}.{f_c}.{t_t}')}",
                      f"    fromColumn: {q(f_t)}.{q(f_c)}",
                      f"    toColumn: {q(t_t)}.{q(t_c)}", ""]
    write("relationships.tmdl", "\n".join(rel_lines))
    for name, fn in TABLES.items():
        write(f"tables/{name}.tmdl", fn())
    for role, region in ROLES.items():
        write(f"roles/{role}.tmdl", f"""
role {role}
    modelPermission: read

    tablePermission Geography = [Region] = "{region}"

    annotation PBI_Id = {tag('role.' + role).replace('-', '')}
""")
    files = sorted(p.relative_to(MODEL_DIR) for p in MODEL_DIR.rglob("*") if p.is_file())
    print(f"Wrote {len(files)} files to {MODEL_DIR}")
    for f in files:
        print("  ", f)


if __name__ == "__main__":
    main()
