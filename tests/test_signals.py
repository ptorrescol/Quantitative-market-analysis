"""Every signal against a slow, separate calculation from the raw daily data."""
import numpy as np
import pandas as pd
import pytest

from edgetest.signals import add_beta_hedge, announcement_month, market_return

STOCK = 10100


@pytest.fixture(scope="module")
def raw(market):
    d = market.truth["daily"]
    return d.pivot(index="dlycaldt", columns="permno", values="dlyret"), d


def value(market, col, month, permno=STOCK):
    p = market.panel
    return p.loc[(p["permno"] == permno) & (p["month"] == month), col].iloc[0]


def monthly(r):
    return (1 + r).resample("ME").prod(min_count=1) - 1


def test_max_and_52_week_high(market, raw):
    r, _ = raw
    m = r.loc["2005-03", STOCK]
    assert value(market, "max1", "2005-03-31") == pytest.approx(m.max())
    assert value(market, "max5", "2005-03-31") == pytest.approx(m.nlargest(5).mean())
    price = (1 + r.loc[:"2005-03-31", STOCK].dropna()).cumprod().iloc[-252:]
    assert value(market, "hi52", "2005-03-31") == pytest.approx(price.iloc[-1] / price.max())


def test_idiosyncratic_volatility(market, raw):
    r, _ = raw
    p = market.panel[market.panel["month"] == "2005-02-28"].set_index("permno")["cap"]
    x = r.loc["2005-03", p.index]
    mkt = (x * p).sum(axis=1) / (x.notna() * p).sum(axis=1)
    y = r.loc["2005-03", STOCK]
    slope, const = np.polyfit(mkt, y, 1)
    e = y - const - slope * mkt
    assert value(market, "ivol", "2005-03-31") == pytest.approx(np.sqrt((e**2).sum() / (len(y) - 2)), rel=1e-6)


def test_beta_uses_only_the_past_60_months(market, raw):
    p = market.panel
    t = pd.Timestamp("2005-03-31")
    y = p[p["permno"] == STOCK].set_index("month")["ret"].loc[t - pd.offsets.MonthEnd(59):t]
    # A return is in the panel row of its own month; its market is the one of the row before.
    m = market_return(p, "fwd_ret")
    m.index = m.index + pd.offsets.MonthEnd(1)
    assert len(y) == 60
    assert value(market, "beta", t) == pytest.approx(np.polyfit(m.reindex(y.index), y, 1)[0])


def test_beta_hedge(market):
    p = add_beta_hedge(market.panel, pd.Series(.002, pd.date_range("1984-01-31", "2017-01-31", freq="ME")))
    row = p[(p["permno"] == STOCK) & (p["month"] == "2005-03-31")].iloc[0]
    m = market_return(p, "fwd_ret_skip")["2005-03-31"]
    assert row["fwd_ret_skip_hedged"] == pytest.approx(row["fwd_ret_skip"] - (.6 * row["beta"] + .4) * (m - .002))


def test_seasonality_points_at_the_coming_month(market, raw):
    r = monthly(raw[0][STOCK])
    want = np.mean([r.loc[f"{y}-04"].iloc[0] for y in (2003, 2002, 2001, 2000)])
    assert value(market, "season", "2005-03-31") == pytest.approx(want)


def test_issuance(protocol):
    """10% more shares and a price that doubles: only the shares count, and a split does not."""
    from edgetest.signals import add_price_signals
    months = pd.date_range("2000-01-31", periods=14, freq="ME")
    p = pd.DataFrame({"permno": 1, "month": months, "ret": .0, "retx": 2 ** (1 / 12) - 1, "siccd": 2000.0})
    p["cap"] = 100 * 2 ** (np.arange(14) / 12) * np.where(np.arange(14) >= 5, 1.1, 1)
    p["fwd_ret"] = 0.0
    out = add_price_signals(p)["issuance"]
    assert out.iloc[12] == pytest.approx(np.log(1.1)) and out.iloc[:12].isna().all()


def test_industry_momentum(market):
    p = market.panel
    now = p[p["month"] == "2005-03-31"].copy()
    six = p[p["month"].between("2004-10-31", "2005-03-31")].groupby("permno")["ret"].agg(lambda x: (1 + x).prod() - 1)
    there = set(p.loc[p["month"] == "2004-09-30", "permno"])
    now = now[now["permno"].isin(there)]
    mine = now[now["siccd"] // 100 == now.set_index("permno").loc[STOCK, "siccd"] // 100].set_index("permno")
    want = (mine["cap"] * six[mine.index]).sum() / mine["cap"].sum()
    assert value(market, "indmom", "2005-03-31") == pytest.approx(want)


def test_report_due(market):
    s = pd.DataFrame({"permno": 1, "rdq": pd.to_datetime(["2000-02-10", "2000-05-10", "2000-08-10", "2000-11-10"]), "rdq_known": 1.0})
    p = pd.DataFrame({"permno": [1] * 4 + [2], "month": pd.to_datetime(["2001-01-31", "2001-02-28", "2001-04-30", "2002-01-31", "2001-01-31"])})
    np.testing.assert_array_equal(announcement_month(p, s), [1, 0, 1, np.nan, np.nan])


def test_earnings_surprise(market):
    s = market.statements[market.statements["permno"] == STOCK].set_index("datadate")
    ib = s["ibq"].reindex(pd.date_range("1984-03-31", "2016-12-31", freq="QE"))
    d = ib - ib.shift(4)
    checked = 0
    for q in s.index[s["sue"].notna()]:
        last = d.loc[:q].iloc[-8:]
        if last.notna().all():
            assert s.loc[q, "sue"] == pytest.approx(d[q] / last.std())
            checked += 1
    assert checked > 5
    used = market.panel.dropna(subset=["sue"])
    assert len(used) > 1000


def test_accounting_ratios(market):
    s = market.statements[market.statements["permno"] == STOCK].set_index("datadate").dropna(subset=["gp", "accruals", "roe"])
    q = s.index[len(s) // 2]
    t = market.truth["statements"].query("permno == @STOCK").set_index("datadate")
    year = t.loc[:q].iloc[-4:]
    assert s.loc[q, "gp"] == pytest.approx((400 - year["cogsq"].sum()) / t.loc[q, "atq"])
    a0 = t.loc[:q, "atq"].iloc[-5]
    assert s.loc[q, "accruals"] == pytest.approx((year["ibq"].sum() - 36) / ((t.loc[q, "atq"] + a0) / 2))
    assert s.loc[q, "roe"] == pytest.approx(t.loc[q, "ibq"] / t["seqq"].loc[:q].iloc[-2])
