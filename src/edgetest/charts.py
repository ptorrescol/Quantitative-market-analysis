"""The chart reader: which shapes of a price chart come before good returns?

At each month end a stock's last 60 trading days are drawn as five lines (close, high, low, 20-day average,
volume), scaled to the window's own range. About 2,000 random pattern detectors slide over the chart. Each gives
two numbers: how often it fires, and how strongly at best. A ridge regression learns which of them come before a
high rank among next month's returns. Detectors are drawn once from a fixed seed and never trained (Dempster,
Petitjean and Webb 2020, ROCKET). Only the regression learns, so everything can be repeated exactly.

    chart        predicted rank of next month's return
    chart_slow   average of the last three monthly predictions, to trade less

No look-ahead: the regression is refitted every December. It uses month s only if the return of s was complete
at the close of that December: the return ends on the first trading day of s+2, so the last month is October.
Everything that has to be chosen (scaling, ridge strength) is chosen inside that window.
"""
from __future__ import annotations

import os
from collections import namedtuple
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import numpy as np
import pandas as pd
from scipy.linalg import cho_factor, cho_solve

from .config import load_protocol

DAYS, AVERAGE = 60, 20          # length of the chart and of the moving average
READ = DAYS + AVERAGE - 1       # days needed to draw it
MIN_DAYS = 55                   # with a price, out of 60
CHANNELS = 5
KERNELS = 2000                  # tests use fewer, through EDGETEST_CHART_KERNELS
SEED = 60
DILATIONS = {7: (1, 2, 3, 5, 9), 9: (1, 2, 4, 7), 11: (1, 2, 3, 5)}         # one detector spans 7 to 57 days
RECENT = 21                     # shorter detectors come twice: on the whole chart, and on their last 21 positions only
STRENGTHS = (1000.0, 100.0, 10.0, 1.0, 0.1)     # ridge, for features with a variance of one
CHECK_YEARS = 3                 # last part of the training window, on which the strength is chosen
FIRST_REFIT = 1988              # December: gives chart_slow its three months before January 1990
MIN_STOCKS = 20                 # in a month, to learn from it
MIN_SPREAD = 1e-3               # a feature that never moved in training is left out
CHUNK = 512                     # stocks at a time, so that the work stays in the processor's cache

Group = namedtuple("Group", "length dilation first last weights bias")      # weights: detectors by (channel, position)


def draw(prc, retx, high, low, vol) -> tuple[np.ndarray, np.ndarray]:
    """Charts from daily data, arrays [READ days, stocks]. Returns (charts [stocks, channels, days], usable).

    Prices are chained with returns without dividends, so splits vanish. Days before a broken chain (a price
    without a return) cannot be compared with later ones and count as missing. Each chart uses only its own days."""
    prc = np.where(np.abs(prc) > 0, np.abs(prc), np.nan)
    has, step = np.isfinite(prc), np.isfinite(retx)
    breaks = has & ~step
    later = np.cumsum(breaks[::-1], axis=0)[::-1] - breaks
    ok = has & (later == 0)
    c = np.cumsum(np.where(step, np.log1p(np.maximum(np.where(step, retx, 0), -.999999)), 0), axis=0)
    with np.errstate(invalid="ignore", divide="ignore"):
        close = np.where(ok, np.exp(c - c[-1]), np.nan)
        factor = close / prc
        top = np.where((high >= prc * .9999) & (high <= 5 * prc), np.maximum(high, prc) * factor, close)
        bottom = np.where((low <= prc * 1.0001) & (low >= prc / 5), np.minimum(low, prc) * factor, close)
        volume = np.where(ok & (vol > 0), vol / factor, 0.0)                    # a split changes the number of shares too
    # A day without a price is drawn as a flat line at the last price, or at the first one before the stock had any.
    row = np.arange(len(prc))[:, None]
    seen = np.maximum.accumulate(np.where(ok, row, -1), axis=0)
    line = np.take_along_axis(close, np.where(seen >= 0, seen, np.argmax(ok, axis=0)), axis=0)
    top, bottom = np.where(ok, top, line), np.where(ok, bottom, line)
    total, n = np.cumsum(np.where(ok, close, 0), axis=0), np.cumsum(ok, axis=0)
    total[AVERAGE:], n[AVERAGE:] = total[AVERAGE:] - total[:-AVERAGE], n[AVERAGE:] - n[:-AVERAGE]
    average = np.where(n > 0, total / np.maximum(n, 1), line)
    line, top, bottom, average, volume, ok = (x[-DAYS:] for x in (line, top, bottom, average, volume, ok))
    lo, hi, most = bottom.min(axis=0), top.max(axis=0), volume.max(axis=0)
    usable = (ok.sum(axis=0) >= MIN_DAYS) & (hi > lo * (1 + 1e-9))
    size = np.where(usable, hi - lo, 1)
    out = np.stack([*((x - lo) / size for x in (line, top, bottom, average)), volume / np.where(most > 0, most, 1)])
    return np.clip(np.where(usable, out, 0), 0, 1).transpose(2, 0, 1).astype("float32"), usable


def random_charts(rng: np.random.Generator, n: int) -> np.ndarray:
    """Charts of simulated random walks. They set the firing levels, so no real data is needed for that."""
    vol = np.exp(rng.uniform(np.log(.008), np.log(.06), n))
    r = np.expm1(vol * rng.standard_t(4, (READ, n)) / np.sqrt(2))
    p = 20 * np.cumprod(1 + r, axis=0)
    reach = lambda: np.exp(.7 * vol * np.abs(rng.standard_normal((READ, n))))   # noqa: E731
    return draw(p, r, p * reach(), p / reach(), np.exp(.6 * rng.standard_normal((READ, n)) + 8 * np.abs(r)))[0]


def outputs(X: np.ndarray, g: Group):
    """Detector outputs [stocks, detectors], one starting day after another."""
    for p in range(g.first, g.last + 1):
        yield X[:, :, p:p + (g.length - 1) * g.dilation + 1:g.dilation].reshape(len(X), -1) @ g.weights.T


def detectors(count: int = KERNELS, seed: int = SEED) -> list[Group]:
    """Random weights on a random choice of channels, with an average of zero and length one. The firing level
    of each detector is a random quantile of its outputs on random walks."""
    rng = np.random.default_rng(seed)
    shapes = []
    for length, dilations in DILATIONS.items():
        for d in dilations:
            last = DAYS - 1 - (length - 1) * d
            shapes += [(length, d, 0, last)] + ([(length, d, last + 1 - RECENT, last)] if last + 1 > RECENT else [])
    walks, out = random_charts(rng, 400), []
    for i, (length, d, first, last) in enumerate(shapes):
        k = len(range(i, count, len(shapes)))
        if not k:
            continue
        used = rng.random((k, CHANNELS)).argsort(axis=1) < rng.integers(1, CHANNELS + 1, k)[:, None]
        used = np.repeat(used, length, axis=1)
        w = np.where(used, rng.standard_normal(used.shape), 0)
        w = np.where(used, w - w.sum(axis=1, keepdims=True) / used.sum(axis=1, keepdims=True), 0)
        w = (w / np.sqrt((w ** 2).sum(axis=1, keepdims=True))).astype("float32")
        g = Group(length, d, first, last, w, None)
        z = np.concatenate(list(outputs(walks, g)))
        level = np.array([np.quantile(z[:, j], q) for j, q in enumerate(rng.uniform(.05, .95, k))], "float32")
        out.append(g._replace(bias=level))
    return out


def features(X: np.ndarray, bank: list[Group]) -> np.ndarray:
    """[stocks, 2 * detectors]: share of positions above the firing level, then the highest output."""
    K = sum(len(g.bias) for g in bank)
    out = np.empty((len(X), 2 * K), "float32")
    for a in range(0, len(X), CHUNK):
        x, j = X[a:a + CHUNK], 0
        for g in bank:
            k = len(g.bias)
            fired, best = np.zeros((len(x), k), "uint8"), np.full((len(x), k), -np.inf, "float32")
            for z in outputs(x, g):
                fired += z > g.bias
                np.maximum(best, z, out=best)
            out[a:a + CHUNK, j:j + k] = fired / np.float32(g.last - g.first + 1)
            out[a:a + CHUNK, K + j:K + j + k] = best
            j += k
    return out


def learn(months: list[tuple[np.ndarray, np.ndarray]], bank: list[Group]) -> tuple[np.ndarray, np.ndarray, int]:
    """Cross products of one training year, each month with the same weight. `months`: (charts, returns)."""
    p = 2 * sum(len(g.bias) for g in bank)
    G, v = np.zeros((p, p)), np.zeros(p)
    for X, ret in months:
        F = features(X, bank)
        F -= F.mean(axis=0, dtype="float64").astype("float32")      # only differences between stocks of one month count
        y = pd.Series(ret).rank().to_numpy()
        y = ((y - 1) / (len(y) - 1) - .5).astype("float32")
        G += F.T @ F / np.float32(len(y))
        v += F.T @ y / np.float32(len(y))
    return G.astype("float32"), v, len(months)


def ridge(G: np.ndarray, v: np.ndarray, n: int, strengths) -> list[np.ndarray]:
    """Weights on the raw features, one set per strength. Features are first divided by their spread in this sample."""
    sd = np.sqrt(np.maximum(np.diag(G) / n, 0))
    keep = sd > MIN_SPREAD
    s = np.where(keep, sd, 1)
    A = np.where(keep & keep[:, None], G / n / s / s[:, None], 0)
    b, out = np.where(keep, v / n / s, 0), []
    at = np.diag_indices_from(A)
    diagonal = A[at].copy()
    for k in strengths:
        A[at] = diagonal + k
        out.append(cho_solve(cho_factor(A, lower=True), b) / s)
    return out


def refit(years: dict[int, tuple], year: int) -> tuple[np.ndarray, float, int] | None:
    """Model of December `year`: (weights, strength, training months). `years`: results of `learn`; the training
    year Y runs from November Y-1 to October Y, so everything up to `year` was known."""
    def total(which):
        return [sum(np.asarray(years[y][i], "float64") for y in which) for i in range(2)] + [sum(years[y][2] for y in which)]

    known = sorted(y for y in years if y <= year)
    old, check = known[:-CHECK_YEARS], known[-CHECK_YEARS:]
    if not old:
        return None
    a, c = total(old), total(check)
    score = []
    for w in ridge(*a, STRENGTHS):              # correlation with the outcome in the last years, all months together
        spread = w @ c[0] @ w
        score.append(w @ c[1] / np.sqrt(spread) if spread > 0 else -np.inf)
    best = STRENGTHS[int(np.argmax(score))]
    a[0] += c[0]
    return ridge(a[0], a[1] + c[1], a[2] + c[2], [best])[0], best, a[2] + c[2]


def predict(X: np.ndarray, investable: np.ndarray, w: np.ndarray, bank: list[Group]) -> np.ndarray:
    """Scores of one month, measured from the average investable stock."""
    s = features(X, bank).astype("float64") @ w
    return s - (s[investable].mean() if investable.any() else s.mean())


def load_charts(db, panel: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """Charts of all panel rows that have one: (row positions, charts), one month after the other."""
    days = pd.DatetimeIndex(db.df("SELECT date FROM calendar ORDER BY date")["date"])
    month, permno = pd.DatetimeIndex(panel["month"]), panel["permno"].to_numpy("int64")
    rows, charts = [], []
    for year in sorted(set(month.year)):
        here = np.flatnonzero(month.year == year)
        ends = {m: days.searchsorted(m, side="right") - 1 for m in month[here].unique().sort_values()}
        first = max(0, min(ends.values()) - READ + 1)
        final = days[max(ends.values())]
        d = db.con.execute(f"""SELECT permno, date, prc, retx, high, low, vol FROM daily
                               WHERE date BETWEEN DATE '{days[first].date()}' AND DATE '{final.date()}'""").fetchnumpy()
        names = np.unique(permno[here])
        col = np.minimum(np.searchsorted(names, d["permno"]), len(names) - 1)
        ok = names[col] == d["permno"]
        at = READ + days.searchsorted(pd.DatetimeIndex(d["date"])) - first, col         # READ empty days in front
        table = {}
        for c in ("prc", "retx", "high", "low", "vol"):
            table[c] = np.full((READ + max(ends.values()) - first + 1, len(names)), np.nan)
            table[c][at[0][ok], at[1][ok]] = np.ma.filled(np.ma.asarray(d[c], "float64"), np.nan)[ok]
        for m, e in ends.items():
            r = here[month[here] == m]
            k, e = np.searchsorted(names, permno[r]), READ + e - first
            X, usable = draw(*(table[c][e - READ + 1:e + 1][:, k] for c in table))
            rows.append(r[usable])
            charts.append(X[usable])
    return np.concatenate(rows), np.concatenate(charts)


def run_all(fn, tasks: list[tuple], bank: list[Group], heavy: bool) -> list:
    """One result per task. Real data: one process per core, each with one thread, because many small matrix
    products gain nothing from more. Small data: right here."""
    cpus = int(os.environ.get("SLURM_CPUS_PER_TASK") or os.cpu_count() or 1)
    n = min(cpus, len(tasks))
    if not heavy or n < 2:
        return [fn(*t, bank) for t in tasks]
    old = {k: os.environ.get(k) for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")}
    os.environ.update({k: "1" for k in old})                        # read by the new processes when they start
    try:
        with ProcessPoolExecutor(n, mp_context=get_context("spawn")) as pool:
            return [j.result() for j in [pool.submit(fn, *t, bank) for t in tasks]]
    finally:
        for k, v in old.items():
            os.environ.pop(k) if v is None else os.environ.__setitem__(k, v)


def scores(db, panel: pd.DataFrame, bank: list[Group]) -> tuple[pd.Series, dict]:
    """(score of every panel row, models by year of their December)."""
    out = pd.Series(np.nan, panel.index)
    rows, X = load_charts(db, panel)
    month = pd.DatetimeIndex(panel["month"])[rows]
    number = (month.year * 12 + month.month - 1).to_numpy()         # months are in order, so each is one slice
    investable = panel["investable"].to_numpy(bool)[rows]
    ret = panel["fwd_ret_skip"].to_numpy(float)[rows]
    heavy = len(rows) * sum(len(g.bias) for g in bank) > 2e8
    last = int(number.max() + 1) // 12 - 1                          # latest December in the data
    parts = {m: slice(*np.searchsorted(number, [m, m + 1])) for m in np.unique(number)}
    train = {}
    for m, s in parts.items():
        use = s.start + np.flatnonzero(investable[s] & np.isfinite(ret[s]))
        if len(use) >= MIN_STOCKS and (m + 2) // 12 <= last:        # November and December belong to the next year
            train.setdefault((m + 2) // 12, []).append((X[use], ret[use]))
    years = dict(zip(train, run_all(learn, [(t,) for t in train.values()], bank, heavy)))
    del train
    models = {y: refit(years, y) for y in range(FIRST_REFIT, last + 1)}
    models = {y: m for y, m in models.items() if m is not None}
    todo = {m: models[(m + 1) // 12 - 1] for m in parts if (m + 1) // 12 - 1 in models}       # December up to next November
    done = run_all(predict, [(X[parts[m]], investable[parts[m]], w[0]) for m, w in todo.items()], bank, heavy)
    for m, s in zip(todo, done):
        out.iloc[rows[parts[m]]] = s
    return out, models


def diagnostics(panel: pd.DataFrame, score: pd.Series, models: dict) -> pd.DataFrame:
    """One line per refit. Only returns that were complete before the sealed years are ever used here, even when the
    later years are open, and refits that learned from sealed years are not shown."""
    p = load_protocol()
    holdout = p.date("holdout_start")
    d = pd.DataFrame({"month": panel["month"], "s": score, "r": panel["fwd_ret_skip"], "inv": panel["investable"]}).dropna()
    # The return of month t ends on the first trading day of t+2.
    d = d[(d["month"] + pd.offsets.MonthEnd(2) < holdout) & (d["month"] + pd.offsets.MonthEnd(1) >= p.date("start"))]

    def average(x: pd.DataFrame) -> float:
        r = x.groupby("month")[["s", "r"]].rank()
        return r["s"].groupby(x["month"]).corr(r["r"]).mean() if len(x) else np.nan

    rows = []
    for y, (_, strength, months) in models.items():
        if y >= holdout.year:
            continue
        x = d[(d["month"] >= f"{y}-12-01") & (d["month"] < f"{y + 1}-12-01")]
        rows.append({"refit": f"{y}-12", "ridge": strength, "training_months": months, "months_after": x["month"].nunique(),
                     "rank_corr": average(x), "rank_corr_investable": average(x[x["inv"]])})
    return pd.DataFrame(rows)


def add(db, panel: pd.DataFrame) -> pd.DataFrame:
    bank = detectors(int(os.environ.get("EDGETEST_CHART_KERNELS") or KERNELS))
    score, models = scores(db, panel, bank)
    month = pd.DatetimeIndex(panel["month"])
    at = pd.MultiIndex.from_arrays([panel["permno"], month.year * 12 + month.month])
    known = pd.Series(score.to_numpy(), at)
    past = [known.reindex(pd.MultiIndex.from_arrays([panel["permno"], at.get_level_values(1) - k])).to_numpy() for k in range(3)]
    table = diagnostics(panel, score, models)
    text = f"{sum(len(g.bias) for g in bank)} detectors, {len(models)} refits, {score.notna().sum()} scores\n"
    text += table.to_string(index=False, float_format="%.4g") if len(table) else "no refit"
    print("\n".join("[chart reader] " + x for x in text.splitlines()), flush=True)
    return panel.assign(chart=score, chart_slow=sum(past) / 3)
