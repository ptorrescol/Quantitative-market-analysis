"""Factory heat against slow, separate calculations, and the sales check on planted sales."""
import numpy as np
import pandas as pd
import pytest

from edgetest import batch
from edgetest.factory_heat import SIGNALS, add, by_stock, clustered, owner_heat, sales_check, sales_growth


def images(rows):
    d = pd.DataFrame(rows, columns=["cik", "fid", "known", "dh", "share", "sic"])
    return d.assign(known=pd.to_datetime(d["known"]).astype("datetime64[us]"), company="X")


def test_owner_heat_by_hand():
    f = images([(1, "a", "2005-03-01", 4.0, 1.0, "3312"), (1, "a", "2005-03-20", 2.0, 1.0, "3312"), (1, "b", "2005-03-31", 0.0, .5, "3312"),
                (1, "b", "2005-04-01", 99.0, .5, "3312"), (1, "a", "2004-12-01", 99.0, 1.0, "3312"),    # too late, too old
                (1, "c", "2005-03-02", 99.0, .1, "3312"),                                                 # a small stake
                (2, "d", "2005-03-02", 1.0, 1.0, "3312"), (2, "d", "2005-03-03", 1.0, 1.0, "3312")])      # two images are not enough
    r = owner_heat(f, pd.DatetimeIndex(["2005-03-31"])).set_index("cik")
    assert r.index.tolist() == [1] and r.loc[1, "factory_count"] == 2 and r.loc[1, "images"] == 3
    assert r.loc[1, "factory_heat"] == pytest.approx((3 * 1 + 0 * .5) / 1.5)
    average = (3 + 0 + 1) / 3                                                # every factory of the industry, one vote each
    assert r.loc[1, "factory_heat_within"] == pytest.approx(((3 - average) * 1 + (0 - average) * .5) / 1.5)


@pytest.mark.parametrize("month", ["1996-04-30", "2006-02-28", "2016-12-31"])
def test_panel_by_hand(market, month):
    month, f = pd.Timestamp(month), pd.read_parquet(market.root / "extra" / "factory_heat.parquet")
    f = f[(f["known"] <= month) & (f["known"] > month - pd.Timedelta(days=120)) & (f["share"] >= .2)]
    now = market.panel[market.panel["month"] == month].set_index("permno")
    checked = 0
    for permno, row in now.iterrows():
        mine = f[f["cik"] == permno + 1_000_000]
        index = permno - 10_001
        if index % 2 or len(mine) < 3:
            assert np.isnan(row["factory_heat"])
        elif index % 3 or not np.isnan(row["factory_heat"]):                 # without a CIK the name must be clear, and is not always
            assert row["factory_heat"] == pytest.approx(mine.groupby("fid")["dh"].mean().mean())
            assert row["factory_owner"]
            checked += 1
    assert checked > 20


def test_later_images_do_not_move_the_signal(market):
    db, new = market.db, [*SIGNALS, "factory_owner"]
    base = market.panel.drop(columns=new)
    view = db.execute("SELECT sql FROM duckdb_views() WHERE view_name = 'factory_heat'").fetchone()[0].rstrip(";")
    try:
        db.execute(view.replace("CREATE VIEW", "CREATE OR REPLACE VIEW") + " AND known < DATE '2007-01-01'")
        after = add(db, base)
    finally:
        db.execute(view.replace("CREATE VIEW", "CREATE OR REPLACE VIEW"))
    early = base["month"] < "2007-01-01"
    pd.testing.assert_frame_equal(market.panel.loc[early, new], after.loc[early, new])
    late = base["month"] >= "2008-06-01"
    assert after.loc[late, "factory_heat"].isna().all() and not after.loc[late, "factory_owner"].any()


def test_nothing_after_the_seal(make_market):
    m = make_market(poison=True)
    assert m.db.df("SELECT max(known) AS d FROM factory_heat")["d"].iloc[0] < pd.Timestamp("2017-01-01")
    assert m.panel["factory_heat"].abs().max() < 100


def test_sales_growth():
    q = pd.date_range("2004-03-31", periods=8, freq="QE")
    s = pd.DataFrame({"permno": 1, "datadate": q, "avail": q, "saleq": [100, 100, 100, 100, 110, 120, 0, 90.0]})
    g = sales_growth(s).set_index("datadate")
    assert g.loc["2005-03-31", "growth"] == pytest.approx(np.log(1.1)) and g.loc["2005-06-30", "growth_before"] == pytest.approx(np.log(1.1))
    assert g.loc["2005-03-31", "growth_next"] == pytest.approx(np.log(1.2)) and pd.Timestamp("2005-09-30") not in g.index
    assert np.isnan(g.loc["2005-12-31", "growth_before"])


def planted(market, slope):
    """Statements whose sales grow with the heat of the quarter."""
    s, rng = market.statements.copy(), np.random.default_rng(0)
    f, _ = by_stock(market.db, pd.date_range("1994-03-31", "2016-12-31", freq="QE"), (-61, 15))
    heat = f.set_index(["permco", "day"])["factory_heat"]
    key = pd.MultiIndex.from_arrays([s["permno"] + 50000, s["datadate"].astype("datetime64[us]")])
    s["g"] = rng.normal(.05, .1, len(s)) + slope * heat.reindex(key).fillna(0).to_numpy()
    s = s.sort_values(["permno", "datadate"])
    s["saleq"] = 100 * np.exp(s.groupby(["permno", s.groupby("permno").cumcount() % 4])["g"].cumsum())
    return s


def test_sales_check_finds_what_was_planted(market, protocol):
    t = sales_check(market.db, planted(market, .02), protocol)["sales"].set_index("test")
    assert t.loc["primary", "slope_pct"] == pytest.approx(2, abs=.5) and t.loc["primary", "t"] > 5
    assert abs(t.loc["sales of the next quarter", "t"]) < 3.5 and np.isnan(t.loc["glass", "t"])
    none = sales_check(market.db, planted(market, 0), protocol)["sales"].set_index("test")
    assert abs(none.loc["primary", "t"]) < 3


def test_sales_must_come_after_the_images(market, protocol):
    s = planted(market, .02)
    early = s.assign(avail=s["datadate"] + pd.Timedelta(days=15))
    assert sales_check(market.db, early, protocol)["sales"].iloc[0]["rows"] == 0


def test_clustered_errors_see_repeated_rows():
    rng = np.random.default_rng(1)
    d = pd.DataFrame({"permco": np.repeat(np.arange(40), 40), "when": np.tile(np.arange(40), 40), "industry": "steel"})
    d["x"], d["y"] = rng.normal(size=1600), rng.normal(size=1600)
    d["x"], d["y"] = d["x"] * .2 + rng.normal(size=40)[d["permco"]], d["y"] * .2 + rng.normal(size=40)[d["permco"]]
    once = clustered(d, "y", ["x"])
    twice = clustered(pd.concat([d, d.assign(when=d["when"] + 100)]), "y", ["x"])
    assert twice["slope_pct"] == pytest.approx(once["slope_pct"]) and twice["t"] == pytest.approx(once["t"], rel=.05)


def test_sales_kind_is_checked():
    batch.validate({"edge": "x", "kind": "sales"})
    with pytest.raises(ValueError):
        batch.validate({"edge": "x", "kind": "sales", "signal": "mom"})
