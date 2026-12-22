"""The raw data must be internally consistent."""

from __future__ import annotations

import pandas as pd
import pytest

from src import load


@pytest.fixture(scope="module")
def frames():
    return load.read_raw()


def test_cpi_has_all_categories_every_year(frames):
    cpi = load.validate_cpi(frames["cpi"])
    years = cpi["year"].unique()
    for year in years:
        cats = set(cpi[cpi["year"] == year]["category"])
        assert {"total", "food_bev_tobacco", "non_food", "services"} <= cats


def test_cpi_index_values_are_positive(frames):
    cpi = load.validate_cpi(frames["cpi"])
    assert (cpi["index_prev_year"] > 0).all()


def test_cpi_rejects_unknown_category(frames):
    bad = frames["cpi"].copy()
    bad.loc[0, "category"] = "alien_goods"
    with pytest.raises(load.DataIntegrityError):
        load.validate_cpi(bad)


def test_cpi_rejects_duplicate_year_category(frames):
    bad = pd.concat([frames["cpi"], frames["cpi"].iloc[[0]]], ignore_index=True)
    with pytest.raises(load.DataIntegrityError):
        load.validate_cpi(bad)


def test_cpi_rejects_missing_category_in_a_year(frames):
    bad = frames["cpi"]
    bad = bad[~((bad["year"] == 2022) & (bad["category"] == "services"))]
    with pytest.raises(load.DataIntegrityError):
        load.validate_cpi(bad)


def test_weights_sum_to_100_each_year(frames):
    weights = load.validate_weights(frames["weights"])
    totals = weights.groupby("year")["weight_pct"].sum()
    assert (totals - 100.0).abs().max() <= 0.5


def test_weights_reject_out_of_range_value(frames):
    bad = frames["weights"].copy()
    bad.loc[0, "weight_pct"] = 150.0
    with pytest.raises(load.DataIntegrityError):
        load.validate_weights(bad)


def test_weights_reject_bad_total(frames):
    bad = frames["weights"].copy()
    bad.loc[0, "weight_pct"] += 20.0
    with pytest.raises(load.DataIntegrityError):
        load.validate_weights(bad)


def test_weight_years_are_subset_of_cpi_years(frames):
    """The weight table (2020+) must not claim years the CPI table doesn't have."""
    cpi_years = set(frames["cpi"]["year"])
    weight_years = set(frames["weights"]["year"])
    assert weight_years <= cpi_years
