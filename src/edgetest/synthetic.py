"""Simulated markets with known answers. No real data is used or imitated.

`simulate_panel` makes a monthly panel directly (fast, for many repetitions).
`write_market` writes daily files with the real column names, so the whole
pipeline runs exactly as it does on the real database. It contains traps:

* A stock's price jumps on the day a report is published. Using the report
  even one day early earns the jump; an honest pipeline cannot.
* Delistings of every kind, with the correct answer returned to the caller.
* Absurd values after the holdout start, which must never change a result.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from .panel import finish_panel


FUND = 90001


def simulate_panel(protocol, seed: int, n_stocks: int = 300, start="1990-01", months: int = 240,
                   premium: float = 0.0, persistence: float = 0.9) -> pd.DataFrame:
    """`premium`: expected monthly return gap per unit of a standard normal signal."""
    rng = np.random.default_rng(seed)
    idx = pd.date_range(pd.Timestamp(start), periods=months, freq="ME")
    T, N = months, n_stocks
    sig = np.empty((T, N))
    sig[0] = rng.standard_normal(N)
    for t in range(1, T):
        sig[t] = persistence * sig[t - 1] + np.sqrt(1 - persistence**2) * rng.standard_normal(N)
    beta = 1 + 0.3 * rng.standard_normal(N)
    mkt = 0.007 + 0.044 * rng.standard_normal(T + 1)
    noise = 0.10 * rng.standard_normal((T + 1, N))
    r = beta * mkt[:, None] + noise
    r[1:] += premium * sig                       # signal of month t moves the return of month t+1
    r = np.maximum(r, -0.95)
    logcap = 20 + 1.5 * rng.standard_normal(N) + 0.05 * np.cumsum(rng.standard_normal((T, N)), axis=0)
    flat = lambda x: np.broadcast_to(x, (T, N)).ravel()                     # noqa: E731
    p = pd.DataFrame({
        "permno": flat(np.arange(N) + 10001), "month": np.repeat(idx, N), "cap": np.exp(logcap).ravel(),
        "prc": flat(np.exp(rng.normal(3, 0.8, N))), "exch": flat(rng.choice(["N", "A", "Q"], N, p=[.4, .1, .5])),
        "siccd": flat(rng.choice([2000, 2830, 3570, 3300, 4911, 5311, 6020, 1311], N)),
        "ret": r[:-1].ravel(), "fwd_ret": r[1:].ravel(), "fwd_ret_skip": r[1:].ravel(), "signal": sig.ravel(),
        "spread": 0.01, "fwd_assumed": False, "fwd_assumed_skip": False})
    p["permco"] = p["permno"]
    return finish_panel(p, protocol)


def write_market(root, seed: int = 1, n_stocks: int = 160, start="1984-01-02", end="2017-12-29",
                 premium: float = 0.0, jump: float = 0.0, poison: bool = False, overnight: float = 0.0) -> dict:
    """Write the five source files under `root`. Returns the known answers.

    `premium`: daily drift per unit of the profitability rank after it is public.
    `jump`: one-day return per unit of a pure surprise, printed in the report as
    interest expense, that is unrelated to anything known before.
    `overnight`: extra return from close to open every night, given back during the day.
    """
    root, rng = Path(root), np.random.default_rng(seed)
    days = pd.bdate_range(start, end)
    D, N = len(days), n_stocks
    permno = np.arange(N) + 10001
    shares = np.exp(rng.normal(9.5, 1.3, N)).round() + 1
    half = .0005 + .01 * rng.random(N)
    exch = rng.choice(["N", "A", "Q"], N, p=[.45, .1, .45])
    first = np.where(rng.random(N) < .6, 0, rng.integers(0, D // 2, N))
    last = np.full(N, D - 1)

    # Quarterly statements: a slowly moving profitability rank in [-0.5, 0.5].
    qends = pd.date_range("1984-03-31", end, freq="QE")
    Q = len(qends)
    z = np.empty((Q, N))
    z[0] = rng.standard_normal(N)
    for q in range(1, Q):
        z[q] = .8 * z[q - 1] + .6 * rng.standard_normal(N)
    rank = z.argsort(axis=1).argsort(axis=1) / (N - 1) - .5
    lag = np.where(qends.quarter.to_numpy()[:, None] == 4, 55, 35) + rng.integers(-8, 9, (Q, N))
    rdq = qends.to_numpy()[:, None] + lag.astype("timedelta64[D]")
    no_rdq = rng.random((Q, N)) < .05
    empty = rng.random((Q, N)) < .05
    surprise = rng.standard_normal((Q, N))

    ret = .0003 + .009 * rng.standard_normal(D)[:, None] + .018 * rng.standard_normal((D, N))
    pub = np.searchsorted(days.to_numpy(), rdq)                    # first trading day on or after the report
    for i in range(N):
        drift = np.zeros(D)
        for q in range(Q):
            a = pub[q, i]
            if a >= D or empty[q, i]:
                continue
            ret[a, i] += jump * surprise[q, i]
            drift[a + 1:] = premium * rank[q, i]
        ret[:, i] += drift

    # Delistings: one stock of each kind, repeated.
    kinds = ["in_daily", "in_table", "fail_missing", "merger_missing", "moved_missing"]
    rows, truth = [], []
    for j in range(40):
        i, kind = j, kinds[j % 5]
        last[i] = int(rng.integers(max(first[i] + 300, D // 4), int(np.searchsorted(days, pd.Timestamp("2016-10-01")))))
        action, reason, value = {"in_daily": ("GDR", "BKPY", -.6), "in_table": ("MER", "UNAV", .02),
                                 "fail_missing": ("GDR", "LP", np.nan), "merger_missing": ("MER", "UNAV", np.nan),
                                 "moved_missing": ("GDR", "MVB", np.nan)}[kind]
        pay = days[last[i] + 1]
        rows.append({"permno": permno[i], "delistingdt": str(days[last[i]].date()), "deldlydt": str(pay.date()),
                     "delactiontype": action, "delreasontype": reason, "delret": value})
        truth.append({"permno": permno[i], "kind": kind, "last": days[last[i]], "pay": pay,
                      "final": {"in_daily": -.6, "in_table": .02, "fail_missing": -.3}.get(kind, np.nan)})
    # Second random stream, so that adding a field never changes the ones above.
    extra = np.random.default_rng(seed + 1000)
    night = .3 * ret + .004 * extra.standard_normal((D, N)) + overnight
    if poison:
        ret[days >= "2017-01-01"] = np.random.default_rng(0).choice([-.9, 4.0], (int((days >= "2017-01-01").sum()), N))

    parts = []
    for i in range(N):
        s = slice(first[i], last[i] + 1)
        r = ret[s, i]
        px = 25 * np.exp(np.cumsum(np.log1p(np.maximum(r, -.95))))
        d = pd.DataFrame({"permno": permno[i], "dlycaldt": days[s], "dlyprc": px, "dlyclose": px,
                          "dlyhigh": px * (1 + half[i]), "dlylow": px * (1 - half[i]), "dlyret": r, "dlyretx": r,
                          "dlycap": px * shares[i], "dlyvol": 1e4, "dlybid": px * (1 - half[i]), "dlyask": px * (1 + half[i])})
        opened = px / (1 + r) * (1 + night[s, i])
        d["dlyhigh"], d["dlylow"] = np.maximum(d["dlyhigh"], opened), np.minimum(d["dlylow"], opened)
        d["dlyopen"] = np.where(d["dlycaldt"] < "1992-06-15", None, np.char.mod("%.6f", opened))     # text, as in the source
        payer = i % 3 == 0                                          # quarterly dividends, each stock in its own months
        ex = payer & (d["dlycaldt"].dt.month % 3 == i % 9 // 3) & (d["dlycaldt"].dt.day.between(10, 16)) & (d["dlycaldt"].dt.weekday == 2)
        d["dlyorddivamt"] = np.where(ex, .1, 0.0)
        t = truth[i] if i < len(truth) else None
        if t and t["kind"] in ("in_daily", "fail_missing"):         # a payoff row, with or without its return
            d = pd.concat([d, pd.DataFrame({"permno": [permno[i]], "dlycaldt": [t["pay"]], "dlyvol": [0.0],
                                            "dlyret": [t["final"] if t["kind"] == "in_daily" else np.nan]})])
        parts.append(d)
    fund = pd.DataFrame({"permno": FUND, "dlycaldt": days[days >= "1999-03-10"]})     # an index fund, not a common stock
    j = np.flatnonzero(days >= "1999-03-10")
    r, over = ret[j].mean(axis=1), night[j].mean(axis=1)
    px = 50 * np.exp(np.cumsum(np.log1p(np.maximum(r, -.95))))
    fund = fund.assign(dlyprc=px, dlyclose=px, dlyret=r, dlyretx=r, dlycap=1e6, dlyvol=1e6, dlyorddivamt=0.0,
                       dlyopen=np.char.mod("%.6f", px / (1 + r) * (1 + over)), dlyhigh=px * 1.2, dlylow=px * .8,
                       dlybid=px * .9999, dlyask=px * 1.0001)
    daily = pd.concat([*parts, fund], ignore_index=True)
    (root / "processed" / "daily_prices").mkdir(parents=True, exist_ok=True)
    (root / "raw").mkdir(exist_ok=True)
    for y, g in daily.groupby(daily["dlycaldt"].dt.year):
        g.to_parquet(root / "processed" / "daily_prices" / f"year={y}.parquet", index=False)
    pd.DataFrame({"permno": permno, "permco": permno + 50000}).to_parquet(root / "processed" / "security.parquet")
    history = pd.DataFrame({"permno": permno, "secinfostartdt": days[first], "secinfoenddt": days[last], "sharetype": "NS",
                            "securitytype": "EQTY", "securitysubtype": "COM", "usincflg": "Y", "issuertype": "CORP",
                            "primaryexch": exch, "siccd": rng.choice([1311, 2000, 2830, 3570, 4911, 5311, 6020, 7370], N),
                            "ticker": [f"T{p}" for p in permno]})
    etf = pd.DataFrame({"permno": FUND, "secinfostartdt": pd.to_datetime(["1999-03-10", "2004-12-01", "2011-03-23"]),
                        "secinfoenddt": pd.to_datetime(["2004-11-30", "2011-03-22", days[-1]]), "sharetype": "SB",
                        "securitytype": "FUND", "securitysubtype": "ETF", "usincflg": "Y", "issuertype": "ACOR",
                        "primaryexch": "Q", "siccd": 6726, "ticker": ["QQQ", "QQQQ", "QQQ"]})
    history["securitynm"] = [f"{name}; COM NONE; CONS" for name in company_names(N)[0]]
    pd.concat([history, etf.assign(securitynm="INDEX TRUST; ETF")]).to_parquet(root / "processed" / "security_history.parquet")
    # Splits (two for one, and small stock dividends that must be ignored) and an index that changes every quarter.
    k = extra.integers(0, N, 400)
    when = days[extra.integers(0, D, 400)]
    pd.DataFrame({"permno": permno[k], "disexdt": when, "disfacshr": extra.choice([1.0, .5, .05, 0.0], 400)}
                 ).to_parquet(root / "processed" / "distributions.parquet")
    members, stays = list(range(40, 40 + N // 4)), {i: days[0] for i in range(40, 40 + N // 4)}
    rows_ix = []
    for q in pd.date_range("1985-01-15", days[-1], freq="QS-JAN") + pd.Timedelta(days=17):
        if q >= days[-1]:
            break
        for _ in range(max(1, N // 80)):
            out = members.pop(int(extra.integers(0, len(members))))
            rows_ix.append((permno[out], stays.pop(out), q))
            new = int(extra.choice([i for i in range(40, N) if i not in stays and i != out]))
            members.append(new)
            stays[new] = q + pd.Timedelta(days=1)
    rows_ix += [(permno[i], start_, days[-1]) for i, start_ in stays.items()]
    pd.DataFrame(rows_ix, columns=["permno", "start_date", "end_date"]).to_parquet(root / "processed" / "sp500_membership.parquet")
    pd.DataFrame(rows).to_parquet(root / "raw" / "crsp_stkdelists.parquet")

    write_outside(root, permno, seed, days, poison)
    reports = write_reports(root, permno, seed, days, poison)
    write_factory_heat(root, permno, seed, days, poison)
    write_company_values(root, permno, seed, days, poison)

    q, i = (x.ravel() for x in np.meshgrid(np.arange(Q), np.arange(N), indexing="ij"))
    at = .05 * shares * np.exp(rng.normal(-.5, .6, N)) * np.exp(np.cumsum(rng.normal(.01, .03, (Q, N)), axis=0))
    f = pd.DataFrame({"gvkey": [f"{p:06d}" for p in permno[i]], "permno": permno[i], "datadate": qends[q],
                      "rdq": pd.to_datetime(np.where(no_rdq | empty, np.datetime64("NaT", "ns"), rdq).ravel()),
                      "fqtr": qends.quarter.to_numpy()[q].astype(float), "atq": at.ravel(), "ltq": .5 * at.ravel(),
                      "ceqq": .5 * at.ravel(), "seqq": .5 * at.ravel(), "pstkq": 0.0, "txditcq": 0.0, "mibq": 0.0,
                      "saleq": 100.0, "cogsq": 60 - 20 * rank.ravel(), "xsgaq": 20.0, "xintq": 1 + .1 * surprise.ravel(),
                      "ibq": 10.0 + surprise.ravel(), "niq": 10.0, "dpq": 2.0, "oancfq_derived": 9.0, "rank": rank.ravel()})
    size = at.ravel()
    noise = lambda level: level * size * np.exp(extra.normal(0, .2, len(size)))            # noqa: E731
    f = f.assign(cheq=noise(.1), actq=noise(.4), lctq=noise(.2), rectq=noise(.1), invtq=noise(.1), apq=noise(.08), dlttq=noise(.2),
                 dlcq=noise(.05), xrdq=np.where(i % 2 == 0, noise(.01), np.nan))
    more = np.random.default_rng(seed + 5000)                       # the other items, only for ratios.py. Its own random stream
    level = lambda share: share * size * np.exp(more.normal(0, .2, len(size)))             # noqa: E731
    f = f.assign(ppentq=level(.3), ppegtq=level(.5), intanq=np.where(i % 3 == 0, level(.1), np.nan), gdwlq=np.where(i % 3 == 0, level(.05), np.nan),
                 txpq=level(.01), req=level(.2), **{c: 100 * share * np.exp(more.normal(0, .2, len(size))) for c, share in (
                     ("oibdpq", .2), ("oiadpq", .15), ("nopiq", .01), ("piq", .15), ("txtq", .05), ("dvpq", .001), ("stkcoq", .01), ("capxq_derived", .1),
                     ("dpcq_derived", .02), ("prstkcq_derived", .02), ("sstkq_derived", .02), ("dltisq_derived", .1), ("dltrq_derived", .1),
                     ("dvq_derived", .02), ("aqcq_derived", .02))}, spiq=more.normal(0, 2, len(size)), xidoq=0.0)
    items = [c for c in f if c not in ("gvkey", "permno", "datadate", "rdq", "fqtr")]
    f.loc[empty.ravel(), items] = np.nan
    if poison:
        f.loc[f["datadate"] >= "2017-01-01", ["atq", "saleq"]] = 1e12
    f["cik"] = np.where(i % 3 == 0, None, np.char.zfill((permno[i] + 1_000_000).astype(str), 10))     # a third has no CIK
    f.drop(columns="rank").to_parquet(root / "processed" / "fundamentals.parquet")
    return {"reports": reports, "delistings": pd.DataFrame(truth), "daily": daily, "statements": f,
            "empty": int(empty.sum()), "no_rdq": int((no_rdq & ~empty).sum())}


def write_outside(root: Path, permno: np.ndarray, seed: int, days: pd.DatetimeIndex, poison: bool) -> None:
    """Patents in 40 technology groups of 8 classes, and one ready-made signal. Its own random stream."""
    rng, N = np.random.default_rng(seed + 2000), len(permno)
    codes = np.array([f"{c}{g}" for c in ("A61K", "B60K", "C07D", "C08L", "F02D", "G06F", "H01L", "H04L") for g in (1, 5, 9, 17, 21)])
    home = rng.integers(0, 8, N)
    rows = []
    for y in range(1984, days[-1].year + 1):
        for i in np.flatnonzero(rng.random(N) < .9):
            field = np.where(rng.random(4) < .7, home[i], rng.integers(0, 8, 4))
            picked = np.unique(5 * field + rng.integers(0, 5, 4))
            rows += [(permno[i] + 50000, pd.Timestamp(y, 12, 31), codes[k], float(rng.integers(1, 9)) / 2) for k in picked]
    f = pd.DataFrame(rows, columns=["permco", "known", "code", "n"])
    if poison:
        f.loc[f["known"] >= "2017-01-01", "n"] = 1e9
    (root / "extra" / "signals").mkdir(parents=True, exist_ok=True)
    f.to_parquet(root / "extra" / "patents.parquet", index=False)
    s = pd.DataFrame({"permno": permno[rng.integers(0, N, 4000)], "known": days[rng.integers(0, len(days), 4000)],
                      "signal": "outside_example", "value": rng.standard_normal(4000), "valid_days": 100})
    s.drop_duplicates(["permno", "known"]).to_parquet(root / "extra" / "signals" / "example.parquet", index=False)
    # Flows of scientists (H050): one value a year, public on 30 June, for 40% of the stocks. Its own random stream too.
    rng = np.random.default_rng(seed + 3050)
    june = pd.to_datetime([f"{y}-06-30" for y in range(1986, days[-1].year + 1)])
    j, i = (x.ravel() for x in np.meshgrid(np.arange(len(june)), np.flatnonzero(rng.random(N) < .4), indexing="ij"))
    s = pd.DataFrame({"permno": permno[i], "known": june[j], "value": rng.normal(0, .15, len(i)), "valid_days": 396})
    pd.concat([s.assign(signal="scientist_flow"), s[rng.random(len(s)) < .6].assign(signal="scientist_flow_30")]
              ).to_parquet(root / "extra" / "signals" / "scientists.parquet", index=False)
    simulate_weather(seed, days[-1], poison).to_parquet(root / "extra" / "weather.parquet", index=False)


def simulate_weather(seed: int, end, poison: bool = False) -> pd.DataFrame:
    """Cold and warm seasons in four regions, with random months. Its own random stream."""
    rng = np.random.default_rng(seed + 3000)
    months = pd.date_range("1966-01-31", pd.Timestamp(end) + pd.offsets.MonthEnd(0), freq="ME")
    parts = []
    for k, region in enumerate(("Midwest", "Northeast", "South", "West")):
        t = 12 - 13 * np.cos(2 * np.pi * (months.month - 1) / 12) + 2 * rng.standard_normal(len(months)) + 2 * (k == 2)
        wet = 80 * np.exp(.4 * rng.standard_normal(len(months)))
        parts.append(pd.DataFrame({"known": months, "region": region, "hdd": 30 * np.logaddexp(0, 18.3 - t), "cdd": 30 * np.logaddexp(0, t - 18.3),
                                   "prcp": wet, "snow": wet / (1 + np.exp(t)), "pop": 1e6 * (k + 1)}))
    f = pd.concat(parts, ignore_index=True)
    if poison:
        f.loc[f["known"] >= "2017-01-01", ["hdd", "cdd", "prcp", "snow"]] = 1e9
    return f


def company_names(n: int) -> tuple[list[str], list[str]]:
    """The same companies as CRSP and as the SEC write them. Every tenth has another name at the SEC."""
    a = ["ALPINE", "BOREAL", "CEDAR", "DELTA", "EMBER", "FALCON", "GRANITE", "HARBOR", "IRON", "JUNIPER", "KEYSTONE", "LAUREL", "MERIDIAN"]
    b = [("INTL", "International"), ("LABS", "Laboratories"), ("PETE", "Petroleum"), ("SVCS", "Services"), ("MACHS", "Machines"),
         ("ELEC", "Electric"), ("PHARMACEUTICALS", "Pharmaceuticals")]
    c = ["OHIO", "TEXAS", "NEVADA", "UTAH", "MAINE", "IOWA", "KANSAS", "IDAHO", "OREGON", "FLORIDA", "ARIZONA"]
    crsp, sec = [], []
    for i in range(n):
        x, (short, full), z = a[i % 13], b[i % 7], c[i % 11]
        crsp.append(f"{x} {short} {z} INC")
        sec.append(f"{x.title()} {full} {z.title()}, Inc. /{'DE' if i % 2 else 'NY'}/" if i % 10 != 9 else f"Renamed Venture {i} Corp")
    return crsp, sec


def write_reports(root: Path, permno: np.ndarray, seed: int, days: pd.DatetimeIndex, poison: bool) -> pd.DataFrame:
    """One annual report per company and year, as made by scripts/reports/. Returns it with the true stock."""
    rng, N = np.random.default_rng(seed + 3000), len(permno)
    years = np.arange(1994, days[-1].year + 1)
    y, i = (x.ravel() for x in np.meshgrid(years, np.arange(N), indexing="ij"))
    n = len(y)
    period = pd.to_datetime({"year": y - 1, "month": 12, "day": 31})
    words = rng.integers(2000, 30000, n).astype(float)
    f = pd.DataFrame({"permno": permno[i], "cik": permno[i] + 1_000_000, "company": np.array(company_names(N)[1])[i], "sic": "2000",
                      "filed": period + pd.to_timedelta(rng.integers(50, 100, n), unit="D"), "period": period,
                      "n_new": words, "n_old": words, "jaccard": rng.beta(8, 2, n), "own_added": rng.beta(2, 9, n),
                      "own_removed": rng.beta(2, 9, n), "bad_added": rng.integers(0, 90, n).astype(float),
                      "bad_removed": rng.integers(0, 90, n).astype(float)})
    lost = rng.random(n) < .1                                               # could not be compared with the year before
    f.loc[lost, ["n_new", "n_old", "jaccard", "own_added", "own_removed", "bad_added", "bad_removed"]] = np.nan
    if poison:
        f.loc[f["filed"] >= "2017-01-01", ["jaccard", "bad_added"]] = [-1e9, 1e9]
    f.drop(columns="permno").to_parquet(root / "extra" / "report_changes.parquet", index=False)
    return f


def write_factory_heat(root: Path, permno: np.ndarray, seed: int, days: pd.DatetimeIndex, poison: bool) -> None:
    """Images of two factories for every other company, about one a month each, as made by scripts/heat/."""
    rng, owners = np.random.default_rng(seed + 4000), np.arange(0, len(permno), 2)
    when = pd.date_range("1994-01-05", days[-1], freq="16D")
    k, i, plant = (x.ravel() for x in np.meshgrid(np.arange(len(when)), owners, [0, 1], indexing="ij"))
    seen = rng.random(len(k)) < .5                                          # clouds
    k, i, plant = k[seen], i[seen], plant[seen]
    f = pd.DataFrame({"fid": np.char.add(np.char.mod("F%d_", i), plant.astype(str)), "date": when[k], "dh": rng.normal(0, 2, len(k)),
                      "company": np.array(company_names(len(permno))[1])[i], "cik": permno[i] + 1_000_000,
                      "sic": np.array(["3312", "2911", "3241"])[(i // 2 + plant) % 3], "share": np.where((i % 5 == 0) & (plant == 1), .1, 1.0)})
    f["known"] = f["date"] + pd.Timedelta(days=30)
    if poison:
        f.loc[f["known"] >= "2017-01-01", "dh"] = 1e9
    f.to_parquet(root / "extra" / "factory_heat.parquet", index=False)


def write_company_values(root: Path, permno: np.ndarray, seed: int, days: pd.DatetimeIndex, poison: bool) -> None:
    """New construction and light at night, once a year, for two of every three companies, as made by scripts/factories/ and scripts/lights/."""
    rng, owners = np.random.default_rng(seed + 5000), np.flatnonzero(np.arange(len(permno)) % 3 != 1)
    parts = []
    for name, when, valid in ((n, pd.date_range("1988-10-31", days[-1], freq="YE-OCT"), 400)
                              for n in ("construction", "construction_3y", "construction_documented")):
        k, i = (x.ravel() for x in np.meshgrid(np.arange(len(when)), owners, indexing="ij"))
        parts.append(pd.DataFrame({"cik": permno[i] + 1_000_000, "company": np.array(company_names(len(permno))[1])[i], "sic": "2000",
                                   "known": when[k], "signal": name, "value": rng.normal(size=len(k)), "valid_days": valid})[rng.random(len(k)) < .9])
    rng = np.random.default_rng(seed + 6700)                        # light at the factories (H067), public on 31 March. Its own random stream
    for name in ("night_lights", "night_lights_documented"):
        k, i = (x.ravel() for x in np.meshgrid(np.arange(1994, days[-1].year + 1), owners, indexing="ij"))
        parts.append(pd.DataFrame({"cik": permno[i] + 1_000_000, "company": np.array(company_names(len(permno))[1])[i], "sic": "",
                                   "known": pd.to_datetime(pd.Series(k).astype(str) + "-03-31"), "signal": name,
                                   "value": rng.normal(size=len(k)), "valid_days": 400})[rng.random(len(k)) < .8])
    f = pd.concat(parts, ignore_index=True)
    if poison:
        f.loc[f["known"] >= "2017-01-01", "value"] = 1e9
    f.to_parquet(root / "extra" / "company_values.parquet", index=False)
