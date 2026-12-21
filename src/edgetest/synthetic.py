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
                 premium: float = 0.0, jump: float = 0.0, poison: bool = False) -> dict:
    """Write the five source files under `root`. Returns the known answers.

    `premium`: daily drift per unit of the profitability rank after it is public.
    `jump`: one-day return per unit of a pure surprise, printed in the report as
    interest expense, that is unrelated to anything known before.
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
        t = truth[i] if i < len(truth) else None
        if t and t["kind"] in ("in_daily", "fail_missing"):         # a payoff row, with or without its return
            d = pd.concat([d, pd.DataFrame({"permno": [permno[i]], "dlycaldt": [t["pay"]], "dlyvol": [0.0],
                                            "dlyret": [t["final"] if t["kind"] == "in_daily" else np.nan]})])
        parts.append(d)
    daily = pd.concat(parts, ignore_index=True)
    (root / "processed" / "daily_prices").mkdir(parents=True, exist_ok=True)
    (root / "raw").mkdir(exist_ok=True)
    for y, g in daily.groupby(daily["dlycaldt"].dt.year):
        g.to_parquet(root / "processed" / "daily_prices" / f"year={y}.parquet", index=False)
    pd.DataFrame({"permno": permno, "permco": permno + 50000}).to_parquet(root / "processed" / "security.parquet")
    pd.DataFrame({"permno": permno, "secinfostartdt": days[first], "secinfoenddt": days[last], "sharetype": "NS",
                  "securitytype": "EQTY", "securitysubtype": "COM", "usincflg": "Y", "issuertype": "CORP",
                  "primaryexch": exch, "siccd": rng.choice([1311, 2000, 2830, 3570, 4911, 5311, 6020, 7370], N)}
                 ).to_parquet(root / "processed" / "security_history.parquet")
    pd.DataFrame(rows).to_parquet(root / "raw" / "crsp_stkdelists.parquet")

    q, i = (x.ravel() for x in np.meshgrid(np.arange(Q), np.arange(N), indexing="ij"))
    at = .05 * shares * np.exp(rng.normal(-.5, .6, N)) * np.exp(np.cumsum(rng.normal(.01, .03, (Q, N)), axis=0))
    f = pd.DataFrame({"gvkey": [f"{p:06d}" for p in permno[i]], "permno": permno[i], "datadate": qends[q],
                      "rdq": pd.to_datetime(np.where(no_rdq | empty, np.datetime64("NaT", "ns"), rdq).ravel()),
                      "fqtr": qends.quarter.to_numpy()[q].astype(float), "atq": at.ravel(), "ltq": .5 * at.ravel(),
                      "ceqq": .5 * at.ravel(), "seqq": .5 * at.ravel(), "pstkq": 0.0, "txditcq": 0.0, "mibq": 0.0,
                      "saleq": 100.0, "cogsq": 60 - 20 * rank.ravel(), "xsgaq": 20.0, "xintq": 1 + .1 * surprise.ravel(),
                      "ibq": 10.0 + surprise.ravel(), "niq": 10.0, "dpq": 2.0, "oancfq_derived": 9.0, "rank": rank.ravel()})
    items = [c for c in f if c not in ("gvkey", "permno", "datadate", "rdq", "fqtr")]
    f.loc[empty.ravel(), items] = np.nan
    if poison:
        f.loc[f["datadate"] >= "2017-01-01", ["atq", "saleq"]] = 1e12
    f.drop(columns="rank").to_parquet(root / "processed" / "fundamentals.parquet")
    return {"delistings": pd.DataFrame(truth), "daily": daily, "statements": f,
            "empty": int(empty.sum()), "no_rdq": int((no_rdq & ~empty).sum())}
