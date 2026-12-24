"""Step 2: from pictures to one number per factory and image, using only what was known on that day.

    python scripts/heat/heat.py chips/ plants.parquet owners.csv factory_heat.parquet

`plants`: fid, ind (first four digits of the industry code). `owners`: fid, start, end, company, cik, share: the listed company
that owned the factory between two dates, put together from filings of the time (see README.md).

1. Hot spots: the six points that were hottest, at the median, in winter images of the eight years BEFORE the image. In winter
   sun and vegetation disturb least. At least eight such images are needed.
2. Heat: the average of those six points, compared with the surroundings.
3. Change: heat minus its average at the same season (45 days around) in the three years before, seen by the same kind of
   satellite, from at least three images. Landsat 8 and 9 carry the same camera and count as one kind.
4. An image counts from 30 days after it was taken.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HOT, RADIUS, WINTER, YEARS, MIN_WINTER = 6, 22, [11, 12, 1, 2, 3], 8, 8         # RADIUS in points of 60 m
SEASON, OLDEST, NEWEST, MIN_BEFORE = 45, 1145, 300, 3
DELAY, LIMIT = 30, 10
INDUSTRY = {"3311": "3312", "3241": "2911", "3272": "3211", "3273": "3241", "3274": "3274"}          # NAICS to SIC


def past_only_heat(file: Path) -> pd.DataFrame:
    z = np.load(file)
    if not len(z["n"]):
        return pd.DataFrame()
    near = np.hypot(*(np.mgrid[-33:34, -33:34])) <= RADIUS
    who, date, sat = z["fid"][z["n"]], pd.to_datetime([p[17:25] for p in z["pid"]]), np.array([p[:4] for p in z["pid"]])
    chips, out = z["chip"], []
    for fid in np.unique(who):
        ix = np.flatnonzero(who == fid)
        ix = ix[np.argsort(date[ix], kind="stable")]
        a, d = np.where(chips[ix] == -32768, np.nan, chips[ix]).astype("f4") / 100, date[ix]
        year, winter = d.year.to_numpy(), d.month.isin(WINTER)
        for y in np.unique(year):
            before = winter & (year < y) & (year >= y - YEARS)
            if before.sum() < MIN_WINTER:
                continue
            usual = np.where(near, np.nan_to_num(np.nanmedian(a[before], axis=0), nan=-99), -99)
            spots, now = usual >= np.sort(usual[near])[-HOT], year == y
            out.append(pd.DataFrame({"fid": fid, "date": d[now], "sat": sat[ix][now], "heat": np.nanmean(a[now][:, spots], axis=1)}))
    return pd.concat(out) if out else pd.DataFrame()


def change(g: pd.DataFrame) -> pd.DataFrame:
    """`g`: the images of one factory by one kind of satellite."""
    day, season, heat = (g["date"] - pd.Timestamp("1990-01-01")).dt.days.to_numpy(), g["date"].dt.day_of_year.to_numpy(), g["heat"].to_numpy()
    age, apart = day[:, None] - day, np.abs(season[:, None] - season)
    use = (age >= NEWEST) & (age <= OLDEST) & (np.minimum(apart, 365 - apart) <= SEASON)
    n = use.sum(axis=1)
    return g.assign(dh=np.where(n >= MIN_BEFORE, heat - use @ heat / np.maximum(n, 1), np.nan))


def heat_changes(folder: str, plants: pd.DataFrame) -> pd.DataFrame:
    with ProcessPoolExecutor() as pool:
        h = pd.concat(pool.map(past_only_heat, sorted(Path(folder).glob("*.npz"))))
    h = h.dropna(subset=["heat"]).drop_duplicates(["fid", "date", "sat"])
    h = h.assign(ind=h["fid"].map(plants.set_index("fid")["ind"]), kind=h["sat"].replace({"LC09": "LC08"}))
    h = h[h["ind"].isin(list(INDUSTRY))].sort_values(["fid", "date"], kind="stable")
    h = pd.concat([change(g) for _, g in h.groupby(["fid", "kind"])]).dropna(subset=["dh"])
    return h.assign(known=h["date"] + pd.Timedelta(days=DELAY), sic=h["ind"].map(INDUSTRY), dh=h["dh"].clip(-LIMIT, LIMIT))


def main(folder: str, plants: str, owners: str, target: str) -> None:
    h = heat_changes(folder, pd.read_parquet(plants))
    o = pd.read_csv(owners, parse_dates=["start", "end"])
    m = h.merge(o, on="fid")
    m = m[(m["date"] >= m["start"]) & (m["date"] <= m["end"])].sort_values(["known", "fid"])
    m[["fid", "date", "known", "dh", "company", "cik", "sic", "share"]].to_parquet(target, index=False)
    print(f"{len(h)} images with a heat change, {len(m)} of a factory with a listed owner, {m['cik'].nunique()} companies")


if __name__ == "__main__":
    main(*sys.argv[1:])
