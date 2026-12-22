"""End-to-end pipeline: load -> validate -> database -> metrics -> figures -> report.

Run with:  python -m src.pipeline
"""

from __future__ import annotations

import json
import logging

import pandas as pd

from . import load, metrics, plots
from .config import BASE_YEAR, PROCESSED, FIGURES, CONTRIBUTION_GAP_TOLERANCE_PP
from .database import create_schema, get_engine, query

logging.basicConfig(level=logging.INFO, format="%(levelname)-7s %(name)-14s %(message)s")
log = logging.getLogger("pipeline")


def build() -> dict:
    engine = get_engine()
    create_schema(engine)

    frames = load.read_raw()
    loaded = load.load_database(engine, frames)
    cpi, weights = loaded["cpi"], loaded["weights"]

    # prove the SQL views agree with the Python layer
    sql_contrib = query(engine, "SELECT year, category, contribution_pp FROM v_contribution")

    idx = metrics.cumulative_index(cpi, BASE_YEAR)
    contrib = metrics.contribution(weights, cpi)
    ranked = metrics.category_rank(contrib)
    check = metrics.contribution_vs_official(contrib, cpi)

    py_contrib = contrib[["year", "category", "contribution_pp"]]
    sql_matches = (
        len(sql_contrib) == len(py_contrib)
        and float((
            sql_contrib.sort_values(["year", "category"])["contribution_pp"].to_numpy()
            - py_contrib.sort_values(["year", "category"])["contribution_pp"].to_numpy()
        ).max()) < 1e-9
    )

    last_year = int(contrib["year"].max())

    plots.plot_category_inflation(cpi)
    plots.plot_cumulative(idx)
    plots.plot_contribution(contrib)
    plots.plot_rate_vs_contribution(ranked, last_year)
    plots.plot_weight_check(check)

    PROCESSED.mkdir(parents=True, exist_ok=True)
    idx.to_csv(PROCESSED / "cumulative_index.csv", index=False)
    contrib.to_csv(PROCESSED / "contribution.csv", index=False)
    ranked.to_csv(PROCESSED / "category_rank.csv", index=False)
    check.to_csv(PROCESSED / "weight_check.csv", index=False)

    disagreements = ranked[ranked["rate_rank"] != ranked["contribution_rank"]]

    results = {
        "years": [int(cpi["year"].min()), int(cpi["year"].max())],
        "sql_matches_python": bool(sql_matches),
        "max_gap_pp": float(check["gap_pp"].abs().max()),
        "gap_within_tolerance": bool(check["gap_pp"].abs().max() <= CONTRIBUTION_GAP_TOLERANCE_PP),
        "rank_disagreement_years": sorted(set(int(y) for y in disagreements["year"])),
        "contribution": contrib.to_dict(orient="records"),
    }
    (PROCESSED / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    log.info("pipeline finished: %d figures in %s", len(list(FIGURES.glob('*.png'))), FIGURES)
    return results


def _print_headlines(r: dict) -> None:
    pd.set_option("display.width", 120)
    print("\n" + "=" * 68)
    print(f"Years covered        : {r['years'][0]}-{r['years'][1]}")
    print(f"SQL views == Python  : {r['sql_matches_python']}")
    print(f"Max gap vs official  : {r['max_gap_pp']:.2f} pp (tolerance ok: {r['gap_within_tolerance']})")
    print(f"Years where highest rate != biggest contributor: {r['rank_disagreement_years']}")
    print("=" * 68 + "\n")


if __name__ == "__main__":
    _print_headlines(build())
