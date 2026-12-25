"""Signals built from data outside CRSP and Compustat.

Outside files live in one folder (`EDGETEST_EXTRA_ROOT`, or `extra/` inside the data folder) and are
listed in configs/data.yaml with `root: ${EDGETEST_EXTRA_ROOT}`. They are cut at the seal like everything else.

A signal that is already one number per stock needs no code. Put a Parquet file in `signals/` with the columns

    permno      CRSP stock number
    known       day on which the value became public (not the day or period it describes)
    signal      name of the signal: this becomes the column of the panel
    value       the number; an empty value withdraws the one before it
    valid_days  after this many days the value is out of date

A signal that needs returns gets its own module with `add(db, panel) -> panel`, listed in MODULES.
"""
from __future__ import annotations

import traceback

import numpy as np
import pandas as pd

from . import charts, company_values, echo, factory_heat, inventions, ratios, report_changes, weather


def as_of_value(panel: pd.DataFrame, s: pd.DataFrame) -> np.ndarray:
    """For each stock-month, the last value that was public at the month end and is not out of date."""
    s = s.assign(known=s["known"].astype("datetime64[us]")).sort_values("known", kind="stable")
    left = pd.DataFrame({"permno": panel["permno"].to_numpy("int64"), "month": panel["month"].astype("datetime64[us]").to_numpy(),
                         "_row": np.arange(len(panel))})
    out = pd.merge_asof(left.sort_values("month"), s[["permno", "known", "value", "valid_days"]], left_on="month",
                        right_on="known", by="permno").sort_values("_row")
    return out["value"].where((out["month"] - out["known"]).dt.days <= out["valid_days"]).to_numpy()


def add_signal_file(db, panel: pd.DataFrame, view: str) -> pd.DataFrame:
    s = db.df(f"SELECT * FROM {view}")
    if s[["permno", "known", "signal", "valid_days"]].isna().any().any():
        raise ValueError(f"{view}: permno, known, signal and valid_days may not be empty")
    double = s.duplicated(["permno", "known", "signal"])
    if double.any():
        raise ValueError(f"{view}: {int(double.sum())} stocks have two values on one day")
    db.seal.check(s["known"])
    taken = set(s["signal"]) & set(panel.columns)
    if taken:
        raise ValueError(f"{view}: these names are already used: {sorted(taken)}")
    s["permno"] = s["permno"].astype("int64")
    return panel.assign(**{name: as_of_value(panel, g) for name, g in s.groupby("signal")})


MODULES = [inventions.add, report_changes.add, weather.add, charts.add, factory_heat.add, company_values.add, ratios.add, echo.add]


def add_extra(db, panel: pd.DataFrame) -> pd.DataFrame:
    """Add every outside signal. One that fails is reported and left out, so only the edges that use it stop."""
    views = db.execute("SELECT view_name FROM duckdb_views() WHERE NOT internal AND view_name LIKE 'outside_signals_%' ORDER BY 1").fetchall()
    steps = [(f"{add.__module__}.{add.__name__}", add) for add in MODULES]
    steps += [(v, lambda db, panel, v=v: add_signal_file(db, panel, v)) for (v,) in views]
    for name, add in steps:
        try:
            new = add(db, panel)
            if len(new) != len(panel) or not new.index.equals(panel.index):
                raise ValueError("an outside signal may add columns, not change the rows")
            panel = new
        except Exception:
            print(f"left out: {name}\n{traceback.format_exc()}", flush=True)
    return panel
