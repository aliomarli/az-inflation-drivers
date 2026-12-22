-- Analysis views. Every derived quantity is defined once, here.

-- Each category's approximate contribution to that year's headline inflation,
-- in percentage points: weight (%) x (that category's inflation rate, as a fraction).
-- "other" and "total" are excluded -- the weighted contribution is only defined for
-- the three official CPI groups.
CREATE VIEW v_contribution AS
SELECT w.year,
       w.category,
       w.weight_pct,
       f.index_prev_year,
       (f.index_prev_year - 100.0) AS inflation_pct,
       w.weight_pct * (f.index_prev_year - 100.0) / 100.0 AS contribution_pp
FROM expenditure_weight w
JOIN fact_cpi_year f ON f.year = w.year AND f.category = w.category
WHERE w.category IN ('food_bev_tobacco', 'non_food', 'services');

-- Sanity check: summed contributions vs the officially published total inflation rate.
-- They will not match exactly -- the weights are approximated, and "other" is excluded
-- (see data/SOURCES.md) -- so this view is read as a diagnostic, not an identity.
CREATE VIEW v_weight_check AS
SELECT c.year,
       SUM(c.contribution_pp) AS summed_contribution_pp,
       t.index_prev_year - 100.0 AS official_inflation_pp,
       (t.index_prev_year - 100.0) - SUM(c.contribution_pp) AS gap_pp
FROM v_contribution c
JOIN fact_cpi_year t ON t.year = c.year AND t.category = 'total'
GROUP BY c.year;
