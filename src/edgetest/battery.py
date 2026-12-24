"""The full set of tests of the protocol for one edge (Sections 4 and 5).

`run_battery` returns every table and a list of pass/fail checks whose limits
were fixed beforehand in configs/protocol.yaml. All of it is always reported.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from . import stats
from .config import Protocol
from .industries import ff12
from .panel import with_failure_return
from .portfolios import (SortResult, SortSpec, bin_returns, daily_long_short, hold_returns, month_codes,
                         nyse_breakpoints, run_sort, to_bins)
from .regressions import fama_macbeth
from .report import md_table
from .signals import CONTROLS

RECESSIONS = [("1990-08", "1991-03"), ("2001-04", "2001-11"), ("2008-01", "2009-06"), ("2020-03", "2020-04")]
MIN_MONTHS = 24                 # a t-statistic from fewer months means nothing
MODELS = {"CAPM": ["MKT"], "Q4": ["MKT", "Q_ME", "Q_IA", "Q_ROE"], "FF3": ["MKT", "SMB", "HML"], "FF5+MOM": ["MKT", "SMB", "HML", "RMW", "CMA", "MOM"]}


# What decides when an idea taken from 1990-2016 results is judged only on later years (protocol 5.8).
CONFIRMING = ("holds on new years", "at least half the earlier average", "beats shuffled signals", "not explained by known factors",
              "not a few lucky months", "survives harsher delisting returns")
COSTS = "pays after costs"


@dataclass
class Battery:
    spec: SortSpec | None
    confirm: bool = False
    tables: dict[str, pd.DataFrame] = field(default_factory=dict)
    numbers: dict = field(default_factory=dict)
    checks: list[dict] = field(default_factory=list)
    verdict: str = ""
    series: dict[str, pd.DataFrame] = field(default_factory=dict)

    def check(self, section: str, name: str, passed, detail: str) -> None:
        result = "not run" if passed is None else "pass" if passed else "FAIL"
        if self.confirm and name not in CONFIRMING and not name.startswith(COSTS):
            result, detail = "not judged", f"{detail} ({result})"
        self.checks.append({"section": section, "check": name, "result": result, "detail": detail})

    def not_run(self) -> str:
        """Checks without enough data. The sealed holdout is not one of them."""
        return ", ".join(c["check"] for c in self.checks if c["result"] == "not run" and c["check"] != "holdout")

    def failed(self, *names: str) -> bool:
        return any(c["check"] in names and c["result"] == "FAIL" for c in self.checks)


def _window(s: pd.Series, window) -> pd.Series:
    return s[(s.index >= window[0]) & (s.index < window[1])]


def _row(x: pd.Series, lags: int, **label) -> dict:
    m = stats.mean_test(x, lags)
    return {**label, "mean_pct": 100 * m["mean"], "t": m["t"], "sharpe": m["sharpe"], "months": m["n"]}


def recession_flag(index: pd.DatetimeIndex) -> np.ndarray:
    out = np.zeros(len(index), bool)
    for a, b in RECESSIONS:
        out |= (index >= pd.Timestamp(a)) & (index <= pd.Timestamp(b) + pd.offsets.MonthEnd(0))
    return out


def permutation_placebo(panel: pd.DataFrame, spec: SortSpec, reps: int, rng) -> np.ndarray:
    """Mean long-short return after shuffling, within each month, which stock got which portfolio."""
    d = panel[panel[spec.signal].notna() & panel[spec.ret].notna()]
    if spec.universe == "investable":
        d = d[d["investable"]]
    code, months = month_codes(d["month"])
    k = spec.bins
    bins = spec.assign(code, d[spec.signal], d["exch"] == "N")
    top, bottom = (k - 1, 0) if spec.direction > 0 else (0, k - 1)
    side = np.where(bins == top, 1, np.where(bins == bottom, -1, 0)).astype(np.int8)
    w = d["cap"].to_numpy(float) if spec.weighting == "vw" else np.ones(len(d))
    r = d[spec.ret].to_numpy(float)
    order = np.argsort(code, kind="stable")
    edges = np.searchsorted(code[order], np.arange(len(months) + 1))
    total, used = np.zeros(reps), np.zeros(reps)
    for m in range(len(months)):
        i = order[edges[m]:edges[m + 1]]
        if min((side[i] == 1).sum(), (side[i] == -1).sum()) < spec.min_leg:
            continue
        s = rng.permuted(np.broadcast_to(side[i], (reps, len(i))).copy(), axis=1)
        up, dn = (s == 1).astype(np.float64), (s == -1).astype(np.float64)
        total += up @ (w[i] * r[i]) / (up @ w[i]) - dn @ (w[i] * r[i]) / (dn @ w[i])
        used += 1
    return total / np.maximum(used, 1)


def double_sort(panel: pd.DataFrame, spec: SortSpec, control: str, groups: int = 5, bins: int = 5) -> pd.DataFrame:
    """Sort on `control` first, then on the signal inside each group. One long-short column per group."""
    d = panel[panel[spec.signal].notna() & panel[control].notna()]
    code, months = month_codes(d["month"])
    nyse = (d["exch"] == "N").to_numpy()
    q = lambda k: np.arange(1, k) / k                                       # noqa: E731
    g = to_bins(code, d[control], nyse_breakpoints(code, d[control], nyse, q(groups)))
    inner = np.where(g >= 0, code * groups + g, 0)
    bins = bins if spec.cut is None else 2
    b = spec.assign(inner, np.where(g >= 0, d[spec.signal], np.nan), nyse, bins)
    b = np.where(g >= 0, b, -1)
    w = d["cap"] if spec.weighting == "vw" else np.ones(len(d))
    n = len(months)
    r, _ = bin_returns(inner, b, w, d[spec.ret], n * groups, bins)
    ls = spec.direction * (r[:, -1] - r[:, 0]).reshape(-1, groups)
    return pd.DataFrame(ls, months + pd.offsets.MonthEnd(1), range(1, groups + 1)).dropna()


def alpha_table(ls: pd.Series, factors: pd.DataFrame, lags: int, own_factor: str | None = None) -> pd.DataFrame:
    rows = []
    for name, cols in MODELS.items():
        cols = [c for c in cols if c != own_factor]
        if not cols or not set(cols) <= set(factors):
            continue
        d = pd.concat([ls.rename("y"), factors[cols]], axis=1, join="inner").dropna()
        f = stats.newey_west_ols(d["y"], d[cols], lags)
        rows.append({"model": name, "alpha_pct": 100 * f.coef[0], "t": f.t[0], "r2": f.r2,
                     **{f"b_{c}": b for c, b in zip(cols, f.coef[1:])}})
    return pd.DataFrame(rows)


def outliers(ls: pd.Series, daily: pd.Series | None, lags: int, n: int = 10) -> pd.DataFrame:
    rows = [_row(ls, lags, case="all months"),
            _row(ls.drop(ls.nlargest(n).index), lags, case=f"without {n} best months"),
            _row(ls.drop(ls.nsmallest(n).index), lags, case=f"without {n} worst months")]
    if daily is not None and len(daily):
        for case, gone in (("without 10 best days", daily.nlargest(10).index),
                           ("without 10 worst days", daily.nsmallest(10).index)):
            d = daily.drop(gone)
            rows.append(_row(d.groupby(d.index.to_period("M")).sum(), lags, case=case + " (sum of daily returns)"))
    x = np.sort(ls.to_numpy())
    k = int(0.05 * len(x))
    rows += [{"case": "median month", "mean_pct": 100 * np.median(x), "months": len(x)},
             {"case": "5% trimmed mean", "mean_pct": 100 * x[k:len(x) - k].mean(), "months": len(x) - 2 * k}]
    return pd.DataFrame(rows)


HINDSIGHT = "reported only: without the best 1% of firms"


def concentration(panel: pd.DataFrame, res: SortResult, lags: int) -> pd.DataFrame:
    """Dropping only the best firms uses hindsight and lowers any edge, real or not, so it is shown but not judged."""
    h = res.holdings
    gain = (h["leg"] * h["w"] * h["r"].fillna(0)).groupby(h["permno"]).sum().sort_values(ascending=False)
    held = h["w"].groupby(h["permno"]).sum().sort_values(ascending=False)
    n = max(1, int(np.ceil(0.01 * len(gain))))
    drop = {f"without the 1% of firms with the largest positions ({n})": held.index[:n],
            f"without the best 1% and the worst 1% of firms ({2 * n})": gain.index[:n].append(gain.index[-n:]),
            f"{HINDSIGHT} ({n})": gain.index[:n]}
    rows = [_row(run_sort(panel[~panel["permno"].isin(firms)], res.spec).ls, lags, case=case) for case, firms in drop.items()]
    ind = ff12(panel["siccd"])
    sector = pd.Series(ff12(panel.drop_duplicates("permno", keep="last")["siccd"]),
                       panel.drop_duplicates("permno", keep="last")["permno"])
    share = gain.groupby(gain.index.map(sector)).sum() / gain.sum()
    for name in sorted(set(ind)):
        rows.append({**_row(run_sort(panel[ind != name], res.spec).ls, lags, case=f"without {name}"),
                     "share_of_profit": share.get(name, 0.0)})
    return pd.DataFrame(rows)


def data_cuts(panel: pd.DataFrame, res: SortResult, market: pd.Series | None, lags: int) -> pd.DataFrame:
    spec, ls, rows = res.spec, res.ls, []
    for y in range(1990, 2030, 10):
        x = ls[(ls.index.year >= y) & (ls.index.year < y + 10)]
        if len(x) > 24:
            rows.append(_row(x, lags, cut="decade", cell=f"{y}s"))
    rec = recession_flag(ls.index)
    rows += [_row(ls[rec], lags, cut="economy", cell="NBER recession"), _row(ls[~rec], lags, cut="economy", cell="expansion"),
             _row(ls[ls.index.month != 1], lags, cut="January", cell="excluded")]
    if market is not None:
        m = market.reindex(ls.index)
        vol = market.rolling(12).std().shift(1).reindex(ls.index)            # known before the month starts
        rows += [_row(ls[m > 0], lags, cut="market", cell="up months"), _row(ls[m <= 0], lags, cut="market", cell="down months"),
                 _row(ls[vol > vol.median()], lags, cut="volatility", cell="high"),
                 _row(ls[vol <= vol.median()], lags, cut="volatility", cell="low")]
    groups = {"micro": panel["size_q"] == 1, "small": panel["size_q"].isin([2, 3]), "large": panel["size_q"] >= 4}
    cells = [("size", k, v) for k, v in groups.items()]
    cells += [("exchange", n, panel["exch"] == c) for c, n in (("N", "NYSE"), ("A", "AMEX"), ("Q", "NASDAQ"))]
    sic = panel["siccd"]
    cells.append(("industry", "no financials or utilities", ~(sic.between(6000, 6999) | sic.between(4900, 4999))))
    for cut, cell, mask in cells:
        # Breakpoints inside the cell: the NYSE rule would leave NASDAQ and AMEX without any.
        sub = panel[mask].assign(exch="N")
        if len(sub):
            rows.append(_row(run_sort(sub, spec.with_(n_bins=5)).ls, lags, cut=cut + " (quintiles)", cell=cell))
    return pd.DataFrame(rows)


def announcement_split(db, holdings: pd.DataFrame) -> pd.DataFrame:
    """Profit earned within one trading day of an earnings report versus all other days."""
    db.con.register("_h", holdings[["permno", "ret_month", "leg", "w"]])
    out = db.df("""
        WITH cal AS (SELECT date, row_number() OVER (ORDER BY date) AS i FROM (SELECT DISTINCT date FROM calendar)),
        a AS (SELECT DISTINCT f.permno, c.i FROM (SELECT DISTINCT permno, rdq FROM fundamentals WHERE rdq IS NOT NULL) f
              ASOF JOIN cal c ON c.date >= f.rdq),
        near AS (SELECT DISTINCT a.permno, c.date FROM a JOIN cal c ON c.i BETWEEN a.i - 1 AND a.i + 1)
        SELECT CASE WHEN n.permno IS NULL THEN 'other days' ELSE 'earnings window' END AS days,
               sum(h.leg * h.w * d.ret) AS profit, count(*) AS stock_days
        FROM _h h JOIN daily d ON d.permno = h.permno AND d.hold_month = CAST(h.ret_month AS DATE)
        LEFT JOIN near n ON n.permno = d.permno AND n.date = d.date
        WHERE d.ret IS NOT NULL GROUP BY 1 ORDER BY 1""")
    db.con.unregister("_h")
    out["share_of_profit"] = out["profit"] / out["profit"].sum()
    out["share_of_stock_days"] = out["stock_days"] / out["stock_days"].sum()
    return out


def daily_results(db, panel: pd.DataFrame, spec: SortSpec, start: str = "1990-01-01") -> tuple[pd.Series | None, pd.DataFrame]:
    """The two parts that need daily data. Hedged edges have no matching daily series."""
    h = run_sort(panel, spec).holdings
    h = h[h["ret_month"] >= pd.Timestamp(start)]
    return None if spec.ret.endswith("_hedged") else daily_long_short(db, h), announcement_split(db, h)


def few_months(ls: pd.Series, confirm: bool) -> int:
    """How many best months to drop: 10, or the same share of the months (10 of 324) in a shorter final exam."""
    return max(1, round(len(ls) * 10 / 324)) if confirm else 10


def main_checks(B: Battery, ls: pd.Series, protocol: Protocol, prior_exposure: str | None, confirm: dict | None) -> tuple[dict, dict]:
    """Section 2: the hurdles, the later samples and the final exam. Returns (full sample, holdout) statistics."""
    T, splits = protocol["tests"], protocol.splits()
    H, lags = T["hurdle_t"], T["nw_lags"]
    full = stats.mean_test(ls, lags)
    dev, val, hold = (stats.mean_test(_window(ls, splits[s]), lags) for s in ("development", "validation", "holdout"))
    one_sided = hold["p"] / 2 if hold["t"] > 0 else 1 - hold["p"] / 2
    B.numbers |= {"full": full, "development": dev, "validation": val, "holdout": hold if hold["n"] else None}
    if confirm:
        limit = T["confirm_p"] / confirm["tests"]
        B.numbers |= {"earlier_mean": confirm["earlier_mean"], "p_one_sided": one_sided, "p_limit": limit}
        B.check("5.8", "holds on new years", hold["t"] > 0 and one_sided <= limit,
                f"{100 * hold['mean']:.2f}% a month, t = {hold['t']:.2f}, one-sided p = {one_sided:.4f}, needs {limit:.4f} or less")
        B.check("5.8", "at least half the earlier average", hold["mean"] > 0 and hold["mean"] >= confirm["earlier_mean"] / 2,
                f"{100 * hold['mean']:.2f}% vs {100 * confirm['earlier_mean']:.2f}% in 1990-2016")
        return full, hold
    B.check("2", "primary hurdle, development", dev["t"] >= H, f"t = {dev['t']:.2f}, needs {H}")
    B.check("2", "primary hurdle, full sample", full["t"] >= H, f"t = {full['t']:.2f}, needs {H}")
    B.check("2", "validation", val["mean"] >= dev["mean"] / 2 and val["mean"] > 0,
            f"{100 * val['mean']:.2f}% a month vs {100 * dev['mean']:.2f}% in development")
    if hold["n"] < 12:
        B.check("2", "holdout", None, "sealed")
        return full, hold
    ok = hold["mean"] >= dev["mean"] / 2 and hold["mean"] > 0 and one_sided < 0.05
    B.check("2", "holdout", ok, f"{100 * hold['mean']:.2f}% a month, one-sided p = {one_sided:.3f}")
    if prior_exposure:
        clean = stats.mean_test(ls[ls.index >= protocol.date("clean_from")], lags)
        B.check("2", "new data after prior exposure", clean["mean"] >= dev["mean"] / 2 if clean["n"] >= 12 else None,
                f"{clean['n']} months of unseen data; the edge was partly seen before testing")
    return full, hold


def enough_data(B: Battery, ls: pd.Series, protocol: Protocol, smallest_leg: float | None = None) -> None:
    """Too few months or stocks is not evidence against an edge, so it gets its own answer."""
    T, s = protocol["tests"], protocol.splits()
    dev, val = (len(_window(ls, s[k])) for k in ("development", "validation"))
    ok = dev >= T["min_months_development"] and val >= T["min_months_validation"]
    text = f"{dev} months in development, {val} in validation"
    if smallest_leg is not None:
        ok = ok and smallest_leg >= T["min_stocks_per_side"]
        text += f"; {smallest_leg:.0f} stocks on the smaller side in the median month"
    B.check("2", "enough data", ok, text)


def run_battery(panel: pd.DataFrame, spec: SortSpec, protocol: Protocol, *, factors: pd.DataFrame | None = None,
                variants: list[SortSpec] = (), n_trials: int = 1, db=None, accepted: pd.DataFrame | None = None,
                published_sample: tuple[str, str] | None = None, prior_exposure: str | None = None,
                own_factor: str | None = None, timing_specific: bool = False, uses_accounts: bool = False,
                daily: pd.Series | None = None, earnings_window: pd.DataFrame | None = None,
                confirm: dict | None = None) -> Battery:
    """Run everything. `panel` must hold the signal and (ideally) the control columns.

    own_factor: the known factor built on this same signal, left out of the alpha models.
    timing_specific: the signal is about one particular month, so a delay is expected to kill it.
    daily, earnings_window: results of `daily_results`, when the database is no longer open.
    confirm: {"earlier_mean", "tests"} for an idea taken from 1990-2016 results: only 2017 onwards is used.
    """
    T = protocol["tests"]
    lags, splits = T["nw_lags"], protocol.splits()
    if prior_exposure is not None and prior_exposure not in protocol["prior_exposure"]:
        raise ValueError(f"unknown prior exposure {prior_exposure}")
    if spec.signal not in panel:
        raise KeyError(spec.signal)
    rng = np.random.default_rng(T["seed"])
    # History before the sample is only for building signals. It ends here.
    panel = panel[panel["ret_month"] >= splits["holdout" if confirm else "full"][0]].reset_index(drop=True)
    B = Battery(spec, confirm=bool(confirm))
    res = run_sort(panel, spec)
    ls = res.ls
    if not confirm:
        enough_data(B, ls, protocol, float(res.counts[[1, spec.bins]].min(axis=1).median()) if len(ls) else 0)
    if len(ls) < 24:
        B.verdict = "Not testable: too little data"
        return B
    full, hold = main_checks(B, ls, protocol, prior_exposure, confirm)
    boot = stats.bootstrap_summary(ls, T["bootstrap"], T["bootstrap_block"], rng)
    B.numbers |= {**boot, "missing_return_share": res.missing_ret,
                  "one_way_turnover_per_month": float(res.turnover.iloc[1:].mean() / 4)}

    # 4.1 sorts: every universe and weighting, every split
    rows = []
    for uni in ("all", "investable"):
        # The other weighting on later years can be a registered edge of its own, with its exam still sealed.
        for wt in ("vw", "ew") if not confirm else (spec.weighting,):
            for nb in ((10, 5) if spec.cut is None else (2,)):
                r = run_sort(panel, spec.with_(universe=uni, weighting=wt, n_bins=nb))
                for name, win in splits.items():
                    x = _window(r.ls, win)
                    if len(x) >= 12:
                        net = stats.mean_test(_window(r.net, win), lags)
                        rows.append({**_row(x, lags, universe=uni, weighting=wt, bins=nb, sample=name),
                                     "net_mean_pct": 100 * net["mean"], "net_t": net["t"]})
    B.tables["sorts"] = pd.DataFrame(rows)
    B.tables["portfolios"] = pd.DataFrame([_row(res.returns[b], lags, portfolio=b) for b in res.returns])
    B.numbers["monotonic_p"] = stats.monotonic_test(res.returns, spec.direction, T["bootstrap"], T["bootstrap_block"], rng)

    # 4.2 to 4.4
    if factors is not None:
        B.tables["alphas"] = alpha_table(ls, factors, lags, own_factor)
        a = B.tables["alphas"].set_index("model").loc["FF5+MOM"]
        B.check("5.5e", "not explained by known factors", a["alpha_pct"] >= 50 * full["mean"] and a["t"] >= 2,
                f"alpha {a['alpha_pct']:.2f}% (t = {a['t']:.2f}) vs raw {100 * full['mean']:.2f}%")
        if accepted is not None and len(accepted.columns):
            rows = []
            for c in accepted:
                d = pd.concat([ls.rename("y"), accepted[c].rename("x")], axis=1, join="inner").dropna()
                f, g = stats.newey_west_ols(d["y"], d["x"], lags), stats.newey_west_ols(d["x"], d["y"], lags)
                rows.append({"accepted_edge": c, "alpha_pct": 100 * f.coef[0], "t": f.t[0],
                             "reverse_alpha_pct": 100 * g.coef[0], "reverse_t": g.t[0]})
            B.tables["spanning"] = pd.DataFrame(rows)
    controls = [c for c in CONTROLS if c in panel and c != spec.signal]
    fm = [fama_macbeth(panel, spec.ret, [spec.signal], lags).assign(model="alone")]
    if controls:
        fm.append(fama_macbeth(panel, spec.ret, [spec.signal, *controls], lags).assign(model="with controls"))
        s = fm[1].iloc[0]
        # An edge with few stocks often has too few of them for a regression with all controls. That is no evidence against it.
        enough = s["months"] >= max(MIN_MONTHS, len(ls) / 2)
        B.check("4.3", "Fama-MacBeth with controls", spec.direction * s["t"] >= 2 if enough else None,
                f"t = {s['t']:.2f}, {s['months']} of {len(ls)} months have enough stocks")
    B.tables["fama_macbeth"] = fm = pd.concat(fm)
    if hold["n"]:           # the slopes of the controls on later years belong to edges that are still sealed
        B.tables["fama_macbeth"] = fm[fm["variable"] == spec.signal]
    trials = max(n_trials, 1 + len(variants))
    B.numbers |= {"trials": trials, "deflated_sharpe": stats.deflated_sharpe(ls, trials)}
    B.check("4.4", "deflated Sharpe ratio", B.numbers["deflated_sharpe"] >= 0.95,
            f"{B.numbers['deflated_sharpe']:.3f} with {trials} trials, needs 0.95")
    if variants:
        names = [v.label or f"variant {i + 1}" for i, v in enumerate(variants)]
        other = {n: run_sort(panel, v).ls for n, v in zip(names, variants)}
        # A version that hardly ever has enough stocks must not shorten the comparison of the others.
        thin = [n for n in names if ls.index.intersection(other[n].dropna().index).size < max(24, len(ls) / 2)]
        X = pd.concat({"primary": ls, **{n: other[n] for n in names if n not in thin}}, axis=1, join="inner").dropna()
        rw = dict(zip(X, stats.romano_wolf(X, T["bootstrap"], T["bootstrap_block"], rng)))
        v = pd.DataFrame([{**_row(X[n] if n in X else other[n], lags, variant=n), "romano_wolf_p": rw.get(n, np.nan)}
                          for n in ["primary", *names]])
        B.tables["variants"] = v.assign(t=v["t"].where(v["months"] >= MIN_MONTHS))
        B.numbers |= {"spa_p": stats.spa_test(X, T["bootstrap"], T["bootstrap_block"], rng),
                      "backtest_overfitting": stats.backtest_overfitting(X) if X.shape[1] > 1 else None}

    # 5.2 placebo and timing
    fake = permutation_placebo(panel, spec, T["permutations"], rng)
    p = float((1 + (fake >= full["mean"]).sum()) / (len(fake) + 1))
    B.numbers |= {"placebo_p": p, "placebo_99th_pct": 100 * float(np.quantile(fake, .99))}
    B.check("5.5c", "beats shuffled signals", p <= T["placebo_top_share"], f"p = {p:.4f}")
    B.check("5.5c", "bootstrap interval above zero", boot["mean_ci"][0] > 0,
            f"95% interval {100 * boot['mean_ci'][0]:.2f}% to {100 * boot['mean_ci'][1]:.2f}% a month")
    timing = [_row(run_sort(panel, spec.with_(lag=k)).ls, lags, signal=n)
              for k, n in ((0, "one month early (cheating)"), (1, "as traded"), (2, "one month late"))]
    B.tables["timing"] = pd.DataFrame(timing)
    late, cheat = timing[2]["mean_pct"], timing[0]["mean_pct"]
    B.check("5.2", "survives a one-month delay", None if timing_specific else full["mean"] > 0 and late >= 50 * full["mean"],
            f"{late:.2f}% delayed vs {100 * full['mean']:.2f}%; cheating would give {cheat:.2f}%")
    B.tables["holding_period"] = pd.DataFrame([_row(hold_returns(panel, spec, k), lags, months_held=k) for k in (1, 3, 6, 12)])

    # 5.4 costs
    gross_months = full["mean"]
    traded = res.turnover.mean()
    B.tables["costs"] = pd.DataFrame(
        [_row(ls - m * res.cost, lags, costs=f"{m:g}x") for m in (0, 1, protocol["costs"]["stress_multiplier"])])
    inv = run_sort(panel, spec.with_(universe="investable"))
    net = stats.mean_test(inv.net, lags)
    B.numbers |= {"break_even_cost_bps": 1e4 * gross_months / traded if traded > 0 else None,
                  "average_cost_bps": 1e4 * float(res.cost.sum() / res.turnover.sum()) if traded > 0 else None,
                  "investable_net": net}
    B.check("5.4", "pays after costs in investable stocks", net["mean"] > 0 and net["t"] >= 2 if net["n"] >= max(MIN_MONTHS, len(ls) / 2) else None,
            f"{100 * net['mean']:.2f}% a month, t = {net['t']:.2f}, {net['n']} of {len(ls)} months have enough stocks")

    # 5.5 try to break it
    if db is not None:
        daily, earnings_window = daily_results(db, panel, spec)
    B.tables["outliers"] = o = outliers(ls, daily, lags, few_months(ls, bool(confirm)))
    if daily is not None and len(daily):
        top = daily.nlargest(max(1, len(daily) // 100)).sum()
        B.numbers["share_of_profit_from_best_1pct_days"] = float(top / daily.sum())
        B.series["daily"] = daily.rename_axis("date").reset_index(name="ls")
    if earnings_window is not None:
        B.tables["earnings_window"] = earnings_window
    B.check("5.5a", "not a few lucky months", o["mean_pct"][1] >= o["mean_pct"][0] / 2,
            f"{o['mean_pct'][1]:.2f}% without the {few_months(ls, bool(confirm))} best months vs {o['mean_pct'][0]:.2f}%")
    years = pd.DataFrame([_row(ls[ls.index.year != y], lags, without=y) for y in sorted(set(ls.index.year))])
    B.tables["leave_one_year_out"] = years
    worst = years.loc[years["t"].idxmin()]
    B.check("5.5a", "not one lucky year", worst["t"] >= T["break_t"], f"lowest t = {worst['t']:.2f}, without {worst['without']:.0f}")
    B.tables["concentration"] = c = concentration(panel, res, lags)
    judged = c[~c["case"].str.startswith(HINDSIGHT)]
    thin = judged["months"] < max(MIN_MONTHS, len(ls) / 2)
    worst = judged.loc[judged["t"].where(~thin).fillna(np.inf).idxmin()]
    ok = worst["t"] >= T["break_t"]
    B.check("5.5b", "not a few firms or one industry", None if ok and thin.any() else ok, f"lowest t = {worst['t']:.2f}, {worst['case']}"
            + ("; too few stocks left: " + ", ".join(judged.loc[thin, "case"]) if thin.any() else ""))
    B.numbers["share_of_reorderings_with_deeper_drawdown"] = stats.drawdown_vs_shuffled(ls, 1000, rng)
    B.tables["cuts"] = data_cuts(panel, res, factors["MKT"] if factors is not None else None, lags)
    roll = ls.rolling(60)
    B.tables["rolling_5y"] = pd.DataFrame({"end": ls.index, "mean_pct": 100 * roll.mean(),
                                           "t_simple": roll.mean() / roll.std() * np.sqrt(60)}).dropna()
    B.tables["legs"] = pd.DataFrame([
        _row(res.long - res.returns.mean(axis=1), lags, leg="long minus average portfolio"),
        _row(res.returns.mean(axis=1) - res.short, lags, leg="average portfolio minus short")])
    rows = [_row(double_sort(panel, spec, k).mean(axis=1), lags, within=k) for k in controls]
    if spec.cut is None:
        x = panel.assign(_i=ff12(panel["siccd"]))
        x["_w"] = x.groupby(["month", "_i"])[spec.signal].rank(pct=True)
        rows.append(_row(run_sort(x, spec.with_(signal="_w")).ls, lags, within="industry"))
    B.tables["double_sorts"] = pd.DataFrame(rows)
    rows = [_row(run_sort(with_failure_return(panel, protocol, v), spec).ls, lags, assumed_return=v)
            for v in (protocol["delisting"]["failure_return"], *protocol["delisting"]["harsher_returns"])]
    B.tables["delisting"] = pd.DataFrame(rows)
    B.check("3", "survives harsher delisting returns", min(r["t"] for r in rows) >= T["break_t"],
            f"lowest t = {min(r['t'] for r in rows):.2f}")
    if uses_accounts and "rdq_known" in panel:
        dated = run_sort(panel[panel["rdq_known"] == 1], spec).ls
        B.tables["report_dates"] = pd.DataFrame([_row(ls, lags, statements="all"),
                                                 _row(dated, lags, statements="only with a known report date")])
    if published_sample:
        end, pub = (pd.Timestamp(s) + pd.offsets.MonthEnd(0) for s in published_sample)
        parts = {"original sample": ls[ls.index <= end], "after sample, before publication": ls[(ls.index > end) & (ls.index <= pub)],
                 "after publication": ls[ls.index > pub]}
        B.tables["publication"] = pd.DataFrame([_row(v, lags, period=k) for k, v in parts.items() if len(v) >= 12])
    monthly = pd.concat([ls.rename("ls"), res.net.rename("net"), res.cost.rename("cost"), res.turnover.rename("traded"),
                         inv.ls.rename("ls_investable"), inv.net.rename("net_investable")], axis=1)
    B.series["monthly"] = monthly.join(res.returns.add_prefix("p")).rename_axis("month").reset_index()
    B.verdict = suggest_verdict(B, hold["n"] >= 12, prior_exposure)
    return B


def suggest_verdict(B: Battery, holdout_open: bool, prior_exposure: str | None) -> str:
    """Mechanical reading of Section 7. The multiple-testing adjustment across all edges comes on top."""
    results = {c["check"]: c["result"] for c in B.checks}
    unpaid = any(r == "FAIL" for c, r in results.items() if c.startswith(COSTS))
    unknown = ", costs could not be tested" if any(r == "not run" for c, r in results.items() if c.startswith(COSTS)) else ""
    if B.confirm:
        if B.failed("holds on new years", "at least half the earlier average", "beats shuffled signals"):
            return "Not supported by new years"
        if B.failed("not explained by known factors"):
            return "Subsumed"
        if B.failed("not a few lucky months", "survives harsher delisting returns"):
            return "Fragile"
        return "Supported, not tradable" if unpaid else "Supported" + unknown
    if B.failed("enough data"):
        return "Not testable: too little data"
    if B.failed("primary hurdle, development", "beats shuffled signals"):
        return "False"
    if B.failed("not explained by known factors", "Fama-MacBeth with controls"):
        return "Subsumed"
    if B.failed("validation", "holdout"):
        return "Decayed"
    if B.failed("bootstrap interval above zero", "not a few lucky months", "not one lucky year",
                "not a few firms or one industry", "survives a one-month delay", "survives harsher delisting returns",
                "primary hurdle, full sample", "deflated Sharpe ratio"):
        return "Fragile"
    if not holdout_open:
        return "Open: passed so far, holdout still sealed"
    if prior_exposure and results.get("new data after prior exposure") != "pass":
        return "Open: holdout years were partly seen before, needs new data"
    return "Real, not tradable" if unpaid else "Real" + unknown if unknown else "Real and tradable"


def write_battery(B: Battery, out: Path, meta: dict, title: str) -> None:
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    checks = pd.DataFrame(B.checks)
    text = [f"# {title}", "", f"**Suggested verdict:** {B.verdict}", "", md_table(checks), ""]
    for name, t in {"checks": checks, **B.tables}.items():
        t.to_csv(out / f"{name}.csv", index=False)
        if name not in ("checks", "rolling_5y", "leave_one_year_out"):
            text += [f"## {name.replace('_', ' ').capitalize()}", "", md_table(t), ""]
    for name, t in B.series.items():
        t.to_csv(out / f"series_{name}.csv", index=False)
    (out / "SUMMARY.md").write_text("\n".join(text))
    (out / "numbers.json").write_text(json.dumps({"verdict": B.verdict, **B.numbers, "run": meta}, indent=2, default=str))
