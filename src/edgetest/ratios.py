"""The ratio machine: about 1,900 accounting ratios made by rule, and what the past says about all of them together.

Every item of the accounts is set against twelve measures of size, in four ways. No ratio is chosen by hand.
Each ratio gives a rank within the month, minus the average rank of the stock's industry; a missing ratio counts
as the middle. Holding stocks in proportion to that rank is a portfolio, so every ratio has a history of monthly
returns. Every December the machine asks which mix of these 1,900 portfolios had the best return for its risk so far.

With about 60 to 320 months for 1,900 portfolios most of what one sees is luck, so averages are pulled toward zero by
the rule of Kozak, Nagel and Santosh (2020): weights = (covariance + pull)^-1 x average return. The pull comes from
one belief stated beforehand (the best possible mix has a yearly Sharpe ratio of about 1) and is never tuned.

    ratio_machine       the score: weights times ranks, without what company size and beta explain
    ratio_average       the same with an endless pull: each ratio counts by its past average return alone
    ratio_eligible      stocks that should have a score: not financial, listed for two years

No look-ahead: accounts count from the day they were public. The fit of a December uses month s only if the return
of s was complete at the close of that December: it ends on the first trading day of s+2, so the last month is October.
"""
from __future__ import annotations

from collections import namedtuple

import numpy as np
import pandas as pd
from scipy.stats import rankdata

from . import fundamentals as fnd
from .charts import run_all
from .config import load_protocol
from .industries import ff12

STOCKS = ["atq", "actq", "cheq", "rectq", "invtq", "ppentq", "ppegtq", "intanq", "gdwlq", "ltq", "lctq", "apq", "txpq", "txditcq",
          "dlttq", "dlcq", "ceqq", "seqq", "req", "pstkq", "mibq"]                          # on the balance sheet at one date
FLOWS = ["saleq", "cogsq", "xsgaq", "oibdpq", "oiadpq", "dpq", "xintq", "nopiq", "piq", "txtq", "ibq", "niq", "dvpq", "spiq", "xidoq",
         "xrdq", "stkcoq", "oancfq", "capxq", "dpcq", "prstkcq", "sstkq", "dltisq", "dltrq", "dvq", "aqcq"]     # over four quarters
ITEMS = STOCKS + FLOWS
CAPITAL = "capital"                     # long-term debt + common equity + preferred stock + minority interest
SIZES = ["atq", "actq", "invtq", "ppentq", "ltq", "lctq", "dlttq", "ceqq", CAPITAL, "saleq", "cogsq", "xsgaq"]     # below the line
WAYS = {"level": "x / y", "growth": "change of x in a year / y a year ago", "shift": "change of x / y in a year",
        "quarter": "newest quarter of x minus the same quarter a year ago / y a year ago"}
BELIEF = 1.0                            # yearly Sharpe ratio of the best mix that we think possible
FIRST_FIT = 1989                        # December: scores from there on, returns from January 1990
MIN_MONTHS = 36                         # to learn from
MIN_STOCKS = 20                         # in a month, to learn from it
MIN_SHARE = .25                         # of all ratios a stock must have; levels alone are not enough
CUT = .01                               # returns are cut at these quantiles of their month while learning
LISTED = 24                             # months, for ratio_eligible
KNOWN_EDGES = ["bm", "op", "inv", "gp", "accruals", "noa", "cashprof", "roe", "research", "issuance", "mom", "size", "beta"]

Month = namedtuple("Month", "now old quarter industry weight size_beta ret")        # one row per scored stock
Block = namedtuple("Block", "way y x")                                              # ratios of one kind with one y


def blocks() -> list[Block]:
    """All ratios. y/x is x/y upside down, so of each pair only one is kept; x over itself says nothing."""
    out, seen = [], set()
    for way in WAYS:
        for y in SIZES:
            x = FLOWS if way == "quarter" else ITEMS
            if way in ("level", "shift"):
                x = [i for i in x if i != y and (way, y, i) not in seen]
                seen |= {(way, i, y) for i in x}
            out.append(Block(way, y, np.array([ITEMS.index(i) for i in x])))
    return out


BLOCKS = blocks()
COUNT = sum(len(b.x) for b in BLOCKS)


def names() -> pd.DataFrame:
    return pd.DataFrame([(b.way, ITEMS[i], b.y) for b in BLOCKS for i in b.x], columns=["way", "x", "y"])


def item_tables(f: pd.DataFrame) -> tuple[pd.DataFrame, np.ndarray, np.ndarray]:
    """From cleaned statements: (rows with their dates, items, newest quarter minus the same quarter a year ago).

    Flows are sums of four quarters in a row. `old` is the position of the statement a year earlier, or -1. A
    statement counts from the day on which it and the seven before it, which these numbers may use, were public."""
    f = f.sort_values(["permno", "datadate"], ignore_index=True)
    g = f.groupby("permno", sort=False)
    ago = lambda k: (f["datadate"] - g["datadate"].shift(k)).dt.days.where(f["gvkey"] == g["gvkey"].shift(k))       # noqa: E731
    in_a_row, a_year = ago(3).between(260, 290).to_numpy(), ago(4).between(350, 380).to_numpy()
    out, q = np.empty((len(f), len(ITEMS)), "float32"), np.full((len(f), len(FLOWS)), np.nan, "float32")
    out[:, :len(STOCKS)] = f[STOCKS]
    for j, c in enumerate(FLOWS):
        total = f[c] + g[c].shift(1) + g[c].shift(2) + g[c].shift(3)
        out[:, len(STOCKS) + j] = np.where(in_a_row, total, np.nan)
        q[:, j] = np.where(a_year, f[c] - g[c].shift(4), np.nan)
    avail = pd.concat([g["avail"].shift(k) for k in range(8)], axis=1).max(axis=1)
    rows = f[["permno", "datadate"]].assign(avail=avail, row=np.arange(len(f), dtype=float),
                                            old=np.where(a_year, np.arange(len(f)) - 4, -1))
    return rows, out, q


def capital(a: np.ndarray) -> np.ndarray:
    d, c, p, m = (a[:, ITEMS.index(k)] for k in ("dlttq", "ceqq", "pstkq", "mibq"))
    return d + c + np.nan_to_num(p) + np.nan_to_num(m)


def below(a: np.ndarray, y: str) -> np.ndarray:
    v = capital(a) if y == CAPITAL else a[:, ITEMS.index(y)]
    return np.where(v > 0, v, np.nan)[:, None]


def ranks(x: np.ndarray, member: np.ndarray, weight: np.ndarray) -> np.ndarray:
    """Rank of each stock from -0.5 to 0.5, equal values share theirs, minus the average of its industry.
    `member`: stocks by industries, 0 or 1. Missing values become 0, the middle."""
    has = np.isfinite(x)
    n = has.sum(axis=0)
    r = rankdata(np.where(has, x, np.inf), axis=0)
    z = np.where(has, (r - .5) / np.maximum(n, 1) - .5, 0)
    w = weight[:, None] * has
    total = member.T @ w
    mean = member.T @ (w * z) / np.where(total > 0, total, 1)
    return np.where(has, z - member @ mean, 0).astype("float32")


def ratios(m: Month):
    """Values of all ratios, one block of columns after another."""
    for b in BLOCKS:
        with np.errstate(invalid="ignore", divide="ignore", over="ignore"):
            if b.way == "level":
                yield m.now[:, b.x] / below(m.now, b.y)
            elif b.way == "growth":
                yield (m.now[:, b.x] - m.old[:, b.x]) / below(m.old, b.y)
            elif b.way == "shift":
                yield m.now[:, b.x] / below(m.now, b.y) - m.old[:, b.x] / below(m.old, b.y)
            else:
                yield m.quarter[:, b.x - len(STOCKS)] / below(m.old, b.y)


def ranked(m: Month):
    member = (m.industry[:, None] == np.unique(m.industry)).astype(float)
    for x in ratios(m):
        yield ranks(x, member, m.weight)


def without(v: np.ndarray, X: np.ndarray, w: np.ndarray) -> np.ndarray:
    """What is left of `v` after a weighted regression on X and a constant."""
    X = np.column_stack([np.ones(len(X)), X])
    s = np.sqrt(w)[:, None]
    return v - X @ np.linalg.lstsq(s * X, s * v, rcond=None)[0]


def learn(m: Month, _) -> tuple[np.ndarray, np.ndarray]:
    """Return of every ratio's portfolio in one month, and the spread of its ranks. Rows without a return do not count.

    Returns are taken without what size and beta explain, so every portfolio is neutral to both."""
    use = np.isfinite(m.ret)
    w = m.weight[use] / m.weight[use].sum()
    y = np.clip(m.ret[use], *np.quantile(m.ret[use], [CUT, 1 - CUT]))
    wy = w * without(y[:, None], m.size_beta[use], w)[:, 0]
    out, spread = [], []
    for z in ranked(m):
        z = z[use]
        out.append(wy @ z)
        spread.append(w @ z ** 2)
    return np.concatenate(out), np.concatenate(spread)


def mix(R: np.ndarray, belief: float = BELIEF) -> np.ndarray:
    """Weights of the ratios from their returns [months, ratios]: (covariance + pull)^-1 x average, solved among months.

    pull = total variance / (belief^2 x months), with the belief per month (Kozak, Nagel and Santosh 2020, eq. 22)."""
    T = len(R)
    mean = R.mean(axis=0)
    D = (R - mean) / np.sqrt(T)
    g = (D ** 2).sum() / (belief ** 2 / 12 * T)
    return (mean - D.T @ np.linalg.solve(g * np.eye(T) + D @ D.T, D @ mean)) / g


def predict(m: Month, weights: np.ndarray, _) -> tuple[np.ndarray, np.ndarray]:
    """Scores of all stocks of one month, a column for each set of weights, and the share of ratios each stock has."""
    s, at, has = np.zeros((len(m.now), weights.shape[1])), 0, np.zeros(len(m.now))
    member = (m.industry[:, None] == np.unique(m.industry)).astype(float)
    for x in ratios(m):
        k = x.shape[1]
        s += ranks(x, member, m.weight) @ weights[at:at + k]
        has += np.isfinite(x).sum(axis=1)
        at += k
    return without(s, m.size_beta, m.weight), has / COUNT


def gather(panel: pd.DataFrame, statements: pd.DataFrame) -> dict[int, tuple[np.ndarray, Month]]:
    """The stocks of every month that have accounts: (positions in the panel, what `learn` and `predict` need).
    `ret` is there only for stocks that teach: investable ones with accounts of a year earlier."""
    rows, items, quarter = item_tables(statements)
    last = fnd.as_of(panel, rows, ["row", "old"], load_protocol()["fundamentals"]["max_age_days"])
    row = last["row"].fillna(-1).to_numpy(int)
    old = last["old"].fillna(-1).to_numpy(int)
    month = pd.DatetimeIndex(panel["month"])
    number = (month.year * 12 + month.month - 1).to_numpy()
    industry = ff12(panel["siccd"])
    cap, ret = panel["cap"].to_numpy(float), panel["fwd_ret_skip"].to_numpy(float)
    beta = panel["beta"].fillna(1).clip(-1, 4).to_numpy(float)
    ok = (row >= 0) & (industry != "Money") & (cap > 0)
    codes = pd.factorize(industry, sort=True)[0]
    ret = np.where(panel["investable"].to_numpy(bool) & (old >= 0), ret, np.nan)
    out = {}
    at = np.flatnonzero(ok)
    at = at[np.argsort(number[at], kind="stable")]
    for r in np.split(at, np.flatnonzero(np.diff(number[at])) + 1):
        if len(r) < MIN_STOCKS:
            continue
        o = old[r]
        size = pd.Series(np.log(cap[r])).rank(pct=True).to_numpy()
        w = np.sqrt(cap[r])
        out[int(number[r[0]])] = r, Month(items[row[r]], np.where(o[:, None] >= 0, items[o], np.nan).astype("float32"), quarter[row[r]],
                                          codes[r], w / w.sum(), np.column_stack([size, beta[r]]), ret[r])
    return out


def scores(panel: pd.DataFrame, statements: pd.DataFrame) -> tuple[pd.DataFrame, dict[int, tuple[np.ndarray, int]], np.ndarray]:
    """(the two scores of each panel row, models by year of their December, average spread of each ratio's ranks)."""
    months = gather(panel, statements)
    out = pd.DataFrame(np.nan, panel.index, ["ratio_machine", "ratio_average"])
    if not months:
        return out, {}, np.zeros(COUNT)
    heavy = sum(len(r) for r, _ in months.values()) > 100_000
    last = (max(months) + 1) // 12 - 1                                      # latest December in the data
    teach = [m for m, (_, d) in months.items() if np.isfinite(d.ret).sum() >= MIN_STOCKS and (m + 2) // 12 <= last]
    got = run_all(learn, [(months[m][1],) for m in teach], None, heavy)
    models, spread = {}, np.zeros(COUNT)
    if got:
        R, year = np.stack([g[0] for g in got]), np.array([(m + 2) // 12 for m in teach])       # November belongs to the next fit
        for y in range(FIRST_FIT, last + 1):
            if (year <= y).sum() >= MIN_MONTHS:
                known = R[year <= y]
                models[y] = np.column_stack([mix(known), known.mean(axis=0)]), len(known)
        spread = np.mean([g[1] for g, y in zip(got, year) if y <= FIRST_FIT] or [np.zeros(COUNT)], axis=0)
    todo = [m for m in months if (m + 1) // 12 - 1 in models]               # December up to next November
    done = run_all(predict, [(months[m][1], models[(m + 1) // 12 - 1][0]) for m in todo], None, heavy)
    values = out.to_numpy(copy=True)
    for m, (s, has) in zip(todo, done):
        values[months[m][0]] = np.where(has[:, None] >= MIN_SHARE, s, np.nan)
    return pd.DataFrame(values, out.index, out.columns), models, spread


def diagnostics(panel: pd.DataFrame, score: pd.DataFrame, models: dict, spread: np.ndarray) -> list[str]:
    """For the log: what carries the weight, and how close the score is to known signals. No returns, no year after 2016."""
    end = load_protocol().date("holdout_start")
    shown = {y: m for y, m in models.items() if y < end.year}
    if not shown:
        return ["no fit"]
    out = [f"{COUNT} ratios, fits of December {min(shown)} to {max(shown)}, {shown[min(shown)][1]} to {shown[max(shown)][1]} months"]
    label = names().replace({c: {i: i.removesuffix("q") for i in ITEMS} for c in "xy"})
    heft = np.mean([np.abs(w[:, 0]) * np.sqrt(spread) / (np.abs(w[:, 0]) @ np.sqrt(spread)) for w, _ in shown.values()], axis=0)
    for by in ("way", "y", "x"):
        s = (100 * pd.Series(heft).groupby(label[by].to_numpy()).sum()).sort_values(ascending=False)
        out.append(f"share of the weight by {by}, %: " + ", ".join(f"{k} {v:.1f}" for k, v in s.items()))
    p = panel[(panel["month"] < end - pd.offsets.MonthEnd(1)) & score["ratio_machine"].notna()]
    for name in ["ratio_average", *(k for k in KNOWN_EDGES if k in panel)]:
        a = pd.DataFrame({"a": score.loc[p.index, "ratio_machine"], "b": score.loc[p.index, name] if name in score else p[name]}).dropna()
        by = p.loc[a.index, "month"]
        a = a.groupby(by).rank()
        a = a - a.groupby(by).transform("mean")
        s = pd.DataFrame({"ab": a["a"] * a["b"], "aa": a["a"] ** 2, "bb": a["b"] ** 2}).groupby(by).sum()
        c = (s["ab"] / np.sqrt(s["aa"] * s["bb"])).replace([np.inf, -np.inf], np.nan)
        out.append(f"average rank correlation of the score with {name}: {c.mean():+.2f}")
    return out


def add(db, panel: pd.DataFrame) -> pd.DataFrame:
    if not db.execute("SELECT count(*) FROM duckdb_views() WHERE view_name = 'accounts'").fetchone()[0]:
        return panel
    statements, _ = fnd.clean(fnd.load(db, "accounts"), load_protocol())
    score, models, spread = scores(panel, statements)
    for line in diagnostics(panel, score, models, spread):
        print("[ratio machine] " + line, flush=True)
    eligible = ~panel["siccd"].between(6000, 6999) & (panel["age"] >= LISTED)
    return panel.join(score).assign(ratio_eligible=eligible)
