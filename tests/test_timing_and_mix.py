"""Index strategies and the combined edge: hand calculations, false alarms, and planted effects."""
import numpy as np
import pandas as pd
import pytest

from edgetest import mix, timing
from edgetest.config import Protocol


@pytest.fixture(scope="module")
def light(protocol):
    return Protocol({**protocol.raw, "tests": {**protocol["tests"], "bootstrap": 300}, "timing": {**protocol["timing"], "placebo": 300}}, "test")


def index(seed, start="1990-01-01", end="2016-12-31", weekend=0.0, monday=0.0, night=0.0, turn=0.0):
    r = np.random.default_rng(seed)
    days = pd.bdate_range(start, end)
    days = days[r.random(len(days)) > .03]           # holidays
    n = len(days)
    a, b = .0002 + night + .004 * r.standard_normal(n), .0002 - night + .009 * r.standard_normal(n)
    a[timing.week_starts(days)] += weekend
    b[days.weekday == 0] += monday
    b[timing.turn_days(days)[0]] += turn
    d = pd.DataFrame({"night": a, "day": b, "ret": (1 + a) * (1 + b) - 1, "half_spread": .0001, "coverage": 1.0, "stocks": 100}, days)
    d["gap"] = d.index.to_series().diff().dt.days.fillna(1)
    return timing.add_cash(d, pd.Series(.003, pd.date_range("1989-12-31", "2026-12-31", freq="ME")))


def build(name, d):
    return timing.build(name, d, 200, np.random.default_rng(0), pd.Timestamp("1990-01-01"))


def test_week_and_month_edges():
    d = pd.DatetimeIndex(["2020-12-30", "2020-12-31", "2021-01-04", "2021-01-05", "2021-01-06", "2021-01-07", "2021-01-12"])
    assert timing.week_starts(d).tolist() == [True, False, True, False, False, False, True]
    turn, owner = timing.turn_days(d)
    # The sample ends on the 12th, so that day looks like the last of its month; incomplete months are dropped later.
    assert turn.tolist() == [True, True, True, True, True, False, True]
    assert str(owner[1]) == "2021-01" and str(owner[2]) == "2021-01"


def test_each_strategy_by_hand():
    d = index(1)
    m = d.loc["2005-03"]
    first = timing.week_starts(d.index)[d.index.slice_indexer("2005-03-01", "2005-03-31")]
    cash = .003 * m["gap"] / 31
    assert m["cash"].to_numpy() == pytest.approx(cash.to_numpy())
    hold = ((1 + m["night"]) * (1 + m["day"])).prod()
    s = build("weekend_off", d)
    own = ((1 + m["night"].where(~first, m["cash"])) * (1 + m["day"])).prod()
    assert s.gap["2005-03-31"] == pytest.approx(own - hold) and s.net["2005-03-31"] == pytest.approx(own - hold - first.sum() * .0002)
    s = build("night", d)
    assert s.gap["2005-03-31"] == pytest.approx((1 + m["night"]).prod() - (1 + m["day"]).prod())
    assert s.net["2005-03-31"] == pytest.approx((1 + m["night"]).prod() - 1 - len(m) * .0002 - (hold - 1))
    s = build("monday", d)
    mon = m.index.weekday == 0
    assert s.gap["2005-03-31"] == pytest.approx(m.loc[mon, "day"].mean() - m.loc[~mon, "day"].mean())
    s = build("turn_of_month", d)
    before = d.loc["2005-02"].index[-1]
    on = [before, *m.index[:3]]
    off = m.index[3:-1]
    assert s.gap["2005-03-31"] == pytest.approx(d.loc[on, "ret"].mean() - d.loc[off, "ret"].mean())


@pytest.mark.parametrize("name", list(timing.UNIT))
def test_false_alarms_and_shuffled_calendars(name):
    from edgetest.stats import mean_test
    # No effect: every night like every other, night and day alike, cash worth as much as a night.
    t, p = [], []
    for seed in range(120):
        d = index(seed, end="2005-12-31")
        if name == "night":
            r = np.random.default_rng(seed + 500)
            d["night"], d["day"] = .0002 + .006 * r.standard_normal(len(d)), .0002 + .006 * r.standard_normal(len(d))
        d["cash"] = .0002
        s = build(name, d)
        g = s.gap.dropna()
        t.append(mean_test(g)["p"])
        p.append((s.fake >= g.mean()).mean())
    assert (np.array(t) < .05).mean() <= .12         # 120 draws around 5%
    assert np.mean(p) == pytest.approx(.5, abs=.09)  # the shuffled calendars are centred on the truth


@pytest.mark.parametrize("name,effect", [("weekend_off", {"weekend": -.004}), ("monday", {"monday": .004}), ("night", {"night": .001}),
                                         ("turn_of_month", {"turn": .003})])
def test_planted_effects_are_found(light, name, effect):
    B = timing.run_timing({"nasdaq": index(3, **effect), "QQQ fund": index(3, start="1999-03-10", **effect)}, name, "nasdaq", light, n_trials=59)
    assert B.verdict.startswith("Open: passed so far"), (B.verdict, B.checks)
    quiet = timing.run_timing({"nasdaq": index(4)}, name, "nasdaq", light, n_trials=59, prior_exposure="calendar")
    assert quiet.verdict == "False"


def test_index_from_stock_files(market, protocol):
    d = timing.index_days(market.db, market.panel, "Q", protocol)
    assert d.loc["1990":"1992-05", "day"].isna().all() and d.loc["1992-07":, "day"].notna().all()       # opens start in June 1992
    raw = market.truth["daily"]
    raw = raw[raw["permno"] < 90000].sort_values(["permno", "dlycaldt"])
    day, before = pd.Timestamp("2005-03-16"), pd.Timestamp("2005-03-15")
    q = market.panel[(market.panel["month"] == "2005-02-28") & (market.panel["exch"] == "Q")]["permno"]
    x = raw[(raw["dlycaldt"] == day) & raw["permno"].isin(q)].set_index("permno")
    w = raw[raw["dlycaldt"] == before].set_index("permno")["dlycap"].reindex(x.index)
    move = x["dlyprc"] / x["dlyopen"].astype(float) - 1
    assert d.loc[day, "ret"] == pytest.approx(np.average(x["dlyret"], weights=w))
    assert d.loc[day, "day"] == pytest.approx(np.average(move, weights=w))
    assert d.loc[day, "night"] == pytest.approx(np.average((1 + x["dlyret"]) / (1 + move) - 1, weights=w))
    fund = timing.fund_days(market.db, protocol)
    assert fund.index[0] == pd.Timestamp("1999-03-10")
    assert d.index.max() < pd.Timestamp("2017-01-01") and fund.index.max() < pd.Timestamp("2017-01-01")


FAMILIES = {"A": ["H1", "H2"], "B": ["H3"], "C": ["H4"]}


def members(seed, mean=0.0, months=324):
    r = np.random.default_rng(seed)
    x = mean * np.array([1, 1, 3, .5]) + r.standard_normal((months, 4)) * [.02, .02, .06, .01]
    x[:, 1] = x[:, 0] + .002 * r.standard_normal(months)                     # a near copy
    idx = pd.date_range("1990-01-31", periods=months, freq="ME")
    return pd.DataFrame(x, idx, ["H1", "H2", "H3", "H4"])


def test_mix_weights_use_only_the_past_and_share_risk():
    x = members(1)
    w = mix.risk_weights(x, FAMILIES, 36)
    assert w.iloc[:36].isna().all().all() and w.iloc[36:].sum(axis=1).to_numpy() == pytest.approx(1)
    t = 100
    changed = x.copy()
    changed.iloc[t:] *= 50
    pd.testing.assert_series_equal(mix.risk_weights(changed, FAMILIES, 36).iloc[t], w.iloc[t])
    past = x.iloc[t - 36:t]
    risk = [(past[g] @ w.iloc[t][g]).std() for g in FAMILIES.values()]
    assert risk == pytest.approx([risk[0]] * 3)                              # the copy does not count twice
    s = mix.combine(x, x * 0 + .001, FAMILIES, 36)
    assert s["net"].iloc[10] == pytest.approx((w.iloc[46] * x.iloc[46]).sum() - .001)


def test_mix_verdicts(light):
    idx = pd.date_range("1990-01-31", periods=432, freq="ME")
    f = pd.DataFrame(np.random.default_rng(0).normal(0, .03, (432, 6)), idx, ["MKT", "SMB", "HML", "RMW", "CMA", "MOM"])
    fam = {str(i): [f"F{i}"] for i in range(10)}

    def verdict(seed, mean):
        r = np.random.default_rng(seed)
        x = pd.DataFrame(mean + .03 * r.standard_normal((432, 10)), idx, [f"F{i}" for i in range(10)])
        s = mix.combine(x, x * 0 + .0005, fam, 36)
        B = mix.run_mix(s, {-.55: s["net"]}, light, factors=f, n_trials=59, confirm={"earlier_mean": s["net"][:"2016"].mean(), "tests": 3})
        assert B.series["monthly"]["month"].min() == pd.Timestamp("2017-01-31") and list(B.series["monthly"]) == ["month", "ls"]
        assert not any("family" in str(t.to_csv()) for t in B.tables.values())
        return B.verdict
    assert [verdict(s, .006) for s in range(5)].count("Supported") >= 4
    assert [verdict(s, 0) for s in range(5)].count("Supported") == 0
