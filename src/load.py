"""Read the CSVs, validate them, and load the database."""

from __future__ import annotations

import logging

import pandas as pd
from sqlalchemy.engine import Engine

from .config import CATEGORIES, DATA_RAW

log = logging.getLogger(__name__)


class DataIntegrityError(Exception):
    """Raised when the raw data fails a validation check."""


def read_raw() -> dict[str, pd.DataFrame]:
    """Load the two raw CSVs into DataFrames."""
    frames = {
        "cpi": pd.read_csv(DATA_RAW / "cpi_by_category.csv"),
        "weights": pd.read_csv(DATA_RAW / "expenditure_weights.csv"),
    }
    log.info("read %d raw files", len(frames))
    return frames


def validate_cpi(cpi: pd.DataFrame) -> pd.DataFrame:
    """Check the CPI table: known categories, positive index, one row per year-category."""
    unknown = set(cpi["category"]) - set(CATEGORIES)
    if unknown:
        raise DataIntegrityError(f"unknown CPI categories: {sorted(unknown)}")
    if cpi.duplicated(subset=["year", "category"]).any():
        raise DataIntegrityError("duplicate (year, category) rows in CPI data")
    if (cpi["index_prev_year"] <= 0).any():
        raise DataIntegrityError("non-positive CPI index value found")

    # Every year must have all three official categories plus a total.
    needed = {"total", "food_bev_tobacco", "non_food", "services"}
    for year, grp in cpi.groupby("year"):
        missing = needed - set(grp["category"])
        if missing:
            raise DataIntegrityError(f"{year} is missing CPI categories: {sorted(missing)}")
    return cpi


def validate_weights(weights: pd.DataFrame) -> pd.DataFrame:
    """Check the weight table: known categories, 0-100 range, each year sums to ~100."""
    unknown = set(weights["category"]) - set(CATEGORIES)
    if unknown:
        raise DataIntegrityError(f"unknown weight categories: {sorted(unknown)}")
    if weights.duplicated(subset=["year", "category"]).any():
        raise DataIntegrityError("duplicate (year, category) rows in weight data")
    if ((weights["weight_pct"] < 0) | (weights["weight_pct"] > 100)).any():
        raise DataIntegrityError("a weight is outside the 0-100 range")

    totals = weights.groupby("year")["weight_pct"].sum()
    bad = totals[(totals - 100.0).abs() > 0.5]
    if not bad.empty:
        raise DataIntegrityError(f"weights do not sum to ~100% in years: {bad.to_dict()}")
    return weights


def load_database(engine: Engine, frames: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Validate and write every table. Returns the validated frames."""
    cpi = validate_cpi(frames["cpi"])
    weights = validate_weights(frames["weights"])

    dim = pd.DataFrame(
        [{"category": c, **meta} for c, meta in CATEGORIES.items()]
    )[["category", "label", "is_official"]]

    with engine.begin() as conn:
        dim.to_sql("dim_category", conn, if_exists="append", index=False)
        cpi.to_sql("fact_cpi_year", conn, if_exists="append", index=False)
        weights.to_sql("expenditure_weight", conn, if_exists="append", index=False)

    log.info("loaded %d CPI rows and %d weight rows", len(cpi), len(weights))
    return {"cpi": cpi, "weights": weights}
