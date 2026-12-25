"""Steps 2 and 3 of the construction signal: from greenness to hectares built on, and to one number per company and year.

    python scripts/factories/construction.py measure chips/ old.parquet            1984 to 2021
    python scripts/factories/construction.py measure recent/ recent.parquet new    2018 to 2025
    python scripts/factories/construction.py companies old.parquet recent.parquet owners_listed.csv company_values.parquet

A point of ground was built on if it turned green in every one of the last four summers (at least three must be known) and
stayed bare this summer. Only earlier summers are used, so the number of a year never changes later. The two archives store
colours on different scales. The limits of the second were set where both agree on the same ground in 2019 to 2021.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd

GREEN, BARE = {"old": .45, "new": .525}, {"old": .35, "new": .41}
RADIUS, YEARS, MIN_YEARS, MIN_SEEN, HECTARE = 300, 4, 3, .6, .09
FIRST_NEW, READY, VALID, SHRINK = 2022, "-10-31", 400, 5
GUESSED = ("between_same_owner", "_carried", "_idcode")            # ownership that was filled in with the help of later filings


def one_file(file: Path, scale: str) -> pd.DataFrame:
    z, out = dict(np.load(file)), []
    away = np.hypot(*(np.mgrid[-33:34, -33:34] * 30))
    circles = [away <= r for r in (300, 500, 900)]
    for k in np.unique(z["n"]):
        ix = np.flatnonzero(z["n"] == k)
        ix = ix[np.argsort(z["y"][ix])]
        year, green = z["y"][ix], z["nd"][ix].astype("f4")
        green[green == -128] = np.nan
        green /= 100
        for j, y in enumerate(year):
            before = (year < y) & (year >= y - YEARS)
            if before.sum() < MIN_YEARS:
                continue
            usable = np.isfinite(green[j]) & (np.isfinite(green[before]).sum(axis=0) >= 2)
            if any((usable & c).sum() < MIN_SEEN * c.sum() for c in circles):
                continue
            lowest = np.fmin.reduce(green[before], axis=0)
            built = usable & (lowest > GREEN[scale]) & (green[j] < BARE[scale]) & (away <= RADIUS)
            out.append((str(z["fid"][k]), int(y), built.sum() * HECTARE))
    return pd.DataFrame(out, columns=["fid", "year", "hectares"]).assign(tile=file.name[:6])


def measure(folder: str, target: str, scale: str = "old") -> None:
    with ProcessPoolExecutor() as pool:
        d = pd.concat(pool.map(partial(one_file, scale=scale), sorted(Path(folder).glob("*.npz"))))
    d.to_parquet(target, index=False)
    print(f"{d['fid'].nunique()} factories, {len(d)} summers")


def unusual(old: pd.DataFrame, new: pd.DataFrame) -> pd.DataFrame:
    """Hectares (log) minus the average of the factories on the same satellite tile in that summer: a drought turns whole regions bare."""
    d = pd.concat([old[old["year"] < FIRST_NEW], new[new["year"] >= FIRST_NEW]]).sort_values("tile").drop_duplicates(["fid", "year"])
    d = d.assign(size=np.log1p(d["hectares"]))
    tile, country = d.groupby(["tile", "year"])["size"], d.groupby("year")["size"].transform("mean")
    usual = (tile.transform("sum") + SHRINK * country) / (tile.transform("size") + SHRINK)            # small tiles lean on the country
    d = d.assign(one=d["size"] - usual).sort_values(["fid", "year"])
    past = [d[["fid", "year", "one"]].assign(year=d["year"] + k) for k in range(3)]
    three = pd.concat(past).groupby(["fid", "year"])["one"].agg(["mean", "size"])
    three = three.loc[three["size"] >= 2, "mean"].rename("three")
    return d.join(three, on=["fid", "year"])[["fid", "year", "one", "three"]]


def companies(old: str, new: str, owners: str, target: str) -> None:
    d = unusual(pd.read_parquet(old), pd.read_parquet(new))
    d["known"] = pd.to_datetime(d["year"].astype(int).astype(str) + READY)
    o = pd.read_csv(owners, dtype={"fid": str}, parse_dates=["start", "end"]).dropna(subset=["cik"])
    m = d.merge(o, on="fid")
    m = m[(m["known"] >= m["start"]) & (m["known"] <= m["end"].fillna(pd.Timestamp("2100-01-01")))].drop_duplicates(["fid", "year", "cik"])
    documented = ~m["route"].str.contains("|".join(GUESSED)) & (m["confidence"] != "low")
    parts = []
    for name, rows, column in (("construction", m, "one"), ("construction_3y", m, "three"), ("construction_documented", m[documented], "one")):
        g = rows.dropna(subset=[column]).groupby(["cik", "known"]).agg(company=("company", "last"), value=(column, "mean")).reset_index()
        parts.append(g.assign(signal=name))
    out = pd.concat(parts, ignore_index=True).assign(sic="", valid_days=VALID).astype({"cik": "int64"})
    out[["cik", "company", "sic", "known", "signal", "value", "valid_days"]].to_parquet(target, index=False)
    print(out.groupby(["signal", out["known"].dt.year]).size().unstack(0).to_string())


if __name__ == "__main__":
    {"measure": measure, "companies": companies}[sys.argv[1]](*sys.argv[2:])
