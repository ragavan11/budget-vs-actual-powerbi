-- =====================================================================
-- Budget construction: Month x Country x Category, Indian FY (Apr-Mar)
-- =====================================================================
-- Rule: the budget for fiscal year FY uses ONLY actuals from years before FY.
--   1. Base      = actual net sales of (country, category) in FY-1
--   2. Annual    = Base x (1 + region growth % + category adjustment %)
--   3. Monthly   = Annual x seasonality share of the fiscal month
-- Seasonality = average share of annual company sales falling in each
-- fiscal month, over all COMPLETE fiscal years before FY (shares sum to 1).
--
-- Inputs : sales, product, store (raw Contoso), geography, assumptions
-- Output : one row per FiscalYear x FiscalMonth x CountryCode x CategoryKey
-- Fiscal year naming: FiscalYearNo 2025 = "FY 2024-25" = Apr 2024 - Mar 2025
-- =====================================================================

WITH sales_lines AS (            -- one row per order line, with keys we need
    SELECT st.CountryCode,
           p.CategoryKey,
           CAST(substr(s.OrderDate, 1, 4) AS INTEGER) AS cal_year,
           CAST(substr(s.OrderDate, 6, 2) AS INTEGER) AS cal_month,
           s.Quantity * s.NetPrice                    AS net_sales
    FROM sales s
    JOIN store   st ON st.StoreKey  = s.StoreKey
    JOIN product p  ON p.ProductKey = s.ProductKey
),
sales_fiscal AS (                -- add fiscal year and fiscal month (Apr = 1)
    SELECT *,
           CASE WHEN cal_month >= 4 THEN cal_year + 1 ELSE cal_year END AS fy,
           ((cal_month + 8) % 12) + 1                                   AS fm
    FROM sales_lines
),
complete_fy AS (                 -- fiscal years with sales in all 12 months
    SELECT fy
    FROM sales_fiscal
    GROUP BY fy
    HAVING COUNT(DISTINCT fm) = 12
),
annual_actual AS (               -- actual sales per FY x country x category
    SELECT fy, CountryCode, CategoryKey, SUM(net_sales) AS actual
    FROM sales_fiscal
    GROUP BY fy, CountryCode, CategoryKey
),
month_share AS (                 -- share of each fiscal month in its FY (company level)
    SELECT fy, fm,
           SUM(net_sales) / SUM(SUM(net_sales)) OVER (PARTITION BY fy) AS share
    FROM sales_fiscal
    WHERE fy IN (SELECT fy FROM complete_fy)
    GROUP BY fy, fm
),
budget_years AS (                -- a budget is built when the previous FY is complete
    SELECT fy + 1 AS budget_fy
    FROM complete_fy
),
seasonality AS (                 -- average month share over all complete FYs BEFORE the budget year
    SELECT b.budget_fy, ms.fm, AVG(ms.share) AS share
    FROM budget_years b
    JOIN month_share ms ON ms.fy < b.budget_fy
    GROUP BY b.budget_fy, ms.fm
),
growth AS (                      -- region growth + category adjustment per country x category
    SELECT g.CountryCode, c.CategoryKey,
           r.GrowthPct AS region_growth,
           k.GrowthPct AS category_adjustment
    FROM geography g
    JOIN assumptions r ON r.AssumptionType = 'Region'   AND r.Name = g.Region
    CROSS JOIN (SELECT DISTINCT CategoryKey, CategoryName FROM product) c
    JOIN assumptions k ON k.AssumptionType = 'Category' AND k.Name = c.CategoryName
),
annual_budget AS (
    SELECT b.budget_fy,
           a.CountryCode,
           a.CategoryKey,
           a.actual                                          AS base_amount,
           gr.region_growth + gr.category_adjustment         AS growth_pct,
           a.actual * (1 + gr.region_growth + gr.category_adjustment) AS annual_budget
    FROM budget_years b
    JOIN annual_actual a ON a.fy = b.budget_fy - 1
    JOIN growth gr       ON gr.CountryCode = a.CountryCode AND gr.CategoryKey = a.CategoryKey
)
SELECT
    -- first day of the month, e.g. fiscal month 1 of FY 2025 -> 2024-04-01
    printf('%04d-%02d-01',
           CASE WHEN ((se.fm + 2) % 12) + 1 >= 4 THEN ab.budget_fy - 1 ELSE ab.budget_fy END,
           ((se.fm + 2) % 12) + 1)                         AS MonthStart,
    ab.budget_fy                                           AS FiscalYearNo,
    se.fm                                                  AS FiscalMonthNo,
    ab.CountryCode,
    ab.CategoryKey,
    ROUND(ab.base_amount, 2)                               AS BaseAmount,
    ab.growth_pct                                          AS GrowthPct,
    ROUND(se.share, 6)                                     AS SeasonalityPct,
    ROUND(ab.annual_budget * se.share, 2)                  AS BudgetAmount
FROM annual_budget ab
JOIN seasonality se ON se.budget_fy = ab.budget_fy
ORDER BY MonthStart, ab.CountryCode, ab.CategoryKey;
