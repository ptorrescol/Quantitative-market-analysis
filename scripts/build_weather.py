"""Make extra/weather.parquet from NOAA's daily county weather (nClimGrid-Daily, public domain, no login).

    python scripts/build_weather.py CACHE_FOLDER extra/weather.parquet

Files already in the cache are not fetched again, except preliminary ones, so the script can be stopped and
restarted. About 1,800 files of 1 MB, stored compressed.

One row per month and Census region, lower 48 states and Washington DC. County values are weighted by population:

    hdd, cdd   heating and cooling degree days: sum over the days of how far the mean is below or above 18.3 C
    prcp       precipitation in mm
    snow       precipitation in mm on days with a county mean below 0 C, a stand-in for snow
    pop        people in the region, to add the regions up
    known      last day of the month

Known imperfections:
* The population is that of about 2014 in every year. Only the weights depend on it, and it does not know future
  weather, but Phoenix counts too much in 1951.
* `known` is the last day of the month although its last evening is public only the next morning. The return that
  tests a signal starts at the close of the first trading day of the next month, so there is a day in between.
* These are NOAA's final values. What was seen live came from fewer stations and differs a little.
"""
import gzip
import io
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

NOAA = "https://noaa-nclimgrid-daily-pds.s3.amazonaws.com/access/averages"
PEOPLE = "https://raw.githubusercontent.com/plotly/datasets/master/minoritymajority.csv"
BASE = 18.3
REGION = {"Northeast": "CT ME MA NH RI VT NJ NY PA", "Midwest": "IL IN MI OH WI IA KS MN MO NE ND SD",
          "South": "DE FL GA MD NC SC VA DC WV AL KY MS TN AR LA OK TX", "West": "AZ CO ID MT NV NM UT WY CA OR WA"}
REGION = {state: region for region, states in REGION.items() for state in states.split()}
# NOAA files Washington under Maryland and uses the new name and number of a county in South Dakota.
RENUMBERED = {"18511": 11001, "39102": 46113}


def fetch(url: str) -> bytes | None:
    """The file, or None if the server does not have it."""
    for attempt in range(6):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as exc:
            if exc.code in (403, 404):
                return None
            error = exc
        except OSError as exc:
            error = exc
        time.sleep(2 ** attempt)
    raise RuntimeError(f"cannot fetch {url}") from error


def cached(cache: Path, month: pd.Period, variable: str, area: str = "cty") -> bytes:
    """Final values if they exist, preliminary ones otherwise. Only final values are kept in the cache."""
    name = f"{variable}-{month.strftime('%Y%m')}-{area}"
    file = cache / f"{name}.csv.gz"
    if file.exists():
        return gzip.decompress(file.read_bytes())
    data = fetch(f"{NOAA}/{month.year}/{name}-scaled.csv")
    if data is None:
        data = fetch(f"{NOAA}/{month.year}/{name}-prelim.csv")
        if data is None:
            raise FileNotFoundError(f"NOAA has no {name}")
        return data
    part = file.with_suffix(".part")
    part.write_bytes(gzip.compress(data, 5))
    part.rename(file)                                   # a stopped download never leaves half a file
    return data


def table(data: bytes, month: pd.Period) -> pd.DataFrame:
    """Counties in rows, days in columns. Days that do not exist carry a filler and are cut off."""
    d = pd.read_csv(io.BytesIO(data), header=None, dtype={1: str}, skipinitialspace=True)
    if not ((d[3] == month.year) & (d[4] == month.month)).all():
        raise ValueError(f"wrong month in the file for {month}")
    v = d.set_index(1).iloc[:, 5:5 + month.days_in_month].astype(float)
    if d[1].duplicated().any() or v.shape[1] != month.days_in_month or not np.isfinite(v.to_numpy()).all() or (v < -90).any(axis=None):
        raise ValueError(f"missing days or double counties in {month}")
    return v


def counties(cache: Path) -> pd.DataFrame:
    """Region and population of every county code. NOAA numbers the states in its own way (02 is Arizona, not
    Alaska), so states are matched by name and every county name is compared afterwards."""
    month = pd.Period("1977-01")
    read = lambda area: pd.read_csv(io.BytesIO(cached(cache, month, "tavg", area)), header=None, dtype={1: str}, usecols=[1, 2])    # noqa: E731
    c, states = read("cty"), read("ste").set_index(1)[2]
    file = cache / "population.csv"
    if not file.exists():
        file.write_bytes(fetch(PEOPLE))
    p = pd.read_csv(file, encoding="utf-8")
    number = (p["FIPS"] // 1000).groupby(p["STNAME"]).first()
    c["fips"] = c[1].str[:2].map(states).map(number) * 1000 + c[1].str[2:].astype(int)
    c["fips"] = c[1].map(RENUMBERED).fillna(c["fips"]).astype(int)
    c = c.merge(p[["FIPS", "CTYNAME", "TOT_POP"]], left_on="fips", right_on="FIPS", how="left").set_index(1)
    if c["TOT_POP"].isna().any():
        raise ValueError(f"no population for {c.loc[c['TOT_POP'].isna(), 2].tolist()}")
    plain = lambda s: re.sub("[^a-z]", "", re.sub(" (county|parish|city)$", "", s.lower().replace("ñ", "n")))              # noqa: E731
    other = [(a, b) for a, b in zip(c[2].str[4:], c["CTYNAME"]) if plain(a) != plain(b)]
    if [a for a, _ in other] not in ([], ["Oglala Lakota County"]):
        raise ValueError(f"county names do not agree: {other}")
    return pd.DataFrame({"region": c[2].str[:2].map(REGION), "pop": c["TOT_POP"].astype(float)})


def one_month(cache: Path, month: pd.Period, c: pd.DataFrame) -> pd.DataFrame:
    t, p = (table(cached(cache, month, v), month) for v in ("tavg", "prcp"))
    if set(t.index) != set(c.index) or set(p.index) != set(c.index):
        raise ValueError(f"other counties than usual in {month}")
    p = p.loc[t.index]
    x = pd.DataFrame({"hdd": (BASE - t).clip(lower=0).sum(axis=1), "cdd": (t - BASE).clip(lower=0).sum(axis=1),
                      "prcp": p.sum(axis=1), "snow": pd.Series(np.where(t < 0, p, 0).sum(axis=1), t.index)})
    w = c.loc[t.index]
    total = w["pop"].groupby(w["region"]).sum()
    out = x.mul(w["pop"], axis=0).groupby(w["region"]).sum().div(total, axis=0).assign(pop=total).reset_index()
    out.insert(0, "known", month.end_time.normalize())
    return out


def main(cache: Path, target: Path, first: str = "1951-01") -> None:
    cache.mkdir(parents=True, exist_ok=True)
    c = counties(cache)
    months = pd.period_range(first, pd.Timestamp.now().to_period("M") - 1, freq="M")            # complete months only
    with ThreadPoolExecutor(8) as pool:
        out = pd.concat(pool.map(lambda m: one_month(cache, m, c), months), ignore_index=True)
    out.to_parquet(target, index=False)
    year = out.groupby([out["known"].dt.year, "region"])[["hdd", "cdd", "prcp", "snow"]].sum()
    print(f"{len(out)} rows, {out['known'].min().date()} to {out['known'].max().date()}, {len(c)} counties, "
          f"{c['pop'].sum() / 1e6:.0f} million people")
    print(year.groupby("region").mean().round(0).to_string())


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
