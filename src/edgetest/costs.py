"""Trading costs that vary by year and company size.

The cost of trading one dollar is half the bid-ask spread. For each year and
NYSE size quintile we take the median stock's spread (closing quotes, or the
Corwin-Schultz high-low estimate where quotes are missing). Commissions, market
impact and the fee for borrowing shares to short are not included, so real
costs are higher.
"""
from __future__ import annotations

import pandas as pd

from .config import Protocol


def cost_table(panel: pd.DataFrame, min_stocks: int) -> pd.DataFrame:
    d = panel.loc[panel["spread"].notna(), ["month", "size_q", "spread", "permno"]]
    g = d.assign(year=d["month"].dt.year).groupby(["year", "size_q"])
    t = g.agg(spread=("spread", "median"), stocks=("permno", "nunique")).reset_index()
    t.loc[t["stocks"] < min_stocks, "spread"] = float("nan")
    # Thin cell: use the nearest year of the same size group.
    t["spread"] = t.sort_values("year").groupby("size_q")["spread"].transform(lambda s: s.ffill().bfill())
    t["half_spread"] = t["spread"] / 2
    return t


def attach_costs(panel: pd.DataFrame, protocol: Protocol) -> pd.DataFrame:
    t = cost_table(panel, protocol["costs"]["min_stocks_per_cell"])
    key = pd.MultiIndex.from_arrays([panel["month"].dt.year, panel["size_q"]])
    lookup = t.set_index(["year", "size_q"])["half_spread"]
    return panel.assign(half_spread=lookup.reindex(key).to_numpy())
