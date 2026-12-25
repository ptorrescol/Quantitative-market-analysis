"""The ratio machine: ratios by hand, no look-ahead, a planted effect is found, noise is not."""
import numpy as np
import pandas as pd
import pytest

from edgetest import fundamentals as fnd
from edgetest import ratios
from edgetest.config import load_data_config
from edgetest.db import Database
from edgetest.portfolios import SortSpec, run_sort
from edgetest.seal import Seal, closed
from edgetest.stats import mean_test
from edgetest.synthetic import write_market

BOTH = ["ratio_machine", "ratio_average"]
SIC = [1311, 2000, 2830, 3570, 4911, 5311, 6020, 7370]


def world(protocol, premium=0.0, common=0.0, seed=0, n=240, start="1984-01-31", end="1999-12-31"):
    """Companies whose items move around habits of their own, some items missing.

    `premium`: monthly return for one standard deviation more in the habit behind costs over sales, after the report.
    `common`: spread of a monthly shock to all stocks with much debt, which pays nothing on average."""
    rng = np.random.default_rng(seed)
    months = pd.date_range(start, end, freq="ME")
    ends = pd.date_range("1984-03-31", end, freq="QE")
    T, Q = len(months), len(ends)

    def slow(keep):
        z = rng.standard_normal((Q, n))
        for q in range(1, Q):
            z[q] = keep * z[q - 1] + np.sqrt(1 - keep ** 2) * z[q]
        return z

    habit = {c: rng.normal(-1, .4, n) + .15 * slow(.8) for c in ratios.ITEMS}
    cost, debt = slow(.9), slow(.95)
    habit["cogsq"], habit["dlttq"] = np.log(.6) + .2 * cost, np.log(.2) + .5 * debt
    assets = np.exp(rng.normal(6, 1.5, n) + np.cumsum(rng.normal(.02, .03, (Q, n)), axis=0))
    q, i = (x.ravel() for x in np.meshgrid(np.arange(Q), np.arange(n), indexing="ij"))
    f = pd.DataFrame({"gvkey": np.char.mod("%06d", i), "permno": 10001 + i, "datadate": ends[q], "fqtr": ends.quarter.to_numpy()[q].astype(float),
                      "rdq": ends[q] + pd.to_timedelta(rng.integers(20, 60, len(q)), "D")})
    f = f.assign(**{c: np.where(rng.random(len(q)) < .1, np.nan, (assets * np.exp(h)).ravel()) for c, h in habit.items()})
    f["atq"], f["saleq"] = assets.ravel(), (assets * np.exp(habit["saleq"])).ravel()
    f["cogsq"] = f["saleq"] * np.exp(habit["cogsq"]).ravel()
    for c in ("datadate", "rdq"):
        f[c] = f[c].astype("datetime64[us]")
    s = fnd.clean(f, protocol)[0]
    beta = 1 + .3 * rng.standard_normal(n)
    p = pd.DataFrame({"permno": np.tile(np.arange(n) + 10001, T), "month": np.repeat(months, n).astype("datetime64[us]"),
                      "siccd": np.tile(rng.choice(SIC, n), T).astype(float), "beta": np.tile(beta, T), "age": 60,
                      "exch": np.tile(rng.choice(["N", "Q"], n), T), "half_spread": .001,
                      "cap": np.exp(np.tile(rng.normal(19, 1.5, n), T) + .05 * rng.standard_normal(n * T)),
                      "investable": np.tile(rng.random(n) < .8, T)})
    p["me"], p["permco"], p["ret_month"] = p["cap"], p["permno"], p["month"] + pd.offsets.MonthEnd(1)
    seen = fnd.as_of(p, s.assign(at=(s["datadate"].dt.year - 1984) * 4 + s["datadate"].dt.quarter - 1), ["at"], 366)["at"].to_numpy()
    k, who = np.nan_to_num(seen).astype(int), p["permno"].to_numpy() - 10001
    month = np.repeat(np.arange(T), n)
    shock = common * rng.standard_normal(T)
    p["fwd_ret_skip"] = (.08 * rng.standard_normal(n * T) + p["beta"] * (.007 + .04 * rng.standard_normal(T))[month]
                         + np.where(np.isfinite(seen), premium * cost[k, who] + shock[month] * debt[k, who], 0))
    return p, f, s


@pytest.fixture(scope="module")
def planted(protocol):
    p, f, s = world(protocol, premium=.01)
    return p, f, s, ratios.scores(p, s)


def test_every_ratio_once():
    d = ratios.names()
    assert len(d) == ratios.COUNT == 1872 and not d.duplicated().any()
    twice = d[d["way"].isin(["level", "shift"])]
    pair = [tuple(sorted(x)) for x in zip(twice["x"], twice["y"])]
    assert not pd.DataFrame(pair).assign(way=twice["way"].to_numpy()).duplicated().any() and all(a != b for a, b in pair)
    assert not {"cap", "me", "prc"} & {*d["x"], *d["y"]}                    # no market value anywhere


def test_ratios_by_hand(protocol, planted):
    """Four kinds of ratio of a few stocks, from the raw reports."""
    p, f, _, _ = planted
    month = pd.Timestamp("1992-04-30")
    rows, m = ratios.gather(p, fnd.clean(f, protocol)[0])[1992 * 12 + 3]
    d = ratios.names()
    x = np.hstack(list(ratios.ratios(m)))
    col = {k: i for i, k in enumerate(zip(d["way"], d["x"], d["y"]))}
    done = 0
    for j, who in enumerate(p["permno"].to_numpy()[rows][:60]):
        g = f[(f["permno"] == who)].sort_values("datadate").reset_index(drop=True)
        k = g.index[g["rdq"] < month].max()                                 # reported at least a day before
        now, old = g.loc[k - 3:k], g.loc[k - 7:k - 4]
        a, a0, i, i0 = now["atq"].iloc[-1], old["atq"].iloc[-1], now["ibq"].sum(skipna=False), old["ibq"].sum(skipna=False)
        want = {("level", "ibq", "atq"): i / a, ("growth", "ibq", "atq"): (i - i0) / a0, ("shift", "ibq", "atq"): i / a - i0 / a0,
                ("quarter", "ibq", "atq"): (now["ibq"].iloc[-1] - old["ibq"].iloc[-1]) / a0,
                ("growth", "atq", "atq"): a / a0 - 1, ("level", "cheq", "atq"): now["cheq"].iloc[-1] / a}
        n = now.iloc[-1]
        want["level", "atq", ratios.CAPITAL] = a / (n["dlttq"] + n["ceqq"] + np.nan_to_num(n["pstkq"]) + np.nan_to_num(n["mibq"]))
        for key, v in want.items():
            np.testing.assert_allclose(x[j, col[key]], v, rtol=2e-4, atol=2e-5)
        done += np.isfinite(i + i0)
    assert done > 15


def test_ranks_by_hand(rng):
    x = np.array([[3.0, 1.0], [1.0, 1.0], [2.0, np.nan], [2.0, 5.0], [np.inf, 1.0]])
    x[4, 0] = np.nan
    member, w = np.array([[1.0, 0], [1, 0], [1, 0], [0, 1], [0, 1]]), np.array([1.0, 3, 1, 2, 5])
    z = ratios.ranks(x, member, w)
    raw = np.array([.375, -.375, 0, 0])                                     # ranks 4, 1, 2.5, 2.5 of 4
    mean = (raw[0] + 3 * raw[1] + raw[2]) / 5
    np.testing.assert_allclose(z[:, 0], [raw[0] - mean, raw[1] - mean, raw[2] - mean, 0, 0], atol=1e-7)
    np.testing.assert_allclose(z[:, 1], [0, 0, 0, (.375 - (.375 * 2 - .125 * 5) / 7), (-.125 - (.375 * 2 - .125 * 5) / 7)], atol=1e-7)


def test_mix_by_hand(rng):
    R = rng.normal(.01, .05, (40, 90)) @ rng.normal(0, 1, (90, 90))
    S, mean = np.cov(R.T, bias=True), R.mean(axis=0)
    pull = np.trace(S) / (ratios.BELIEF ** 2 / 12 * 40)
    np.testing.assert_allclose(ratios.mix(R), np.linalg.solve(S + pull * np.eye(90), mean), rtol=1e-8)
    assert np.corrcoef(ratios.mix(R, 1e-6), mean)[0, 1] > .999999            # a hopeless belief leaves the averages


def test_learning_by_hand(planted):
    """The return of a ratio's portfolio is a regression coefficient with size and beta held fixed."""
    m = ratios.gather(planted[0], planted[2])[1992 * 12 + 3][1]
    R, spread = ratios.learn(m, None)
    use = np.isfinite(m.ret)
    w = m.weight[use] / m.weight[use].sum()
    y = np.clip(m.ret[use], *np.quantile(m.ret[use], [.01, .99]))
    Z = np.hstack(list(ratios.ranked(m)))[use]
    X = np.column_stack([np.ones(use.sum()), m.size_beta[use]])
    for j in (0, 700, 1500):
        z = Z[:, j] - X @ np.linalg.solve((X.T * w) @ X, (X.T * w) @ Z[:, j])
        assert R[j] == pytest.approx(w @ (z * y), abs=1e-9) and spread[j] == pytest.approx(w @ Z[:, j] ** 2, rel=1e-5)


def test_planted_effect_is_found(planted):
    p, _, _, (s, models, spread) = planted
    p = p.join(s)
    assert min(models) == 1989 and p.loc[s["ratio_machine"].notna(), "month"].min() == pd.Timestamp("1989-12-31")
    for name in BOTH:
        got = mean_test(run_sort(p[p["month"] >= "1989-12-31"], SortSpec(name, n_bins=5, weighting="ew")).ls, 12)
        assert got["t"] > 5 and .01 < got["mean"] < .03                     # a perfect fifth would earn 0.028
    d = ratios.names()
    heft = pd.Series(np.abs(models[1999][0][:, 0]) * np.sqrt(spread)).groupby((d["x"] == "cogsq") | (d["y"] == "cogsq")).mean()
    assert heft[True] > 2 * heft[False]


def test_noise_gives_nothing(protocol):
    got = []
    for seed in range(4):
        p, _, s = world(protocol, common=.02, seed=seed, n=160)
        p = p.join(ratios.scores(p, s)[0])
        got.append(run_sort(p[p["month"] >= "1989-12-31"], SortSpec("ratio_machine", n_bins=5)).ls)
    assert abs(mean_test(pd.concat(got), 12)["t"]) < 3


@pytest.mark.parametrize("cut", ["1992-12-31", "1995-05-31"])
def test_the_future_changes_nothing(protocol, planted, cut):
    p, raw, _, (before, *_) = planted
    cut, rng = pd.Timestamp(cut), np.random.default_rng(1)
    bad, later = raw.copy(), raw["rdq"] >= cut                              # reported too late to be used at the cut
    bad.loc[later, ratios.ITEMS] = rng.lognormal(3, 3, (later.sum(), len(ratios.ITEMS)))
    unknown = p["month"] > cut - pd.offsets.MonthEnd(2)
    q = p.assign(fwd_ret_skip=np.where(unknown, 9 * rng.random(len(p)), p["fwd_ret_skip"]))
    after = ratios.scores(q, fnd.clean(bad, protocol)[0])[0]
    early = p["month"] <= cut
    assert before.loc[early, BOTH].notna().any().all()
    pd.testing.assert_frame_equal(after[early], before[early])
    assert not np.allclose(after[~early].fillna(0), before[~early].fillna(0))


def test_the_fit_uses_returns_that_were_complete_and_no_others(planted):
    p, _, s, (before, *_) = planted
    december, rng = p["month"] == "1992-12-31", np.random.default_rng(3)

    def changed_from(month):
        return ratios.scores(p.assign(fwd_ret_skip=np.where(p["month"] >= month, rng.random(len(p)), p["fwd_ret_skip"])), s)[0]

    pd.testing.assert_frame_equal(changed_from("1992-11-30")[december], before[december])
    assert not np.allclose(changed_from("1992-10-31").loc[december, BOTH].dropna(), before.loc[december, BOTH].dropna())


def test_data_can_end_anywhere(planted):
    p, _, s, (before, *_) = planted
    short = p[p["month"] <= "1996-08-31"]
    after = ratios.scores(short, s[s["datadate"] <= "1996-08-31"])[0]
    pd.testing.assert_frame_equal(after, before.loc[short.index])


def test_who_gets_a_score(planted):
    p, _, _, (s, *_) = planted
    use = p["month"] >= "1990-01-01"
    bank = p["siccd"] == 6020
    assert not s.loc[bank, BOTH].notna().any(axis=None) and s.loc[use & ~bank, BOTH].notna().all(axis=None)
    m = s.loc[use & ~bank, "ratio_machine"] * np.sqrt(p["cap"])
    assert abs(m.groupby(p["month"]).sum()).max() < 1e-6                    # measured from the average of the month


def test_many_workers_give_the_same(planted, monkeypatch):
    """The path for real data, with processes."""
    p, _, s, (before, *_) = planted
    monkeypatch.setenv("SLURM_CPUS_PER_TASK", "2")
    real = ratios.run_all
    monkeypatch.setattr(ratios, "run_all", lambda fn, tasks, extra, heavy: real(fn, tasks, extra, True))
    pd.testing.assert_frame_equal(ratios.scores(p, s)[0], before, rtol=1e-6)


def test_the_past_is_the_same_with_the_seal_open(protocol, tmp_path, make_market, capsys):
    a = make_market(n_stocks=100, poison=True).panel
    said = capsys.readouterr().out
    b = make_market(n_stocks=100, poison=True, seal=Seal(None)).panel
    again = capsys.readouterr().out
    k = ["permno", "month"]
    x, y = a.set_index(k)[[*BOTH, "ratio_eligible"]], b.set_index(k)[[*BOTH, "ratio_eligible"]]
    assert x["ratio_machine"].notna().sum() > 5000 and y.index[-1][1].year == 2017
    pd.testing.assert_frame_equal(y.loc[x.index], x)
    log = [[z for z in t.splitlines() if z.startswith("[ratio machine]")] for t in (said, again)]
    assert log[0] == log[1] and len(log[0]) > 10                            # and the log says nothing about later years


def test_accounts_from_before_the_first_year_are_not_read(protocol, tmp_path):
    write_market(tmp_path, n_stocks=60, end="1996-12-31")
    cfg = load_data_config(root=tmp_path)
    path = tmp_path / cfg["sources"]["accounts"]["path"]
    f = pd.read_parquet(path)
    old = f[f["datadate"].dt.year == f["datadate"].dt.year.min()]
    pd.concat([old.assign(datadate=old["datadate"] - pd.DateOffset(years=4)), f]).to_parquet(path)
    start = protocol.date("history_start")
    db = Database(cfg, closed(protocol), start)
    for view in ("accounts", "fundamentals"):
        assert db.df(f"SELECT min(datadate) AS d FROM {view}")["d"][0] >= start


def test_missing_items_stop_nothing_and_a_missing_file_stops_only_this(protocol, tmp_path, capsys):
    write_market(tmp_path, n_stocks=60, end="1996-12-31")
    path = tmp_path / "processed" / "fundamentals.parquet"
    pd.read_parquet(path).drop(columns=["aqcq_derived", "gdwlq", "rectq"]).to_parquet(path)
    cfg = load_data_config(root=tmp_path)
    cfg["sources"]["fundamentals"]["columns"].pop("rectq")
    db = Database(cfg, closed(protocol), protocol.date("history_start"))
    assert "accounts: these items are not in the file and stay empty: ['rectq', 'gdwlq', 'aqcq_derived']" in capsys.readouterr().out
    assert db.df("SELECT count(gdwlq) AS a, count(atq) AS b FROM accounts").iloc[0].tolist()[0] == 0
    cfg["sources"]["accounts"]["columns"]["gvkey"] = "nothing"              # without it nothing can be matched
    db = Database(cfg, closed(protocol), protocol.date("history_start"))
    panel = pd.DataFrame({"permno": [1]})
    assert ratios.add(db, panel) is panel and len(db.df("SELECT 1 FROM fundamentals LIMIT 1"))
