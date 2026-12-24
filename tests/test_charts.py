"""The chart reader: charts drawn by hand, no look-ahead, a planted shape is found, noise is not."""
from types import SimpleNamespace

import duckdb
import numpy as np
import pandas as pd
import pytest

from edgetest import charts
from edgetest.seal import Seal, closed

BUMP = np.concatenate([np.full(8, .012), np.full(8, -.012)])        # up and down again: no return over the month


def tiny_market(seed: int, effect: float, stocks: int = 120, end="1993-12-31"):
    """Random walks. Every month a third of the stocks show a bump in the last 16 days, and `effect` is
    added to their next return."""
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("1984-01-02", end)
    D, N = len(days), stocks
    logr = .015 * rng.standard_normal((D, N))
    month = days + pd.offsets.MonthEnd(0)
    ends = np.flatnonzero(np.append(month[1:] != month[:-1], True))
    fwd = .08 * rng.standard_normal((len(ends), N))
    for j, e in enumerate(ends[3:], 3):
        hit = rng.random(N) < 1 / 3
        logr[e - 15:e + 1, hit] += BUMP[:, None]
        fwd[j, hit] += effect
    px = 30 * np.exp(np.cumsum(logr, axis=0))
    flat = lambda x: np.asarray(x).ravel()                                # noqa: E731
    daily = pd.DataFrame({"permno": np.tile(np.arange(N) + 1, D), "date": np.repeat(days, N), "prc": flat(px),
                          "retx": flat(np.expm1(logr)), "high": flat(px * 1.006), "low": flat(px * .994),
                          "vol": flat(rng.lognormal(8, .5, (D, N)))})
    panel = pd.DataFrame({"permno": np.tile(np.arange(N) + 1, len(ends)), "month": np.repeat(month[ends], N),
                          "investable": np.tile(np.arange(N) % 5 > 0, len(ends)), "fwd_ret_skip": flat(fwd)})
    return daily, panel


def database(daily: pd.DataFrame):
    con = duckdb.connect()
    con.register("d", daily)
    con.execute("CREATE TABLE daily AS SELECT * REPLACE (CAST(date AS DATE) AS date) FROM d")
    con.execute("CREATE TABLE calendar AS SELECT DISTINCT date FROM daily")
    return SimpleNamespace(con=con, df=lambda q: con.execute(q).df())


def run(daily, panel):
    return charts.add(database(daily), panel)


@pytest.fixture(scope="module")
def planted():
    daily, panel = tiny_market(0, .05)
    return daily, panel, run(daily, panel)


def monthly_corr(p):
    p = p[p["chart"].notna()]
    r = p.groupby("month")[["chart", "fwd_ret_skip"]].rank()
    return r["chart"].groupby(p["month"]).corr(r["fwd_ret_skip"])


def test_planted_shape_is_found_and_noise_is_not(planted):
    found = monthly_corr(planted[2])
    # Known group of a third, 0.05 apart with noise of 0.08: a perfect reader gets a rank correlation of about 0.27.
    assert .15 < found.mean() < .35 and len(found) == 61
    rng = np.random.default_rng(1)
    noise = planted[1].assign(fwd_ret_skip=rng.normal(0, .08, len(planted[1])))
    none = monthly_corr(run(planted[0], noise))
    assert abs(none.mean()) < 3 / np.sqrt(120 * len(none))


def test_later_prices_do_not_move_earlier_scores(planted):
    daily, panel, before = planted
    cut = pd.Timestamp("1991-05-31")
    rng, late = np.random.default_rng(2), daily["date"] > cut
    wild = daily.copy()
    for c in ("prc", "retx", "high", "low", "vol"):
        wild.loc[late, c] = wild.loc[late, c] * rng.lognormal(0, 2, late.sum())
    unknown = panel["month"] > cut - pd.offsets.MonthEnd(2)
    changed = panel.assign(fwd_ret_skip=np.where(unknown, 99 * rng.random(len(panel)), panel["fwd_ret_skip"]))
    after = run(wild, changed)
    early = panel["month"] <= cut
    both = ["chart", "chart_slow"]
    np.testing.assert_allclose(after.loc[early, both], before.loc[early, both], rtol=0, atol=1e-9)
    assert before.loc[early, "chart"].notna().any()
    assert not np.allclose(after.loc[~early, "chart"], before.loc[~early, "chart"])


def test_the_refit_uses_returns_that_were_complete_and_no_others(planted):
    """The December refit may use October's return, which ended on the first trading day of December, not November's."""
    daily, panel, before = planted
    rng = np.random.default_rng(3)
    december = panel["month"] == "1991-12-31"

    def changed_from(month):
        ret = np.where(panel["month"] >= month, rng.random(len(panel)), panel["fwd_ret_skip"])
        return run(daily, panel.assign(fwd_ret_skip=ret))

    same = changed_from("1991-11-30")
    np.testing.assert_allclose(same.loc[december, "chart"], before.loc[december, "chart"], rtol=0, atol=1e-9)
    assert not np.allclose(changed_from("1991-10-31").loc[december, "chart"], before.loc[december, "chart"], atol=1e-6)


def test_data_can_end_anywhere(planted):
    """Scores of the first part of a job (data cut at a date) come out again when later data is there."""
    daily, panel, before = planted
    end = pd.Timestamp("1992-08-31")
    short = panel[panel["month"] <= end]
    after = run(daily[daily["date"] <= end], short)
    np.testing.assert_allclose(after["chart"], before.loc[short.index, "chart"], rtol=0, atol=1e-9)


def walk(rng, n=6):
    r = np.expm1(.02 * rng.standard_normal((charts.READ, n)))
    p = 50 * np.cumprod(1 + r, axis=0)
    return dict(prc=p, retx=r, high=p * (1 + .01 * rng.random(p.shape)), low=p * (1 - .01 * rng.random(p.shape)),
                vol=rng.lognormal(8, 1, p.shape))


def test_chart_by_hand(rng):
    d = walk(rng, 1)
    X, ok = charts.draw(**d)
    p, hi, lo = (d[c][:, 0] for c in ("prc", "high", "low"))
    bottom, top = lo[-60:].min(), hi[-60:].max()
    average = np.array([p[k - 19:k + 1].mean() for k in range(19, 79)])
    want = [(x - bottom) / (top - bottom) for x in (p[-60:], hi[-60:], lo[-60:], np.clip(average, bottom, top))]
    want.append(d["vol"][-60:, 0] / d["vol"][-60:].max())
    assert ok[0]
    np.testing.assert_allclose(X[0], want, atol=1e-6)


def test_splits_and_quote_prices_change_nothing(rng):
    d = walk(rng)
    s = {k: v.copy() for k, v in d.items()}
    for c in ("prc", "high", "low"):
        s[c][50:] /= 4
    s["vol"][50:] *= 4
    s["prc"][30] *= -1                                                      # a negative price marks a quote
    np.testing.assert_allclose(charts.draw(**s)[0], charts.draw(**d)[0], atol=1e-6)


def test_missing_and_impossible_values(rng):
    d = walk(rng, 7)
    want = charts.draw(**d)[0]
    d["prc"][-60:-54, 0] = np.nan                                           # 54 days left
    d["prc"][-60:-55, 1] = np.nan                                           # 55 days left
    d["retx"][-20, 2] = np.nan                                              # the chain is broken: 20 days left
    d["prc"][:25, 3], d["retx"][:26, 3] = np.nan, np.nan                    # listed 54 days ago
    d["high"][-5, 4], d["low"][-5, 4] = 0.0, 1e6
    d["prc"][-60:-1, 5], d["retx"][-60:-1, 5] = 10.0, 0.0
    d["prc"][-10, 6], d["high"][-10, 6], d["vol"][-10, 6] = np.nan, np.nan, -99
    X, ok = charts.draw(**d)
    assert ok.tolist() == [False, True, False, False, True, True, True] and np.isfinite(X).all()
    assert X.min() == 0 and X.max() == 1 and not X[0].any()
    assert X[4, 1, -5] == X[4, 2, -5] == X[4, 0, -5]                        # high and low fall back to the close
    np.testing.assert_allclose(X[6, 0, -11], X[6, 0, -10])                  # a gap is a flat line without volume
    assert X[6, 4, -10] == 0
    np.testing.assert_allclose(np.delete(X[6, 0], -10), np.delete(want[6, 0], -10), atol=1e-6)


def test_short_history_gets_no_score(planted):
    daily, panel, before = planted
    start = pd.Timestamp("1991-03-01")
    young = daily[(daily["permno"] != 7) | (daily["date"] >= start)].copy()
    young.loc[(young["permno"] == 7) & (young["date"] == start), "retx"] = np.nan
    out = run(young, panel[(panel["permno"] != 7) | (panel["month"] >= start)])
    got = out[(out["permno"] == 7) & (out["month"] >= start)].set_index("month")
    days = daily.loc[(daily["permno"] == 7) & (daily["date"] >= start), "date"]
    enough = [(days <= m).sum() >= 55 for m in got.index]
    assert got["chart"].notna().tolist() == enough and enough[:3] == [False, False, True]
    assert got["chart_slow"].first_valid_index() == got["chart"].first_valid_index() + pd.offsets.MonthEnd(2)


def test_detectors(rng):
    a, b = charts.detectors(300), charts.detectors(300)
    assert sum(len(g.bias) for g in a) == 300
    for g, h in zip(a, b):
        np.testing.assert_array_equal(g.weights, h.weights)
        np.testing.assert_array_equal(g.bias, h.bias)
        np.testing.assert_allclose(g.weights.sum(axis=1), 0, atol=1e-6)
        assert g.last + (g.length - 1) * g.dilation == charts.DAYS - 1
    spans = [(g.length - 1) * g.dilation + 1 for g in a]
    assert min(spans) == 7 and max(spans) == 57
    X = charts.draw(**walk(rng, 5))[0]
    F, j = charts.features(X, a), 0
    for g in a:                                                             # one detector at a time, position by position
        w = g.weights[0].reshape(charts.CHANNELS, g.length)
        z = np.array([[sum(w[c, k] * x[c, p + k * g.dilation] for c in range(charts.CHANNELS) for k in range(g.length))
                       for p in range(g.first, g.last + 1)] for x in X])
        np.testing.assert_allclose(F[:, j], (z > g.bias[0]).mean(axis=1), atol=1e-6)
        np.testing.assert_allclose(F[:, 300 + j], z.max(axis=1), atol=1e-5)
        j += len(g.bias)


def test_ridge_against_the_textbook(rng):
    X, y = rng.normal(0, [1, 3, .5, 0], (500, 4)), rng.standard_normal(500)
    w, = charts.ridge(X.T @ X, X.T @ y, 500, [2.0])
    sd = np.sqrt((X[:, :3] ** 2).mean(axis=0))
    Z = X[:, :3] / sd
    np.testing.assert_allclose(w, [*np.linalg.solve(Z.T @ Z / 500 + 2 * np.eye(3), Z.T @ y / 500) / sd, 0], atol=1e-12)


def test_processes_give_the_same_scores(planted, monkeypatch):
    daily, panel, before = planted
    monkeypatch.setenv("SLURM_CPUS_PER_TASK", "2")
    real = charts.run_all
    monkeypatch.setattr(charts, "run_all", lambda fn, tasks, bank, heavy: real(fn, tasks, bank, True))
    np.testing.assert_allclose(run(daily, panel)["chart"], before["chart"], rtol=0, atol=1e-6)


def test_sealed_years_change_nothing_and_are_not_shown(make_market, protocol, capsys):
    """The whole pipeline twice: data cut at 2017, then open, with absurd values from 2017 on."""
    kw = dict(n_stocks=110, end="2018-12-31", poison=True)
    parts = []
    for seal in (closed(protocol), Seal(None)):
        p = make_market(**kw, seal=seal).panel
        text = [x for x in capsys.readouterr().out.splitlines() if x.startswith("[chart reader]")]
        parts.append((p[p["month"] < "2017-01-01"].reset_index(drop=True), text[1:]))
    (a, text), (b, again) = parts
    assert text == again and "2016-12" in text[-1] and not any("2017-12" in x for x in again)
    for c in ("chart", "chart_slow"):
        assert a.loc[a["month"] >= "1989-12-01", c].notna().mean() > .9
        np.testing.assert_allclose(a[c], b[c], rtol=0, atol=1e-9)
