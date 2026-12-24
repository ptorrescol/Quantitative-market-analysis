"""What companies rewrite in their annual reports (H055 to H058).

The text work is done beforehand by `scripts/reports/`, from public filings only. Here each report is given to its stock
and becomes usable on the day after it was filed. The newest report always counts: if it could not be compared with the
one before, the stock has no value, rather than an old one.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .company_links import link

MAX_AGE = 400                   # days since filing: one year and some delay
FRESH = 92
SIGNALS = ["rewrite", "rewrite_fresh", "rewrite_own", "bad_words", "rewrite_quiet"]


def measures(f: pd.DataFrame) -> pd.DataFrame:
    """Per report, higher means more change (or more new bad language)."""
    return f.assign(rewrite=1 - f["jaccard"], rewrite_own=(f["own_added"] + f["own_removed"]) / 2,
                    bad_words=1000 * (f["bad_added"] / f["n_new"] - f["bad_removed"] / f["n_old"]), log_words=np.log(f["n_new"]))


def newest(panel: pd.DataFrame, f: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """The latest report filed before the end of each month, given to every share class of the company."""
    s = f.assign(avail=f["filed"] + pd.Timedelta(days=1)).sort_values(["permco", "avail", "period"])
    s = s[s["period"] >= s.groupby("permco")["period"].cummax()]          # a late report about an older year changes nothing
    s = s.drop_duplicates(["permco", "avail"], keep="last")
    left = pd.DataFrame({"permco": panel["permco"].astype("int64").to_numpy(), "month": panel["month"].astype("datetime64[us]").to_numpy(),
                         "_row": np.arange(len(panel))})
    out = pd.merge_asof(left.sort_values("month"), s.sort_values("avail")[["permco", "avail", *cols]], left_on="month",
                        right_on="avail", by="permco").sort_values("_row")
    age = (out["month"] - out["avail"]).dt.days
    if (age < 0).any():
        raise AssertionError("look-ahead: a report was used before it was filed")
    out.loc[~(age <= MAX_AGE), cols] = np.nan
    return out.assign(age=age)[["age", *cols]].set_index(panel.index)


def unexplained(p: pd.DataFrame, y: str, x: list[str]) -> pd.Series:
    """Part of y (as a rank from 0 to 1) that the ranks of x do not explain, month by month."""
    d = p[["month", y, *x]].dropna()
    r = d.groupby("month")[[y, *x]].rank(pct=True) - .5
    out = pd.Series(np.nan, index=p.index)
    for _, i in d.groupby("month").groups.items():
        if len(i) >= 10 * (len(x) + 1):
            X = np.column_stack([np.ones(len(i)), r.loc[i, x]])
            out.loc[i] = r.loc[i, y] - X @ np.linalg.lstsq(X, r.loc[i, y].to_numpy(), rcond=None)[0]
    return out


def add(db, panel: pd.DataFrame) -> pd.DataFrame:
    if "report_changes" not in db.snapshot:         # the file is not there
        return panel
    f = db.df("SELECT * FROM report_changes")
    db.seal.check(f["filed"])
    f, counts = link(db, f)
    f.loc[~f["linked"], ["jaccard", "own_added", "own_removed", "bad_added", "bad_removed", "n_new"]] = np.nan
    print("reports per filing year and how their stock was found\n" + counts.to_string(index=False), flush=True)
    p, a = panel.copy(), newest(panel, measures(f), ["rewrite", "rewrite_own", "bad_words", "log_words"])
    for c in ("rewrite", "rewrite_own", "bad_words"):
        p[c] = a[c]
    p["rewrite_fresh"] = a["rewrite"].where(a["age"] <= FRESH)
    # What the numbers of the company already tell: how much it grew or shrank, its price move, its size, the report's length.
    p = p.assign(_y=a["rewrite_own"], _len=a["log_words"], _inv=p["inv"].abs(), _mom=p["mom"].abs(), _gap=(p["roe"]).abs())
    p["rewrite_quiet"] = unexplained(p, "_y", ["_len", "_inv", "_mom", "_gap", "size"])
    return p.drop(columns=["_y", "_len", "_inv", "_mom", "_gap"])
