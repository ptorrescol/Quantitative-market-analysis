"""Step 2: compare each annual report with the one of the year before.

    python scripts/reports/compare.py FILING_YEAR        needs step 1 for that year and the three before

Only sections found in both reports are compared, so a section that the archive failed to cut out is not mistaken for a
deletion. A section that the archive broke off in one of the two years is left out, and at least half of each report must
be compared. A run of 5 words that is anywhere in the other report counts as kept; all other words were added or removed. An added or removed word counts as the company's OWN if no run of 8 words around it was already used by three
or more reports filed earlier (since January of the year before): that leaves out text that everybody copies, such as
the wording of a new rule. The word lists are those of Loughran and McDonald (2011), from the package pysentiment2.
"""
import os
import sys
import zlib

import numba as nb
import numpy as np
import pandas as pd
import pysentiment2
from words import ITEMS, ROOT

USE = [ITEMS.index(f"item_{i}") for i in ("1", "1A", "2", "3", "7", "7A")]     # business, risks, property, lawsuits, discussion, market risk
MIN_ITEM, MAX_RATIO, MIN_ALL = 100, 5, 500      # words in a section, longer / shorter version, words in all
MIN_SHARE, CUT_RATIO = 0.5, 1.25
MATCH, BOILER, COMMON, BITS = 5, 8, 3, 30
STOP = """an and are as at be been but by for from had has have he her his if in into is it its may more no not of on or our
she such than that the their them there these they this to was we were which will with would you your me my us who whom
what when where how all any both each few most other some own same so too very can do does did just should now am being
because until while about against between through during before after above below up down out off over under again further
then once here only nor""".split()


def ids(words) -> np.ndarray:
    return np.unique(np.array([zlib.crc32(str(w).lower().encode()) for w in words], np.uint32))


LM = pd.read_csv(os.path.join(os.path.dirname(pysentiment2.__file__), "static", "LM.csv"), low_memory=False)
STOP = ids(STOP)
NEGATIVE = ids(LM.loc[LM["Negative"] > 0, "Word"])
BAD = np.unique(np.concatenate([NEGATIVE, *(ids(LM.loc[LM[c] > 0, "Word"]) for c in ("Litigious", "Uncertainty"))]))


@nb.njit(cache=True)
def grams(t, k):
    """One number for every run of k words."""
    n = max(len(t) - k + 1, 0)
    out = np.empty(n, np.uint64)
    for i in range(n):
        h = np.uint64(1469598103934665603)
        for j in range(k):
            h = (h ^ np.uint64(t[i + j])) * np.uint64(1099511628211)
            h ^= h >> np.uint64(29)
        out[i] = h
    return out


@nb.njit(cache=True)
def isin(x, s):
    """s must be sorted."""
    out = np.zeros(len(x), np.bool_)
    if len(s) == 0:
        return out
    p = np.searchsorted(s, x)
    for i in range(len(x)):
        out[i] = p[i] < len(s) and s[p[i]] == x[i]
    return out


@nb.njit(cache=True)
def cover(hit, k, n):
    """The words that lie inside at least one run marked in `hit`."""
    out, left = np.zeros(n, np.bool_), 0
    for i in range(n):
        if i < len(hit) and hit[i]:
            left = k
        if left > 0:
            out[i] = True
            left -= 1
    return out


class Seen:
    """Counts runs of words. Each run is counted in two tables at unrelated places, and the smaller count is used, so
    two runs that share a place in one table are not taken for the same."""

    def __init__(self):
        self.tables = np.zeros((2, 1 << BITS), np.uint8)

    def add(self, g: np.ndarray) -> None:
        _insert(self.tables, g)

    def common(self, g: np.ndarray) -> np.ndarray:
        return _common(self.tables, g)


@nb.njit(cache=True)
def _place(x):
    y = x * np.uint64(0x9E3779B97F4A7C15)
    return x & np.uint64((1 << BITS) - 1), y >> np.uint64(64 - BITS)


@nb.njit(cache=True)
def _insert(tables, g):
    for x in g:
        for k, place in enumerate(_place(x)):
            if tables[k, place] < 255:
                tables[k, place] += 1


@nb.njit(cache=True)
def _common(tables, g):
    out = np.empty(len(g), np.bool_)
    for i in range(len(g)):
        a, b = _place(g[i])
        out[i] = min(tables[0, a], tables[1, b]) >= COMMON
    return out


def comparable(new: dict, old: dict, cut_new, cut_old) -> list[int]:
    """Sections that are really in both reports. `cut_*`: did the archive break this section off?"""
    keep = []
    for i in USE:
        small, large = sorted((len(new[i]), len(old[i])))
        if small >= MIN_ITEM and large <= MAX_RATIO * small and cut_new[i] == cut_old[i] and (not cut_new[i] or large <= CUT_RATIO * small):
            keep.append(i)
    return keep


def compare(new: dict, old: dict, seen: Seen, cut_new, cut_old) -> dict | None:
    """`new` and `old`: section number to word numbers, for all sections. None if too little can be compared."""
    keep = comparable(new, old, cut_new, cut_old)
    if not keep:
        return None
    a, b = np.concatenate([new[i] for i in keep]), np.concatenate([old[i] for i in keep])
    share = min(len(x) / sum(len(r[i]) for i in USE) for x, r in ((a, new), (b, old)))
    if min(len(a), len(b)) < MIN_ALL or share < MIN_SHARE:
        return None
    whole = [np.unique(np.concatenate([grams(x, MATCH) for x in r.values()])) for r in (new, old)]
    added = ~cover(isin(grams(a, MATCH), whole[1]), MATCH, len(a))
    removed = ~cover(isin(grams(b, MATCH), whole[0]), MATCH, len(b))
    copied_a = cover(seen.common(grams(a, BOILER)), BOILER, len(a))
    copied_b = cover(seen.common(grams(b, BOILER)), BOILER, len(b))
    own_a, own_b = added & ~copied_a, removed & ~copied_b
    bad_a, bad_b, neg_a, neg_b = isin(a, BAD), isin(b, BAD), isin(a, NEGATIVE), isin(b, NEGATIVE)
    ua, ca = np.unique(a[~isin(a, STOP)], return_counts=True)
    ub, cb = np.unique(b[~isin(b, STOP)], return_counts=True)
    _, ia, ib = np.intersect1d(ua, ub, assume_unique=True, return_indices=True)
    out = {"n_new": len(a), "n_old": len(b), "sections": sum(1 << USE.index(i) for i in keep), "share": share,
           "jaccard": len(ia) / (len(ua) + len(ub) - len(ia)),
           "cosine": float(ca[ia] @ cb[ib] / np.sqrt(float(ca @ ca) * float(cb @ cb))),
           "added": added.mean(), "removed": removed.mean(), "own_added": own_a.mean(), "own_removed": own_b.mean(),
           "copied_new": copied_a.mean(), "bad_added": (own_a & bad_a).sum(), "bad_removed": (own_b & bad_b).sum(),
           "neg_added": (own_a & neg_a).sum(), "neg_removed": (own_b & neg_b).sum(), "bad_new": bad_a.sum(), "bad_old": bad_b.sum(),
           "neg_new": neg_a.sum(), "neg_old": neg_b.sum()}
    for i in keep:
        x, y = np.unique(new[i][~isin(new[i], STOP)]), np.unique(old[i][~isin(old[i], STOP)])
        k = len(np.intersect1d(x, y, assume_unique=True))
        out["jaccard_" + ITEMS[i]] = k / (len(x) + len(y) - k)
    return out


def load(folders) -> tuple[pd.DataFrame, np.ndarray, np.ndarray, dict]:
    """One row per report, its number of words per section, which sections were broken off, and the words of each year."""
    tables, sizes, cuts, words = [], [], [], {}
    for y in folders:
        if not os.path.exists(f"{ROOT}/tok/{y}_m.parquet"):
            continue
        m, n = pd.read_parquet(f"{ROOT}/tok/{y}_m.parquet"), np.load(f"{ROOT}/tok/{y}_n.npy")
        words[y] = np.load(f"{ROOT}/tok/{y}_t.npy", mmap_mode="r")
        m["pos"] = np.concatenate([[0], np.cumsum(n.sum(1, dtype=np.int64))[:-1]])
        tables.append(m)
        sizes.append(n)
        cuts.append(np.load(f"{ROOT}/tok/{y}_c.npy"))
    m = pd.concat(tables, ignore_index=True)
    m["nrow"] = np.arange(len(m))
    return m, np.concatenate(sizes), np.concatenate(cuts), words


def sections(r, sizes: np.ndarray, words: dict) -> dict:
    at = r.pos + np.concatenate([[0], np.cumsum(sizes[r.nrow], dtype=np.int64)])
    return {i: np.asarray(words[r.folder][at[i]: at[i + 1]]) for i in range(len(ITEMS))}


def reports(m: pd.DataFrame) -> pd.DataFrame:
    """One row per company and period: the report filed first."""
    m = m.assign(filed=pd.to_datetime(m["filing_date"], errors="coerce"), period=pd.to_datetime(m["period_of_report"], errors="coerce"))
    m = m.dropna(subset=["filed", "period", "cik"]).astype({"cik": "int64"})
    m = m[(m["filed"] > m["period"]) & ~m["filing_type"].fillna("").str.endswith("/A")]
    return m.sort_values(["filed", "filename"]).drop_duplicates(["cik", "period"])


def year_before(now: pd.DataFrame, m: pd.DataFrame) -> pd.Series:
    """Number of last year's report for each report: 300 to 430 days older, filed earlier, the closest to one year."""
    j = now[["cik", "nrow", "period", "filed"]].merge(m[["cik", "nrow", "period", "filed"]], on="cik", suffixes=("", "_old"))
    gap = (j["period"] - j["period_old"]).dt.days
    j = j[gap.between(300, 430) & (j["filed_old"] < j["filed"])].assign(off=(gap - 365).abs())
    return j.sort_values(["nrow", "off"]).drop_duplicates("nrow").set_index("nrow")["nrow_old"]


def main(year: int) -> None:
    m, sizes, cuts, words = load(range(year - 3, year + 1))
    m = reports(m)
    now = m[m["filed"].dt.year == year]
    before, look = year_before(now, m), {r.nrow: r for r in m.itertuples()}
    seen, counted = Seen(), set()

    def remember(r) -> None:
        x = sections(r, sizes, words)
        number = r.filename.split("_")[-1]              # one filing can cover several companies: count its text once
        if len(number) < 20:                            # the later source does not name the filing, but the text is the same
            number = zlib.crc32(np.concatenate(list(x.values())).tobytes())
        if number not in counted:
            counted.add(number)
            seen.add(np.unique(np.concatenate([grams(x[i], BOILER) for i in USE])))

    for r in m[m["filed"].dt.year == year - 1].itertuples():
        remember(r)
    out = []
    for _, day in now.groupby("filed", sort=True):
        day = list(day.itertuples())
        for r in day:                                   # only reports of earlier days count as known text
            row = {"cik": r.cik, "company": r.company, "sic": r.sic, "form": r.filing_type, "filed": r.filed, "period": r.period,
                   "file": r.filename, "words": int(sizes[r.nrow][USE].sum())}
            if r.nrow in before.index:
                old = look[before[r.nrow]]
                row |= {"file_old": old.filename, "filed_old": old.filed} | (compare(sections(r, sizes, words), sections(old, sizes, words), seen,
                                                                                             cuts[r.nrow], cuts[old.nrow]) or {})
            out.append(row)
        for r in day:
            remember(r)
    d = pd.DataFrame(out)
    d.to_parquet(f"{ROOT}/pairs_{year}.parquet", index=False)
    print(year, len(d), "reports,", int(d["file_old"].notna().sum()), "with one a year before,", int(d["jaccard"].notna().sum()), "compared", flush=True)


if __name__ == "__main__":
    main(int(sys.argv[1]))
