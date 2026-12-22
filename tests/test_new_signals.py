"""Signals of the second batch against slow, separate calculations from the raw files."""
import numpy as np
import pandas as pd
import pytest

STOCK = 10100                                       # pays dividends (every third stock)


@pytest.fixture(scope="module")
def daily(market):
    d = market.truth["daily"]
    return d[d["permno"] == STOCK].set_index("dlycaldt").sort_index()


@pytest.fixture(scope="module")
def rows(market):
    p = market.panel
    return p[p["permno"] == STOCK].set_index("month")


def test_illiquidity(market, daily, rows):
    t = pd.Timestamp("2006-03-31")
    d = daily.loc["2005-04-01":t]
    exch = rows["exch"].loc[t]
    fix = np.ones(len(d))                           # after 2003 volume is taken as it is
    want = (d["dlyret"].abs() / (d["dlyvol"] * d["dlyprc"] / fix)).mean()
    assert rows.loc[t, "illiq"] == pytest.approx(want)
    old = pd.Timestamp("2000-12-31")
    d = daily.loc["2000-01-01":old]
    want = (d["dlyret"].abs() / (d["dlyvol"] * d["dlyprc"] / (2 if exch == "Q" else 1))).mean()
    assert rows.loc[old, "illiq"] == pytest.approx(want)


def test_volume_jump(market, daily, rows):
    t = pd.Timestamp("2006-03-31")
    x = (daily["dlyvol"] * daily["dlyprc"] / (daily["dlycap"] * 1000)).loc[:t]
    assert rows.loc[t, "volume_jump"] == pytest.approx(x.iloc[-5:].mean() / x.iloc[-50:-5].mean())


def test_long_term_reversal(rows):
    t = pd.Timestamp("2006-03-31")
    r = rows["ret"]
    window = r.loc[t - pd.offsets.MonthEnd(59):t - pd.offsets.MonthEnd(12)]
    assert len(window) == 48
    assert rows.loc[t, "ltrev"] == pytest.approx((1 + window).prod() - 1)


def test_industry_leaders(market):
    p = market.panel
    now = p[p["month"] == "2006-03-31"].copy()
    now["ind"] = now["siccd"] // 100
    checked = 0
    for _, g in now.groupby("ind"):
        rank = g["me"].rank(pct=True)
        big = g[(rank > .7) & g["ret"].notna()]
        small = g[rank <= .3]
        if len(big) >= 3:
            np.testing.assert_allclose(small["leaders"], np.average(big["ret"], weights=big["cap"]))
            assert g.loc[rank > .3, "leaders"].isna().all()
            checked += 1
        else:
            assert g["leaders"].isna().all()
    assert checked


def test_dividend_due(daily, rows):
    paid = set(daily.index[daily["dlyorddivamt"] > 0].to_period("M"))
    checked = {0: 0, 1: 0}
    for t in rows.loc["2001":"2008"].index:
        coming = t.to_period("M") + 1
        if not any(coming - k in paid for k in range(1, 13)):
            assert np.isnan(rows.loc[t, "dividend_due"])
            continue
        want = (coming - 12 in paid) or (coming - 3 in paid and coming - 6 in paid)
        assert rows.loc[t, "dividend_due"] == want
        checked[int(want)] += 1
    assert min(checked.values()) > 10


def test_splits_listings_and_index_changes(market):
    root, p = market.root, market.panel
    s = pd.read_parquet(root / "processed" / "distributions.parquet")
    s = s[s["disfacshr"] >= .25]
    now = p[p["month"] == "2006-03-31"].set_index("permno")
    want = set(s.loc[s["disexdt"].between("2005-04-01", "2006-03-31"), "permno"])
    assert set(now.index[now["recent_split"] == 1]) == want & set(now.index) and len(want) > 3
    assert (now["recent_split"].notna()).all()

    first = market.truth["daily"].groupby("permno")["dlycaldt"].min()
    q = p[p["month"] == "1998-03-31"].set_index("permno")
    age = (1998 * 12 + 3) - (first.dt.year * 12 + first.dt.month).reindex(q.index)
    np.testing.assert_array_equal(q["new_listing"], np.where(age == 0, np.nan, (age <= 35).astype(float)))
    assert (q["new_listing"] == 1).sum() > 3

    m = pd.read_parquet(root / "processed" / "sp500_membership.parquet")
    inside = lambda c: m[m[c].between("2005-04-01", "2006-03-31")].groupby("permno")[c].max()      # noqa: E731
    added, removed = inside("start_date").reindex(now.index), inside("end_date").reindex(now.index)
    both = added.notna() & removed.notna()
    want = np.where(removed.notna() & (~both | (removed > added)), 1.0, np.where(added.notna(), 0.0, np.nan))
    np.testing.assert_array_equal(now["index_change"], want)
    assert (want == 1).sum() > 3 and (want == 0).sum() > 3


def test_members_of_today_did_not_leave_the_index(protocol, tmp_path):
    from edgetest.config import load_data_config
    from edgetest.db import Database
    from edgetest.seal import Seal, closed
    from edgetest.synthetic import write_market
    write_market(tmp_path, n_stocks=80, end="2017-12-29")
    for seal in (closed(protocol), Seal(None)):
        db = Database(load_data_config(root=tmp_path), seal, protocol.date("history_start"))
        gone = db.df('SELECT "end" FROM sp500_ended')["end"]
        assert len(gone) > 20 and gone.max() < (seal.cutoff or pd.Timestamp("2017-12-29"))


def test_balance_sheet_measures(market):
    t = market.truth["statements"].query("permno == @STOCK").set_index("datadate")
    s = market.statements[market.statements["permno"] == STOCK].set_index("datadate")
    q = s.index[s["noa"].notna() & s["cashprof"].notna() & s["fsigns"].notna()][3]
    y = q - pd.offsets.QuarterEnd(4)
    now, ago = t.loc[q], t.loc[y]
    year, before = t.loc[:q].iloc[-4:], t.loc[:y].iloc[-4:]
    assert s.loc[q, "noa"] == pytest.approx((now["dlcq"] + now["dlttq"] + now["ceqq"] - now["cheq"]) / ago["atq"])
    research = year["xrdq"].sum() if year["xrdq"].notna().all() else 0
    profit = 400 - year["cogsq"].sum() - (80 - research)
    change = lambda c: now[c] - ago[c]                                      # noqa: E731
    assert s.loc[q, "cashprof"] == pytest.approx((profit - change("rectq") - change("invtq") + change("apq")) / now["atq"])
    ib, ib0 = year["ibq"].sum(), before["ibq"].sum()
    margin = lambda x: 1 - x["cogsq"].sum() / 400                            # noqa: E731
    signs = [ib > 0, True, 36 > ib, ib / now["atq"] > ib0 / ago["atq"], now["dlttq"] / now["atq"] < ago["dlttq"] / ago["atq"],
             now["actq"] / now["lctq"] > ago["actq"] / ago["lctq"], margin(year) > margin(before), now["atq"] < ago["atq"]]
    assert s.loc[q, "fsigns"] == sum(signs)


def test_improving_companies_are_cheap(market):
    p = market.panel[market.panel["month"] == "2006-03-31"]
    limit = p.loc[p["exch"] == "N", "bm"].quantile(.8)
    x = p[p["fscore"].notna()]
    assert (x["bm"] > limit).all() and x["fscore"].between(0, 9).all() and len(x) > 5
    assert (x.loc[x["fscore"] >= 7, "improving"] == 1).all() and (x.loc[x["fscore"] <= 3, "improving"] == 0).all()
    assert x.loc[x["fscore"].between(4, 6), "improving"].isna().all()


def test_failure_risk(market):
    """Rebuilt for one month with plain pandas."""
    p, t = market.panel, pd.Timestamp("2006-03-31")
    from edgetest import fundamentals as fnd
    a = fnd.as_of(p, market.statements, ["ltq", "cheq", "niq", "be"], 366)
    me, debt = p["me"], a["ltq"] * 1e6
    keep = p["month"] == t
    phi = .5 ** (1 / 3)

    def back(x, k):
        s = pd.Series(x.to_numpy(), pd.MultiIndex.from_frame(p[["permno", "month"]]))
        return s.reindex(pd.MultiIndex.from_arrays([p.loc[keep, "permno"], [t - pd.offsets.MonthEnd(k)] * keep.sum()])).to_numpy()

    income = a["niq"] * 1e6 / (me + debt)
    w = np.array([1, .5, .25, .125])
    nimta = sum(wi * back(income, k) for wi, k in zip(w, (0, 3, 6, 9))) / w.sum()
    total = (p["cap"] * p["fwd_ret"]).groupby(p["month"]).sum() / p["cap"].where(p["fwd_ret"].notna()).groupby(p["month"]).sum()
    mkt = p["month"].map(total.shift(1))
    ex = np.log1p(p["ret"]) - np.log1p(mkt)
    w = phi ** np.arange(12)
    exret = sum(wi * back(ex, k) for k, wi in enumerate(w)) / w.sum()
    d = market.truth["daily"]
    d = d[d["dlycaldt"].between("2006-01-01", t) & d["dlyret"].notna()]
    sigma = d.groupby("permno")["dlyret"].agg(lambda x: np.sqrt(252 * (x**2).sum() / (len(x) - 1))).reindex(p.loc[keep, "permno"]).to_numpy()
    m, l_, c, be = me[keep].to_numpy(), debt[keep].to_numpy(), a["cheq"][keep].to_numpy() * 1e6, a["be"][keep].to_numpy() * 1e6
    clip = lambda x: np.clip(x, *np.nanquantile(x, [.05, .95]))             # noqa: E731
    want = (-20.264 * clip(nimta) + 1.416 * clip(l_ / (m + l_)) - 7.129 * clip(exret) + 1.411 * clip(sigma)
            - .045 * clip(np.log(m / np.sort(m)[-500:].sum())) - 2.132 * clip(c / (m + l_)) + .075 * clip(m / (be + .1 * (m - be)))
            - .058 * np.log(np.minimum(p.loc[keep, "prc"].to_numpy(), 15)))
    want[p.loc[keep, "prc"].to_numpy() < 1] = np.nan
    got = p.loc[keep, "distress"].to_numpy()
    assert np.isfinite(got).sum() > 50
    np.testing.assert_allclose(got, want, rtol=1e-6)
