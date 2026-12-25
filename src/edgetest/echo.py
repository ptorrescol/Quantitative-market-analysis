"""Earnings echo: whose price moves when another company reports, and who should still follow?

Everything is measured in daily returns against the stocks of the same industry, size and beta that day, in units
of the stock's own usual day, cut at five. A company's report days are the report date and the trading day after it.

At the end of every December two tables of links are drawn from the last five years. Each cell says how much
stock j moves when company i moves by one unit, pulled hard toward zero:

    everyday    from days on which neither of the two reported (over a thousand days, so fairly exact)
    report days from days on which i reported and j did not (about 40 days, so mostly noise)

How much weight each table gets is learned from the reactions of earlier years to reports that came after their
tables were drawn. No return after the month of the signal is used anywhere.

    echo            expected reaction to the reports of other companies this month, without the part that goes
                    with the stock's own return of the month. Reports before the stock's own last one do not count.
    echo_missing    the same, only for stocks that have reacted less than the median stock so far
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.optimize import nnls

from . import fundamentals as fnd
from . import stats
from .config import load_protocol

YEARS = 5                   # of days behind each table of links
FIRST_FIT = 1986            # December; the reactions of 1987 give the first weights, used in 1988
MIN_DAYS = 250              # ordinary days with a return, to be on the map
CUT = 5.0                   # units; a larger move counts as this
LARGEST = .25               # daily return that enters the averages
PULL = 1000.0               # squared units. Links have a spread of about 0.03, and 1 / 0.03^2 is about 1000
SMALL = 10                  # industries with fewer stocks are put together
PARTS = 20                  # own-return groups inside which echoes are compared
SIGNALS = ["echo", "echo_missing"]


@dataclass
class Days:
    """Daily tables, one column per stock."""
    days: pd.DatetimeIndex
    stocks: np.ndarray
    move: np.ndarray        # adjusted return
    report: np.ndarray      # the stock's own report days


@dataclass
class Links:
    col: np.ndarray         # columns of the stocks on the map
    unit: np.ndarray        # usual size of an ordinary day
    tables: list            # everyday, report days: [who reports, who reacts]


def industries(panel: pd.DataFrame) -> np.ndarray:
    """Two-digit SIC code in each month; small and unknown ones share one number."""
    code = (panel["siccd"] // 100).fillna(-1).astype(int)
    return code.where(code.groupby([panel["month"], code]).transform("size") >= SMALL, -1).to_numpy()


def report_days(statements: pd.DataFrame, days: pd.DatetimeIndex, stocks: np.ndarray) -> np.ndarray:
    """True on the report date (or the first trading day after it) and on the next trading day."""
    s = statements[(statements["rdq"] >= statements["datadate"]) & statements["permno"].isin(stocks)]
    at, col = days.searchsorted(pd.DatetimeIndex(s["rdq"])), np.searchsorted(stocks, s["permno"].to_numpy("int64"))
    out = np.zeros((len(days) + 2, len(stocks)), bool)
    after = (s["rdq"] >= days[0]).to_numpy() & (at < len(days))
    out[at[after], col[after]] = out[at[after] + 1, col[after]] = True
    return out[:len(days)]


def shared(report: np.ndarray, company: np.ndarray) -> np.ndarray:
    """All share classes of a company report on the same days, also those without statements of their own."""
    out, code = report.copy(), pd.factorize(company)[0]
    for c in np.flatnonzero(np.bincount(code) > 1):
        same = code == c
        out[:, same] = report[:, same].any(axis=1, keepdims=True)
    return out


def adjust(r: np.ndarray, use: np.ndarray, group: np.ndarray, x: np.ndarray) -> np.ndarray:
    """Returns [days, stocks] minus the day's average of the industry and the day's slopes on `x` [stocks, 2].

    Averages and slopes come from `use` only. Reporting companies are not in it: otherwise a good report would
    lift the average and seem to hurt everybody else in the industry."""
    g = (group[:, None] == np.unique(group)).astype(float)
    k, w = g.argmax(axis=1), use.astype(float)
    n = w @ g
    with np.errstate(invalid="ignore", divide="ignore"):
        inside = lambda v: v - ((w * np.nan_to_num(v)) @ g / n)[:, k]       # noqa: E731
        y, (a, b) = inside(r), (inside(np.broadcast_to(c, r.shape)) for c in x.T)
        y0, a0, b0 = (np.where(use, np.nan_to_num(v), 0) for v in (y, a, b))
        saa, sbb, sab, say, sby = ((p * q).sum(axis=1) for p, q in ((a0, a0), (b0, b0), (a0, b0), (a0, y0), (b0, y0)))
        det = saa * sbb - sab ** 2
        fine = det > 1e-9
        alone = np.where(saa > 1e-9, say / np.where(saa > 1e-9, saa, 1), 0)         # no betas yet in the first two years
        ca = np.where(fine, (say * sbb - sby * sab) / np.where(fine, det, 1), alone)
        cb = np.where(fine, (sby * saa - say * sab) / np.where(fine, det, 1), 0)
        return y - ca[:, None] * a - cb[:, None] * b


def number(dates) -> np.ndarray:
    d = pd.DatetimeIndex(dates)
    return (d.year * 12 + d.month - 1).to_numpy()


def daily_moves(ret: np.ndarray, report: np.ndarray, days: pd.DatetimeIndex, stocks: np.ndarray, panel: pd.DataFrame) -> np.ndarray:
    """Adjusted daily returns. Industry, size and beta are those of the month end before."""
    out = np.full(ret.shape, np.nan, "float32")
    month, day = number(panel["month"]), number(days)
    group, col = industries(panel), np.searchsorted(stocks, panel["permno"])
    x = panel.groupby("month")[["me", "beta"]].rank(pct=True).fillna(.5).to_numpy()
    for m in np.unique(day):
        rows, t = np.flatnonzero(month == m - 1), slice(*np.searchsorted(day, [m, m + 1]))
        if len(rows):
            c = col[rows]
            r = np.clip(ret[t][:, c].astype(float), -LARGEST, LARGEST)
            out[t.start:t.stop, c] = adjust(r, np.isfinite(r) & ~report[t][:, c], group[rows], x[rows])
    return out


def draw(d: Days, t: slice, col: np.ndarray, company: np.ndarray, industry: np.ndarray) -> Links:
    """The two tables from the days `t`, for the stocks `col`."""
    move, report = d.move[t][:, col], d.report[t][:, col]
    free = np.isfinite(move) & ~report
    n = free.sum(axis=0)
    unit = np.sqrt((np.where(free, move, 0).astype(float) ** 2).sum(axis=0) / np.maximum(n, 1))
    ok = (n >= MIN_DAYS) & (unit > 1e-6)
    col, unit, move, report, free = col[ok], unit[ok].astype("float32"), move[:, ok], report[:, ok], free[:, ok]
    company, industry = company[ok], industry[ok]
    z = np.clip(np.nan_to_num(move) / unit, -CUT, CUT)
    reaction, seen = np.where(free, z, 0), free.astype("float32")
    other = (company[:, None] != company).astype("float32")                 # share classes of one company do not count
    g = (industry[:, None] == np.unique(industry)).astype("float32")
    k, size = g.argmax(axis=1), np.maximum(other @ g, 1)
    tables = []
    for source in (reaction, np.where(report, z, 0)):
        b = source.T @ reaction
        b /= (source ** 2).T @ seen + np.float32(PULL)
        b *= other
        # Reactions are measured against the industry, so the links of i with the stocks of one industry average zero.
        # Everyday links need this step, because there i itself was part of the average.
        b -= (b @ g / size)[:, k]
        tables.append(b * other)
    return Links(col, unit, tables)


def expected(d: Days, t: slice, links: Links) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """For the days `t`: (reaction expected from each table, moves in units, days that count as a reaction)."""
    move, report = d.move[t][:, links.col], d.report[t][:, links.col]
    z = np.clip(np.nan_to_num(move) / links.unit, -CUT, CUT)
    news = np.where(report, z, 0)
    return np.stack([news @ b for b in links.tables]), z, np.isfinite(move) & ~report


def daily_fit(e: np.ndarray, z: np.ndarray, free: np.ndarray) -> np.ndarray:
    """Correlation across stocks of expected and seen reaction, one number a day, missing on days without reports."""
    n = np.maximum(free.sum(axis=1, keepdims=True), 1)
    a, b = (np.where(free, x - np.where(free, x, 0).sum(axis=1, keepdims=True) / n, 0).astype(float) for x in (e, z))
    size = np.sqrt((a ** 2).sum(axis=1) * (b ** 2).sum(axis=1))
    return np.where((size > 1e-12) & (n[:, 0] >= 20), (a * b).sum(axis=1) / np.maximum(size, 1e-12), np.nan)


def purge(x: np.ndarray, own: list[np.ndarray]) -> np.ndarray:
    """x minus what goes with the stock's own returns: least squares on groups of each return in `own`."""
    ok = np.isfinite(x) & np.isfinite(own).all(axis=0)
    out = np.full(len(x), np.nan)
    if ok.sum() < 2 * PARTS:
        return out
    part = [np.minimum(((pd.Series(o[ok]).rank().to_numpy() - 1) * PARTS / ok.sum()).astype(int), PARTS - 1) for o in own]
    D = np.concatenate([(p[:, None] == np.arange(PARTS)).astype(float) for p in part], axis=1)
    out[ok] = x[ok] - D @ (np.linalg.pinv(D.T @ D, rcond=1e-9) @ (D.T @ x[ok]))
    return out


def echoes(d: Days, panel: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """(signals of each panel row, fit of every day, weights of every year)."""
    out = {name: np.full(len(panel), np.nan) for name in SIGNALS}
    month, day = number(panel["month"]), number(d.days)
    col = np.searchsorted(d.stocks, panel["permno"])
    company, group = panel["permco"].to_numpy(), industries(panel)
    own = panel["ret"].to_numpy(float)
    beside = (panel["ret"] - panel["ret"].groupby([panel["month"], group]).transform("mean")).to_numpy(float)
    A, v, fits, weights = np.zeros((2, 2)), np.zeros(2), [], []
    for year in range(FIRST_FIT, int(day.max() // 12)):
        rows = np.flatnonzero(month == 12 * year + 11)                      # listed at the end of December
        a, b, c = np.searchsorted(day, [12 * (year - YEARS + 1), 12 * (year + 1), 12 * (year + 2)])
        if len(rows) < SMALL or b - a < MIN_DAYS or b == c:
            continue
        rows = rows[np.argsort(col[rows])]
        links = draw(d, slice(a, b), col[rows], company[rows], group[rows])
        if len(links.col) < SMALL:
            continue
        e, z, free = expected(d, slice(b, c), links)
        w = np.zeros(2)
        if np.linalg.det(A) > 0:                                            # only reactions of the years before
            w = nnls(np.linalg.cholesky(A).T, np.linalg.solve(np.linalg.cholesky(A), v))[0]
        flat = [np.where(free, x, 0).astype(float) for x in (*e, z)]
        A += [[(p * q).sum() for q in flat[:2]] for p in flat[:2]]
        v += [(p * flat[2]).sum() for p in flat[:2]]
        use = w if w.any() else np.array([1.0, 0.0])                        # nothing learned: the more exact table alone
        e = np.tensordot(use.astype("float32"), e, axes=1)
        fits.append(pd.DataFrame({"date": d.days[b:c], "fit": daily_fit(e, z, free)}))
        weights.append({"year": year + 1, "everyday": w[0], "report_days": w[1], "stocks": len(links.col)})
        for m in range(12 * (year + 1), 12 * (year + 2)):
            t = slice(*(np.searchsorted(day, [m, m + 1]) - b))
            r = np.flatnonzero(month == m)
            k = np.minimum(np.searchsorted(links.col, col[r]), len(links.col) - 1)
            r, k = r[links.col[k] == col[r]], k[links.col[k] == col[r]]
            if t.start == t.stop or not len(r):
                continue
            reported = d.report[b:c][t][:, links.col[k]]
            open_ = np.cumsum(reported[::-1], axis=0)[::-1] == 0            # days after the stock's own last report
            x, f = np.where(open_, e[t][:, k], 0).astype(float), free[t][:, k]
            total = x.sum(axis=0)
            if not total.any():                                             # nobody reported
                continue
            size = (x ** 2 * f).sum(axis=0)
            share = (x * z[t][:, k] * f).sum(axis=0) / np.where(size > 0, size, np.nan)     # 1: reacted as usual
            late = share < np.nanmedian(share) if np.isfinite(share).any() else np.zeros(len(r), bool)
            returns = [own[r], beside[r]]
            out["echo"][r] = purge(total, returns)
            out["echo_missing"][r] = purge(np.where(late, total, np.nan), returns)
    fit = pd.concat(fits, ignore_index=True) if fits else pd.DataFrame({"date": pd.DatetimeIndex([]), "fit": []})
    return pd.DataFrame(out, panel.index), fit.dropna(), pd.DataFrame(weights, columns=["year", "everyday", "report_days", "stocks"])


def load(db, panel: pd.DataFrame, statements: pd.DataFrame) -> Days:
    days = pd.DatetimeIndex(db.df("SELECT date FROM calendar ORDER BY date")["date"])
    stocks = np.unique(panel["permno"].to_numpy("int64"))
    ret = np.full((len(days), len(stocks)), np.nan, "float32")
    for year in np.unique(days.year):
        d = db.con.execute(f"SELECT permno, date, ret FROM daily WHERE year(date) = {year} AND ret IS NOT NULL").fetchnumpy()
        col = np.minimum(np.searchsorted(stocks, d["permno"]), len(stocks) - 1)
        ok = stocks[col] == d["permno"]
        ret[days.searchsorted(pd.DatetimeIndex(d["date"]))[ok], col[ok]] = np.asarray(d["ret"], "float32")[ok]
    company = panel.drop_duplicates("permno").set_index("permno")["permco"][stocks].to_numpy()
    report = shared(report_days(statements, days, stocks), company)
    return Days(days, stocks, daily_moves(ret, report, days, stocks, panel), report)


def show(fit: pd.DataFrame, weights: pd.DataFrame) -> None:
    """How well earlier years predicted the reactions on report days. It uses no later returns, and sealed years are left out."""
    end = load_protocol().date("holdout_start")
    f, w = fit[(fit["date"] >= "1990-01-01") & (fit["date"] < end)], weights[weights["year"].between(1990, end.year - 1)]
    if len(f) < 60:
        print("[echo] too few report days to judge the links", flush=True)
        return
    r = stats.mean_test(f.set_index("date")["fit"], 12)
    print(f"[echo] {f['date'].min().year}-{f['date'].max().year}: correlation of expected and seen reactions on the day {r['mean']:+.4f}, "
          f"t = {r['t']:.1f} over {len(f)} days; average weight of everyday links {w['everyday'].mean():.2f}, "
          f"of report-day links {w['report_days'].mean():.2f}; {w['stocks'].mean():.0f} stocks", flush=True)


def add(db, panel: pd.DataFrame) -> pd.DataFrame:
    signals, fit, weights = echoes(load(db, panel, fnd.load(db)), panel)
    show(fit, weights)
    # For the coverage rule of the final exam: stocks old enough to be on last December's map.
    return panel.join(signals).assign(echo_eligible=panel["age"] >= 24)
