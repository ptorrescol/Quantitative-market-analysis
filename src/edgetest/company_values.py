"""Signals that are one number per company and day, for data that names companies by their SEC number (CIK).

The file `company_values.parquet` holds the rows of every such signal:

    cik, company, sic   the company on that day (its name and industry help where the accounts have no SEC number)
    known               day on which the number was public
    signal, value       name of the signal, which becomes a column of the panel, and the number
    valid_days          after this many days the number is out of date

A company is given to its stock on the day the number was known. All its share classes get the number. For every signal
there is also a yes/no column `NAME_known`: did the company have a value in the last 800 days? The final exam counts coverage
only among these, because most companies own no factory at all.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .company_links import link

RECENT = 800                     # more than two yearly numbers: a company whose data stops counts as missing, not as gone


def last_known(panel: pd.DataFrame, s: pd.DataFrame) -> pd.DataFrame:
    """For each row of the panel: the last value known at the month end, its age limit and its day."""
    left = pd.DataFrame({"permco": panel["permco"].to_numpy(float), "month": panel["month"].astype("datetime64[us]").to_numpy(),
                         "_row": np.arange(len(panel))}).sort_values("month")
    right = s.assign(known=s["known"].astype("datetime64[us]"), permco=s["permco"].astype(float)).sort_values("known")
    m = pd.merge_asof(left, right[["permco", "known", "value", "valid_days"]], left_on="month", right_on="known", by="permco")
    m = m.sort_values("_row", ignore_index=True)
    m["days"] = (m["month"] - m["known"]).dt.days
    return m


def add(db, panel: pd.DataFrame) -> pd.DataFrame:
    if not db.execute("SELECT count(*) FROM duckdb_views() WHERE view_name = 'company_values'").fetchone()[0]:
        return panel
    v = db.df("SELECT * FROM company_values")
    db.seal.check(v["known"])
    if v.duplicated(["cik", "known", "signal"]).any():
        raise ValueError("company_values: a company has two values of one signal on one day")
    new = {}
    for name, s in v.groupby("signal"):
        f, counts = link(db, s.assign(filed=s["known"], period=s["known"]))
        print(f"{name}: how the stock was found\n{counts.to_string(index=False)}", flush=True)
        f = f[f["linked"]].sort_values(["route", "cik"]).drop_duplicates(["permco", "known"])
        m = last_known(panel, f)
        new[name] = m["value"].where(m["days"] <= m["valid_days"]).to_numpy()
        new[f"{name}_known"] = (m["days"] <= RECENT).to_numpy()
    taken = set(new) & set(panel.columns)
    if taken:
        raise ValueError(f"company_values: these names are already used: {sorted(taken)}")
    return panel.assign(**new)
