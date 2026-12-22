"""Standard signals, all known at the close of the formation month.

They serve as controls for new edges and as the calibration set. Every
function returns one value per panel row.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import fundamentals as fnd
from .config import Protocol


def past_return(panel: pd.DataFrame, first: int, last: int) -> pd.Series:
    """Compounded return from month t-first to month t-last (both included, last <= first).

    The stock must have been listed at the start of the window and have a return in its last month.
    """
    months = pd.date_range(panel["month"].min(), panel["month"].max(), freq="ME")
    col = months.get_indexer(panel["month"].astype(months.dtype))
    row, _ = pd.factorize(panel["permno"])
    shape = (row.max() + 1, len(months))
    logr, listed = np.full(shape, np.nan), np.zeros(shape, bool)
    logr[row, col] = np.log(np.maximum(1 + panel["ret"].to_numpy(float), 1e-12))
    listed[row, col] = True
    cum = np.column_stack([np.zeros(shape[0]), np.nancumsum(logr, axis=1)])     # cum[:, j] = sum of months < j
    lo, hi = col - first, col - last
    ok = lo - 1 >= 0
    out = np.full(len(panel), np.nan)
    r, a, b = row[ok], lo[ok], hi[ok]
    val = np.exp(cum[r, b + 1] - cum[r, a]) - 1
    out[ok] = np.where(listed[r, a - 1] & np.isfinite(logr[r, b]), val, np.nan)
    return pd.Series(out, index=panel.index)


class Grid:
    """The panel as stock-by-month matrices, so that lags always mean calendar months."""

    def __init__(self, panel: pd.DataFrame):
        self.months = pd.date_range(panel["month"].min(), panel["month"].max(), freq="ME")
        self.col = self.months.get_indexer(panel["month"].astype(self.months.dtype))
        self.row, _ = pd.factorize(panel["permno"])
        self.shape, self.index = (self.row.max() + 1, len(self.months)), panel.index

    def matrix(self, values) -> np.ndarray:
        m = np.full(self.shape, np.nan)
        m[self.row, self.col] = np.asarray(values, float)
        return m

    def series(self, m: np.ndarray) -> pd.Series:
        return pd.Series(m[self.row, self.col], index=self.index)

    @staticmethod
    def lag(m: np.ndarray, k: int) -> np.ndarray:
        out = np.full_like(m, np.nan)
        if k < m.shape[1]:
            out[:, k:] = m[:, :m.shape[1] - k]
        return out

    @staticmethod
    def total(m: np.ndarray, window: int) -> tuple[np.ndarray, np.ndarray]:
        """Sum and count of the non-missing values in the last `window` months, this one included."""
        def roll(x):
            c = np.cumsum(x, axis=1)
            c[:, window:] = c[:, window:] - c[:, :-window]
            return c
        return roll(np.nan_to_num(m)), roll(np.isfinite(m).astype(float))


def market_return(panel: pd.DataFrame, ret: str) -> pd.Series:
    """Value-weighted return of `ret` by formation month."""
    ok = panel[ret].notna()
    w = panel["cap"].where(ok)
    return (w * panel[ret]).groupby(panel["month"]).sum() / w.groupby(panel["month"]).sum()


def add_price_signals(p: pd.DataFrame) -> pd.DataFrame:
    g = Grid(p)
    r, rx, cap = g.matrix(p["ret"]), g.matrix(p["retx"]), g.matrix(p["cap"])
    # Beta: 60 monthly returns on the value-weighted market, at least 24.
    m = market_return(p, "fwd_ret").reindex(g.months).shift(1).to_numpy()
    x = np.where(np.isfinite(r), m, np.nan)
    y = np.where(np.isfinite(x), r, np.nan)
    sx, n = g.total(x, 60)
    sy, sxx, sxy = g.total(y, 60)[0], g.total(x * x, 60)[0], g.total(x * y, 60)[0]
    with np.errstate(invalid="ignore", divide="ignore"):
        beta = (sxy - sx * sy / n) / (sxx - sx * sx / n)
        p["beta"] = g.series(np.where(n >= 24, beta, np.nan))
        # Net share issuance: growth in market value over 12 months that price changes do not explain.
        s, k = g.total(np.log(np.maximum(1 + rx, 1e-12)), 12)
        p["issuance"] = g.series(np.where(k == 12, np.log(cap / g.lag(cap, 12)) - s, np.nan))
    # Seasonality: average return in the coming calendar month, two to five years ago.
    past = np.stack([g.lag(r, k) for k in (23, 35, 47, 59)])
    k = np.isfinite(past).sum(axis=0)
    p["season"] = g.series(np.where(k >= 3, np.nansum(past, axis=0) / np.maximum(k, 1), np.nan))
    # Industry momentum: value-weighted six-month return of the two-digit SIC industry.
    own = past_return(p, 5, 0)
    ind = [p["month"], (p["siccd"] // 100).fillna(-1)]
    w = p["cap"].where(own.notna())
    big = own.groupby(ind).transform("count") >= 5
    p["indmom"] = ((w * own).groupby(ind).transform("sum") / w.groupby(ind).transform("sum")).where(big)
    return p


def add_new_price_signals(p: pd.DataFrame) -> pd.DataFrame:
    """Second batch: illiquidity, long-term reversal, industry leaders, dividend month, splits, listings, index changes."""
    g = Grid(p)
    with np.errstate(invalid="ignore", divide="ignore"):
        days = g.total(g.matrix(p["illiq_days"]), 12)[0]
        total = g.total(g.matrix(p["illiq_sum"]), 12)[0]
        p["illiq"] = g.series(np.where(days >= 200, total / days, np.nan))
        n = g.total(g.matrix(p["ret_days"]), 3)[0]
        p["sigma3"] = g.series(np.where(n >= 40, np.sqrt(252 * g.total(g.matrix(p["ret2"]), 3)[0] / (n - 1)), np.nan))
    p["ltrev"] = past_return(p, 59, 12)
    # Last month's return of the largest 30% of an industry, given to its smallest 30%.
    ind = [p["month"], (p["siccd"] // 100).fillna(-1)]
    rank = p.groupby(ind)["me"].rank(pct=True)
    leaders = (rank > .7) & p["ret"].notna()
    w = p["cap"].where(leaders)
    move = (w * p["ret"]).groupby(ind).transform("sum") / w.groupby(ind).transform("sum")
    enough = leaders.groupby(ind).transform("sum") >= 3
    p["leaders"] = move.where(enough & (rank <= .3))
    # Coming month: a dividend is due if one was paid 12 months before it, or both 3 and 6 months before it.
    paid = g.matrix(p["paid"].fillna(0))
    past = np.stack([np.nan_to_num(g.lag(paid, k)) for k in range(12)])
    count = past.sum(axis=0)
    due = (past[11] > 0) | ((past[2] > 0) & (past[5] > 0))
    p["dividend_due"] = g.series(np.where((count >= 1) & (count <= 6), due.astype(float), np.nan))
    p["recent_split"] = (p["since_split"] <= 11).astype(float) if "since_split" in p else np.nan
    p["new_listing"] = p["age"].between(0, 35).astype(float).where(p["age"] >= 1)
    if "since_added" in p:
        out, new = p["since_removed"] <= 11, p["since_added"] <= 11
        p["index_change"] = np.where(out & (~new | (p["since_removed"] < p["since_added"])), 1.0, np.where(new, 0.0, np.nan))
    return p


def distress(p: pd.DataFrame, a: pd.DataFrame) -> pd.Series:
    """Failure probability of Campbell, Hilscher and Szilagyi (2008), 12 months ahead, without its constant.

    `a`: latest public accounts (liabilities, cash, income, book equity) in millions. Stocks under $1 are left out."""
    g = Grid(p)
    me, debt = p["me"], a["ltq"] * 1e6
    total = me + debt
    by = p["month"]

    def clip(x: pd.Series) -> pd.Series:
        q = x.groupby(by)
        return x.clip(q.transform("quantile", .05), q.transform("quantile", .95))

    phi = 2 ** (-1 / 3)
    income = g.matrix(a["niq"] * 1e6 / total)
    past = np.stack([g.lag(income, k) for k in (0, 3, 6, 9)])
    nimta = g.series((1 - phi**3) / (1 - phi**12) * np.tensordot(phi ** np.array([0, 3, 6, 9]), past, axes=1))
    market = market_return(p, "fwd_ret").reindex(g.months).shift(1).to_numpy()
    excess = np.log(np.maximum(1 + g.matrix(p["ret"]), 1e-12)) - np.log(1 + market)
    past = np.stack([g.lag(excess, k) for k in range(12)])
    exret = g.series((1 - phi) / (1 - phi**12) * np.tensordot(phi ** np.arange(12), past, axes=1))
    top = me.groupby(by).transform(lambda x: x.nlargest(500).sum())
    book = a["be"] * 1e6
    book = book + .1 * (me - book)
    out = (-20.264 * clip(nimta) + 1.416 * clip(debt / total) - 7.129 * clip(exret) + 1.411 * clip(p["sigma3"])
           - .045 * clip(np.log(me / top)) - 2.132 * clip(a["cheq"] * 1e6 / total) + .075 * clip((me / book).where(book > 0))
           - .058 * np.log(p["prc"].clip(upper=15)))
    return out.where(p["prc"] >= 1)


def announcement_month(p: pd.DataFrame, statements: pd.DataFrame) -> pd.Series:
    """1 if the company reported in the same calendar month last year, so a report is expected next month.
    0 if it reported in other months of the last year. Missing if it did not report at all."""
    s = statements.loc[statements["rdq_known"] == 1, ["permno", "rdq"]].dropna()
    said = pd.DataFrame({"permno": s["permno"], "month": (s["rdq"] + pd.offsets.MonthEnd(0)).dt.normalize()})
    said = pd.MultiIndex.from_frame(said.drop_duplicates())
    hit = np.stack([pd.MultiIndex.from_arrays([p["permno"], p["month"] - pd.offsets.MonthEnd(k)]).isin(said)
                    for k in range(12)])
    return pd.Series(np.where(hit.any(axis=0), hit[11].astype(float), np.nan), index=p.index)


def add_beta_hedge(p: pd.DataFrame, rf: pd.Series) -> pd.DataFrame:
    """Stock returns after selling beta dollars of the market for every dollar held.

    Extreme measured betas are partly noise, so the hedge uses 0.6 * beta + 0.4 (Frazzini and Pedersen 2014)."""
    excess = market_return(p, "fwd_ret_skip")
    excess = excess - rf.reindex(excess.index + pd.offsets.MonthEnd(1)).to_numpy()
    return p.assign(fwd_ret_skip_hedged=p["fwd_ret_skip"] - (0.6 * p["beta"] + 0.4) * p["month"].map(excess))


def add_standard(panel: pd.DataFrame, statements: pd.DataFrame | None, protocol: Protocol) -> pd.DataFrame:
    """Add size, momentum, short-term reversal, book-to-market, profitability and investment."""
    p = panel.copy()
    p["size"] = np.log(p["me"])
    p["mom"] = past_return(p, 11, 1)
    p["rev"] = p["ret"]
    if "retx" in p:
        p = add_price_signals(p)
        if "illiq_sum" in p:
            p = add_new_price_signals(p)
    if statements is not None:
        a = fnd.as_of(p, statements, ["be", "op", "inv", "gp", "accruals", "roe", "sue", "ib_ttm", "dp_ttm", "rdq_known",
                                     "noa", "cashprof", "xrd_ttm", "fsigns", "ltq", "cheq", "niq"],
                      protocol["fundamentals"]["max_age_days"])
        for c in ("gp", "accruals", "roe", "rdq_known"):
            p[c] = a[c]
        p["ep"] = a["ib_ttm"] * 1e6 / p["me"]
        p["cfp"] = (a["ib_ttm"] + a["dp_ttm"]) * 1e6 / p["me"]
        # A surprise is news for three months at most.
        p["sue"] = a["sue"].where((p["month"] - a["avail"]).dt.days <= 92)
        p["report_due"] = announcement_month(p, statements)
        p["bm"] = (a["be"] * 1e6 / p["me"]).where(a["be"] > 0)
        p["op"], p["inv"] = a["op"], a["inv"]
        if "illiq" in p:
            p = add_new_account_signals(p, a)
    return p


def add_new_account_signals(p: pd.DataFrame, a: pd.DataFrame) -> pd.DataFrame:
    """Second batch: net operating assets, cash profitability, research spending, F-score, failure risk."""
    from .portfolios import month_codes, nyse_breakpoints
    financial = p["siccd"].between(6000, 6999)
    p["noa"], p["cashprof"] = a["noa"].where(~financial), a["cashprof"].where(~financial)
    p["research"] = (a["xrd_ttm"] * 1e6 / p["me"]).where(a["xrd_ttm"] > 0)
    code, _ = month_codes(p["month"])
    cheap = p["bm"] > nyse_breakpoints(code, p["bm"], p["exch"] == "N", [.8])[code, 0]
    score = a["fsigns"] + (p["issuance"] <= .001)
    score = score.where(cheap & a["fsigns"].notna() & p["issuance"].notna())
    p["fscore"] = score
    p["improving"] = pd.Series(np.where(score >= 7, 1.0, np.where(score <= 3, 0.0, np.nan)), index=p.index)
    p["distress"] = distress(p, a)
    return p


CONTROLS = ["size", "bm", "mom", "rev", "op", "inv"]
