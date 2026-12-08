from collections import defaultdict
import pytest
from warehouse import connect, query, export

@pytest.fixture(scope="module")
def db():
    with connect() as con:
        yield con


def test_star_grain_and_amounts(db):
    assert db.execute("SELECT count(*),count(DISTINCT line_id) FROM sales").fetchone() == (24000,24000)
    assert db.execute("SELECT count(*) FROM dim_date").fetchone()[0] == 731
    assert db.execute("SELECT count(*) FROM fact_sale WHERE net_pence != (units*unit_price_pence*(100-discount_pct)) // 100").fetchone()[0] == 0


def test_every_cube_level_reconciles(db):
    rows = query(db, "cube")
    leaf = [r for r in rows if r["grouping_id"] == 0]
    expected = defaultdict(lambda: [0,0,0])
    for r in leaf:
        for gid in range(8):
            key = (r["month"],None if gid & 4 else r["region"],
                   None if gid & 2 else r["category"],None if gid & 1 else r["channel"],gid)
            for i,measure in enumerate(("lines","units","net_pence")):
                expected[key][i] += r[measure]
    observed = {(r["month"],r["region"],r["category"],r["channel"],r["grouping_id"]):
                [r[m] for m in ("lines","units","net_pence")] for r in rows}
    assert len(observed) == len(rows)
    assert observed == dict(expected)


def test_rollup_reconciles(db):
    rows = query(db, "rollup")
    base = db.execute("SELECT count(*),sum(units),sum(net_pence) FROM sales").fetchone()
    for gid in (0,1,3,7):
        assert tuple(sum(r[m] for r in rows if r["grouping_id"] == gid) for m in ("lines","units","net_pence")) == base
    assert {r["grouping_id"] for r in rows} == {0,1,3,7}


def test_grouping_sets_match_union(db):
    assert query(db,"grouping_sets") == query(db,"grouping_sets_union")


def test_rank_and_quartiles(db):
    rows = query(db,"rank")
    assert len(rows) == 16
    for region in {r["region"] for r in rows}:
        local = [r for r in rows if r["region"] == region]
        assert [r["net_pence"] for r in local] == sorted((r["net_pence"] for r in local),reverse=True)
        for r in local:
            assert r["revenue_rank"] == 1 + sum(s["net_pence"] > r["net_pence"] for s in local)
    quartiles = query(db,"ntile")
    assert [r["revenue_quartile"] for r in quartiles] == [1]*3+[2]*3+[3]*3+[4]*3


def test_export(db,tmp_path):
    import json
    data = export(db,tmp_path)
    assert sum(r["lines"] for r in data["leaf"]) == 24000
    assert "__DATA__" not in (tmp_path/"report.html").read_text(encoding="utf-8")
    assert json.loads((tmp_path/"analytics.json").read_text()) == data
    assert len(list(tmp_path.glob("*.csv"))) == 6
    assert all(v["samples"] == 9 for v in data["benchmark"].values())
    assert len(data["leaf"]) == 24*4*4*3
