"""Standard signals, all known at the close of the formation month.

They serve as controls for new edges and as the calibration set. Every
function returns one value per panel row.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import fundamentals as fnd
from .config import Protocol


def past_return(panel: pd.DataFrame, first: int, last: int) -> pd.Series:
    """Compounded return from month t-first to month t-last (both included, last <= first).

    The stock must have been listed at the start of the window and have a return in its last month.
    """
    months = pd.date_range(panel["month"].min(), panel["month"].max(), freq="ME")
    col = months.get_indexer(panel["month"].astype(months.dtype))
    row, _ = pd.factorize(panel["permno"])
    shape = (row.max() + 1, len(months))
    logr, listed = np.full(shape, np.nan), np.zeros(shape, bool)
    logr[row, col] = np.log(np.maximum(1 + panel["ret"].to_numpy(float), 1e-12))
    listed[row, col] = True
    cum = np.column_stack([np.zeros(shape[0]), np.nancumsum(logr, axis=1)])     # cum[:, j] = sum of months < j
    lo, hi = col - first, col - last
    ok = lo - 1 >= 0
    out = np.full(len(panel), np.nan)
    r, a, b = row[ok], lo[ok], hi[ok]
    val = np.exp(cum[r, b + 1] - cum[r, a]) - 1
    out[ok] = np.where(listed[r, a - 1] & np.isfinite(logr[r, b]), val, np.nan)
    return pd.Series(out, index=panel.index)


def add_standard(panel: pd.DataFrame, statements: pd.DataFrame | None, protocol: Protocol) -> pd.DataFrame:
    """Add size, momentum, short-term reversal, book-to-market, profitability and investment."""
    p = panel.copy()
    p["size"] = np.log(p["me"])
    p["mom"] = past_return(p, 11, 1)
    p["rev"] = p["ret"]
    if statements is not None:
        a = fnd.as_of(p, statements, ["be", "op", "inv"], protocol["fundamentals"]["max_age_days"])
        p["bm"] = (a["be"] * 1e6 / p["me"]).where(a["be"] > 0)
        p["op"], p["inv"] = a["op"], a["inv"]
    return p


CONTROLS = ["size", "bm", "mom", "rev", "op", "inv"]
