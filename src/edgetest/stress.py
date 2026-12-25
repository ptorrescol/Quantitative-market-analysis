"""Attempts to break an edge that already passed and whose final exam is spent (docs/STRESS_TESTS.md).

Nothing here can make a result stronger: 2017 onwards was opened before. The questions, the assumed
costs and the pass rules were written down before the run, the numbers in configs/protocol.yaml.

Costs per dollar traded are added up trade by trade: half the spread (as everywhere), a commission in
cents per share, and price impact = daily volatility x sqrt(order / daily volume), as if every order
were done within one day. Stocks sold short also pay a yearly fee that depends on their size.
"""
from __future__ import annotations

import traceback
from pathlib import Path

import numpy as np
import pandas as pd

from . import fundamentals as fnd
from . import stats
from .battery import _row, _window, alpha_table
from .config import Protocol
from .industries import ff12
from .portfolios import SortSpec, run_sort
from .report import md_table
from .signals import market_return

EXTRA = ["prc", "volatility", "dollars"]


def prepare(db, panel: pd.DataFrame, statements: pd.DataFrame, protocol: Protocol) -> pd.DataFrame:
    """The part of the panel these tests need, with the signal rebuilt from reported debt items only."""
    s = statements.assign(debt_known=statements[["dlcq", "dlttq"]].notna().all(axis=1).astype(float),
                          all_known=statements[["dlcq", "dlttq", "mibq", "pstkq"]].notna().all(axis=1).astype(float))
    a = fnd.as_of(panel, s, ["debt_known", "all_known"], protocol["fundamentals"]["max_age_days"])
    # Nasdaq volume counted dealers' trades twice; same correction as in panel.trading_statistics.
    db.con.register("_p", panel[["permno", "month", "exch"]])
    traded = db.df("""
        SELECT d.permno, CAST(d.month AS TIMESTAMP) AS month, stddev_samp(d.ret) AS volatility,
               avg(d.vol * abs(d.prc) / CASE WHEN p.exch <> 'Q' OR d.date >= DATE '2004-01-01' THEN 1
                   WHEN d.date < DATE '2001-02-01' THEN 2 WHEN d.date < DATE '2002-01-01' THEN 1.8 ELSE 1.6 END) AS dollars
        FROM daily d JOIN _p p ON p.permno = d.permno AND CAST(p.month AS DATE) = d.month
        WHERE d.vol >= 0 GROUP BY 1, 2""")
    db.con.unregister("_p")
    keep = ["permno", "month", "ret_month", "cap", "prc", "exch", "siccd", "size_q", "investable", "half_spread", "fwd_ret_skip", "noa"]
    p = panel[keep].assign(debt_known=a["debt_known"], all_known=a["all_known"]).merge(traded, on=["permno", "month"], how="left")
    p = p[p["ret_month"] >= protocol.date("start")].reset_index(drop=True)
    p["industry"] = ff12(p["siccd"])
    p["noa_debt_known"] = p["noa"].where(p["debt_known"] == 1)
    p["noa_all_known"] = p["noa"].where(p["all_known"] == 1)
    p["noa_debt_missing"] = p["noa"].where(p["debt_known"] == 0)
    p["noa_in_industry"] = p.groupby(["month", "industry"])["noa"].rank(pct=True)
    p["noa_in_narrow_industry"] = p.groupby(["month", p["siccd"] // 100])["noa"].rank(pct=True).where(
        p.groupby(["month", p["siccd"] // 100])["noa"].transform("count") >= 10)
    return p


def trades(panel: pd.DataFrame, holdings: pd.DataFrame) -> pd.DataFrame:
    """Every trade as a share of its side of the portfolio: `month` is the month whose return pays for it.
    A stock that leaves is sold with the liquidity of the last month in which it was held."""
    cols = ["half_spread", "size_q", *EXTRA]
    h = holdings.merge(panel[["permno", "month", *cols]], on=["permno", "month"], how="left")
    code = pd.factorize(h["ret_month"], sort=True)
    h["code"], months = code[0], pd.DatetimeIndex(code[1])
    h = h.sort_values(["leg", "permno", "code"], ignore_index=True)
    r = h["r"].fillna(0)
    port = (h["w"] * r).groupby([h["leg"], h["code"]]).transform("sum")
    h["drift"] = h["w"] * (1 + r) / np.maximum(1 + port, 1e-9)
    g = h.groupby(["leg", "permno"])
    nxt, prev = g[["code", "w"]].shift(-1), g["code"].shift(1)
    stays, enters = nxt["code"] == h["code"] + 1, prev != h["code"] - 1
    parts = [h.assign(size=(nxt["w"] - h["drift"]).abs(), at=h["code"] + 1)[stays], h.assign(size=h["drift"], at=h["code"] + 1)[~stays],
             h.assign(size=h["w"], at=h["code"])[enters]]
    t = pd.concat(parts, ignore_index=True)
    t = t[t["at"] < len(months)]
    return t.assign(month=months[t["at"].to_numpy()])[["month", "leg", "size", *cols]]


def commission(price: pd.Series, month: pd.Series, protocol: Protocol) -> np.ndarray:
    """Cents per share turned into a share of the price."""
    cents = np.zeros(len(price))
    for first_year, c in sorted(protocol["stress"]["commission_cents"].items()):
        cents = np.where(month.dt.year >= first_year, c, cents)
    return cents / 100 / price.clip(lower=1).to_numpy()


def costs(panel: pd.DataFrame, holdings: pd.DataFrame, dollars: float, protocol: Protocol) -> pd.DataFrame:
    """Monthly cost of each kind and side, as a share of one side. `dollars`: size of one side in December
    2016; in other months it is the same share of the whole market."""
    S = protocol["stress"]
    t = trades(panel, holdings)
    market = panel.groupby("ret_month")["cap"].sum()
    size = dollars * market / market[market.index <= pd.Timestamp(S["size_month"])].iloc[-1]
    order = t["size"] * t["month"].map(size)
    part = order / t["dollars"].where(t["dollars"] > 0)
    # No volume or volatility known: treated like the hardest 5% of the trades, never as free.
    impact = S["impact"] * t["volatility"] * np.sqrt(part)
    impact = impact.fillna(impact.quantile(.95) if impact.notna().any() else 0).clip(upper=1)
    t = t.assign(spread=t["size"] * t["half_spread"].fillna(0), commission=t["size"] * commission(t["prc"], t["month"], protocol),
                 impact=t["size"] * impact, large=t["size"] * (part.fillna(np.inf) > .1))
    months = pd.DatetimeIndex(sorted(holdings["ret_month"].unique()))
    out = {}
    for leg, side in ((1, "long"), (-1, "short")):
        x = t[t["leg"] == leg].groupby("month")[["spread", "commission", "impact", "size", "large"]].sum().reindex(months).fillna(0)
        out |= {f"{side}_{c}": x[c] for c in x}
    h = holdings[holdings["leg"] == -1].merge(panel[["permno", "month", "size_q"]], on=["permno", "month"], how="left")
    for name in ("borrow_fee_pct", "borrow_fee_hard_pct"):
        fee = h["size_q"].map(dict(enumerate(S[name], start=1))).fillna(S[name][0]) / 1200
        out[name.replace("_pct", "")] = (h["w"] * fee).groupby(h["ret_month"]).sum().reindex(months).fillna(0)
    return pd.DataFrame(out)


WINDOWS = {"1990-2009": "development", "2010-2016": "validation", "2017-latest": "holdout", "1990-latest": "full"}


def rows(x: pd.Series, protocol: Protocol, **label) -> list[dict]:
    splits, lags = protocol.splits(), protocol["tests"]["nw_lags"]
    out = []
    for name, split in WINDOWS.items():
        part = _window(x.dropna(), splits[split])
        if len(part) >= 24:
            out.append(_row(part, lags, **label, years=name))
    return out


def pick(table: pd.DataFrame, years: str, **label) -> pd.Series:
    t = table[table["years"] == years]
    for k, v in label.items():
        t = t[t[k] == v]
    return t.iloc[0] if len(t) else pd.Series({"mean_pct": np.nan, "t": np.nan, "months": 0})


NO_ANSWER = "cannot be judged: too little data"


def said(r: pd.Series) -> str:
    return f"{r['mean_pct']:.2f}% (t = {r['t']:.2f}, {r['months']:.0f} months)"


def analyse(p: pd.DataFrame, spec: SortSpec, factors: pd.DataFrame, protocol: Protocol) -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    """Returns (tables, answers)."""
    S, lags = protocol["stress"], protocol["tests"]["nw_lags"]
    base = run_sort(p, spec)
    T: dict[str, pd.DataFrame] = {}
    series = {"as registered": base.ls}

    def sorted_on(signal: str, panel: pd.DataFrame = p) -> pd.Series:
        # A month with fewer stocks on a side than the protocol asks for does not count.
        return run_sort(panel, spec.with_(signal=signal, min_leg=max(spec.min_leg, protocol["tests"]["min_stocks_per_side"]))).ls

    # 1. Is it only a bet on technology companies?
    ind = {"as registered": base.ls, "ranked inside 12 industries": sorted_on("noa_in_industry"),
           "ranked inside two-digit industries": sorted_on("noa_in_narrow_industry"),
           "without technology (BusEq)": sorted_on("noa", p[p["industry"] != "BusEq"]),
           "only technology (BusEq), five groups": run_sort(p[p["industry"] == "BusEq"].assign(exch="N"), spec.with_(n_bins=5)).ls}
    ind |= {f"without {i}": sorted_on("noa", p[p["industry"] != i]) for i in sorted(set(p["industry"])) if i not in ("BusEq", "Money")}
    T["industry"] = pd.DataFrame([r for k, x in ind.items() for r in rows(x, protocol, case=k)])
    share = base.holdings.merge(p[["permno", "month", "industry"]], on=["permno", "month"], how="left")
    share = share.assign(profit=share["leg"] * share["w"] * share["r"].fillna(0), side=share["leg"].map({1: "long", -1: "short"}),
                         period=np.where(share["ret_month"] >= protocol.date("holdout_start"), "2017-latest", "1990-2016"))
    n = share.groupby("period")["ret_month"].nunique()
    share = share.groupby(["period", "side", "industry"])[["w", "profit"]].sum().reset_index()
    T["industry_weights"] = share.assign(weight_pct=100 * share["w"] / share["period"].map(n),
                                         profit_pct_a_month=100 * share["profit"] / share["period"].map(n)).drop(columns=["w", "profit"])

    # 2. Do missing debt figures create it?
    debt = {"as registered": base.ls, "both debt items reported": sorted_on("noa_debt_known"),
            "all four items reported": sorted_on("noa_all_known"), "only companies with a debt item missing": sorted_on("noa_debt_missing")}
    T["missing_debt"] = pd.DataFrame([r for k, x in debt.items() for r in rows(x, protocol, case=k)])
    q = p[p["noa"].notna()]
    code = pd.factorize(q["month"], sort=True)[0]
    q = q.assign(portfolio=spec.assign(code, q["noa"], q["exch"] == "N") + 1, year=q["ret_month"].dt.year,
                 debt_missing_pct=100 * (q["debt_known"] != 1), any_missing_pct=100 * (q["all_known"] != 1))
    T["missing_debt_share"] = q.groupby(["year", "portfolio"])[["debt_missing_pct", "any_missing_pct"]].mean().reset_index()

    # 3. to 5. Real costs, no short selling, and size. All in stocks large enough to trade.
    inv = run_sort(p, spec.with_(universe="investable"))
    market = market_return(p, "fwd_ret_skip")
    market.index = market.index + pd.offsets.MonthEnd(1)
    over = (inv.long - market.reindex(inv.long.index)).dropna()
    series |= {"investable": inv.ls, "long side minus market": over}
    cost_rows, long_rows, size_rows = rows(inv.ls, protocol, costs="none", side_musd=0), rows(over, protocol, costs="none", side_musd=0), []
    orders = []
    for musd in S["sizes_musd"]:
        c = costs(p, inv.holdings, musd * 1e6, protocol).reindex(inv.ls.index).fillna(0)
        both = {k: c[f"long_{k}"] + c[f"short_{k}"] for k in ("spread", "commission", "impact")}
        trade = both["spread"] + both["commission"] + both["impact"]
        steps = {"spread": both["spread"], "+ commission": both["spread"] + both["commission"], "+ price impact": trade,
                 "+ borrowing fee (all costs)": trade + c["borrow_fee"], "all costs, hard borrowing fee": trade + c["borrow_fee_hard"],
                 "all costs, trading costs doubled": 2 * trade + c["borrow_fee"]}
        one = c["long_spread"] + c["long_commission"] + c["long_impact"]
        if musd == S["judged_size_musd"]:
            for k, x in steps.items():
                cost_rows += rows(inv.ls - x, protocol, costs=k, side_musd=musd)
            series |= {"investable after all costs": inv.ls - steps["+ borrowing fee (all costs)"], "long side minus market after costs": over - one}
            T["cost_by_month"] = c.rename_axis("month").reset_index()
        size_rows += rows(inv.ls - steps["+ borrowing fee (all costs)"], protocol, side="long and short", side_musd=musd)
        size_rows += rows(over - one, protocol, side="long only, minus market", side_musd=musd)
        orders.append({"side_musd": musd, "impact_pct_a_month": 100 * both["impact"].mean(), "traded_above_10pct_of_daily_volume_pct":
                       100 * (c["long_large"] + c["short_large"]).sum() / max((c["long_size"] + c["short_size"]).sum(), 1e-12)})
        if musd == S["judged_size_musd"]:
            long_rows += rows(over - one, protocol, costs="spread, commission and price impact", side_musd=musd)
    T["costs"], T["long_only"], T["size"] = pd.DataFrame(cost_rows), pd.DataFrame(long_rows), pd.DataFrame(size_rows)
    T["order_size"] = pd.DataFrame(orders)
    al = [alpha_table(series[k], factors, lags).assign(case=k) for k in ("as registered", "investable after all costs", "long side minus market",
                                                                          "long side minus market after costs")]
    T["alphas"] = pd.concat(al, ignore_index=True)
    T["series_monthly"] = pd.DataFrame(series | {f"industry: {k}": x for k, x in ind.items() if k != "as registered"}
                                       | {f"debt: {k}": x for k, x in debt.items() if k != "as registered"}).rename_axis("month").reset_index()

    # The answers, by the rules written down beforehand.
    new, all_ = "2017-latest", "1990-latest"
    b_new = pick(T["industry"], new, case="as registered")["mean_pct"]

    def judge(a: pd.Series, n: pd.Series, ok: bool) -> str:
        """No verdict, in either direction, from much less data than the registered version has."""
        need = {k: S["min_share_of_months"] * pick(T["industry"], k, case="as registered")["months"] for k in (all_, new)}
        if not (a["months"] >= need[all_] and n["months"] >= need[new]):
            return NO_ANSWER
        return "survives" if ok else "BROKEN"

    def holds(table: str, case: str) -> tuple[str, str]:
        a, n = pick(T[table], all_, case=case), pick(T[table], new, case=case)
        return judge(a, n, a["t"] >= 2 and n["mean_pct"] >= b_new / 2), (
            f"{case}: {said(a)} in 1990-latest, {said(n)} in 2017-latest, "
            f"where the registered version earns {b_new:.2f}%")

    def pays(table: str, **label) -> tuple[str, str]:
        a, n = pick(T[table], all_, **label), pick(T[table], new, **label)
        return judge(a, n, a["mean_pct"] > 0 and a["t"] >= 2 and n["mean_pct"] > 0), f"{said(a)} in 1990-latest, {said(n)} in 2017-latest"

    answers = []
    for question, checks in (("Only a bet on technology companies?", [("industry", "ranked inside 12 industries"), ("industry", "without technology (BusEq)")]),
                             ("Made by missing debt figures?", [("missing_debt", "both debt items reported"), ("missing_debt", "all four items reported")])):
        got = [holds(*c) for c in checks]
        worst = next(r for r in ("BROKEN", NO_ANSWER, "survives") if r in [g[0] for g in got])
        answers.append({"question": question, "result": worst, "detail": "; ".join(g[1] for g in got)})
    result, text = pays("costs", costs="+ borrowing fee (all costs)")
    answers.append({"question": "Gone after real costs?", "result": result, "detail": text})
    result, text = pays("long_only", costs="spread, commission and price impact")
    answers.append({"question": "Needs short selling?", "result": result, "detail": "long side minus market: " + text})
    fits = 0
    for m in sorted(S["sizes_musd"]):                    # the first size that fails ends it
        if pays("size", side="long and short", side_musd=m)[0] != "survives":
            break
        fits = m
    first = pays("size", side="long and short", side_musd=min(S["sizes_musd"]))[0]
    answers.append({"question": "How much money fits in it?", "result": "reported only",
                    "detail": f"still passes the cost rule with {fits} million dollars on each side" if fits else
                    NO_ANSWER if first == NO_ANSWER else "fails the cost rule at the smallest size"})
    return T, pd.DataFrame(answers)


def run(p: pd.DataFrame, hypothesis: str, spec: SortSpec, factors: pd.DataFrame, protocol: Protocol, out: Path, recorded_t: float) -> pd.DataFrame:
    """Write everything to `out`/stress/ID. An error is written down and never stops the job."""
    folder = Path(out) / "stress" / hypothesis
    folder.mkdir(parents=True, exist_ok=True)
    try:
        T, answers = analyse(p, spec, factors, protocol)
        for name, t in T.items():
            t.to_csv(folder / f"{name}.csv", index=False)
        ls = T["series_monthly"].set_index("month")["as registered"].dropna()
        t = stats.mean_test(ls[ls.index < protocol.date("holdout_start")], protocol["tests"]["nw_lags"])["t"]
        same = abs(t - recorded_t) <= protocol["final_exam"]["first_batch_max_t_gap"]
        note = f"The registered version gives t = {t:.2f} for 1990-2016; {recorded_t:.2f} was recorded" + (
            "." if same else ". **They do not match, so the answers below cannot be used.**")
        text = [f"# {hypothesis}: attempts to break it", "", note, "", md_table(answers), ""]
        for name in ("industry", "missing_debt", "costs", "long_only", "size", "order_size", "alphas"):
            text += [f"## {name.replace('_', ' ').capitalize()}", "", md_table(T[name]), ""]
        (folder / "SUMMARY.md").write_text("\n".join(text))
        answers = answers.assign(usable=same)
        answers.to_csv(folder / "answers.csv", index=False)
        return answers
    except Exception:
        (folder / "ERROR.txt").write_text(traceback.format_exc())
        print(f"{hypothesis} stress tests ERROR\n{traceback.format_exc()}", flush=True)
        return pd.DataFrame()
