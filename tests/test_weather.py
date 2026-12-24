"""Weather in the accounts: planted effects, noise, and no look into the future."""
import numpy as np
import pandas as pd
import pytest

from edgetest import weather as wx
from edgetest.config import load_data_config
from edgetest.db import Database
from edgetest.fundamentals import clean
from edgetest.seal import Seal, closed
from edgetest.synthetic import simulate_weather, write_market

INDUSTRIES = [4900, 5300, 2000, 7300, 1300, 3500, 2800, 6000]


@pytest.fixture(scope="module")
def climate():
    return simulate_weather(3, "2004-12-31")


def world(protocol, climate, strength, seed=0, n=240, end="2004-12-31", odd_years=True, persistent=False):
    """Companies whose profit moves with the heating news of the Northeast: up in SIC 49, down in 53, no effect
    elsewhere. A quarter of them close their fiscal quarters one month off the calendar."""
    rng = np.random.default_rng(seed)
    months = pd.date_range("1984-01-31", end, freq="ME")
    ends = pd.date_range("1984-03-31", end, freq="ME")
    sic = np.repeat(INDUSTRIES, n // len(INDUSTRIES))
    beta = strength * (np.where(sic == 4900, 1.0, 0) - np.where(sic == 5300, 1.0, 0))
    news = wx.news(climate)
    k = wx.number(ends)
    x = news.between(k - 3, k)[:, HEAT]
    rows = []
    for i in range(n):
        own = (ends.month % 3 == (1 if odd_years and i % 4 == 0 else 0))
        e = rng.normal(0, 1, own.sum())
        profit = 2 + beta[i] * x[own] + (e.cumsum() if persistent else e)
        rows.append(pd.DataFrame({"gvkey": f"{i:06d}", "permno": 10001 + i, "datadate": ends[own], "fqtr": ends[own].quarter.astype(float),
                                  "atq": 100.0, "saleq": 50 + rng.normal(0, 1, own.sum()), "niq": profit, "ibq": profit, "ceqq": 50.0,
                                  "rdq": ends[own] + pd.to_timedelta(rng.integers(25, 55, own.sum()), "D")}))
    f = pd.concat(rows, ignore_index=True)
    for c in ("datadate", "rdq"):
        f[c] = f[c].astype("datetime64[us]")
    p = pd.DataFrame({"permno": np.tile(np.arange(n) + 10001, len(months)), "month": np.repeat(months, n), "siccd": np.tile(sic, len(months))})
    p["month"] = p["month"].astype("datetime64[us]")
    return p, f, clean(f, protocol)[0], beta


HEAT = 1                                                                    # "hdd Northeast" among the ten numbers


def test_news_by_hand(climate):
    n = wx.news(climate)
    w = climate[climate["region"] == "Northeast"].set_index("known")["hdd"]
    own = {m: w[m] - np.mean([w[m - pd.offsets.MonthEnd(12 * k)] for k in range(1, 16)]) for m in w.index if m.year >= 1981}
    s = pd.Series(own)
    s = s / s[:"1989-12-31"].std()
    q = wx.number(["1996-02-29"])
    assert n.between(q - 3, q)[0, HEAT] == pytest.approx(s["1995-12-31":"1996-02-29"].sum())
    wet = climate.assign(x=climate["prcp"] * climate["pop"]).groupby("known")[["x", "pop"]].sum()
    wet = wet["x"] / wet["pop"]
    m = [pd.Timestamp("1996-02-29"), pd.Timestamp("1997-02-28")]
    d = [wet[t] - np.mean([wet[t - pd.offsets.MonthEnd(12 * k)] for k in range(1, 16)]) for t in m]
    got = n.between(wx.number(m) - 1, wx.number(m))[:, 8]
    assert got[0] / got[1] == pytest.approx(d[0] / d[1])                    # the national numbers weigh regions by people
    assert np.isnan(n.between([0], q)).all() and np.isnan(n.between(q, q + 5000)).all()


def test_coefficients_by_hand(protocol, climate):
    """Grouped sums against ordinary weighted ridge regressions, one row per report."""
    p, _, s, _ = world(protocol, climate, .5, n=80, end="1992-12-31")
    d = wx.reports(s, p, "ibq")
    d["company"] = d["gvkey"].astype(int)
    first = d["month"].min()
    m, n = np.arange(first, d["month"].max() + 1), wx.news(climate)
    change = n.between(m - 3, m) - n.between(m - 15, m - 12)
    model = wx.fit(d, change, first)
    X, q = change[d["month"] - first], d["month"].to_numpy() // 3
    y = d["y"].to_numpy().copy()
    for k in np.unique(q):
        lo, mid, hi = np.quantile(y[q == k], [.05, .5, .95])
        y[q == k] = np.clip(y[q == k], lo, hi) - mid

    def ridge(r, w, strength, toward):
        A = (X[r] * w[:, None]).T @ X[r] + strength * np.eye(10)
        return np.linalg.solve(A, X[r].T @ (w * y[r]) + strength * toward)

    size = pd.Series(q).groupby(q).transform("size").to_numpy()
    everyone = ridge(np.arange(len(d)), 1 / (1 + .1 * (size - 1)), wx.PULL_INDUSTRY[1], np.zeros(10))
    np.testing.assert_allclose(model.everyone[1], everyone, atol=1e-12)
    r = np.flatnonzero(d["industry"] == 49)
    size = pd.Series(q[r]).groupby(q[r]).transform("size").to_numpy()
    industry = ridge(r, 1 / (1 + .1 * (size - 1)), wx.PULL_INDUSTRY[1], everyone)
    np.testing.assert_allclose(model.by_industry[1][list(model.industries).index(49)], industry, atol=1e-12)
    who = d.loc[r[0], "company"]
    r = np.flatnonzero(d["company"] == who)
    own = ridge(r, np.ones(len(r)), wx.PULL_COMPANY[2], industry)
    k = wx.PULLS.index((1, 2))
    np.testing.assert_allclose(model.predict(k, np.array([who]), np.array([49]), np.eye(10)[[HEAT]]), own[HEAT], atol=1e-12)
    assert model.predict(k, np.array([who + 1000]), np.array([49]), np.eye(10)[[HEAT]])[0] == pytest.approx(industry[HEAT])
    assert model.predict(k, np.array([who + 1000]), np.array([99]), np.eye(10)[[HEAT]])[0] == pytest.approx(everyone[HEAT])


def test_planted_effect_is_learned(protocol, climate):
    p, _, s, beta = world(protocol, climate, .5)
    out, tables = wx.weather_signals(p, s, climate)
    t = tables["weather_news"]
    t = t[t["year"] >= 1990]
    assert wx.stats.mean_test(t.set_index("quarter")["skill"], 4)["t"] > 4
    x = pd.Series(np.tile(beta, p["month"].nunique()))
    last = wx.fnd.as_of(p, s, ["atq"], 200)["datadate"]
    n = wx.news(climate).between(wx.number(last.fillna(p["month"])), wx.number(p["month"]))
    want, use = x * n[:, HEAT], (p["month"] >= "1992-01-01") & (x != 0) & out["weather_news"].notna()
    assert use.sum() > 5000 and np.corrcoef(want[use], out.loc[use, "weather_news"])[0, 1] > .8
    sales = tables["weather_sales"]                                         # sales are pure noise here
    assert abs(wx.stats.mean_test(sales[sales["year"] >= 1990].set_index("quarter")["skill"], 4)["t"]) < 3


@pytest.mark.parametrize("persistent", [False, True])
def test_noise_has_no_skill(protocol, persistent):
    """Six worlds without any effect. Profits that bounce back after a year must not look like skill either."""
    s = []
    for seed in range(6):
        c = simulate_weather(50 + seed, "2004-12-31")
        p, _, f, _ = world(protocol, c, 0, seed, persistent=persistent)
        t = wx.weather_signals(p, f, c)[1]["weather_news"]
        s.append(t.loc[t["year"] >= 1990, "skill"])
    s = pd.concat(s)
    assert len(s) > 300 and abs(s.mean()) < 3 * s.std() / len(s) ** .5 and abs(s.mean()) < .015


@pytest.mark.parametrize("cut", ["1995-06-30", "1998-12-31"])
def test_the_future_changes_nothing(protocol, climate, cut):
    p, raw, s, _ = world(protocol, climate, .5)
    before, t0 = wx.weather_signals(p, s, climate)
    cut, rng = pd.Timestamp(cut), np.random.default_rng(1)
    dirty = climate.copy()
    later = dirty["known"] > cut
    dirty.loc[later, ["hdd", "cdd", "prcp", "snow"]] = rng.random((later.sum(), 4)) * 1e4
    bad = raw.copy()                                                        # everything published after the cut, even about older quarters
    later = bad["rdq"] >= cut
    bad.loc[later, ["ibq", "saleq", "atq"]] = rng.random((later.sum(), 3)) * 1e6
    q = p.assign(siccd=np.where(p["month"] > cut, 1234, p["siccd"]))
    after, t1 = wx.weather_signals(q, clean(bad, protocol)[0], dirty)
    early = p["month"] <= cut
    assert before[early].notna().any().all()
    np.testing.assert_allclose(after[early], before[early], rtol=0, atol=1e-9)
    assert not np.allclose(after[~early].fillna(0), before[~early].fillna(0))
    # Data that ends at the cut, as in the sealed run, gives the same numbers as data that goes on.
    short, _ = wx.weather_signals(p[early], clean(raw[raw["rdq"] < cut], protocol)[0], climate[climate["known"] <= cut])
    np.testing.assert_allclose(short, before[early], rtol=0, atol=1e-9)


def test_a_reported_quarter_leaves_the_signal(protocol, climate):
    """The signal covers the months after the last reported quarter, and nothing once that report is too old."""
    p, raw, s, _ = world(protocol, climate, .5, odd_years=False)
    f = raw[(raw["permno"] != 10002) | (raw["datadate"] < "1997-01-01") | (raw["datadate"] > "1998-01-01")].copy()
    f.loc[(f["permno"] == 10002) & (f["datadate"] == "1996-12-31"), "rdq"] = pd.Timestamp("1997-02-27")
    f.loc[(f["permno"] == 10002) & (f["datadate"] == "1996-09-30"), "rdq"] = pd.Timestamp("1996-10-25")
    s = clean(f, protocol)[0]
    out, _ = wx.weather_signals(p, s, climate)
    got = out["weather_news"][p["permno"] == 10002].set_axis(p.loc[p["permno"] == 10002, "month"])
    d = wx.reports(s, p, "ibq")
    d["company"] = d["gvkey"].astype(int)
    n = wx.news(climate)
    models, _ = wx.learn(d, n, range(wx.FIRST_FIT, 1998))
    model, k = models[1996]
    m = wx.number(["1997-01-31"])
    for month, after in (("1997-01-31", "1996-09-30"), ("1997-02-28", "1996-12-31"), ("1997-06-30", "1996-12-31")):
        x = n.between(wx.number([after]), wx.number([month]))
        assert got[month] == pytest.approx(model.predict(k, np.array([1]), np.array([49]), x)[0], abs=1e-12)
    assert m[0] - wx.number(["1996-09-30"])[0] == 4
    assert got["1997-08-31":"1998-03-31"].isna().all()                      # 243 days after the last reported quarter


def test_a_report_counts_only_once_it_is_public(protocol, climate):
    p, raw, s, _ = world(protocol, climate, .5, n=80, end="1992-12-31")
    d = wx.reports(s, p, "ibq").set_index(["gvkey", "month"])
    one = raw[raw["gvkey"] == "000005"].set_index("datadate")
    q, old = pd.Timestamp("1990-06-30"), pd.Timestamp("1989-06-30")
    r = d.loc[("000005", wx.number([q])[0])]
    assert r["public"] == one.loc[q, "rdq"] + pd.Timedelta(days=1)
    assert r["y"] == pytest.approx((one.loc[q, "ibq"] - one.loc[old, "ibq"]) / 100)
    raw.loc[(raw["gvkey"] == "000005") & (raw["datadate"] == old), "rdq"] = pd.Timestamp("1991-03-15")          # last year's came later
    d = wx.reports(clean(raw, protocol)[0], p, "ibq").set_index(["gvkey", "month"])
    assert d.loc[("000005", wx.number([q])[0]), "public"] == pd.Timestamp("1991-03-16")


def test_odd_fiscal_quarters_get_their_own_months(protocol, climate):
    """A quarter that ends in January holds November to January."""
    n = wx.news(climate)
    m = wx.number(["1995-01-31"])
    single = sum(n.between(wx.number([a]) - 1, wx.number([a])) for a in ("1994-11-30", "1994-12-31", "1995-01-31"))
    np.testing.assert_allclose(n.between(m - 3, m), single)
    p, _, s, beta = world(protocol, climate, 1.0)
    out, tables = wx.weather_signals(p, s, climate)
    odd = ((p["permno"] - 10001) % 4 == 0) & (p["month"] >= "1994-01-01") & (p["siccd"] == 4900) & out["weather_news"].notna()
    last = wx.fnd.as_of(p, s, ["atq"], 200)["datadate"][odd]
    assert set(last.dt.month) == {1, 4, 7, 10}
    x = n.between(wx.number(last), wx.number(p.loc[odd, "month"]))[:, HEAT]
    assert np.corrcoef(x, out.loc[odd, "weather_news"])[0, 1] > .8


def test_weather_file_is_sealed_and_checked(protocol, tmp_path, climate):
    write_market(tmp_path, n_stocks=60, end="2017-12-29", poison=True)
    cfg = load_data_config(root=tmp_path)
    for seal, last in ((closed(protocol), "2016-12-31"), (Seal(None), "2017-12-31")):
        db = Database(cfg, seal, protocol.date("history_start"))
        assert db.df("SELECT max(known) AS d FROM weather")["d"].iloc[0] == pd.Timestamp(last)
    with pytest.raises(ValueError):
        wx.news(climate[climate["known"] != "1990-03-31"])
    with pytest.raises(ValueError):
        wx.news(climate[(climate["known"] != "1990-03-31") | (climate["region"] != "West")])


def test_nothing_after_2016_is_printed(capsys):
    t = pd.DataFrame({"year": [2016, 2017], "quarter": [1, 2], "skill": [.01, .5], "reports": 50, "pull_industry": 1., "pull_company": 1.})
    wx.show({"weather_news": t})
    out = capsys.readouterr().out
    assert "2016" in out and "2017" not in out and "0.5" not in out and "over 1 quarters" in out
