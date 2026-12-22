"""Portfolio engine: NYSE breakpoints, sorts, weights, turnover and net returns."""
from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np
import pandas as pd


def month_codes(months: pd.Series) -> tuple[np.ndarray, pd.DatetimeIndex]:
    code, uniq = pd.factorize(months, sort=True)
    return code, pd.DatetimeIndex(uniq)


def nyse_breakpoints(code, x, is_nyse, quantiles) -> np.ndarray:
    """Quantiles of x among NYSE stocks, month by month: array [months, quantiles]."""
    code, x = np.asarray(code), np.asarray(x, float)
    n = int(code.max()) + 1 if len(code) else 0
    out = np.full((n, len(quantiles)), np.nan)
    ok = np.asarray(is_nyse, bool) & np.isfinite(x)
    c, v = code[ok], x[ok]
    order = np.argsort(c, kind="stable")
    c, v = c[order], v[order]
    edges = np.searchsorted(c, np.arange(n + 1))
    for m in range(n):
        a, b = edges[m], edges[m + 1]
        if b - a >= len(quantiles) + 1:
            out[m] = np.quantile(v[a:b], quantiles)
    return out


def open_top_group(code, x, breaks) -> np.ndarray:
    """Many stocks can share the highest value (a price exactly at its 52-week high). When they reach
    the last breakpoint nobody lies above it and the top group is empty: put the tied stocks in it."""
    code, x = np.asarray(code), np.asarray(x, float)
    top = np.full(len(breaks), -np.inf)
    ok = np.isfinite(x)
    np.maximum.at(top, code[ok], x[ok])
    return np.where(breaks == top[:, None], np.nextafter(breaks, -np.inf), breaks)


def to_bins(code, x, breaks) -> np.ndarray:
    """Bin number 0..k; a value equal to a breakpoint goes to the lower bin. -1 = no signal."""
    x = np.asarray(x, float)
    b = breaks[np.asarray(code)]
    bins = (x[:, None] > b).sum(axis=1)
    return np.where(np.isfinite(x) & np.isfinite(b).all(axis=1), bins, -1)


def bin_returns(code, bins, weight, ret, n_months: int, n_bins: int):
    """Weighted average return per month and bin. Stocks without a return are left out."""
    bins, w, r = np.asarray(bins), np.asarray(weight, float), np.asarray(ret, float)
    ok = (bins >= 0) & np.isfinite(r) & np.isfinite(w) & (w > 0)
    key = np.asarray(code)[ok] * n_bins + bins[ok]
    size = n_months * n_bins
    den = np.bincount(key, w[ok], size)
    num = np.bincount(key, w[ok] * r[ok], size)
    cnt = np.bincount(key, minlength=size)
    with np.errstate(invalid="ignore", divide="ignore"):
        out = np.where(den > 0, num / den, np.nan)
    return out.reshape(n_months, n_bins), cnt.reshape(n_months, n_bins)


@dataclass(frozen=True)
class SortSpec:
    signal: str
    direction: int = 1             # +1: high signal should earn more, -1: less
    n_bins: int = 10
    weighting: str = "vw"          # vw or ew
    universe: str = "all"          # all or investable
    ret: str = "fwd_ret_skip"      # one trading day between signal and trade
    lag: int = 1                   # 1 = normal; 2 = one month staler; 0 = cheating (tests only)
    cut: float | None = None       # yes/no signals: two groups split at this value instead of quantiles
    breakpoints: str = "nyse"      # nyse, or all when the signal exists only for small stocks
    min_leg: int = 1               # a month counts only if both sides hold at least this many stocks
    label: str = field(default="", compare=False)

    @property
    def bins(self) -> int:
        return self.n_bins if self.cut is None else 2

    def assign(self, code, x, is_nyse, n_bins: int | None = None) -> np.ndarray:
        """Portfolio number of every row, from NYSE quantiles or the fixed cut."""
        if self.breakpoints == "all":
            is_nyse = np.ones(len(np.asarray(x)), bool)
        elif self.breakpoints != "nyse":
            raise ValueError(f"unknown breakpoints {self.breakpoints}")
        if not len(np.asarray(x)):
            return np.empty(0, int)
        if self.cut is not None:
            return to_bins(code, x, np.full((int(np.max(code)) + 1, 1), self.cut))
        k = n_bins or self.n_bins
        breaks = nyse_breakpoints(code, x, is_nyse, np.arange(1, k) / k)
        return to_bins(code, x, open_top_group(code, x, breaks))

    def with_(self, **kw) -> "SortSpec":
        return replace(self, **kw)


@dataclass
class SortResult:
    spec: SortSpec
    returns: pd.DataFrame          # bins 1..n, indexed by return month
    counts: pd.DataFrame
    ls: pd.Series                  # long-short, gross
    long: pd.Series
    short: pd.Series
    turnover: pd.Series            # one-way traded value of both legs per $1 long / $1 short
    cost: pd.Series
    holdings: pd.DataFrame         # permno, month (formation), leg (+1/-1), w
    missing_ret: float             # share of leg weight that had no return next month

    @property
    def net(self) -> pd.Series:
        return self.ls - self.cost


def shift_signal(panel: pd.DataFrame, col: str, k: int) -> pd.Series:
    """The stock's value of `col` k calendar months earlier (k < 0: later)."""
    if k == 0:
        return panel[col]
    src = panel[["permno", "month", col]].copy()
    src["month"] = src["month"] + pd.offsets.MonthEnd(k) if k > 0 else src["month"] - pd.offsets.MonthEnd(-k)
    got = panel[["permno", "month"]].merge(src, on=["permno", "month"], how="left")
    return pd.Series(got[col].to_numpy(), index=panel.index)


def _trading(h: pd.DataFrame, n_months: int) -> tuple[np.ndarray, np.ndarray]:
    """Traded value and cost per month, against last month's weights after price drift."""
    h = h.sort_values(["leg", "permno", "code"], ignore_index=True)
    r = h["r"].fillna(0).to_numpy()
    port = h.assign(x=h["w"] * r).groupby(["leg", "code"])["x"].transform("sum").to_numpy()
    drift = h["w"].to_numpy() * (1 + r) / np.maximum(1 + port, 1e-9)
    nxt = h.groupby(["leg", "permno"])[["code", "w"]].shift(-1)
    stays = (nxt["code"] == h["code"] + 1).to_numpy()
    prev = h.groupby(["leg", "permno"])["code"].shift(1)
    enters = (prev != h["code"] - 1).to_numpy()
    c, hs = h["code"].to_numpy(), h["half_spread"].fillna(0).to_numpy()
    traded, cost = np.zeros(n_months + 1), np.zeros(n_months + 1)
    for mask, month, amount in ((stays, c + 1, np.abs(nxt["w"].to_numpy() - drift)),
                                (~stays, c + 1, drift), (enters, c, h["w"].to_numpy())):
        np.add.at(traded, month[mask], amount[mask])
        np.add.at(cost, month[mask], amount[mask] * hs[mask])
    return traded[:n_months], cost[:n_months]


def run_sort(panel: pd.DataFrame, spec: SortSpec) -> SortResult:
    """Sort on `spec.signal` every month and follow the portfolios for one month."""
    sig = shift_signal(panel, spec.signal, spec.lag - 1)
    keep = sig.notna().to_numpy() & (panel["cap"] > 0).to_numpy()
    if spec.universe == "investable":
        keep &= panel["investable"].to_numpy(bool)
    elif spec.universe != "all":
        raise ValueError(f"unknown universe {spec.universe}")
    d = panel.loc[keep, ["permno", "month", "ret_month", "cap", "exch", "half_spread"]].copy()
    d["x"], d["r"] = sig[keep].to_numpy(), panel.loc[keep, spec.ret].to_numpy()
    d["code"], months = month_codes(d["month"])
    n, k = len(months), spec.bins
    code = d["code"].to_numpy()
    d["bin"] = spec.assign(code, d["x"], d["exch"] == "N")
    raw_w = d["cap"].to_numpy() if spec.weighting == "vw" else np.ones(len(d))
    rets, cnt = bin_returns(code, d["bin"], raw_w, d["r"], n, k)
    idx = months + pd.offsets.MonthEnd(1)
    cols = range(1, k + 1)
    returns = pd.DataFrame(rets, idx, cols)
    top, bottom = (k, 1) if spec.direction > 0 else (1, k)

    legs = d[d["bin"].isin([0, k - 1])].copy()
    legs["leg"] = np.where(legs["bin"] == top - 1, 1, -1)
    legs["w"] = raw_w[d["bin"].isin([0, k - 1]).to_numpy()]
    legs["w"] /= legs.groupby(["code", "leg"])["w"].transform("sum")
    missing = float(legs.loc[legs["r"].isna(), "w"].sum() / max(legs["w"].sum(), 1e-12))
    traded, cost = _trading(legs, n)
    has = np.isfinite(rets).any(axis=1)     # the last formation month may have no return yet
    if spec.min_leg > 1:
        has &= (cnt[:, 0] >= spec.min_leg) & (cnt[:, -1] >= spec.min_leg)
    ls = (returns[top] - returns[bottom])[has]
    return SortResult(spec, returns[has], pd.DataFrame(cnt, idx, cols)[has], ls,
                      returns.loc[has, top], returns.loc[has, bottom],
                      pd.Series(traded, idx)[has], pd.Series(cost, idx)[has],
                      legs[["permno", "month", "ret_month", "leg", "w", "r"]].reset_index(drop=True), missing)


def daily_long_short(db, holdings: pd.DataFrame) -> pd.Series:
    """Daily long-short return of buy-and-hold portfolios, rebalanced monthly."""
    db.con.register("_h", holdings[["permno", "ret_month", "leg", "w"]])
    out = db.df("""
        WITH x AS (
            SELECT h.leg, h.w, d.date, h.permno, d.ret,
                   coalesce(exp(sum(ln(greatest(1 + d.ret, 1e-12))) OVER (
                       PARTITION BY h.leg, h.permno, h.ret_month ORDER BY d.date
                       ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING)), 1) AS grown
            FROM _h h JOIN daily d ON d.permno = h.permno AND d.hold_month = CAST(h.ret_month AS DATE)
            WHERE d.ret IS NOT NULL)
        SELECT date, sum(ret * w * grown) FILTER (WHERE leg = 1) / sum(w * grown) FILTER (WHERE leg = 1)
                   - sum(ret * w * grown) FILTER (WHERE leg = -1) / sum(w * grown) FILTER (WHERE leg = -1) AS ls
        FROM x GROUP BY date ORDER BY date""")
    db.con.unregister("_h")
    return pd.Series(out["ls"].to_numpy(), pd.DatetimeIndex(out["date"]), name="ls").dropna()


def hold_returns(panel: pd.DataFrame, spec: SortSpec, k: int) -> pd.Series:
    """Hold each cohort k months (overlapping portfolios of Jegadeesh and Titman)."""
    parts = [run_sort(panel, spec.with_(lag=spec.lag + j)).ls for j in range(k)]
    return pd.concat(parts, axis=1).dropna().mean(axis=1)
