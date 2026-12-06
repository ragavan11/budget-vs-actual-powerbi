"""Generate the Power BI report (PBIR format) and the .pbip project file.

Usage:  py scripts/generate_report.py
Writes: powerbi/BudgetVsActual.pbip
        powerbi/BudgetVsActual.Report/ (definition.pbir + definition/ pages and visuals)

PBIR is Power BI's documented text format for reports (JSON files, one per
page and per visual). Writing it as code means the dashboard layout can be
reviewed in Git and regenerated. Fine formatting can still be done in
Power BI Desktop afterwards; Desktop saves back into the same files.

Layout: 1280 x 720 pages. Every page carries a page-level filter
Date[Is Closed Month] = True (monthly MIS reports show closed months only).
"""
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PBI = ROOT / "powerbi"
REPORT = PBI / "BudgetVsActual.Report"
DEF = REPORT / "definition"
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition"

DEFAULT_FY = "FY 2025-26"   # latest fiscal year in the data (Apr-Dec 2025 closed)
GREEN, AMBER, RED = "#1B7F3B", "#B7791F", "#B42318"
ACCENT, GREY, INK = "#1F4E79", "#9AA5B1", "#1F2933"


# ------------------------------------------------------------ field helpers
def measure(name):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": name}}


def col(table, name):
    return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": name}}


def proj(field, display=None):
    kind = "Measure" if "Measure" in field else "Column"
    ent = field[kind]["Expression"]["SourceRef"]["Entity"]
    prop = field[kind]["Property"]
    p = {"field": field, "queryRef": f"{ent}.{prop}", "nativeQueryRef": prop}
    if display:
        p["displayName"] = display
    return p


def lit(v):
    if isinstance(v, bool):
        s = "true" if v else "false"
    elif isinstance(v, (int, float)):
        s = f"{v}D"
    else:
        s = "'" + str(v).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": s}}}


def color(hex_):
    return {"solid": {"color": lit(hex_)}}


def in_filter(table, column, value):
    """Filter definition 'table[column] IN {value}' (value is a literal: str or bool)."""
    return {
        "Version": 2,
        "From": [{"Name": "t", "Entity": table, "Type": 0}],
        "Where": [{"Condition": {"In": {
            "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": column}}],
            "Values": [[{"Literal": {"Value": lit(value)["expr"]["Literal"]["Value"]}}]]}}}],
    }


TABLE_FONTS = {name: [{"properties": {"fontSize": lit(11)}}]
               for name in ("columnHeaders", "rowHeaders", "values")}


def title(text, size=12):
    return {"title": [{"properties": {"show": lit(True), "text": lit(text),
                                      "fontSize": lit(size), "bold": lit(True),
                                      "fontColor": color(INK)}}]}


def no_title():
    return {"title": [{"properties": {"show": lit(False)}}]}


# ------------------------------------------------------------ visuals
class Page:
    def __init__(self, name, display, hidden=False):
        self.name, self.display, self.hidden = name, display, hidden
        self.visuals = []
        self.z = 0

    def add(self, vid, vtype, x, y, w, h, roles=None, objects=None, container=None,
            sort=None, drill=True, sync_group=None):
        self.z += 1000
        visual = {"visualType": vtype, "drillFilterOtherVisuals": drill}
        if sync_group:
            visual["syncGroup"] = {"groupName": sync_group, "fieldChanges": True, "filterChanges": True}
        if roles:
            query = {"queryState": {r: {"projections": ps} for r, ps in roles.items()}}
            if sort:
                query["sortDefinition"] = {"sort": [{"field": f, "direction": d} for f, d in sort],
                                           "isDefaultSort": False}
            visual["query"] = query
        if objects:
            visual["objects"] = objects
        if container:
            visual["visualContainerObjects"] = container
        self.visuals.append({
            "$schema": f"{SCHEMA}/visualContainer/2.4.0/schema.json",
            "name": vid,
            "position": {"x": x, "y": y, "z": self.z, "width": w, "height": h, "tabOrder": self.z},
            "visual": visual,
        })


def header(page):
    """Dynamic title + data note + the three standard slicers."""
    page.add(f"{page.name}_title", "card", 16, 8, 760, 52,
             roles={"Values": [proj(measure("Report Title"))]},
             objects={"labels": [{"properties": {"fontSize": lit(20), "color": color(ACCENT)}}],
                      "categoryLabels": [{"properties": {"show": lit(False)}}]},
             container=no_title())
    page.add(f"{page.name}_note", "card", 16, 52, 760, 30,
             roles={"Values": [proj(measure("Data Note"))]},
             objects={"labels": [{"properties": {"fontSize": lit(10), "color": color(GREY)}}],
                      "categoryLabels": [{"properties": {"show": lit(False)}}]},
             container=no_title())
    for i, (tbl, c, label) in enumerate([("Date", "Fiscal Year", "Fiscal year"),
                                          ("Geography", "Region", "Region"),
                                          ("Category", "Category", "Category")]):
        # The visual title already names the slicer, so hide the slicer's own header
        # (with both shown, the dropdown box is pushed down and clipped).
        objects = {"data": [{"properties": {"mode": lit("Dropdown")}}],
                   "header": [{"properties": {"show": lit(False)}}]}
        if c == "Fiscal Year":   # open on the latest fiscal year, single selection
            objects["general"] = [{"properties": {"filter": {"filter": in_filter(tbl, c, DEFAULT_FY)}}}]
            objects["selection"] = [{"properties": {"strictSingleSelect": lit(True)}}]
        page.add(f"{page.name}_slicer{i}", "slicer", 800 + i * 160, 10, 150, 62,
                 roles={"Values": [proj(col(tbl, c))]},
                 objects=objects, container=title(label, 10), sync_group=label)


def kpi(page, vid, x, y, m, label):
    page.add(vid, "card", x, y, 300, 110,
             roles={"Values": [proj(measure(m), label)]},
             objects={"labels": [{"properties": {"fontSize": lit(26), "color": color(INK)}}],
                      "categoryLabels": [{"properties": {"show": lit(True), "fontSize": lit(11)}}]},
             container={"background": [{"properties": {"show": lit(True), "color": color("#F5F7FA")}}],
                        "border": [{"properties": {"show": lit(True), "color": color("#D9E2EC")}}]})


def variance_colour_objects(metadata):
    """Background of a column driven by the Variance Colour measure (field value rule)."""
    return [{"properties": {"backColor": {"solid": {"color": {"expr": measure("Variance Colour")}}},
                            "fontColor": color("#FFFFFF")},
             "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}],
                          "metadata": metadata}}]


# ------------------------------------------------------------ pages
def page_summary():
    p = Page("p1summary", "Executive Summary")
    header(p)
    kpi(p, "k1", 16, 96, "Actual YTD", "Actual YTD")
    kpi(p, "k2", 332, 96, "Budget YTD", "Budget YTD")
    kpi(p, "k3", 648, 96, "Variance YTD %", "Variance vs budget (YTD)")
    kpi(p, "k4", 964, 96, "YoY YTD %", "Growth vs last year (YTD)")
    p.add("trend", "lineClusteredColumnComboChart", 16, 222, 790, 482,
          roles={"Category": [proj(col("Date", "Month"))],
                 "Y": [proj(measure("Actual Sales"), "Actual")],
                 "Y2": [proj(measure("Budget"), "Budget"), proj(measure("Actual SPLY"), "Last year")]},
          sort=[(col("Date", "Month"), "Ascending")],
          # The series-level fill alone colours the legend but not the columns,
          # so the visual-wide default fill (no selector) is set to the same colour.
          objects={"dataPoint": [{"properties": {"fill": color(ACCENT)}},
                                 {"properties": {"fill": color(ACCENT)},
                                  "selector": {"metadata": "_Measures.Actual Sales"}},
                                 {"properties": {"fill": color(AMBER)},
                                  "selector": {"metadata": "_Measures.Budget"}},
                                 {"properties": {"fill": color(GREY)},
                                  "selector": {"metadata": "_Measures.Actual SPLY"}}]},
          container=title("Actual vs Budget by fiscal month (columns = actual, lines = budget and last year)"))
    p.add("byregion", "clusteredBarChart", 822, 222, 442, 482,
          roles={"Category": [proj(col("Geography", "Region"))],
                 "Y": [proj(measure("Variance"), "Variance vs budget")]},
          objects={"dataPoint": [{"properties": {"fill": {"solid": {"color": {"expr": measure("Variance Colour")}}}},
                                  "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}}],
                   "labels": [{"properties": {"show": lit(True)}}]},
          container=title("Variance vs budget by region"))
    return p


def page_variance():
    p = Page("p2variance", "Variance Analysis")
    header(p)
    p.add("matrix", "pivotTable", 16, 96, 760, 608,
          roles={"Rows": [proj(col("Geography", "Region")), proj(col("Geography", "Country")),
                          proj(col("Category", "Category"))],
                 "Values": [proj(measure("Actual Sales"), "Actual"), proj(measure("Budget")),
                            proj(measure("Variance")), proj(measure("Variance %")),
                            proj(measure("YoY %"), "YoY %")]},
          objects={**TABLE_FONTS, "values": TABLE_FONTS["values"] + variance_colour_objects("_Measures.Variance %")},
          container=title("Actual vs Budget: Region > Country > Category (use + to drill down)"))
    p.add("waterfall", "waterfallChart", 792, 96, 472, 360,
          roles={"Category": [proj(col("Geography", "Region"))],
                 "Y": [proj(measure("Variance"), "Variance")]},
          objects={"sentimentColors": [{"properties": {"increaseFill": color(GREEN),
                                                       "decreaseFill": color(RED),
                                                       "totalFill": color(ACCENT)}}],
                   "labels": [{"properties": {"show": lit(True)}}]},
          container=title("Where the gap comes from: variance by region"))
    p.add("bycat", "clusteredBarChart", 792, 472, 472, 232,
          roles={"Category": [proj(col("Category", "Category"))],
                 "Y": [proj(measure("Variance %"), "Variance %")]},
          sort=[(measure("Variance %"), "Ascending")],
          objects={"dataPoint": [{"properties": {"fill": {"solid": {"color": {"expr": measure("Variance Colour")}}}},
                                  "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}}],
                   "labels": [{"properties": {"show": lit(True)}}]},
          container=title("Variance % by category (worst first)"))
    return p


def page_products():
    p = Page("p3products", "Product Drill-down")
    header(p)
    p.add("prodmatrix", "pivotTable", 16, 96, 820, 608,
          roles={"Rows": [proj(col("Geography", "Region")), proj(col("Category", "Category")),
                          proj(col("Product", "Subcategory")), proj(col("Product", "Product"))],
                 "Values": [proj(measure("Actual Sales"), "Actual"), proj(measure("Budget")),
                            proj(measure("Variance %")), proj(measure("Actual SPLY"), "Last year"),
                            proj(measure("YoY %"))]},
          objects={**TABLE_FONTS, "values": TABLE_FONTS["values"] + variance_colour_objects("_Measures.Variance %")},
          container=title("Region > Category > Subcategory > Product. Budget is set per category, "
                          "so it is blank below that level by design"))
    p.add("scatter", "scatterChart", 852, 96, 412, 380,
          roles={"Category": [proj(col("Category", "Category"))],
                 "X": [proj(measure("YoY %"), "Growth vs last year")],
                 "Y": [proj(measure("Variance %"), "Variance vs budget")]},
          objects={"categoryLabels": [{"properties": {"show": lit(True)}}]},
          container=title("Planned too high, or a real decline?"))
    p.add("topprod", "clusteredBarChart", 852, 492, 412, 212,
          roles={"Category": [proj(col("Product", "Subcategory"))],
                 "Y": [proj(measure("Actual Sales"), "Actual")]},
          sort=[(measure("Actual Sales"), "Descending")],
          objects={"dataPoint": [{"properties": {"fill": color(ACCENT)}}]},
          container=title("Actual sales by subcategory"))
    return p


def page_trend():
    p = Page("p4trend", "Monthly Trend")
    header(p)
    p.add("smallmult", "lineChart", 16, 96, 1248, 340,
          roles={"Category": [proj(col("Date", "Month"))],
                 "Y": [proj(measure("Actual Sales"), "Actual"), proj(measure("Budget"))],
                 "Rows": [proj(col("Geography", "Region"))]},
          sort=[(col("Date", "Month"), "Ascending")],
          objects={"dataPoint": [{"properties": {"fill": color(ACCENT)},
                                  "selector": {"metadata": "_Measures.Actual Sales"}},
                                 {"properties": {"fill": color(AMBER)},
                                  "selector": {"metadata": "_Measures.Budget"}}]},
          container=title("Actual vs Budget by month, one panel per region"))
    p.add("monthmatrix", "pivotTable", 16, 452, 1248, 252,
          roles={"Rows": [proj(col("Geography", "Region"))],
                 "Columns": [proj(col("Date", "Month"))],
                 "Values": [proj(measure("Variance %"))]},
          objects={**TABLE_FONTS, "values": TABLE_FONTS["values"] + variance_colour_objects("_Measures.Variance %")},
          container=title("Variance % by region and month"))
    return p


ABOUT_TEXT = (
    "ABOUT THIS REPORT\n\n"
    "Question: where and why do actual sales differ from budget?\n\n"
    "Data: Contoso Data Generator V2 sample data by SQLBI (synthetic, MIT licence), "
    "about 224,000 order lines, May 2016 to Dec 2025, in USD.\n\n"
    "Budget (constructed for this project): last fiscal year's actual sales x (1 + region growth "
    "+ category adjustment), split into months by historical seasonality. Grain: month x country x category.\n\n"
    "Fiscal year: April to March. Only closed months are shown.\n\n"
    "Colours: green = on or above budget, amber = up to 5% below, red = more than 5% below.\n\n"
    "Security: each regional manager role sees only its own region (row-level security).\n\n"
    "Built by Ragavan K."
)


COVER_PARAS = [
    ("Budget vs Actual: Finance MIS Dashboard", "28pt", True, ACCENT),
    ("Where, and why, do actual sales differ from budget? A monthly management report "
     "by region, country, product category and month, with regional access control.", "14pt", False, INK),
    ("Key findings (verified against an independent SQL calculation)", "16pt", True, INK),
    ("1.  FY 2024-25 missed budget by 34.5%: actual $30.0M vs budget $45.8M. Sales fell 29.1% "
     "versus FY 2023-24 while the budget assumed growth, and every region missed "
     "(North America worst at -42.5%).", "13pt", False, INK),
    ("2.  FY 2025-26 to date (Apr-Dec 2025) is 7.3% below budget: $21.4M vs $23.1M, and 3.2% "
     "below the same period last year.", "13pt", False, INK),
    ("3.  The gap is concentrated in Online (-20.5%, -$3.0M vs budget). Europe (+35.7%) and "
     "Asia-Pacific (+27.8%) are ahead of budget; North America is on plan (+1.3%).", "13pt", False, INK),
    ("Data: Contoso Data Generator V2 sample data by SQLBI (synthetic, MIT licence), May 2016 - Dec 2025, USD. "
     "Budget constructed for this project. Data as of 31 Dec 2025, closed months only. "
     "Built by Ragavan K with Power BI (star schema, DAX, row-level security).", "11pt", False, GREY),
]


def page_cover():
    p = Page("p0cover", "Cover")
    p.add("covertext", "textbox", 64, 48, 1152, 624,
          objects={"general": [{"properties": {"paragraphs": [
              {"textRuns": [{"value": text, "textStyle": {"fontSize": size, "color": colour,
                                                          **({"fontWeight": "bold"} if bold else {})}}]}
              for text, size, bold, colour in COVER_PARAS]}}]})
    return p


def page_about():
    p = Page("p5about", "About")
    p.add("abouttext", "textbox", 32, 24, 1100, 660,
          objects={"general": [{"properties": {"paragraphs": [
              {"textRuns": [{"value": para, "textStyle": {"fontSize": "14pt" if i else "22pt",
                                                          **({"fontWeight": "bold"} if i == 0 else {})}}]}
              for i, para in enumerate(ABOUT_TEXT.split("\n\n"))]}}]})
    return p


# ------------------------------------------------------------ write
def dump(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def closed_month_filter():
    return {"filters": [{
        "name": "closedMonthFilter",
        "field": col("Date", "Is Closed Month"),
        "type": "Categorical",
        "filter": in_filter("Date", "Is Closed Month", True),
        "howCreated": "User",
    }]}


def main():
    if REPORT.exists():
        shutil.rmtree(REPORT)
    dump(PBI / "BudgetVsActual.pbip", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0",
        "artifacts": [{"report": {"path": "BudgetVsActual.Report"}}],
        "settings": {"enableAutoRecovery": True},
    })
    dump(REPORT / "definition.pbir", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0",
        "datasetReference": {"byPath": {"path": "../BudgetVsActual.SemanticModel"}},
    })
    dump(DEF / "version.json", {"$schema": f"{SCHEMA}/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
    dump(DEF / "report.json", {
        "$schema": f"{SCHEMA}/report/3.0.0/schema.json",
        "themeCollection": {},
        "filterConfig": closed_month_filter(),
        "settings": {"useStylableVisualContainerHeader": True, "defaultDrillFilterOtherVisuals": True},
    })
    pages = [page_cover(), page_summary(), page_variance(), page_products(), page_trend(), page_about()]
    dump(DEF / "pages" / "pages.json", {
        "$schema": f"{SCHEMA}/pagesMetadata/1.0.0/schema.json",
        "pageOrder": [p.name for p in pages],
        "activePageName": pages[1].name,   # open on Executive Summary
    })
    for p in pages:
        dump(DEF / "pages" / p.name / "page.json", {
            "$schema": f"{SCHEMA}/page/2.0.0/schema.json",
            "name": p.name, "displayName": p.display, "displayOption": "FitToPage",
            "height": 720, "width": 1280,
        })
        for v in p.visuals:
            dump(DEF / "pages" / p.name / "visuals" / v["name"] / "visual.json", v)
    n = sum(len(p.visuals) for p in pages)
    print(f"Wrote {len(pages)} pages, {n} visuals to {REPORT}")


if __name__ == "__main__":
    main()
