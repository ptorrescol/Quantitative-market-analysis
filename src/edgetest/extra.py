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

from . import inventions


def has(db, name: str) -> bool:
    return db.execute("SELECT count(*) FROM duckdb_views() WHERE NOT internal AND view_name = ?", [name]).fetchone()[0] > 0


def as_of_value(panel: pd.DataFrame, s: pd.DataFrame) -> np.ndarray:
    """For each stock-month, the last value that was public at the month end and is not out of date."""
    s = s.assign(known=s["known"].astype("datetime64[us]")).sort_values("known", kind="stable")
    left = pd.DataFrame({"permno": panel["permno"].to_numpy("int64"), "month": panel["month"].astype("datetime64[us]").to_numpy(),
                         "_row": np.arange(len(panel))})
    out = pd.merge_asof(left.sort_values("month"), s[["permno", "known", "value", "valid_days"]], left_on="month",
                        right_on="known", by="permno").sort_values("_row")
    return out["value"].where((out["month"] - out["known"]).dt.days <= out["valid_days"]).to_numpy()


def add_outside_signals(db, panel: pd.DataFrame) -> pd.DataFrame:
    if not has(db, "outside_signals"):
        return panel
    s = db.df("SELECT * FROM outside_signals")
    if s[["permno", "known", "signal", "valid_days"]].isna().any().any():
        raise ValueError("outside signals: permno, known, signal and valid_days may not be empty")
    double = s.duplicated(["permno", "known", "signal"])
    if double.any():
        raise ValueError(f"outside signals: {int(double.sum())} stocks have two values on one day")
    db.seal.check(s["known"])
    taken = set(s["signal"]) & set(panel.columns)
    if taken:
        raise ValueError(f"outside signals: these names are already used: {sorted(taken)}")
    s["permno"] = s["permno"].astype("int64")
    return panel.assign(**{name: as_of_value(panel, g) for name, g in s.groupby("signal")})


MODULES = [add_outside_signals, inventions.add]


def add_extra(db, panel: pd.DataFrame) -> pd.DataFrame:
    """Add every outside signal. One that fails is reported and left out, so only the edges that use it stop."""
    for add in MODULES:
        try:
            new = add(db, panel)
            if len(new) != len(panel) or not new.index.equals(panel.index):
                raise ValueError("an outside signal may add columns, not change the rows")
            panel = new
        except Exception:
            print(f"left out: {add.__module__}.{add.__name__}\n{traceback.format_exc()}", flush=True)
    return panel
