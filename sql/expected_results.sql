-- =====================================================================
-- Independent "expected results" for reconciling the Power BI report.
-- Builds a view of monthly facts (Actual, Budget, Prior-year actual) at
-- Month x Country x Category, limited to CLOSED months only, the same
-- rule the report pages use (Is Closed Month = TRUE).
-- verify.py aggregates this view by fiscal year, region and category.
-- =====================================================================
DROP VIEW IF EXISTS closed_facts;

CREATE VIEW closed_facts AS
WITH last_sale AS (
    SELECT MAX(OrderDate) AS d FROM sales
),
closed_until AS (     -- start of the last fully finished month
    SELECT CASE WHEN strftime('%d', date(d, '+1 day')) = '01'
                THEN date(d, 'start of month')
                ELSE date(d, 'start of month', '-1 month') END AS ms
    FROM last_sale
),
actual_month AS (
    SELECT date(s.OrderDate, 'start of month') AS ms,
           st.CountryCode, p.CategoryKey,
           SUM(s.Quantity * s.NetPrice)        AS amount
    FROM sales s
    JOIN store st  ON st.StoreKey  = s.StoreKey
    JOIN product p ON p.ProductKey = s.ProductKey
    GROUP BY 1, 2, 3
),
facts AS (
    SELECT ms, CountryCode, CategoryKey, amount AS actual, 0 AS budget, 0 AS actual_py
    FROM actual_month
    UNION ALL
    SELECT MonthStart, CountryCode, CategoryKey, 0, BudgetAmount, 0
    FROM budget
    UNION ALL                                   -- last year's actual, moved forward 12 months
    SELECT date(ms, '+1 year'), CountryCode, CategoryKey, 0, 0, amount
    FROM actual_month
)
SELECT f.ms                                              AS MonthStart,
       CASE WHEN CAST(substr(f.ms, 6, 2) AS INTEGER) >= 4
            THEN CAST(substr(f.ms, 1, 4) AS INTEGER) + 1
            ELSE CAST(substr(f.ms, 1, 4) AS INTEGER) END AS FiscalYearNo,
       g.Region, f.CountryCode, c.Category,
       f.actual AS Actual, f.budget AS Budget, f.actual_py AS ActualPY
FROM facts f
JOIN geography g ON g.CountryCode = f.CountryCode
JOIN (SELECT DISTINCT CategoryKey, CategoryName AS Category FROM product) c
     ON c.CategoryKey = f.CategoryKey
WHERE f.ms <= (SELECT ms FROM closed_until);
