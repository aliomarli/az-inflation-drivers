"""Paths, constants and database URL."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_RAW = ROOT / "data" / "raw"
SQL_DIR = ROOT / "sql"
FIGURES = ROOT / "reports" / "figures"
PROCESSED = ROOT / "data" / "processed"

# SQLite by default so the pipeline runs with no server.
DATABASE_URL = os.environ.get("DATABASE_URL", f"sqlite:///{ROOT / 'data' / 'inflation.db'}")

BASE_YEAR = 2019           # first year of the CPI series (index year, cumulative chart)
WEIGHT_FIRST_YEAR = 2020   # first year the Household Survey weight table covers

OFFICIAL_CATEGORIES = ("food_bev_tobacco", "non_food", "services")
CATEGORIES = {
    "total":            {"label": "Total CPI",              "is_official": 0},
    "food_bev_tobacco": {"label": "Food, beverages, tobacco", "is_official": 1},
    "non_food":         {"label": "Non-food products",       "is_official": 1},
    "services":         {"label": "Paid services",           "is_official": 1},
    "other":            {"label": "Other (unclassified)",    "is_official": 0},
}

# Reasonable tolerance for the weighted-contribution sanity check. The weights are
# approximated from a different survey and "other" is excluded, so an exact match
# to the official total is not expected -- see data/SOURCES.md.
CONTRIBUTION_GAP_TOLERANCE_PP = 6.0
