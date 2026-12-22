"""The whole pipeline must run start to finish and agree with itself."""

from __future__ import annotations

import pytest
from sqlalchemy import text

from src import load, metrics
from src.database import create_schema, get_engine, query


@pytest.fixture(scope="module")
def engine(tmp_path_factory):
    db = tmp_path_factory.mktemp("db") / "test.db"
    eng = get_engine(f"sqlite:///{db}")
    create_schema(eng)
    load.load_database(eng, load.read_raw())
    return eng


def test_schema_is_rebuildable(engine):
    create_schema(engine)
    load.load_database(engine, load.read_raw())
    n = query(engine, "SELECT COUNT(*) AS n FROM fact_cpi_year")["n"].item()
    assert n > 0


def test_sql_contribution_matches_python(engine):
    sql = query(engine, "SELECT year, category, contribution_pp FROM v_contribution") \
        .sort_values(["year", "category"]).reset_index(drop=True)
    frames = load.read_raw()
    py = metrics.contribution(frames["weights"], frames["cpi"]) \
        .sort_values(["year", "category"]).reset_index(drop=True)
    assert len(sql) == len(py)
    assert (sql["contribution_pp"] - py["contribution_pp"]).abs().max() < 1e-9


def test_weight_check_view_runs(engine):
    out = query(engine, "SELECT * FROM v_weight_check")
    assert len(out) > 0
    assert "gap_pp" in out.columns


def test_check_constraint_blocks_bad_weight(engine):
    with pytest.raises(Exception):
        with engine.begin() as conn:
            conn.execute(text(
                "INSERT INTO expenditure_weight VALUES (1999, 'food_bev_tobacco', 150)"
            ))
