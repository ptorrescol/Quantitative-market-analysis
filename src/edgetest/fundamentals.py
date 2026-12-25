"""Accounting data as an investor could have seen it.

A statement is usable from the day after its report date. Without a report
date we wait 90 days after the quarter end, or 120 for the fourth quarter.
Rows with no accounting data at all are dropped and counted.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import Protocol
from .db import Database

FLOWS = ["saleq", "cogsq", "xsgaq", "xintq", "ibq", "niq", "dpq", "oancfq", "xrdq"]


def load(db: Database, view: str = "fundamentals") -> pd.DataFrame:
    f = db.df(f"SELECT * FROM {view} WHERE gvkey IS NOT NULL AND permno IS NOT NULL")
    for c in ("datadate", "rdq"):
        f[c] = pd.to_datetime(f[c]).astype("datetime64[us]")
    return f


def clean(raw: pd.DataFrame, protocol: Protocol) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Drop empty rows and date each statement. Returns (statements, yearly counts)."""
    p = protocol["fundamentals"]
    f = raw.copy()
    f["empty"] = f[p["core_items"]].isna().all(axis=1)
    f["no_rdq"] = f["rdq"].isna() | (f["rdq"] < f["datadate"])
    report = (f.drop_duplicates(["gvkey", "datadate"])
              .assign(year=lambda d: d["datadate"].dt.year, kept_without_rdq=lambda d: d["no_rdq"] & ~d["empty"])
              .groupby("year").agg(rows=("gvkey", "size"), empty_dropped=("empty", "sum"),
                                   kept_without_rdq=("kept_without_rdq", "sum")).reset_index())
    f = f[~f["empty"]].copy()
    lag = np.where(f["fqtr"] == 4, p["missing_rdq_lag_days_q4"], p["missing_rdq_lag_days"])
    f["avail"] = np.where(f["no_rdq"], f["datadate"] + pd.to_timedelta(lag, unit="D"),
                          f["rdq"] + pd.Timedelta(days=p["days_after_rdq"]))
    f["rdq_known"] = (~f["no_rdq"]).astype(float)
    f["avail"] = pd.to_datetime(f["avail"]).astype("datetime64[us]")
    if "reported_after_cutoff" in f:     # the true report date is sealed: never usable before the cutoff
        f = f[~f["reported_after_cutoff"].astype(bool)]
    # One statement per stock and quarter: keep the row with the most data.
    f["filled"] = f[p["core_items"]].notna().sum(axis=1)
    f = (f.sort_values(["permno", "datadate", "filled", "gvkey"], ascending=[True, True, False, True])
         .drop_duplicates(["permno", "datadate"]).drop(columns=["empty", "no_rdq", "filled"]))
    return f.reset_index(drop=True), report


def book_equity(f: pd.DataFrame) -> pd.Series:
    """Fama-French book equity: shareholders' equity + deferred taxes (before 1993) - preferred stock."""
    seq = f["seqq"].fillna(f["ceqq"] + f["pstkq"].fillna(0)).fillna(f["atq"] - f["ltq"])
    tax = f["txditcq"].fillna(0).where(f["datadate"].dt.year < 1993, 0)
    return seq + tax - f["pstkq"].fillna(0)


def add_ratios(f: pd.DataFrame) -> pd.DataFrame:
    """Trailing-year items. Each is usable only once every quarter in it was reported."""
    f = f.sort_values(["permno", "datadate"], ignore_index=True)
    g = f.groupby("permno", sort=False)
    span3 = (f["datadate"] - g["datadate"].shift(3)).dt.days.between(260, 290)
    span4 = (f["datadate"] - g["datadate"].shift(4)).dt.days.between(350, 380)
    same3 = f["gvkey"] == g["gvkey"].shift(3)
    same4 = f["gvkey"] == g["gvkey"].shift(4)
    for c in FLOWS:
        total = f[c] + g[c].shift(1) + g[c].shift(2) + g[c].shift(3)
        f[c[:-1] + "_ttm"] = total.where(span3 & same3)
    f["at_lag4"] = g["atq"].shift(4).where(span4 & same4)
    f["be"] = book_equity(f)
    has_cost = f[["cogs_ttm", "xsga_ttm", "xint_ttm"]].notna().any(axis=1)
    profit = f["sale_ttm"] - f[["cogs_ttm", "xsga_ttm", "xint_ttm"]].fillna(0).sum(axis=1)
    denom = f["be"] + f["mibq"].fillna(0)
    f["op"] = (profit / denom).where(has_cost & (f["be"] > 0) & (denom > 0))
    f["inv"] = (f["atq"] / f["at_lag4"] - 1).where((f["at_lag4"] > 0) & (f["atq"] > 0))
    f["gp"] = ((f["sale_ttm"] - f["cogs_ttm"]) / f["atq"]).where(f["atq"] > 0)
    f["accruals"] = ((f["ib_ttm"] - f["oancf_ttm"]) / ((f["atq"] + f["at_lag4"]) / 2)).where(
        (f["at_lag4"] > 0) & (f["atq"] > 0))
    be_lag = f.groupby("permno", sort=False)["be"].shift(1)
    f["roe"] = (f["ibq"] / be_lag).where((be_lag > 0) & (f["gvkey"] == g["gvkey"].shift(1)))
    # Earnings surprise: change on the same quarter last year, in units of its usual size.
    f["_d"] = (f["ibq"] - g["ibq"].shift(4)).where(span4 & same4)
    usual = f.groupby("permno", sort=False)["_d"].rolling(8, min_periods=6).std().reset_index(level=0, drop=True)
    older = pd.concat([g["avail"].shift(k) for k in range(1, 12)], axis=1).max(axis=1)
    f["sue"] = (f["_d"] / usual).where((usual > 0) & ~(older > f["avail"]) & (f["gvkey"] == g["gvkey"].shift(7)))
    f = f.drop(columns="_d")
    f = add_balance_sheet_measures(f, span4 & same4)
    g = f.groupby("permno", sort=False)
    f["avail"] = pd.concat([f["avail"]] + [g["avail"].shift(k) for k in range(1, 5)], axis=1).max(axis=1)
    return f


def add_balance_sheet_measures(f: pd.DataFrame, year_ago: pd.Series) -> pd.DataFrame:
    """Net operating assets, cash profitability, and the eight accounting signs of the F-score.

    `year_ago`: rows whose fourth row back is the same company exactly one year earlier."""
    g = f.groupby("permno", sort=False)
    ok = (f["atq"] > 0) & (f["at_lag4"] > 0)
    zero = lambda c: f[c].fillna(0)                                         # noqa: E731
    # Hirshleifer, Hou, Teoh and Zhang (2004): operating assets minus operating liabilities.
    f["noa"] = ((zero("dlcq") + zero("dlttq") + zero("mibq") + zero("pstkq") + f["ceqq"] - f["cheq"]) / f["at_lag4"]).where(ok)
    # Ball, Gerakos, Linnainmaa and Nikolaev (2016), with the items available every quarter.
    change = lambda c: (f[c] - g[c].shift(4)).where(year_ago)               # noqa: E731
    profit = f["sale_ttm"] - f["cogs_ttm"] - (f["xsga_ttm"].fillna(0) - f["xrd_ttm"].fillna(0).where(f["xsga_ttm"].notna(), 0))
    f["cashprof"] = ((profit - change("rectq").fillna(0) - change("invtq").fillna(0) + change("apq").fillna(0)) / f["atq"]).where(ok)
    # Piotroski (2000): eight of the nine signs. The ninth, no new shares, comes from prices.
    ratios = pd.DataFrame({"roa": f["ib_ttm"] / f["atq"], "debt": f["dlttq"] / f["atq"], "liquid": f["actq"] / f["lctq"],
                           "margin": (f["sale_ttm"] - f["cogs_ttm"]) / f["sale_ttm"], "turn": f["sale_ttm"] / f["atq"]})
    ratios = ratios.replace([np.inf, -np.inf], np.nan).where(ok, axis=0)
    diff = (ratios - ratios.groupby(f["permno"], sort=False).shift(4)).where(year_ago, axis=0)
    signs = pd.concat([f["ib_ttm"] > 0, f["oancf_ttm"] > 0, f["oancf_ttm"] > f["ib_ttm"], diff["roa"] > 0, diff["debt"] < 0,
                       diff["liquid"] > 0, diff["margin"] > 0, diff["turn"] > 0], axis=1).sum(axis=1)
    known = diff.notna().all(axis=1) & f["oancf_ttm"].notna()
    # The ratios of last year need quarters up to seven back. They must all have been public.
    older = pd.concat([g["avail"].shift(k) for k in range(5, 8)], axis=1).max(axis=1)
    newer = pd.concat([g["avail"].shift(k) for k in range(5)], axis=1).max(axis=1)
    f["fsigns"] = signs.where(known & ~(older > newer)).astype(float)
    return f


def as_of(panel: pd.DataFrame, f: pd.DataFrame, cols: list[str], max_age_days: int) -> pd.DataFrame:
    """For each stock-month, the newest quarter that was public at the month end."""
    s = f[["permno", "datadate", "avail", *cols]].sort_values(["permno", "avail", "datadate"])
    # A late report about an older quarter must not replace a newer quarter.
    s = s[s["datadate"] >= s.groupby("permno")["datadate"].cummax()]
    left = panel[["permno", "month"]].copy()
    left["month"] = left["month"].astype("datetime64[us]")
    left["_row"] = np.arange(len(left))
    out = pd.merge_asof(left.sort_values("month"), s.sort_values(["avail", "datadate"]), left_on="month",
                        right_on="avail", by="permno", direction="backward").sort_values("_row")
    stale = (out["month"] - out["datadate"]).dt.days > max_age_days
    out.loc[stale, cols] = np.nan
    if (out["avail"] > out["month"]).any():
        raise AssertionError("look-ahead: a statement was used before it was available")
    return out[["datadate", "avail", *cols]].set_index(panel.index)
