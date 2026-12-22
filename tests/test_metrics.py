"""Unit tests for cumulative indexing and the contribution calculation."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src import metrics


@pytest.fixture
def toy_cpi():
    return pd.DataFrame(
        {
            "year": [2019, 2020, 2021, 2019, 2020, 2021],
            "category": ["food_bev_tobacco"] * 3 + ["total"] * 3,
            "index_prev_year": [110.0, 105.0, 100.0, 102.0, 103.0, 101.0],
        }
    )


@pytest.fixture
def toy_weights():
    return pd.DataFrame(
        {
            "year": [2020, 2020, 2021, 2021],
            "category": ["food_bev_tobacco", "non_food", "food_bev_tobacco", "non_food"],
            "weight_pct": [40.0, 60.0, 40.0, 60.0],
        }
    )


def test_cumulative_index_starts_at_100(toy_cpi):
    out = metrics.cumulative_index(toy_cpi, base_year=2019)
    base = out[(out.year == 2019) & (out.category == "food_bev_tobacco")]
    assert base["index_level"].item() == pytest.approx(100.0)


def test_cumulative_index_compounds(toy_cpi):
    out = metrics.cumulative_index(toy_cpi, base_year=2019)
    food = out[out.category == "food_bev_tobacco"].set_index("year")["index_level"]
    assert food.loc[2020] == pytest.approx(105.0)       # 100 * 1.05
    assert food.loc[2021] == pytest.approx(105.0)       # * 1.00 (no change in 2021)


def test_cumulative_index_rejects_wrong_base_year(toy_cpi):
    with pytest.raises(ValueError):
        metrics.cumulative_index(toy_cpi, base_year=2018)


def test_inflation_rate_is_index_minus_100(toy_cpi):
    out = metrics.inflation_rate(toy_cpi)
    row = out[(out.year == 2020) & (out.category == "food_bev_tobacco")]
    assert row["inflation_pp"].item() == pytest.approx(5.0)


def test_contribution_formula(toy_weights):
    cpi = pd.DataFrame(
        {
            "year": [2020, 2020],
            "category": ["food_bev_tobacco", "non_food"],
            "index_prev_year": [110.0, 101.0],
        }
    )
    out = metrics.contribution(toy_weights[toy_weights.year == 2020], cpi)
    food = out[out.category == "food_bev_tobacco"]
    # 40% weight * 10pp inflation / 100 = 4.0 pp
    assert food["contribution_pp"].item() == pytest.approx(4.0)
    nonfood = out[out.category == "non_food"]
    # 60% weight * 1pp inflation / 100 = 0.6 pp
    assert nonfood["contribution_pp"].item() == pytest.approx(0.6)


def test_contribution_excludes_categories_without_weight():
    weights = pd.DataFrame({"year": [2020], "category": ["food_bev_tobacco"], "weight_pct": [50.0]})
    cpi = pd.DataFrame(
        {"year": [2020, 2020], "category": ["food_bev_tobacco", "services"],
         "index_prev_year": [110.0, 120.0]}
    )
    out = metrics.contribution(weights, cpi)
    assert set(out["category"]) == {"food_bev_tobacco"}


def test_contribution_vs_official_reports_gap():
    contrib = pd.DataFrame(
        {"year": [2020, 2020], "category": ["food_bev_tobacco", "non_food"],
         "contribution_pp": [4.0, 0.6]}
    )
    cpi = pd.DataFrame({"year": [2020], "category": ["total"], "index_prev_year": [106.0]})
    out = metrics.contribution_vs_official(contrib, cpi)
    assert out["summed_contribution_pp"].item() == pytest.approx(4.6)
    assert out["official_inflation_pp"].item() == pytest.approx(6.0)
    assert out["gap_pp"].item() == pytest.approx(1.4)


def test_category_rank_flags_disagreement():
    contrib = pd.DataFrame(
        {
            "year": [2020, 2020],
            "category": ["food_bev_tobacco", "non_food"],
            "weight_pct": [10.0, 90.0],
            "inflation_pp": [20.0, 2.0],       # food has the higher RATE
            "contribution_pp": [2.0, 1.8],      # but food still contributes more here
        }
    )
    out = metrics.category_rank(contrib)
    food = out[out.category == "food_bev_tobacco"].iloc[0]
    assert food["rate_rank"] == 1
    assert food["contribution_rank"] == 1


def test_category_rank_can_disagree():
    contrib = pd.DataFrame(
        {
            "year": [2020, 2020],
            "category": ["food_bev_tobacco", "non_food"],
            "weight_pct": [5.0, 95.0],
            "inflation_pp": [20.0, 3.0],
            "contribution_pp": [1.0, 2.85],     # non_food wins on contribution despite a lower rate
        }
    )
    out = metrics.category_rank(contrib)
    food = out[out.category == "food_bev_tobacco"].iloc[0]
    nonfood = out[out.category == "non_food"].iloc[0]
    assert food["rate_rank"] == 1 and nonfood["rate_rank"] == 2
    assert nonfood["contribution_rank"] == 1 and food["contribution_rank"] == 2
