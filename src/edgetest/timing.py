"""Index strategies that depend on the clock or the calendar, not on ranking stocks.

    weekend_off    hold from the first open to the last close of each week, cash over the weekend
    monday         buy at Monday's open, sell at Monday's close
    night          buy at every close, sell at the next open
    turn_of_month  the last trading day of a month and the first three of the next

Every strategy becomes one number per month, which then goes through the same tests as any edge.
The index is our own: common stocks weighted by yesterday's market value.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import stats
from .battery import (COSTS, Battery, _row, enough_data, main_checks, outliers, recession_flag,
                      suggest_verdict)
from .config import Protocol

FALLBACK_HALF_SPREAD = 0.0005


# ---------------------------------------------------------------- daily index data
def index_days(db, panel: pd.DataFrame, exchange: str | None, protocol: Protocol, skip_largest: int = 0) -> pd.DataFrame:
    """Daily index: close to close (`ret`), close to open (`night`), open to close (`day`), half-spread.

    A stock counts if it was in the panel at the end of the month before. An opening price is used only if
    it lies between the day's low and high and the stock traded. Months in which such prices cover too
    little of the index lose their `night` and `day`."""
    p = panel[["permno", "month", "exch", "cap", "half_spread"]]
    if exchange:
        p = p[p["exch"] == exchange]
    if skip_largest:
        p = p[p.groupby("month")["cap"].rank(ascending=False, method="first") > skip_largest]
    db.con.register("_p", p.assign(use=(p["month"] + pd.offsets.MonthEnd(1)))[["permno", "use", "half_spread"]])
    d = db.df("""
        WITH x AS (
            SELECT permno, date, month, ret, prc, open, high, low, vol,
                   lag(cap) OVER w AS cap0, lag(date) OVER w AS date0
            FROM daily WINDOW w AS (PARTITION BY permno ORDER BY date)),
        cal AS (SELECT date, lag(date) OVER (ORDER BY date) AS before FROM (SELECT DISTINCT date FROM calendar)),
        y AS (
            SELECT x.date, x.ret, x.cap0 AS w, p.half_spread AS hs,
                   CASE WHEN x.open > 0 AND x.prc > 0 AND x.vol > 0 AND x.open BETWEEN x.low * 0.99 AND x.high * 1.01
                        THEN x.prc / x.open - 1 END AS day
            FROM x JOIN cal ON cal.date = x.date AND cal.before = x.date0
            JOIN _p p ON p.permno = x.permno AND CAST(p.use AS DATE) = x.month
            WHERE x.ret IS NOT NULL AND x.cap0 > 0)
        SELECT date, sum(w * ret) / sum(w) AS ret, avg(ret) AS ret_equal, sum(w * hs) / sum(w) AS half_spread,
               sum(w * day) FILTER (WHERE day IS NOT NULL) / sum(w) FILTER (WHERE day IS NOT NULL) AS day,
               sum(w * ((1 + ret) / (1 + day) - 1)) FILTER (WHERE day IS NOT NULL) / sum(w) FILTER (WHERE day IS NOT NULL) AS night,
               coalesce(sum(w) FILTER (WHERE day IS NOT NULL), 0) / sum(w) AS coverage, count(*) AS stocks
        FROM y GROUP BY date ORDER BY date""")
    db.con.unregister("_p")
    return _finish(d, protocol)


def fund_days(db, protocol: Protocol) -> pd.DataFrame | None:
    """The fund that tracks the Nasdaq-100 (QQQ), found by its ticker. None if it is not in the data."""
    hit = db.df("""SELECT permno, min(start) AS first FROM security_history WHERE ticker IN ('QQQ', 'QQQQ')
                   GROUP BY 1 HAVING count(DISTINCT ticker) = 2""")
    if len(hit) != 1:                            # both of its tickers must belong to one security
        return None
    d = db.df(f"""
        SELECT date, ret, CASE WHEN open > 0 AND prc > 0 AND vol > 0 AND open BETWEEN low * 0.99 AND high * 1.01
                               THEN prc / open - 1 END AS day,
               CASE WHEN bid > 0 AND ask > bid THEN (ask - bid) / (ask + bid) END AS half_spread
        FROM daily WHERE permno = {int(hit['permno'].iloc[0])} AND ret IS NOT NULL ORDER BY date""")
    d["night"] = (1 + d["ret"]) / (1 + d["day"]) - 1
    d["coverage"], d["ret_equal"], d["stocks"] = d["day"].notna().astype(float), d["ret"], 1
    d["half_spread"] = d.groupby(d["date"].dt.year)["half_spread"].transform("median")
    return _finish(d, protocol)


def _finish(d: pd.DataFrame, protocol: Protocol) -> pd.DataFrame:
    d = d.set_index(pd.DatetimeIndex(d.pop("date")))
    d["half_spread"] = d["half_spread"].fillna(FALLBACK_HALF_SPREAD)
    month = d.index.to_period("M")
    ok = d["coverage"].groupby(month).transform("mean") >= protocol["timing"]["min_open_coverage"]
    d.loc[~ok, ["night", "day"]] = np.nan
    d["gap"] = d.index.to_series().diff().dt.days.fillna(1)
    return d


def add_cash(d: pd.DataFrame, rf: pd.Series) -> pd.DataFrame:
    """Interest for the calendar days since the last close."""
    month = d.index + pd.offsets.MonthEnd(0)
    monthly = rf.reindex(month.normalize()).to_numpy()
    return d.assign(cash=np.nan_to_num(monthly) * d["gap"].to_numpy() / d.index.days_in_month)


# ---------------------------------------------------------------- strategies
def week_starts(days: pd.DatetimeIndex) -> np.ndarray:
    """True on the first trading day of each calendar week."""
    week = (days - pd.to_timedelta(days.weekday, unit="D")).normalize()
    return np.r_[True, week[1:] != week[:-1]]


def turn_days(days: pd.DatetimeIndex) -> tuple[np.ndarray, np.ndarray]:
    """(is it one of the four turn days, month the turn belongs to). The last day of a month belongs to the next one."""
    m = pd.Series(days.to_period("M"), days)
    first = m.groupby(m).cumcount().to_numpy()
    last = m.groupby(m).cumcount(ascending=False).to_numpy()
    owner = np.where(last == 0, m.array + 1, m.array)
    return (first < 3) | (last == 0), owner


def _compound(x, by) -> pd.Series:
    return np.expm1(pd.Series(np.log1p(np.asarray(x, float))).groupby(np.asarray(by)).sum(min_count=1))


@dataclass
class Strategy:
    gap: pd.Series                 # the number tested, one per month
    net: pd.Series                 # the money question: extra return after costs over the simple alternative
    own: pd.Series                 # the strategy's own monthly return before costs
    hold: pd.Series                # holding the index all the time
    fake: np.ndarray               # average gap with the calendar shuffled
    cash: pd.Series
    extra: dict = field(default_factory=dict)


def _month_index(s: pd.Series) -> pd.Series:
    return s.set_axis(pd.PeriodIndex(s.index).to_timestamp(how="end").normalize())


def build(name: str, d: pd.DataFrame, reps: int, rng, start: pd.Timestamp) -> Strategy:
    if name != "turn_of_month":
        d = d[d["day"].notna() & d["night"].notna()]
    d = d[d.index >= start]
    days, month = d.index, d.index.to_period("M")
    cost, cash = 2 * d["half_spread"].to_numpy(), d["cash"].to_numpy()       # one round trip
    r = d["ret"].to_numpy()
    hold = _compound(r, month)
    interest = _compound(cash, month)

    if name == "turn_of_month":
        turn, owner = turn_days(days)
        def gap(flag):
            x = pd.DataFrame({"m": owner, "r": r, "turn": flag})
            a = x.groupby(["m", "turn"])["r"].mean().unstack()
            return a[True] - a[False]
        complete = pd.Series(1, owner).groupby(level=0).sum() >= 15
        test = gap(turn)[complete]
        own = _compound(np.where(turn, r, cash), month)
        trades = pd.Series(np.where(turn & ~np.r_[False, turn[:-1]], cost, 0)).groupby(np.asarray(month)).sum()
        net = own - trades - hold
        # Shuffle: four neighbouring trading days, starting anywhere in the month.
        code, _ = pd.factorize(owner, sort=True)
        size = np.bincount(code)
        pos = pd.Series(code).groupby(code).cumcount().to_numpy()
        total = np.bincount(code, r)
        fake = np.empty(reps)
        keep = size >= 15
        for i in range(reps):
            begin = (rng.random(len(size)) * size).astype(int)
            on = (pos - begin[code]) % size[code] < 4
            s = np.bincount(code, r * on)
            n = np.bincount(code, on)
            with np.errstate(invalid="ignore", divide="ignore"):       # months too short to count
                fake[i] = (s / n - (total - s) / (size - n))[keep].mean()
        return Strategy(_month_index(test), _month_index(net), _month_index(own), _month_index(hold), fake, _month_index(interest))

    night, day = d["night"].to_numpy(), d["day"].to_numpy()
    hold = _compound((1 + night) * (1 + day) - 1, month)
    if name == "night":
        own, inside = _compound(night, month), _compound(day, month)
        test = own - inside
        trades = pd.Series(cost).groupby(np.asarray(month)).sum()
        net = own - trades - hold
        flip = rng.random((reps, len(d))) < .5                                # swap night and day at random, day by day
        x = pd.Series(np.log1p(night) - np.log1p(day)).to_numpy()
        fake = np.where(flip, x, -x).sum(axis=1) / len(test)
        extra = {"day only": _month_index(inside), "beats holding, before costs": _month_index(own - hold)}
        return Strategy(_month_index(test), _month_index(net), _month_index(own), _month_index(hold), fake, _month_index(interest), extra)
    if name == "weekend_off":
        first = week_starts(days)
        first[0] = False
        value = np.where(first, cash - night, 0)                              # what skipping that night adds
        own = _compound(np.where(first, cash, night), month)
        own = np.expm1(np.log1p(own) + np.log1p(_compound(day, month)))
        test = own - hold
        trades = pd.Series(np.where(first, cost, 0)).groupby(np.asarray(month)).sum()
        net = test - trades
        # Shuffle: skip one random night in each week instead of the weekend. Interest stays with its night.
        week = np.cumsum(first)
        size = np.bincount(week)
        begin_of = np.r_[0, np.cumsum(size)[:-1]]
        gain = cash - night
        fake = np.array([gain[begin_of + (rng.random(len(size)) * size).astype(int)].sum() for _ in range(reps)]) / len(test)
        extra = {"weekend nights only": _month_index(_compound(np.where(first, night, 0), month))}
        extra["skipping, simple sum"] = _month_index(pd.Series(value).groupby(np.asarray(month)).sum())
        return Strategy(_month_index(test), _month_index(net), _month_index(own), _month_index(hold), fake, _month_index(interest), extra)
    if name == "monday":
        monday = days.weekday.to_numpy() == 0
        week = np.cumsum(week_starts(days))
        x = pd.DataFrame({"m": np.asarray(month), "day": day, "mon": monday})
        a = x.groupby(["m", "mon"])["day"].mean().unstack()
        test = (a[True] - a[False]).dropna()
        own = _compound(np.where(monday, day, 0), month)
        net = own - pd.Series(np.where(monday, cost, 0)).groupby(np.asarray(month)).sum()
        # Shuffle: one random day of each week that has a Monday plays the part of Monday.
        code, _ = pd.factorize(np.asarray(month), sort=True)
        size = np.bincount(week)
        begin_of = np.r_[0, np.cumsum(size)[:-1]][1:] if size[0] == 0 else np.r_[0, np.cumsum(size)[:-1]]
        size = size[size > 0]
        has = np.add.reduceat(monday.astype(int), begin_of) > 0
        n_all, s_all = np.bincount(code), np.bincount(code, day)
        fake = np.empty(reps)
        for i in range(reps):
            j = (begin_of + (rng.random(len(size)) * size).astype(int))[has]
            n, s = np.bincount(code[j], minlength=len(n_all)), np.bincount(code[j], day[j], len(n_all))
            with np.errstate(invalid="ignore", divide="ignore"):
                fake[i] = np.nanmean(np.where((n > 0) & (n_all > n), s / n - (s_all - s) / (n_all - n), np.nan))
        return Strategy(_month_index(test), _month_index(net), _month_index(own), _month_index(hold), fake, _month_index(interest))
    raise ValueError(f"unknown strategy {name}")


UNIT = {"turn_of_month": "average day in the turn minus average other day", "monday": "average Monday minus average other day, open to close",
        "night": "monthly return at night minus during the day", "weekend_off": "monthly return without weekends minus always holding"}


def run_timing(days: dict[str, pd.DataFrame], name: str, primary: str, protocol: Protocol, *, n_trials: int,
               prior_exposure: str | None = None, published_sample=None, end: pd.Timestamp | None = None) -> Battery:
    """All tests for one strategy. `days`: index name to daily data; `primary` is the one that decides."""
    T = protocol["tests"]
    lags, rng = T["nw_lags"], np.random.default_rng(T["seed"])
    if end is not None:
        days = {k: v[v.index <= end] for k, v in days.items()}
    S = {k: build(name, v, protocol["timing"]["placebo"], rng, protocol.date("start")) for k, v in days.items()}
    s = S[primary]
    ls = s.gap.dropna()
    B = Battery(None)
    enough_data(B, ls, protocol)
    if len(ls) < 24:
        B.verdict = "Not testable: too little data"
        return B
    full, hold = main_checks(B, ls, protocol, prior_exposure, None)
    boot = stats.bootstrap_summary(ls, T["bootstrap"], T["bootstrap_block"], rng)
    B.numbers |= {**boot, "unit": UNIT[name], "trials": n_trials, "deflated_sharpe": stats.deflated_sharpe(ls, n_trials),
                  "first_month": str(ls.index[0].date()), "last_month": str(ls.index[-1].date())}
    B.check("4.4", "deflated Sharpe ratio", B.numbers["deflated_sharpe"] >= .95,
            f"{B.numbers['deflated_sharpe']:.3f} with {n_trials} trials, needs 0.95")
    p = float((1 + (s.fake >= full["mean"]).sum()) / (len(s.fake) + 1))
    B.numbers |= {"placebo_p": p}
    B.check("5.5c", "beats shuffled signals", p <= T["placebo_top_share"], f"p = {p:.4f} against shuffled calendars")
    B.check("5.5c", "bootstrap interval above zero", boot["mean_ci"][0] > 0,
            f"95% interval {100 * boot['mean_ci'][0]:.3f}% to {100 * boot['mean_ci'][1]:.3f}%")

    splits = protocol.splits()
    rows = []
    for k, x in S.items():
        for sample, (a, b) in splits.items():
            g = x.gap[(x.gap.index >= a) & (x.gap.index < b)].dropna()
            if len(g) >= 12:
                n = stats.mean_test(x.net.reindex(g.index), lags)
                rows.append({**_row(g, lags, index=k, sample=sample), "net_mean_pct": 100 * n["mean"], "net_t": n["t"]})
    B.tables["sorts"] = pd.DataFrame(rows)
    B.tables["variants"] = pd.DataFrame([_row(x.gap.dropna(), lags, variant=k) for k, x in S.items()])
    rows = [_row(s.own - s.cash.reindex(s.own.index), lags, series="the strategy, above cash"),
            _row(s.hold - s.cash.reindex(s.hold.index), lags, series="always holding, above cash"),
            _row(s.net, lags, series="after costs, against its alternative")]
    rows += [_row(v, lags, series=k) for k, v in s.extra.items()]
    B.tables["money"] = pd.DataFrame(rows)
    y, x = s.own - s.cash.reindex(s.own.index), s.hold - s.cash.reindex(s.hold.index)
    f = stats.newey_west_ols(y, x, lags)
    B.tables["alphas"] = pd.DataFrame([{"model": "the index itself", "alpha_pct": 100 * f.coef[0], "t": f.t[0], "b_index": f.coef[1], "r2": f.r2}])
    net = stats.mean_test(s.net, lags)
    B.numbers["investable_net"] = net
    against = "on its own" if name == "monday" else "against always holding"
    B.check("5.4", f"{COSTS}, {against}", net["mean"] > 0 and net["t"] >= 2, f"{100 * net['mean']:.2f}% a month, t = {net['t']:.2f}")

    B.tables["outliers"] = o = outliers(ls, None, lags)
    B.check("5.5a", "not a few lucky months", o["mean_pct"][1] >= o["mean_pct"][0] / 2,
            f"{o['mean_pct'][1]:.3f}% without the 10 best months vs {o['mean_pct'][0]:.3f}%")
    years = pd.DataFrame([_row(ls[ls.index.year != yr], lags, without=yr) for yr in sorted(set(ls.index.year))])
    B.tables["leave_one_year_out"] = years
    worst = years.loc[years["t"].idxmin()]
    B.check("5.5a", "not one lucky year", worst["t"] >= T["break_t"], f"lowest t = {worst['t']:.2f}, without {worst['without']:.0f}")
    rec = recession_flag(ls.index)
    m = s.hold.reindex(ls.index)
    vol = s.hold.rolling(12).std().shift(1).reindex(ls.index)
    rows = [_row(ls[(ls.index.year >= y0) & (ls.index.year < y0 + 10)], lags, cut="decade", cell=f"{y0}s")
            for y0 in range(1990, 2030, 10) if ((ls.index.year >= y0) & (ls.index.year < y0 + 10)).sum() > 24]
    rows += [_row(ls[rec], lags, cut="economy", cell="NBER recession"), _row(ls[~rec], lags, cut="economy", cell="expansion"),
             _row(ls[ls.index.month != 1], lags, cut="January", cell="excluded"), _row(ls[m > 0], lags, cut="market", cell="up months"),
             _row(ls[m <= 0], lags, cut="market", cell="down months"), _row(ls[vol > vol.median()], lags, cut="volatility", cell="high"),
             _row(ls[vol <= vol.median()], lags, cut="volatility", cell="low")]
    B.tables["cuts"] = pd.DataFrame(rows)
    B.tables["by_weekday"] = by_weekday(days[primary], protocol.date("start"))
    roll = ls.rolling(60)
    B.tables["rolling_5y"] = pd.DataFrame({"end": ls.index, "mean_pct": 100 * roll.mean(), "t_simple": roll.mean() / roll.std() * np.sqrt(60)}).dropna()
    if published_sample:
        stop, pub = (pd.Timestamp(x) + pd.offsets.MonthEnd(0) for x in published_sample)
        parts = {"original sample": ls[ls.index <= stop], "after sample, before publication": ls[(ls.index > stop) & (ls.index <= pub)],
                 "after publication": ls[ls.index > pub]}
        B.tables["publication"] = pd.DataFrame([_row(v, lags, period=k) for k, v in parts.items() if len(v) >= 12])
    cover = days[primary].groupby(days[primary].index.year)[["coverage", "stocks", "half_spread"]].mean()
    B.tables["index_data"] = cover.rename_axis("year").reset_index()
    B.series["monthly"] = pd.concat([ls.rename("ls"), s.net.rename("net"), s.own.rename("own"), s.hold.rename("hold"),
                                     s.cash.rename("cash")], axis=1).rename_axis("month").reset_index()
    B.verdict = suggest_verdict(B, hold["n"] >= 12, prior_exposure)
    return B


def by_weekday(d: pd.DataFrame, start: pd.Timestamp) -> pd.DataFrame:
    """Average return of each part of the day by weekday, with simple t-statistics."""
    d = d[d.index >= start]
    rows = []
    for part in ("night", "day", "ret"):
        for k, g in d[part].dropna().groupby(d.index[d[part].notna()].weekday):
            rows.append({"part": {"night": "close to open", "day": "open to close", "ret": "close to close"}[part],
                         "weekday": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][k], "mean_pct": 100 * g.mean(),
                         "t": g.mean() / g.std() * np.sqrt(len(g)), "days": len(g)})
    return pd.DataFrame(rows)
