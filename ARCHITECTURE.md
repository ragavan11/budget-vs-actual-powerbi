# Power BI budget analysis

The main flow begins with contoso csv files. The next stage handles sql budget and semantic model. The output is power bi and saved results.

~~~mermaid
flowchart TD
    A["Contoso CSV files"] --> B["SQL budget and semantic model"]
    B --> C["Power BI and saved results"]
~~~

## Walkthrough

Run configure_data.py after preparing data. Refresh Desktop and follow docs/VERIFICATION.md to check filters and regional visibility.

## Verification

All 300 saved figures matched SQL. The setup test covers missing input files and repeatable path changes. Desktop refresh requires Windows.
