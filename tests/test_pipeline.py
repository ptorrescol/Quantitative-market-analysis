"""The full pipeline on simulated daily files with known answers."""
import numpy as np
import pandas as pd
import pytest

from edgetest import fundamentals as fnd
from edgetest.panel import build_panel
from edgetest.portfolios import SortSpec, daily_long_short, run_sort
from edgetest.seal import Seal, SealError, closed
from edgetest.stats import mean_test


def test_nothing_after_the_seal(market, protocol):
    cut = protocol.date("holdout_start")
    assert market.db.df("SELECT max(date) AS d FROM daily")["d"][0] < cut
    assert market.statements["datadate"].max() < cut and market.statements["avail"].min() > pd.Timestamp("1984-01-01")
    r = run_sort(market.panel, SortSpec("mom", n_bins=5, ret="fwd_ret"))
    assert r.ls.index.max() == pd.Timestamp("2016-12-31")


def test_sealed_years_cannot_change_a_result(market, make_market):
    """Same history, absurd data from 2017 on: every sealed number must be identical."""
    bad = make_market(poison=True)
    pd.testing.assert_frame_equal(market.panel, bad.panel)
    pd.testing.assert_frame_equal(market.statements, bad.statements)


def test_seal_check_raises(protocol):
    with pytest.raises(SealError):
        closed(protocol).check(pd.to_datetime(["2016-12-30", "2017-01-03"]))
    Seal(None).check(pd.to_datetime(["2020-01-01"]))


def test_monthly_returns_match_a_direct_calculation(market):
    d = market.truth["daily"]
    one = d[d["permno"] == 10100].set_index("dlycaldt")["dlyret"]
    p = market.panel[market.panel["permno"] == 10100].set_index("month")
    m = pd.Timestamp("2005-03-31")
    assert p.loc[m, "ret"] == pytest.approx((1 + one["2005-03"]).prod() - 1)
    assert p.loc[m, "fwd_ret"] == pytest.approx((1 + one["2005-04"]).prod() - 1)
    # Traded one day later: from the close of 1 April to the close of 2 May (first trading day).
    assert p.loc[m, "fwd_ret_skip"] == pytest.approx((1 + one["2005-04-02":"2005-05-02"]).prod() - 1)
    assert p.loc[m, "mom"] == pytest.approx((1 + one["2004-04":"2005-02"]).prod() - 1)


def test_every_kind_of_delisting(market):
    n = market.delist.groupby("handling")["n"].sum().to_dict()
    assert n == {"already in daily returns": 8, "added from delisting table": 8,
                 "missing, failure: assumed": 8, "missing, not a failure: last price": 16}
    d = market.db.df("SELECT permno, date, ret FROM daily")
    for t in market.truth["delistings"].itertuples():
        tail = d[(d["permno"] == t.permno) & (d["date"] > t.last)]
        if np.isfinite(t.final):
            assert tail["ret"].tolist() == pytest.approx([t.final]) and tail["date"].iloc[0] == t.pay
        else:
            assert tail["ret"].isna().all()
        months = market.panel.loc[market.panel["permno"] == t.permno, "month"]
        assert months.max() <= t.last + pd.offsets.MonthEnd(0)                                   # never held after it is gone


def test_delisting_return_reaches_the_portfolio_month(market):
    t = market.truth["delistings"].query("kind == 'fail_missing'").iloc[0]
    p = market.panel[market.panel["permno"] == t["permno"]].iloc[-1]
    x = market.truth["daily"].query("permno == @t.permno").set_index("dlycaldt")["dlyret"].dropna()
    month = (p["month"] + pd.offsets.MonthEnd(1)).strftime("%Y-%m")
    lived = x[month:month] if t["pay"].strftime("%Y-%m") == month else None
    if lived is not None:
        assert p["fwd_ret"] == pytest.approx((1 + lived).prod() * .7 - 1) and p["fwd_assumed"]


def test_statements_are_dated_by_the_rules(market):
    t = market.truth["statements"]
    c = market.cleaning
    before = t["datadate"] < "2017-01-01"
    assert c["empty_dropped"].sum() == t.loc[before, "atq"].isna().sum()
    raw = fnd.load(market.db)
    from edgetest.config import load_protocol
    s, _ = fnd.clean(raw, load_protocol())
    m = s.merge(t[["permno", "datadate", "rdq"]], on=["permno", "datadate"], suffixes=("", "_true"))
    has = m["rdq_true"].notna()
    assert (m.loc[has, "avail"] == m.loc[has, "rdq_true"] + pd.Timedelta(days=1)).all()
    wait = (m["avail"] - m["datadate"]).dt.days[~has]
    assert set(wait[m["fqtr"] == 4]) == {120} and set(wait[m["fqtr"] != 4]) == {90}


def test_as_of_join_never_looks_ahead(market):
    a = fnd.as_of(market.panel, market.statements, ["op"], 366)
    ok = a["avail"].notna()
    assert (a.loc[ok, "avail"] <= market.panel.loc[ok, "month"]).all()


def test_late_report_about_an_old_quarter_is_ignored():
    f = pd.DataFrame({"permno": 1, "datadate": pd.to_datetime(["2000-03-31", "2000-06-30"]),
                      "avail": pd.to_datetime(["2000-12-01", "2000-08-01"]), "op": [1., 2.]})
    p = pd.DataFrame({"permno": 1, "month": pd.to_datetime(["2000-07-31", "2000-08-31", "2000-12-31", "2001-12-31"])})
    np.testing.assert_array_equal(fnd.as_of(p, f, ["op"], 366)["op"], [np.nan, 2, 2, np.nan])


def test_look_ahead_trap(make_market, protocol):
    """Prices jump when a report is published. Honest dating must not earn the jump; cheating does."""
    m = make_market(jump=.03, seed=5)
    s, _ = fnd.clean(fnd.load(m.db), protocol)
    t = {}
    for name, dated in (("honest", s), ("cheat", s.assign(avail=s["datadate"]))):
        p = m.panel.assign(x=fnd.as_of(m.panel, dated, ["xintq"], 366)["xintq"])
        t[name] = mean_test(run_sort(p, SortSpec("x", n_bins=5, weighting="ew")).ls)["t"]
    assert abs(t["honest"]) < 2.5
    assert t["cheat"] > 6


def test_planted_edge_is_recovered(make_market, protocol):
    """Drift of .0008 a day per unit of rank: top minus bottom quintile earns .8 * .0008 * 21 = 1.34% a month."""
    m = make_market(premium=.0008, seed=6, n_stocks=240)
    s, _ = fnd.clean(fnd.load(m.db), protocol)
    p = m.panel.assign(x=-fnd.as_of(m.panel, s, ["cogsq"], 366)["cogsq"])
    got = mean_test(run_sort(p, SortSpec("x", n_bins=5, weighting="ew")).ls)
    assert got["mean"] == pytest.approx(.0134, rel=.2) and got["t"] > 8


def test_daily_and_monthly_portfolios_agree(market):
    r = run_sort(market.panel, SortSpec("mom", n_bins=5))
    d = daily_long_short(market.db, r.holdings)
    # Compounding differs between legs, so compare each month's sum with the monthly figure.
    hold = market.db.df("SELECT date, hold_month FROM calendar").set_index("date")["hold_month"]
    m = d.groupby(pd.DatetimeIndex(d.index.map(hold))).sum()
    both = pd.concat([m, r.ls], axis=1, join="inner").dropna()
    assert np.corrcoef(both.T)[0, 1] > .99 and abs(both.iloc[:, 0].mean() - both.iloc[:, 1].mean()) < 5e-4


def test_costs_follow_year_and_size(market, protocol):
    p = market.panel
    assert p["half_spread"].notna().all() and p.groupby([p["month"].dt.year, "size_q"])["half_spread"].nunique().max() == 1
    quoted = p["spread"].median()
    assert .001 < quoted < .021


def test_monthly_returns_are_the_same_to_the_last_digit_every_time(make_market, protocol):
    """Sums in any order differ in the last digit, which would reshuffle stocks that are tied on a signal."""
    db = make_market().db
    cols = ["ret", "retx", "fwd_ret", "fwd_ret_skip"]
    first = build_panel(db, protocol)[0][cols]
    for _ in range(3):
        pd.testing.assert_frame_equal(build_panel(db, protocol)[0][cols], first, check_exact=True)
