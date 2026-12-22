"""One edge made of many: equal risk for every family, then equal risk inside each family.

Weights for a month use only the 36 months before it. Every member keeps the direction it was
registered with, and is taken after costs, in stocks large enough to trade.
"""
from __future__ import annotations

from itertools import product

import numpy as np
import pandas as pd

from . import stats
from .battery import COSTS, Battery, _row, alpha_table, few_months, main_checks, outliers, suggest_verdict
from .config import Protocol
from .panel import with_failure_return
from .portfolios import SortSpec, run_sort


def member_returns(panel: pd.DataFrame, members: dict[str, SortSpec]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(gross return, cost) of every member in investable stocks, by month."""
    res = {h: run_sort(panel, s.with_(universe="investable")) for h, s in members.items()}
    return pd.DataFrame({h: r.ls for h, r in res.items()}), pd.DataFrame({h: r.cost for h, r in res.items()})


def risk_weights(net: pd.DataFrame, families: dict[str, list[str]], window: int) -> pd.DataFrame:
    """Weight of every member and month; they add up to one. Nothing from the month itself is used."""
    names = [h for f in families.values() for h in f]
    group = np.repeat(np.arange(len(families)), [len(f) for f in families.values()])
    x = net[names].to_numpy(float)
    out = np.full(x.shape, np.nan)
    for t in range(window, len(x)):
        past = x[t - window:t]
        sd = past.std(axis=0, ddof=1)                        # missing if any of the months is
        good = np.isfinite(sd) & (sd > 0) & np.isfinite(x[t])
        inner = np.where(good, 1 / np.where(good, sd, 1), 0)
        total = np.bincount(group, inner)
        if (total == 0).any():                               # every family must be there
            continue
        inner /= total[group]
        family = np.stack([np.nan_to_num(past[:, group == k]) @ inner[group == k] for k in range(len(families))], axis=1)
        risk = 1 / family.std(axis=0, ddof=1)
        w = inner * (risk / risk.sum())[group]
        out[t] = np.where(good, w, np.nan)
    return pd.DataFrame(out, net.index, names)


def combine(gross: pd.DataFrame, cost: pd.DataFrame, families: dict[str, list[str]], window: int) -> pd.DataFrame:
    w = risk_weights(gross - cost, families, window)
    ok = w.notna().any(axis=1)
    f = {"gross": (w * gross[w.columns]).sum(axis=1), "cost": (w * cost[w.columns]).sum(axis=1)}
    parts = {name: (w[g] * gross[g]).sum(axis=1) for name, g in families.items()}
    out = pd.DataFrame({**f, **{"family " + k: v for k, v in parts.items()}})[ok]
    out.insert(0, "net", out["gross"] - out["cost"])
    return out


def run_mix(series: pd.DataFrame, harsher: dict[float, pd.Series], protocol: Protocol, *, factors: pd.DataFrame,
            n_trials: int, confirm: dict | None) -> Battery:
    """`series`: result of `combine`. With `confirm`, only 2017 onwards is used and no family is shown."""
    T = protocol["tests"]
    lags, rng, splits = T["nw_lags"], np.random.default_rng(T["seed"]), protocol.splits()
    a, b = splits["holdout" if confirm else "full"]
    d = series[(series.index >= a) & (series.index < b)]
    ls = d["net"].rename("ls")
    B = Battery(None, confirm=bool(confirm))
    full, hold = main_checks(B, ls, protocol, None, confirm)
    boot = stats.bootstrap_summary(ls, T["bootstrap"], T["bootstrap_block"], rng)
    B.numbers |= {**boot, "trials": n_trials, "deflated_sharpe": stats.deflated_sharpe(ls, n_trials), "investable_net": full}
    B.check("4.4", "deflated Sharpe ratio", B.numbers["deflated_sharpe"] >= .95, f"{B.numbers['deflated_sharpe']:.3f} with {n_trials} trials")
    B.check("5.5c", "bootstrap interval above zero", boot["mean_ci"][0] > 0,
            f"95% interval {100 * boot['mean_ci'][0]:.2f}% to {100 * boot['mean_ci'][1]:.2f}% a month")
    # Do the predicted directions matter? Every way of turning families upside down, at the same costs.
    fam = d[[c for c in d if c.startswith("family ")]].mean().to_numpy()
    fake = np.array(list(product([1, -1], repeat=len(fam)))) @ fam - d["cost"].mean()
    p = float((fake >= full["mean"] - 1e-15).mean())
    B.numbers["placebo_p"] = p
    B.check("5.5c", "beats shuffled signals", p <= T["placebo_top_share"], f"p = {p:.4f} against all {len(fake)} ways to flip the families")
    k = few_months(ls, bool(confirm))
    B.tables["outliers"] = o = outliers(ls, None, lags, k)
    B.check("5.5a", "not a few lucky months", o["mean_pct"][1] >= o["mean_pct"][0] / 2,
            f"{o['mean_pct'][1]:.2f}% without the {k} best months vs {o['mean_pct'][0]:.2f}%")
    rows = [_row(ls, lags, assumed_return=protocol["delisting"]["failure_return"])]
    rows += [_row(s.reindex(ls.index), lags, assumed_return=v) for v, s in harsher.items()]
    B.tables["delisting"] = pd.DataFrame(rows)
    low = min(r["t"] for r in rows)
    B.check("3", "survives harsher delisting returns", low >= T["break_t"], f"lowest t = {low:.2f}")
    B.tables["alphas"] = al = alpha_table(ls, factors, lags)
    al = al.set_index("model").loc["FF5+MOM"]
    # Several members are known factors themselves, so an alpha cannot decide.
    B.numbers["alpha_ff5_mom"] = {"alpha_pct": al["alpha_pct"], "t": al["t"]}
    B.tables["costs"] = pd.DataFrame([_row(d["gross"] - m * d["cost"], lags, costs=f"{m:g}x") for m in (0, 1, protocol["costs"]["stress_multiplier"])])
    B.check("5.4", f"{COSTS}, costs already taken off", full["mean"] > 0 and full["t"] >= 2, f"{100 * full['mean']:.2f}% a month, t = {full['t']:.2f}")
    years = pd.DataFrame([_row(ls[ls.index.year != y], lags, without=y) for y in sorted(set(ls.index.year))])
    B.tables["leave_one_year_out"] = years
    B.numbers["max_drawdown"] = float(stats.max_drawdown(ls.to_numpy()))
    if confirm:
        B.series["monthly"] = ls.rename_axis("month").reset_index()
        B.verdict = suggest_verdict(B, True, None)
    else:
        B.series["monthly"] = d.rename_axis("month").reset_index()
        B.verdict = "Background only: these years produced the idea"
    return B


def harsher_mixes(panel: pd.DataFrame, members: dict[str, SortSpec], families: dict, protocol: Protocol) -> dict[float, pd.Series]:
    out = {}
    for v in protocol["delisting"]["harsher_returns"]:
        out[v] = combine(*member_returns(with_failure_return(panel, protocol, v), members), families, protocol["mix"]["risk_months"])["net"]
    return out
