# Azerbaijan Inflation: Which Category Actually Drives It?

Every month the headline CPI number gets one explanation: "food got more expensive"
or "services led the increase." But a category can have the highest inflation *rate*
without being the thing that actually moved the total, because the total also depends
on how much of the household budget goes to that category. This project separates the
two using seven years of official Azerbaijani statistics (2019-2025).

[![tests](https://github.com/aliomarli/az-inflation-drivers/actions/workflows/tests.yml/badge.svg)](https://github.com/aliomarli/az-inflation-drivers/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=flat&logo=postgresql&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat&logo=sqlite&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-150458?style=flat&logo=pandas&logoColor=white)
![Matplotlib](https://img.shields.io/badge/Matplotlib-11557C?style=flat)
![pytest](https://img.shields.io/badge/pytest-0A9EDC?style=flat&logo=pytest&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green?style=flat)

---

## Dataset

**Consumer price statistics** from the State Statistical Committee of Azerbaijan
- Annual CPI for 3 official groups: food/beverages/tobacco, non-food products, paid
  services, plus the published total, **2019-2025**
- Approximated basket weights for the same 3 groups, from the annual Household Survey's
  consumption-expenditure structure, **2020-2025**
- No internal or proprietary data. Every figure is downloadable from stat.gov.az.

See [`data/SOURCES.md`](data/SOURCES.md) for exact tables, links, and -- importantly --
how the three CPI groups were mapped onto the Household Survey's finer categories, since
that mapping is this project's own and not an official one.

---

## Pipeline overview

```
Raw CSVs (2 files)
   │
   ▼
Validation  ──►  known categories only, every year has all 3 + total, weights sum to ~100%
   ▼
SQL database (SQLite by default, PostgreSQL via DATABASE_URL)
   │  • dim_category / fact_cpi_year / expenditure_weight
   ▼
Derived metrics (SQL views + Python, cross-checked to 1e-9)
   ├── cumulative index   = each category chained forward, 2019 = 100
   ├── contribution (pp)  = weight% x category inflation rate / 100
   └── rank               = by raw inflation rate, and separately by contribution
   ▼
Analysis
   │  • Years where the hottest category isn't the biggest contributor
   │  • Summed contributions vs the official total (sanity check, not an identity)
   ▼
5 figures + results.json + processed CSVs
```

---

## Results

### Who actually drove headline inflation each year

| Year | Official inflation | Biggest contributor | Hottest rate | Same category? |
|---|---:|---|---|---|
| 2020 | 2.8% | Food (+2.3 pp) | Food (5.0%) | yes |
| 2021 | 6.7% | Food (+3.7 pp) | Food (8.1%) | yes |
| 2022 | 13.9% | Food (+8.9 pp) | Food (19.5%) | yes |
| 2023 | 8.8% | **Services** (+2.3 pp) | **Non-food** (8.4%) | **no** |
| 2024 | 2.2% | Food (+0.6 pp) | Services (4.0%) | **no** |
| 2025 | 5.6% | Food (+3.1 pp) | Food (6.8%) | yes |

In **2023** and **2024**, the category with the highest inflation *rate* was not the
category that moved the headline number most. In 2023, non-food prices rose faster
(8.4%) than services (8.2%) -- but services still contributed more (2.25 pp vs 1.80 pp),
because services carry a bigger slice of the household budget (27.4% vs 21.4%). In 2024,
food had the *lowest* rate of the three (1.3%) yet was still the second-biggest
contributor, simply because food is still ~45% of the basket.

### Seven years, compounded

| | 2019 | 2025 | Cumulative rise |
|---|---:|---:|---:|
| Food, beverages, tobacco | 100 | **160.8** | **+60.8%** |
| Total CPI | 100 | 146.7 | +46.7% |
| Paid services | 100 | 141.4 | +41.4% |
| Non-food products | 100 | 130.5 | +30.5% |

Food inflation compounds the fastest every year it runs hot, so a 1-2 percentage-point
annual gap over food becomes a 14-point gap in the price *level* by 2025.

### 2022: the shock year

Food alone contributed **8.93 of the 13.9-point headline figure** -- 64% of that year's
entire inflation came from one category that holds less than half the household budget.

### Sanity check: approximated weights vs the official total

| Year | Summed contribution (3 groups) | Official total | Gap |
|---|---:|---:|---:|
| 2020 | 2.84 pp | 2.8 pp | -0.04 pp |
| 2021 | 6.40 pp | 6.7 pp | +0.30 pp |
| 2022 | 13.65 pp | 13.9 pp | +0.25 pp |
| 2023 | 8.48 pp | 8.8 pp | +0.32 pp |
| 2024 | 2.05 pp | 2.2 pp | +0.15 pp |
| 2025 | 5.45 pp | 5.6 pp | +0.15 pp |

The gap stays under 0.35 points every year, which is reassuring given the weights are
approximated from a *different* survey and the ~5% "other" category is excluded
entirely (see [Limitations](#limitations)) -- but it is a diagnostic, not proof that the
approximation is exact.

---

## Figures

![Annual inflation by category](reports/figures/fig1_category_inflation.png)

![Cumulative price level](reports/figures/fig2_cumulative_index.png)

![Contribution stack](reports/figures/fig3_contribution_stack.png)

![Rate vs contribution, 2025](reports/figures/fig4_rate_vs_contribution_2025.png)

![Weighted contribution vs official total](reports/figures/fig5_weight_check.png)

---

## Method

Each category's approximate contribution to that year's headline inflation:

```
contribution_pp = weight_pct x (category_index - 100) / 100
```

This is the standard Laspeyres-style "contribution to inflation" approach central banks
use, not something invented for this project. What's specific to this project is being
explicit that the weights are *approximated*, not the CPI's own unpublished basket
weights -- see [Data Validation](#data-validation) for how that approximation was
checked, and [Limitations](#limitations) for what it does and doesn't let you conclude.

---

## Data Validation

The raw tables are checked before anything is computed:
- every year has all three official CPI categories plus the total, and no unknown
  category name slips through
- every year's weights sum to within 0.5 points of 100%
- `tests/test_data_integrity.py` also proves each check actually fails on bad input
  (corrupted weight, missing category, out-of-range value), not just that it passes on
  good input

The SQL views and the Python layer are cross-checked to agree to within 1e-9 on every
contribution value (`tests/test_pipeline.py`), so querying the database by hand gives
the same numbers as the pipeline.

---

## Limitations

- **The basket weights are approximated, not official.** stat.gov.az does not publish
  the CPI's own weights. This project uses the Household Survey's expenditure shares
  instead, mapped onto the CPI's three groups by hand (see `data/SOURCES.md`). The small,
  consistent gap in the sanity-check table suggests the approximation is reasonable, but
  it is not a guarantee.
- **"Other" (4.6-5.4% of the basket) is excluded** from the contribution breakdown
  because it cannot be assigned to food, non-food, or services from the published
  category list.
- **No weight data before 2020.** The Household Survey table used here has no 2019
  column, so the contribution analysis runs 2020-2025; the raw category-rate comparison,
  which needs no weights, covers the full 2019-2025.
- **Seven annual observations.** As with any short annual series, no seasonality and no
  time-series modelling is attempted here.

---

## Tech Stack

- **Database:** SQLite (default, no server) or PostgreSQL, via SQLAlchemy, same portable schema
- **Data processing:** pandas, NumPy, SQL views
- **Visualisation:** matplotlib, contrast-validated categorical palette
- **Testing:** pytest, 22 tests, run on Python 3.10 and 3.12 in CI

---

## Getting Started

```bash
git clone https://github.com/aliomarli/az-inflation-drivers.git
cd az-inflation-drivers
pip install -r requirements.txt

pytest -q                 # 22 tests
python -m src.pipeline    # rebuilds everything in a few seconds
```

Writes 5 PNGs to `reports/figures/`, processed tables and `results.json` to
`data/processed/`.

To run against PostgreSQL instead of SQLite:

```bash
export DATABASE_URL=postgresql+psycopg2://user:pass@localhost:5432/az_inflation
python -m src.pipeline
```

---

## Project Structure

```
├── .github/workflows/    # CI: tests + full pipeline on every push
├── data/
│   ├── raw/              # 2 source CSVs
│   ├── processed/        # generated tables + results.json
│   └── SOURCES.md        # table-by-table provenance, units, and the category mapping
├── sql/
│   ├── 01_schema.sql     # star schema, CHECK constraints
│   └── 02_analysis_views.sql
├── src/
│   ├── config.py         # paths, database URL, category metadata
│   ├── database.py       # engine, schema execution, query helper
│   ├── load.py           # read -> validate -> load
│   ├── metrics.py        # cumulative index, contribution, ranking
│   ├── plots.py          # 5 figures
│   └── pipeline.py       # entry point
├── tests/                # 22 tests
├── notebooks/            # exploration over the same modules
└── reports/figures/      # generated PNGs
```

---

## Key Takeaways

- The category with the highest inflation *rate* is not always the one that moves the
  headline number -- weight matters as much as rate, and in 2023 and 2024 they pointed
  to different categories.
- Food's share of the household budget (~44-46%) means it dominates the headline figure
  whenever it runs hot, as in 2022, and still shows up even when it runs cold, as in 2024.
- A 1-2 point annual gap compounds into a much larger one: food prices rose 60.8% over
  six years against the headline's 46.7%.
- Where an official weight isn't published, the honest move is to say so and show the
  approximation's own error margin, not to present an approximation as the real number.

---

## Data Sources

State Statistical Committee of the Republic of Azerbaijan:
- *Prices in Azerbaijan* statistical yearbook, [2026 edition](https://stat.gov.az/menu/6/statistical_yearbooks/source/prices_2026.pdf), Table 1.1
- *Household Survey Results* statistical yearbook, [2026 edition](https://stat.gov.az/menu/6/statistical_yearbooks/source/evtes_2026.pdf), Table 37

Full provenance per file: [`data/SOURCES.md`](data/SOURCES.md).

---

## Author

**Ali Omarli**
Business and Data Analyst, Baku

LinkedIn: [linkedin.com/in/ali-omarli](https://www.linkedin.com/in/ali-omarli/)
Email: [alikomarov10@gmail.com](mailto:alikomarov10@gmail.com)

I built the companion [transport revenue project](https://github.com/aliomarli/az-transport-economics)
on the same principle: separate what people assume from what the numbers actually say.
This one applies it to inflation -- a number everyone has an opinion about but rarely
breaks down.

---

## Licence

MIT. See [LICENSE](LICENSE). The underlying statistics are published by the State
Statistical Committee of the Republic of Azerbaijan and should be cited as such.
