-- Azerbaijan inflation drivers: star-shaped schema.
-- Portable SQL: runs unchanged on SQLite and PostgreSQL.

DROP VIEW IF EXISTS v_contribution;
DROP VIEW IF EXISTS v_weight_check;
DROP TABLE IF EXISTS fact_cpi_year;
DROP TABLE IF EXISTS expenditure_weight;
DROP TABLE IF EXISTS dim_category;

CREATE TABLE dim_category (
    category    TEXT PRIMARY KEY,
    label       TEXT    NOT NULL,
    is_official INTEGER NOT NULL DEFAULT 1  -- 1 if it is one of the CPI's own 3 published groups
);

-- One row per category per year: the published index (previous year = 100).
CREATE TABLE fact_cpi_year (
    year    INTEGER NOT NULL,
    category TEXT   NOT NULL REFERENCES dim_category(category),
    index_prev_year REAL NOT NULL CHECK (index_prev_year > 0),
    PRIMARY KEY (year, category)
);

-- Approximated basket weight (% of household consumption), from the Household Survey.
-- Not the CPI's own published weight -- see data/SOURCES.md.
CREATE TABLE expenditure_weight (
    year     INTEGER NOT NULL,
    category TEXT    NOT NULL REFERENCES dim_category(category),
    weight_pct REAL  NOT NULL CHECK (weight_pct >= 0 AND weight_pct <= 100),
    PRIMARY KEY (year, category)
);
