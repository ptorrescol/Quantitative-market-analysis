"""Earnings echo: links by hand, planted echoes, reversal in disguise, and no look into the future."""
import duckdb
import numpy as np
import pandas as pd
import pytest

from edgetest import echo
from edgetest.config import load_data_config
from edgetest.db import Database
from edgetest.panel import build_panel, finish_panel
from edgetest.portfolios import SortSpec, run_sort
from edgetest.seal import Seal, closed
from edgetest.signals import add_standard
from edgetest.stats import mean_test
from edgetest.synthetic import write_market

END = "1997-12-31"


class Source:
    """The three tables the module reads, cut at `cutoff` as the real database does."""

    def __init__(self, ret, reports, cutoff="2100-01-01"):
        self.con = duckdb.connect()
        ret, cutoff = ret[ret.index < cutoff], pd.Timestamp(cutoff)
        d = ret.rename_axis("date").reset_index().melt("date", var_name="permno", value_name="ret").astype({"permno": "int64"})
        f = reports[reports["datadate"] < cutoff].assign(rdq=lambda x: x["rdq"].where(x["rdq"] < cutoff))
        self.con.register("daily", d)
        self.con.register("calendar", pd.DataFrame({"date": ret.index}))
        self.con.register("fundamentals", f)

    def df(self, sql):
        return self.con.execute(sql).df()

    def execute(self, sql):
        return self.con.execute(sql)


def world(protocol, now=0.0, later=0.0, shared=0.0, reversal=0.0, seed=0, n=200):
    """20 hidden groups that cross industries; half of each group moves against the other half.

    `shared`: size of the everyday shocks of a group. `now`, `later`: share of a report's move that the group
    follows on the same day, and over the 25 trading days after it. `reversal`: share of a month's move given back."""
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("1984-01-02", END)
    T, permno = len(days), 10001 + np.arange(n)
    sic, group, side = rng.choice([2000, 2800, 3500, 4900, 7300], n), rng.integers(0, 20, n), rng.choice([-1.0, 1.0], n)
    ends = pd.date_range("1984-03-31", END, freq="QE")
    q, i = (x.ravel() for x in np.meshgrid(np.arange(len(ends)), np.arange(n), indexing="ij"))
    reports = pd.DataFrame({"gvkey": permno[i].astype(str), "permno": permno[i], "datadate": ends[q],
                            "rdq": ends[q] + pd.to_timedelta(rng.integers(12, 75, len(q)), "D")})
    unit, own = .02, .02 * rng.standard_normal((T, n))
    at = days.searchsorted(reports["rdq"]) + rng.integers(0, 2, len(q))                 # before the open or after the close
    jump, inside = np.zeros((T + 30, n)), at < T
    jump[at[inside], i[inside]] = 4 * unit * rng.standard_normal(inside.sum())
    news = np.zeros((T + 30, n))
    for k in range(20):
        g = group == k
        push = (jump[:, g] * side[g]).sum(axis=1, keepdims=True) - jump[:, g] * side[g]
        slow = sum(np.roll(push, s, axis=0) for s in range(1, 26)) / 25
        news[:, g] = (now * push + later * slow) * side[g]
    common = .008 * rng.standard_normal((T, 1)) + .006 * rng.standard_normal((T, 100))[:, sic // 100]
    r = own + jump[:T] + news[:T] + common + shared * unit * rng.standard_normal((T, 20))[:, group] * side
    month = echo.number(days) - echo.number(days)[0]
    if reversal:
        for m in range(1, month.max() + 1):
            a, b = month == m - 1, month == m
            r[b] -= reversal * r[a].sum(axis=0) / b.sum()
    ret = pd.DataFrame(r, days, permno)
    first = month != np.r_[-1, month[:-1]]
    hold = np.where(first, month - 1, month)
    total = lambda key: ((1 + ret).groupby(key).prod() - 1).reindex(range(month.max() + 1))      # noqa: E731
    idx = pd.date_range("1984-01-31", END, freq="ME")
    M = len(idx)
    flat = lambda x: np.broadcast_to(x, (M, n)).ravel()                                  # noqa: E731
    cap = np.exp(20 + rng.standard_normal(n))
    p = pd.DataFrame({"permno": flat(permno), "permco": flat(permno), "month": np.repeat(idx, n), "cap": flat(cap), "prc": 20.0,
                      "exch": flat(rng.choice(["N", "Q"], n)), "siccd": flat(sic), "ret": total(month).to_numpy().ravel(),
                      "fwd_ret": total(month).shift(-1).to_numpy().ravel(), "fwd_ret_skip": total(hold).shift(-1).to_numpy().ravel(),
                      "spread": .01, "fwd_assumed": False, "fwd_assumed_skip": False, "beta": 1.0,
                      "age": np.repeat(np.arange(M), n)})
    p.loc[p["month"] == idx[-1], ["fwd_ret", "fwd_ret_skip"]] = np.nan
    return finish_panel(p, protocol), ret, reports


def solve(w):
    panel, ret, reports = w
    d = echo.load(Source(ret, reports), panel, reports)
    return (d, *echo.echoes(d, panel))


def spread(panel, signals, name, weighting="ew", ret="fwd_ret_skip"):
    return mean_test(run_sort(panel.join(signals), SortSpec(name, n_bins=5, weighting=weighting, ret=ret)).ls, 12)


@pytest.fixture(scope="module")
def slow_world(protocol):
    w = world(protocol, now=.15, later=.3, shared=.3)
    return w, solve(w)


def test_adjusted_returns_by_hand():
    rng = np.random.default_rng(1)
    r, use, group, x = rng.normal(0, .02, (3, 40)), rng.random((3, 40)) < .8, np.repeat([7, 9], 20), rng.random((40, 2))
    r[0, 3] = np.nan
    use &= np.isfinite(r)
    got = echo.adjust(r, use, group, x)
    for t in range(3):
        D = np.column_stack([group == 7, group == 9, x]).astype(float)
        b = np.linalg.lstsq(D[use[t]], r[t, use[t]], rcond=None)[0]
        np.testing.assert_allclose(got[t], r[t] - D @ b, atol=1e-12)


def test_size_is_taken_out_before_there_are_betas(rng):
    size = np.linspace(0, 1, 40)
    r = .01 * rng.standard_normal((300, 40)) + rng.standard_normal((300, 1)) * size
    out = echo.adjust(r, np.ones(r.shape, bool), np.repeat([1, 2], 20), np.column_stack([size, np.full(40, .5)]))
    assert np.abs(out @ (size - size.mean())).max() < .1 and np.std(out) < .02


def test_share_classes_report_together():
    report = np.array([[True, False, False], [False, False, True]])
    assert echo.shared(report, np.array([7, 7, 8])).tolist() == [[True, True, False], [False, False, True]]


def test_links_by_hand(slow_world):
    (panel, _, _), (d, *_) = slow_world
    day = echo.number(d.days)
    t = slice(*np.searchsorted(day, [1986 * 12, 1991 * 12]))
    n = len(d.stocks)
    company, industry = np.arange(n), panel["siccd"].to_numpy()[:n] // 100
    company = np.where(company == 1, 0, company)                            # stocks 0 and 1 are one company
    links = echo.draw(d, t, np.arange(n), company, industry)
    u, own = d.move[t].astype(float), d.report[t]
    unit = np.sqrt([np.mean(u[~own[:, j], j] ** 2) for j in range(n)])
    np.testing.assert_allclose(links.unit, unit, rtol=1e-5)
    z = np.clip(u / unit, -5, 5)
    for i in (0, 5):
        for k, source in enumerate((~own[:, i], own[:, i])):
            b = np.array([(z[source & ~own[:, j], i] @ z[source & ~own[:, j], j]) / ((z[source & ~own[:, j], i] ** 2).sum() + 1000)
                          for j in range(n)])
            others = company != company[i]
            want = [b[j] - b[others & (industry == industry[j])].mean() if others[j] else 0 for j in range(n)]
            np.testing.assert_allclose(links.tables[k][i], want, atol=1e-6)


def test_signal_by_hand(slow_world):
    """One month, one stock at a time: news of the others after the stock's own last report."""
    (panel, _, _), (d, signals, _, weights) = slow_world
    day, m = echo.number(d.days), 1994 * 12 + 4
    last = np.flatnonzero(echo.number(panel["month"]) == 1993 * 12 + 11)
    a, b = np.searchsorted(day, [1989 * 12, 1994 * 12])
    links = echo.draw(d, slice(a, b), np.arange(len(d.stocks)), panel["permco"].to_numpy()[last], echo.industries(panel)[last])
    w = weights.set_index("year").loc[1994, ["everyday", "report_days"]]
    B = w.iloc[0] * links.tables[0] + w.iloc[1] * links.tables[1]
    rows, days = np.flatnonzero(echo.number(panel["month"]) == m), np.flatnonzero(day == m)
    total = np.zeros(len(rows))
    for j in range(len(rows)):
        own = days[d.report[days, j]]
        for t in days[days > own.max()] if len(own) else days:
            for i in np.flatnonzero(d.report[t]):
                total[j] += np.clip(d.move[t, i] / links.unit[i], -5, 5) * B[i, j]
    p = panel.iloc[rows]
    want = echo.purge(total, [p["ret"].to_numpy(), (p["ret"] - p.groupby("siccd")["ret"].transform("mean")).to_numpy()])
    np.testing.assert_allclose(signals["echo"].iloc[rows], want, atol=1e-5)


def test_planted_echo_is_found(slow_world):
    (panel, _, _), (_, signals, fit, weights) = slow_world
    assert spread(panel, signals, "echo")["t"] > 5 and spread(panel, signals, "echo_missing")["t"] > 3
    assert fit["fit"].mean() > .05 and (weights["everyday"][1:] > 0).all()


def test_links_seen_only_on_report_days_are_learned(protocol):
    w = world(protocol, now=.6, later=.6)
    _, signals, fit, weights = solve(w)
    assert (weights["report_days"][1:] > 0).all() and spread(w[0], signals, "echo")["t"] > 4


@pytest.mark.parametrize("case", [{}, {"now": .4, "shared": .3}, {"now": .4, "shared": .3, "reversal": .3}])
def test_no_slow_echo_no_edge(protocol, case):
    """Pure noise; echoes that arrive at once; and the same with strong reversal of every stock's own month."""
    t = []
    for seed in range(3):
        w = world(protocol, seed=seed, **case)
        _, signals, _, _ = solve(w)
        t += [spread(w[0], signals, name)["t"] for name in echo.SIGNALS]
    assert abs(np.mean(t)) < 1.5 and np.max(np.abs(t)) < 3.5


def test_signal_does_not_contain_the_own_return(slow_world):
    (panel, _, _), (_, signals, _, _) = slow_world
    for name in echo.SIGNALS:
        part = panel.join(signals).dropna(subset=[name]).groupby("month")[["ret", name]].corr(method="spearman").iloc[0::2, 1]
        assert abs(part.mean()) < .02


def test_the_future_changes_nothing(protocol, slow_world):
    """Later returns, reports and sizes are replaced; nothing after the month end may reach the signal."""
    (panel, ret, reports), (_, signals, _, _) = slow_world
    for cut in ("1994-05-31", "1994-12-31"):
        rng, late = np.random.default_rng(0), ret.index > cut
        r = ret.copy()
        r[late] = rng.normal(0, .1, (late.sum(), ret.shape[1]))
        moved = reports.assign(rdq=reports["rdq"].where(reports["rdq"] <= cut, reports["rdq"] + pd.to_timedelta(rng.integers(0, 9, len(reports)), "D")))
        p, after = panel.copy(), panel["month"] > cut
        for c in ("ret", "me", "beta", "fwd_ret", "fwd_ret_skip"):
            p[c] = np.where(after, rng.random(len(p)), p[c])
        p["fwd_ret"] = p["fwd_ret_skip"] = 9.0
        got = solve((p, r, moved))[1]
        np.testing.assert_allclose(got[~after], signals[~after], atol=1e-6)
        assert not np.allclose(got[after].fillna(0), signals[after].fillna(0), atol=1e-3)
    # Sealed at a date: the same past, although reports after it lose their date.
    old = panel[panel["month"] < "1995-01-01"].reset_index(drop=True)
    source = Source(ret, reports, "1995-01-01")
    d = echo.load(source, old, source.df("SELECT * FROM fundamentals"))
    np.testing.assert_allclose(echo.echoes(d, old)[0], signals[: len(old)], atol=1e-6)


def pipeline(root, protocol, seal):
    db = Database(load_data_config(root=root), seal, protocol.date("history_start"))
    panel = add_standard(build_panel(db, protocol)[0], None, protocol)
    return echo.add(db, panel)


def test_sealed_equals_open_in_the_real_pipeline(protocol, tmp_path, capsys):
    write_market(tmp_path, n_stocks=120, poison=True)
    rng = np.random.default_rng(3)
    shock = pd.DataFrame(.02 * rng.standard_normal((9000, 6)), pd.bdate_range("1984-01-02", periods=9000))
    for f in (tmp_path / "processed" / "daily_prices").glob("*.parquet"):   # stocks that move together, or there is nothing to learn
        d = pd.read_parquet(f)
        d["dlyret"] += shock.to_numpy()[shock.index.get_indexer(d["dlycaldt"]), d["permno"] % 6] * np.where(d["permno"] % 4 < 2, 1, -1)
        d.to_parquet(f, index=False)
    sealed, full = pipeline(tmp_path, protocol, closed(protocol)), pipeline(tmp_path, protocol, Seal(None))
    past = full[full["month"] < "2017-01-01"].reset_index(drop=True)
    assert sealed["echo"].notna().sum() > 10000 and full.loc[full["month"] > "2017-01-01", "echo"].notna().any()
    np.testing.assert_allclose(sealed[echo.SIGNALS], past[echo.SIGNALS], atol=1e-5)
    lines = [x for x in capsys.readouterr().out.splitlines() if x.startswith("[echo]")]
    assert len(lines) == 2 and lines[0] == lines[1] and "1990-2016" in lines[0]


def test_a_month_without_reports_has_no_signal(protocol, slow_world):
    (panel, ret, reports), (_, signals, _, _) = slow_world
    quiet = reports[~reports["rdq"].between("1994-04-25", "1994-05-31")]
    got = solve((panel, ret, quiet))[1]
    may = panel["month"] == "1994-05-31"
    assert signals.loc[may, "echo"].notna().all() and got.loc[may].isna().all(axis=None)


def test_missing_input_stops_only_this_edge(slow_world, capsys):
    from edgetest import extra
    (panel, ret, reports), _ = slow_world
    source = Source(ret, reports)
    source.con.unregister("fundamentals")
    old, extra.MODULES = extra.MODULES, [echo.add, lambda db, p: p.assign(other=1.0)]
    try:
        got = extra.add_extra(source, panel)
    finally:
        extra.MODULES = old
    assert "echo" not in got and (got["other"] == 1).all() and "left out: edgetest.echo.add" in capsys.readouterr().out
