"""Fama-MacBeth cross-sectional regressions."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .stats import newey_west_ols


def rank_scale(panel: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """Rank each variable within the month and scale to [-0.5, 0.5] (robust to outliers)."""
    g = panel.groupby("month")[cols]
    return (g.rank() - 0.5) / g.transform("count") - 0.5


def fama_macbeth(panel: pd.DataFrame, ret: str, cols: list[str], lags: int = 12, min_obs: int = 50) -> pd.DataFrame:
    """Average monthly slopes. A slope is the return gap between the highest and the lowest rank."""
    ok = panel[cols + [ret]].notna().all(axis=1)
    d = panel.loc[ok, ["month"]].copy()
    d[cols], d["y"] = rank_scale(panel[ok], cols), panel.loc[ok, ret]
    slopes = {}
    for m, g in d.groupby("month"):
        if len(g) >= max(min_obs, 5 * len(cols)):
            X = np.column_stack([np.ones(len(g)), g[cols].to_numpy()])
            slopes[m] = np.linalg.lstsq(X, g["y"].to_numpy(), rcond=None)[0][1:]
    s = pd.DataFrame.from_dict(slopes, orient="index", columns=cols)
    rows = []
    for c in cols:
        f = newey_west_ols(s[c], lags=lags)
        rows.append({"variable": c, "slope": f.coef[0], "t": f.t[0], "p": f.p[0], "months": f.n})
    return pd.DataFrame(rows)
