# Data sources

All figures are official statistics published by the **State Statistical Committee of
the Republic of Azerbaijan** (stat.gov.az). No private, internal or proprietary data
is used.

| File | Source | Table | Coverage |
|---|---|---|---|
| `raw/cpi_by_category.csv` | *Prices in Azerbaijan* statistical yearbook, [2026 edition](https://stat.gov.az/menu/6/statistical_yearbooks/source/prices_2026.pdf) | Table 1.1, *Price indices of consumer goods and paid services provided to population (compared to the previous year, in percent)* | 2019–2025 |
| `raw/expenditure_weights.csv` | *Household Survey Results* (Ev Təsərrüfatları Tədqiqatının Yekunları) statistical yearbook, [2026 edition](https://stat.gov.az/menu/6/statistical_yearbooks/source/evtes_2026.pdf) | Table 37, *Composition of consumption expenditure, national (%)* | 2020–2025 |

## Units

- `index_prev_year` — the CPI for that category, same-year-on-previous-year, as printed
  (100 = no change; 106.8 = 6.8% higher than the previous year).
- `weight_pct` — that category's share of total household consumption expenditure, in
  percent, from the Household Survey, used here as an approximation of the CPI's own
  (unpublished) basket weights.

## How the three CPI categories map onto the Household Survey categories

stat.gov.az publishes the CPI in three groups: **food, beverages and tobacco**, **non-food
products**, and **paid services**. Its basket weights are not published as a table. The
Household Survey publishes consumption shares at a finer level instead. This project maps
them as:

- `food_bev_tobacco` = *food products* + *tobacco products* (the survey already nests
  alcoholic drinks inside the food row as a sub-item, so they are not added separately)
- `non_food` = *clothing and footwear* + *water, electricity, gas and other fuels* +
  *household goods, appliances and daily household services*
- `services` = *health services* + *transport services* + *communication services* +
  *recreation and culture services* + *education expenses* + *hotel, cafe and restaurant
  services*
- `other` = *other goods and services* — a residual the survey does not itemise further.
  It cannot be assigned to one of the three groups above, so it is tracked separately
  and **excluded** from the weighted-contribution calculation. It never exceeds 5.4% of
  the basket in any year.

**This mapping is this project's own classification, not an official one.** The CPI's
real basket weights are almost certainly close to these consumption shares — the CPI
methodology itself states weights come from household expenditure surveys — but they are
not guaranteed to be identical. Table 37 has no 2019 column, so the weighted-contribution
analysis covers 2020–2025; the raw category comparison (which needs no weights) covers
the full 2019–2025.

## Known limitations

- **Weights are approximated, not the CPI's own published weights** (see above). The
  `README` and `tests/test_data_integrity.py` both treat this as an approximation: the
  three weighted contributions are checked against the official total inflation rate with
  a generous tolerance, and the gap is reported rather than hidden.
- **`other` (4.6–5.4% of the basket) is excluded** from the contribution breakdown for the
  reason above.
- **Annual data only**, 7 years. The same caveats as the transport project apply: this
  is too short a series for time-series modelling, and none is attempted here.
