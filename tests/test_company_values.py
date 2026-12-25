"""Numbers per company and day, against a slow, separate calculation."""
import numpy as np
import pandas as pd
import pytest

from edgetest.company_values import add

NAMES = ["construction", "construction_3y", "construction_documented", "night_lights", "night_lights_documented"]
NEW = [*NAMES, *(f"{n}_known" for n in NAMES)]


@pytest.mark.parametrize("month", ["1996-04-30", "2006-02-28", "2016-12-31"])
def test_by_hand(market, month):
    month, f = pd.Timestamp(month), pd.read_parquet(market.root / "extra" / "company_values.parquet")
    now, checked = market.panel[market.panel["month"] == month].set_index("permno"), 0
    for permno, row in now.iterrows():
        for name in NAMES:
            mine = f[(f["cik"] == permno + 1_000_000) & (f["signal"] == name) & (f["known"] <= month)].sort_values("known")
            age = (month - mine["known"].iloc[-1]).days if len(mine) else 10_000
            if (permno - 10_001) % 3 == 0:                                   # no CIK in the accounts: the name is not always clear
                assert np.isnan(row[name]) or row[name] in mine["value"].to_numpy()
            elif age <= 400:
                assert row[name] == mine["value"].iloc[-1] and row[f"{name}_known"]
                checked += 1
            else:
                assert np.isnan(row[name]) and row[f"{name}_known"] == (age <= 800)
    assert checked > 20


def test_later_values_do_not_move_the_signal(market):
    db, base = market.db, market.panel.drop(columns=NEW)
    view = db.execute("SELECT sql FROM duckdb_views() WHERE view_name = 'company_values'").fetchone()[0].rstrip(";")
    try:
        db.execute(view.replace("CREATE VIEW", "CREATE OR REPLACE VIEW") + " AND known < DATE '2007-01-01'")
        after = add(db, base)
    finally:
        db.execute(view.replace("CREATE VIEW", "CREATE OR REPLACE VIEW"))
    early = base["month"] < "2007-01-01"
    pd.testing.assert_frame_equal(market.panel.loc[early, NEW], after.loc[early, NEW])
    late = base["month"] >= "2009-03-01"
    assert after.loc[late, NAMES].isna().all().all() and not after.loc[late, "construction_known"].any()


def test_nothing_after_the_seal(make_market):
    m = make_market(poison=True)
    assert m.db.df("SELECT max(known) AS d FROM company_values")["d"].iloc[0] < pd.Timestamp("2017-01-01")
    assert m.panel[NAMES].abs().max().max() < 100
