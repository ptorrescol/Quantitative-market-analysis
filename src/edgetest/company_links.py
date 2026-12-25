"""Which stock did an SEC filer (CIK) have on the day of a filing?

There is no official table for this, so two routes are used:

* accounts: the CIK in the Compustat header leads to a company (GVKEY), and the dated CUSIP link leads from its
  quarter closest to the report period to the stock. The header holds only the latest CIK, and it is often empty
  for companies that disappeared, so this route alone would favour survivors.
* names: the filer's name on the filing against the names CRSP used on that same day.

If both answer and disagree, the filing is left out and counted. Everything is matched to the company (PERMCO), because
a report belongs to all share classes. A name that fits two companies on that day is not used.

Subsidiaries often file under almost the name of their listed parent. So a company belongs to one filer at a time: see
`one_filer`. Every rule uses only what was filed or named up to the day of the filing.
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

from .config import load_protocol

MAX_PERIOD_GAP = 100            # days between the report period and the Compustat quarter
BEFORE_LISTING = 180            # a report filed this long before the FIRST trading day still belongs to the company
STILL_FILING = {True: 500, False: 430}      # longer than a year between two annual reports. Days after which a silent filer may be replaced (found by accounts, by name)

DROP = {"INC", "INCORPORATED", "CORP", "CORPORATION", "CO", "COMPANY", "COMPANIES", "COS", "LTD", "LIMITED", "PLC", "LP", "LLC", "NV", "SA",
        "AG", "THE", "NEW", "DE", "MD", "NY", "COM", "TRUST", "TR", "REIT", "HOLDINGS", "HOLDING", "HLDGS", "HLDG", "GROUP", "GRP", "AND", "OF", "COR", "DEL"}
SAME = {"INTERNATIONAL": "INTL", "INDUSTRIES": "INDS", "INDUSTRIAL": "INDL", "MANUFACTURING": "MFG", "FINANCIAL": "FINL",
        "NATIONAL": "NATL", "AMERICAN": "AMERN", "AMERICA": "AMER", "LABORATORIES": "LABS", "SYSTEMS": "SYS", "SERVICES": "SVCS",
        "SERVICE": "SVC", "PRODUCTS": "PRODS", "PRODUCT": "PROD", "RESOURCES": "RES", "GENERAL": "GEN", "PETROLEUM": "PETE",
        "MACHINES": "MACHS", "MACHINE": "MACH", "CHEMICAL": "CHEM", "CHEMICALS": "CHEMS", "ASSOCIATES": "ASSOC", "BANCORPORATION": "BANCORP",
        "TECHNOLOGY": "TECH", "COMMUNICATIONS": "COMMS", "COMMUNICATION": "COMM"}


NUMBER = re.compile(r"[0-9]+|[IVX]+")
APART = [{"BANC", "BANCORP", "BANCSHARES"}, {"TECH", "TECHNOLOGIES"}]          # look like short forms of each other, but are not


def tokens(name: str) -> tuple[str, ...]:
    """A company name as comparable words: no legal form, no punctuation, usual abbreviations, single letters joined."""
    x = str(name).upper().split(";")[0]
    x = re.sub(r"[/\\]\s*[A-Z]{2,3}\s*[/\\]?\s*$", " ", x)                # state of incorporation at the end: /DE/
    x = re.sub(r"\bIN\s*$", " ", x)                                       # INC, cut off
    x = re.sub(r"\.COM\b", " COM ", x).replace("&", " AND ").replace("'", "")
    x = re.sub(r"\b([A-Z])\.(?=[A-Z]\b)", r"\1", x)
    words, run = [], ""
    for w in re.findall(r"[A-Z0-9]+", x) + [""]:
        if len(w) == 1:
            run += w
            continue
        if run:
            words.append(run)
            run = ""
        if w:
            words.append(w)
    kept = [SAME.get(w, w) for w in words if w not in DROP]
    return tuple(kept or [SAME.get(w, w) for w in words])


def shortened(a: str, b: str) -> bool:
    """Equal, or the shorter word is made of letters of the longer one in order, from the same first letter."""
    if a == b:
        return True
    if NUMBER.fullmatch(a) or NUMBER.fullmatch(b) or any({a, b} <= x for x in APART):
        return False
    a, b = sorted((a, b), key=len)
    if len(a) < 2 or len(a) == len(b) or a[0] != b[0]:
        return False
    rest = iter(b)
    return all(c in rest for c in a)


def alike(a: tuple, b: tuple) -> bool:
    """Same number of words, the first one equal, every other one equal or shortened."""
    return len(a) == len(b) and len(a) >= 2 and a[0] == b[0] and all(map(shortened, a, b))


def letters(names: pd.Series) -> pd.Series:
    """The full name with its legal form, without punctuation."""
    return names.str.upper().str.split(";").str[0].str.replace(r"[^A-Z0-9]", "", regex=True)


def one_per_name(names: pd.DataFrame) -> pd.DataFrame:
    """"SUN CO INC / SUNOCO INC" is two names of one company. "/DE/" at the end is a state, not a name."""
    out = names.assign(company=names["company"].str.split(" / ", regex=False)).explode("company")
    split = out["row"].duplicated(keep=False)
    return out[~split | (out["company"].str.strip(" /").str.len() > 3)].drop_duplicates(["row", "company"], ignore_index=True)


def by_name(filings: pd.DataFrame, names: pd.DataFrame, sealed_from: pd.Timestamp | None = None) -> pd.DataFrame:
    """`filings`: row, company, filed, sic. `names`: permco, name, start, end, siccd. Returns row, permco, same.

    `same`: 2 the full name is the same, 1 the same words, 0 the same words with some shortened."""
    left, right = one_per_name(filings.dropna(subset=["company"])), names.dropna(subset=["name"])
    left = left.assign(key=left["company"].map(tokens), full=letters(left["company"]))
    right = right.assign(begins=right["start"])
    first = right.groupby("permco")["start"].transform("min")
    # A later name must not be seen before the change, so only the first day of trading gets the allowance.
    right = right.assign(key=right["name"].map(tokens), full=letters(right["name"]),
                         start=right["start"].where(right["start"] > first, right["start"] - pd.Timedelta(days=BEFORE_LISTING)))
    left, right = left[left["key"].map(len) > 0], right[right["key"].map(len) > 0]
    words, begins = {}, {}
    for k in set(right["key"]):
        words.setdefault(tuple(sorted(k)), []).append(k)                   # WALT DISNEY and DISNEY WALT
        begins.setdefault(k[0], []).append(k)
    pairs = []
    for k in set(left["key"]):
        equal = words.get(tuple(sorted(k)), [])
        pairs += [(k, r, 1) for r in equal]
        pairs += [(k, r, 0) for r in begins.get(k[0], []) if r not in equal and alike(k, r)]
    if not pairs:
        return pd.DataFrame({"row": [], "permco": [], "same": []})
    m = left.merge(pd.DataFrame(pairs, columns=["key", "key_r", "same"]), on="key")
    m = m.merge(right.rename(columns={"key": "key_r", "full": "full_r"}), on="key_r")
    m = m[(m["filed"] >= m["start"]) & (m["filed"] <= m["end"])]
    if sealed_from is not None:                                             # see by_accounts
        m = m[(m["begins"] < sealed_from) | (m["filed"] >= sealed_from)]
    m.loc[m["full"] == m["full_r"], "same"] = 2
    industry = pd.to_numeric(m["sic"], errors="coerce") // 100 == pd.to_numeric(m["siccd"], errors="coerce") // 100
    m = m[(m["same"] == 2) | industry | ((m["same"] == 1) & (m["key"].map(len) >= 2))]
    m = m[m["same"] == m.groupby(["row", "company"])["same"].transform("max")]
    m = m.sort_values("same", ascending=False, kind="stable").drop_duplicates(["row", "permco"])
    return m.loc[~m.duplicated("row", keep=False), ["row", "permco", "same"]]


def one_filer(f: pd.DataFrame) -> pd.Series:
    """True for links to keep. `f`: permco, cik, filed, accounts (found by CIK), same.

    A filer found through the accounts goes before one found by name only. Otherwise the filer that already reported for
    this company stays, until it has been silent for longer than STILL_FILING: then a new one is a real change (a new parent)."""
    keep = pd.Series(True, index=f.index)
    f = f.assign(rank=-f["accounts"].astype(int), worse=-f["same"].fillna(0)).sort_values(["permco", "filed", "rank", "worse", "cik"])
    for _, g in f[f.groupby("permco")["cik"].transform("nunique") > 1].groupby("permco"):
        owner = {}                                                          # accounts or not: (filer, last day)
        for i, cik, day, sure in zip(g.index, g["cik"], g["filed"], g["accounts"]):
            for kind in ((True,) if sure else (True, False)):
                if kind in owner and owner[kind][0] != cik and (day - owner[kind][1]).days < STILL_FILING[kind]:
                    keep[i] = False
                    break
            else:
                owner[bool(sure)] = (cik, day)
    return keep


def by_accounts(filings: pd.DataFrame, accounts: pd.DataFrame, permco: pd.Series, sealed_from: pd.Timestamp | None = None) -> pd.DataFrame:
    """`accounts`: gvkey, cik, datadate, permno. Returns row, permco.

    Accounts dated `sealed_from` or later, and a CIK first seen in them, are not used for filings before that day. Otherwise
    opening the later years would change the links, and so the results, of the years before."""
    a = accounts.assign(cik=pd.to_numeric(accounts["cik"], errors="coerce"), permco=accounts["permno"].map(permco))
    ids = a[a["cik"].notna()].groupby(["cik", "gvkey"], as_index=False)["datadate"].min().rename(columns={"datadate": "first"})
    m = filings.merge(ids, on="cik")
    if sealed_from is not None:
        m = m[(m["first"] < sealed_from) | (m["filed"] >= sealed_from)]
    m = m.drop(columns="first").merge(a[["gvkey", "datadate", "permco"]].dropna().drop_duplicates(), on="gvkey")
    if sealed_from is not None:
        m = m[(m["datadate"] < sealed_from) | (m["filed"] >= sealed_from)]
    m["gap"] = (m["period"] - m["datadate"]).dt.days.abs()
    m = m[m["gap"] <= MAX_PERIOD_GAP]
    m = m[m["gap"] == m.groupby("row")["gap"].transform("min")].drop_duplicates(["row", "permco"])
    return m.loc[~m.duplicated("row", keep=False), ["row", "permco"]]


def link(db, filings: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Adds `permco` to `filings` (cik, company, sic, filed, period). Returns (linked filings, yearly counts)."""
    permco = db.df("SELECT permno, any_value(permco) AS permco FROM security GROUP BY 1").set_index("permno")["permco"]
    names = db.df('SELECT permno, name, start, coalesce("end", DATE \'2262-01-01\') AS "end", siccd FROM security_names')
    names["permco"] = names["permno"].map(permco)
    for c in ("start", "end"):
        names[c] = names[c].astype("datetime64[us]")
    f = filings.reset_index(drop=True).copy()
    f["row"], f["cik"] = np.arange(len(f)), pd.to_numeric(f["cik"], errors="coerce")
    for c in ("filed", "period"):
        f[c] = f[c].astype("datetime64[us]")
    sealed_from = load_protocol().date("holdout_start")
    accounts = db.df("SELECT gvkey, cik, datadate, permno FROM company_ids WHERE permno IS NOT NULL")
    accounts["datadate"] = accounts["datadate"].astype("datetime64[us]")
    a = f["row"].map(by_accounts(f, accounts, permco, sealed_from).set_index("row")["permco"])
    found = by_name(f, names.dropna(subset=["permco"]), sealed_from).set_index("row")
    n = f["row"].map(found["permco"])
    clash = a.notna() & n.notna() & (a != n)
    f["permco"] = a.fillna(n).mask(clash)
    f["route"] = np.select([clash, a.notna() & n.notna(), a.notna(), n.notna()], ["disagree", "both", "accounts", "name"], "none")
    d = f.dropna(subset=["permco"]).assign(accounts=a.notna(), same=f["row"].map(found["same"]))
    out = ~one_filer(d)
    f.loc[out.index[out], ["permco", "route"]] = [np.nan, "other filer"]
    report = f.groupby([f["filed"].dt.year.rename("year"), "route"]).size().unstack(fill_value=0).reset_index()
    # A later report of a known filer whose stock was not found still replaces the report before it: it has no measures.
    f = f.sort_values(["cik", "filed"])
    f["linked"] = f["permco"].notna()
    before = f["permco"].groupby(f["cik"]).ffill().where(f["route"].isin(["none", "disagree"]))
    f["permco"] = f["permco"].fillna(before)
    # But not when another filer has taken the company over: after a reorganisation the old operating company often keeps
    # filing as an unlisted subsidiary, and its reports must not wipe out those of the listed parent.
    f = f.sort_values(["filed", "linked"], ascending=[True, False], kind="stable")
    holder = f["cik"].where(f["linked"]).groupby(f["permco"]).ffill()
    f = f[f["linked"] | (holder == f["cik"])]
    return f.dropna(subset=["permco"]).astype({"permco": "int64"}).sort_values("row").drop(columns="row"), report
