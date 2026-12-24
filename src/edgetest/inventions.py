"""The invention map: companies linked by what they patent.

A company is described by the technology groups of the patents granted to it in the last five full
calendar years. Two companies are close when these descriptions point the same way (cosine). The map
drawn at the end of December is used for the twelve months that follow.

    tech_peers          last month's return of the other companies, weighted by closeness (broad classes)
    tech_peers_fine     the same on a much finer map, where rare technologies count more
    tech_peers_outside  like tech_peers, only with companies of other industries (both industries known)
    tech_peers_year     like tech_peers, with the peers' return over the last year, latest month left out

Source `patents`: one row per company, year and technology group (a CPC main group such as G06F17), made by
scripts/build_patents.py. A patent counts once, shared equally among its groups.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import sparse

YEARS = 5               # length of the patent window
MIN_PATENTS = 5         # in the window, to be on the map
MIN_PEERS = 10          # with a return and some closeness
MIN_PRICE = 1.0
SIGNALS = ["tech_peers", "tech_peers_fine", "tech_peers_outside", "tech_peers_year"]


def closeness(patents: pd.DataFrame, year: int, fine: bool) -> tuple[np.ndarray, np.ndarray]:
    """Map used during `year`: (company numbers, closeness matrix with a zero diagonal).

    `patents`: permco, year, code, n. Only grants of the years before `year` are read."""
    d = patents[(patents["year"] < year) & (patents["year"] >= year - YEARS)]
    total = d.groupby("permco")["n"].sum()
    firms = total.index[total >= MIN_PATENTS - 1e-6].to_numpy()
    d = d[d["permco"].isin(firms)]
    code = d["code"] if fine else d["code"].str[:4]
    j, names = pd.factorize(code)
    X = sparse.csr_matrix((d["n"].to_numpy(float), (np.searchsorted(firms, d["permco"]), j)), shape=(len(firms), len(names)))
    if fine:            # a technology that few companies share says more about them
        owners = np.asarray((X > 0).sum(axis=0)).ravel()
        X = X @ sparse.diags(np.log(len(firms) / np.maximum(owners, 1)))
    size = np.sqrt(np.asarray(X.multiply(X).sum(axis=1)).ravel())
    X = sparse.diags(np.divide(1, size, out=np.zeros_like(size), where=size > 0)) @ X
    S = np.asarray((X @ X.T).todense())
    np.fill_diagonal(S, 0)
    return firms, S


def peer_average(S: np.ndarray, x: np.ndarray) -> np.ndarray:
    """Average of x over the other companies, weighted by closeness."""
    ok = np.isfinite(x)
    S = np.where(ok, S, 0)
    weight, peers = S.sum(axis=1), (S > 0).sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(peers >= MIN_PEERS, S @ np.where(ok, x, 0) / weight, np.nan)


def eligible(panel: pd.DataFrame) -> pd.Series:
    return ~panel["siccd"].between(6000, 6999) & (panel["prc"] >= MIN_PRICE)


def companies(panel: pd.DataFrame) -> pd.DataFrame:
    """One row per company and month: returns over its share classes, weighted by size at the start of the month.
    Financial companies and shares under $1 are left out, as in Lee, Sun, Wang and Zhang (2019)."""
    p = panel.loc[eligible(panel), ["month", "permco", "siccd", "cap", "retx", "ret", "mom"]]
    w = p["cap"] / (1 + p["retx"].fillna(0)).clip(lower=1e-6)
    key = [p["month"], p["permco"]]
    out = {}
    for c in ("ret", "mom"):
        ok = p[c].notna()
        out[c] = (w * p[c]).where(ok).groupby(key).sum(min_count=1) / w.where(ok).groupby(key).sum(min_count=1)
    big = p.sort_values("cap", ascending=False).drop_duplicates(["month", "permco"]).set_index(["month", "permco"])
    known = big["siccd"].between(100, 9899)            # 0 and 9900-9999 mean "not classified"
    out["industry"] = (big["siccd"] // 100).where(known)
    return pd.DataFrame(out)


def peer_signals(panel: pd.DataFrame, patents: pd.DataFrame) -> pd.DataFrame:
    """The four signals for each row of the panel."""
    c = companies(panel)
    parts, year, maps = [], None, None
    for month, g in c.groupby(level="month"):
        if month.year != year:
            year = month.year
            maps = (closeness(patents, year, False), closeness(patents, year, True)) if (patents["year"] == year - 1).any() else None
        if maps is None:
            continue
        g = g.droplevel("month")
        (firms, broad), (_, fine) = maps
        here = np.isin(firms, g.index)
        g, k = g.loc[firms[here]], np.flatnonzero(here)
        if not len(k):
            continue
        broad, fine = broad[np.ix_(k, k)], fine[np.ix_(k, k)]
        ret, ind = g["ret"].to_numpy(float), g["industry"].to_numpy(float)
        elsewhere = (ind[:, None] != ind[None, :]) & np.isfinite(ind)[:, None] & np.isfinite(ind)[None, :]
        parts.append(pd.DataFrame({"month": month, "permco": g.index, "tech_peers": peer_average(broad, ret),
                                   "tech_peers_fine": peer_average(fine, ret),
                                   "tech_peers_outside": peer_average(np.where(elsewhere, broad, 0), ret),
                                   "tech_peers_year": peer_average(broad, g["mom"].to_numpy(float))}))
    if not parts:
        return pd.DataFrame(np.nan, panel.index, SIGNALS)
    s = pd.concat(parts, ignore_index=True)
    s["month"] = s["month"].astype(panel["month"].dtype)
    out = panel[["month", "permco"]].merge(s, on=["month", "permco"], how="left")[SIGNALS].set_index(panel.index)
    return out.where(eligible(panel))


def add(db, panel: pd.DataFrame) -> pd.DataFrame:
    if not db.execute("SELECT count(*) FROM duckdb_views() WHERE view_name = 'patents'").fetchone()[0]:
        return panel
    patents = db.df("SELECT permco, year(known) AS year, code, n FROM patents")
    db.seal.check(db.df("SELECT max(known) AS d FROM patents")["d"])
    # For the coverage rule of the final exam: companies that have had five years to fill the patent window.
    return panel.join(peer_signals(panel, patents)).assign(tech_eligible=eligible(panel) & (panel["age"] >= 12 * YEARS))
