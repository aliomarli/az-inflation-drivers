"""Derived series: cumulative price index, and weighted contribution to inflation."""

from __future__ import annotations

import pandas as pd

from .config import BASE_YEAR, OFFICIAL_CATEGORIES


def cumulative_index(cpi: pd.DataFrame, base_year: int = BASE_YEAR) -> pd.DataFrame:
    """Chain each category's annual index into a level with base_year = 100.

    ``index_prev_year`` for year y is "y versus y-1", so a category's level in
    base_year starts at 100 and compounds forward for every later year.
    """
    out_rows = []
    for category, grp in cpi.groupby("category"):
        grp = grp.sort_values("year")
        level = None
        for _, row in grp.iterrows():
            year = int(row["year"])
            if level is None:
                if year != base_year:
                    raise ValueError(f"{category} data does not start at base year {base_year}")
                level = 100.0
            else:
                level *= row["index_prev_year"] / 100.0
            out_rows.append({"year": year, "category": category, "index_level": level})
    return pd.DataFrame(out_rows).sort_values(["category", "year"]).reset_index(drop=True)


def inflation_rate(cpi: pd.DataFrame) -> pd.DataFrame:
    """Annual inflation rate in percentage points (index - 100)."""
    out = cpi.copy()
    out["inflation_pp"] = out["index_prev_year"] - 100.0
    return out


def contribution(weights: pd.DataFrame, cpi: pd.DataFrame) -> pd.DataFrame:
    """Each official category's approximate contribution to that year's headline inflation.

    contribution_pp = weight_pct * inflation_rate / 100, for the three official
    groups only. ``other`` is excluded -- see data/SOURCES.md.
    """
    off = cpi[cpi["category"].isin(OFFICIAL_CATEGORIES)]
    merged = weights.merge(off, on=["year", "category"], how="inner")
    merged["inflation_pp"] = merged["index_prev_year"] - 100.0
    merged["contribution_pp"] = merged["weight_pct"] * merged["inflation_pp"] / 100.0
    return merged[["year", "category", "weight_pct", "inflation_pp", "contribution_pp"]]


def contribution_vs_official(contrib: pd.DataFrame, cpi: pd.DataFrame) -> pd.DataFrame:
    """Summed contribution per year against the officially published total inflation."""
    summed = contrib.groupby("year")["contribution_pp"].sum().rename("summed_contribution_pp")
    total = (
        cpi[cpi["category"] == "total"]
        .set_index("year")["index_prev_year"]
        .sub(100.0)
        .rename("official_inflation_pp")
    )
    out = pd.concat([summed, total], axis=1).dropna().reset_index()
    out["gap_pp"] = out["official_inflation_pp"] - out["summed_contribution_pp"]
    return out


def category_rank(contrib: pd.DataFrame) -> pd.DataFrame:
    """Rank categories within each year by contribution, and separately by raw inflation rate.

    The two rankings often disagree -- a category can have the highest inflation
    *rate* without being the biggest *contributor*, because it carries a small
    weight. That gap is this project's main point.
    """
    out = contrib.copy()
    out["rate_rank"] = out.groupby("year")["inflation_pp"].rank(ascending=False, method="min")
    out["contribution_rank"] = out.groupby("year")["contribution_pp"].rank(
        ascending=False, method="min"
    )
    return out
