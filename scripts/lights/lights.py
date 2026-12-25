"""City lights at night: from satellite pictures to one number per company and year.

    python scripts/lights/lights.py pictures pictures/                                        the United States cut out of each picture
    python scripts/lights/lights.py measure pictures/ factories.parquet lights.parquet        light around each factory, year on year
    python scripts/lights/lights.py companies lights.parquet owners_listed.csv company_values.parquet

Two satellite series see the lights: DMSP (yearly, 1992 to 2013) and VIIRS (monthly, from 2012). Their scales have nothing in common, so
light is only ever compared with the year before in the SAME series: DMSP up to 2013, VIIRS from 2014.
"""
import re
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import Window, from_bounds

USA = (-125, 24.4, -66.5, 49.6)
OLD = "https://zenodo.org/records/6644980/files/CCNL_DMSP_{}_V1.tif"
NEW = "https://globalnightlight.s3.amazonaws.com/"
SCALE = {"old": 100, "new": 20, "nights": 1}                   # pictures are kept as whole numbers
KM_PER_DEGREE = 111.2
SITE, RING = 1.5, (5, 25)                                       # kilometres
BRIGHT = 45                                                     # DMSP stops counting at 63. Repaired city centres are left out
FIRST_NEW, LAST, MIN_MONTHS, MIN_NIGHTS = 2014, 2024, 6, 2
READY, VALID, LIMIT = "-03-31", 400, 4
GUESSED = ("between_same_owner", "_carried", "_idcode")         # ownership that was filled in with the help of later filings


# ---------------------------------------------------------------- pictures
def monthly_files() -> dict:
    """(kind, month) -> address of the VIIRS file, stray light corrected. The first satellite (npp) wins where there are two."""
    found, more = {}, ""
    while more is not None:
        query = {"list-type": 2, "prefix": "composites/", **({"continuation-token": more} if more else {})}
        text = urllib.request.urlopen(NEW + "?" + urllib.parse.urlencode(query)).read().decode()
        for key in re.findall(r"<Key>(.*?)</Key>", text):
            kind = "new" if key.endswith("avg_rade9.tif") else "nights" if key.endswith("n_cf.tif") else None
            if kind and "slcorr" in key:
                month = re.search(r"_(\d{6})_", key).group(1)
                if (kind, month) not in found or "npp" in key:
                    found[kind, month] = NEW + key
        more = (re.findall(r"<NextContinuationToken>(.*?)<", text) or [None])[0]
    return found


def cut(job: tuple) -> str:
    kind, address, target = job
    if not target.exists():
        with rasterio.open("/vsicurl/" + address) as s:
            w = from_bounds(*USA, s.transform).round_offsets().round_lengths()
            profile = dict(driver="GTiff", width=int(w.width), height=int(w.height), count=1, crs="EPSG:4326", transform=s.window_transform(w),
                           compress="deflate", zlevel=1, tiled=True, dtype="uint8" if kind == "nights" else "int16")
            part = target.with_suffix(".part")
            with rasterio.open(part, "w", **profile) as d:
                for row in range(0, int(w.height), 1024):
                    n = min(1024, int(w.height) - row)
                    x = np.nan_to_num(s.read(1, window=Window(w.col_off, w.row_off + row, w.width, n)).astype("f4"))
                    x = np.where(x < -1e30, 0, x) * SCALE[kind]
                    x = np.clip(x, 0, 255) if kind == "nights" else np.clip(np.round(x), -2000, 32000)
                    d.write(x.astype(profile["dtype"]), 1, window=Window(0, row, w.width, n))
        part.rename(target)
    return target.name


def pictures(folder: str) -> None:
    out = Path(folder)
    out.mkdir(exist_ok=True)
    jobs = [("old", OLD.format(y), out / f"old_{y}.tif") for y in range(1992, FIRST_NEW)]
    jobs += [(kind, address, out / f"{kind}_{month}.tif") for (kind, month), address in sorted(monthly_files().items())]
    with ProcessPoolExecutor(6) as pool:
        for name in pool.map(cut, jobs):
            print(name, flush=True)


# ---------------------------------------------------------------- light around a factory
def load(file: Path, kind: str) -> tuple:
    with rasterio.open(file) as s:
        return s.read(1).astype("f4") / SCALE[kind], s.transform


def around(a: np.ndarray, row, col, lat, km: float, step: float) -> tuple:
    """Sum over the points within `km`, and how many points that is."""
    h, narrow = int(km / step) + 1, np.cos(np.radians(lat))
    total, count = np.zeros(len(row)), np.zeros(len(row))
    for i in range(-h, h + 1):
        for j in range(-2 * h, 2 * h + 1):
            inside = (i * step) ** 2 + (j * step * narrow) ** 2 <= km ** 2
            total += np.where(inside, a[np.clip(row + i, 0, a.shape[0] - 1), np.clip(col + j, 0, a.shape[1] - 1)], 0)
            count += inside
    return total, count


def box(a: np.ndarray, row, col, lat, km: float, step: float) -> np.ndarray:
    s = np.zeros((a.shape[0] + 1, a.shape[1] + 1))
    s[1:, 1:] = a.cumsum(axis=0, dtype="f8").cumsum(axis=1)
    h, w = int(round(km / step)), np.round(km / step / np.cos(np.radians(lat))).astype(int)
    top, bottom = np.clip(row - h, 0, a.shape[0]), np.clip(row + h + 1, 0, a.shape[0])
    left, right = np.clip(col - w, 0, a.shape[1]), np.clip(col + w + 1, 0, a.shape[1])
    return s[bottom, right] - s[top, right] - s[bottom, left] + s[top, left]


def places(light: np.ndarray, usable: np.ndarray, transform, f: pd.DataFrame, coarse: int) -> dict:
    """Mean light at the site and in the ring around it, over usable points. The ring is read on a grid `coarse` times rougher."""
    lat, step = f["lat"].to_numpy(), -transform.e * KM_PER_DEGREE
    row = np.clip(((lat - transform.f) / transform.e).astype(int), 0, light.shape[0] - 1)
    col = np.clip(((f["lon"].to_numpy() - transform.c) / transform.a).astype(int), 0, light.shape[1] - 1)
    light = light * usable
    (s, _), (n, size) = (around(x, row, col, lat, SITE, step) for x in (light, usable))
    h, w = (k // coarse * coarse for k in light.shape)
    rough = [x[:h, :w].reshape(h // coarse, coarse, w // coarse, coarse).mean(axis=(1, 3)) for x in (light, usable)]
    r, c = np.minimum(row // coarse, h // coarse - 1), np.minimum(col // coarse, w // coarse - 1)
    a, b = (box(x, r, c, lat, RING[1], step * coarse) - box(x, r, c, lat, RING[0], step * coarse) for x in rough)
    return {"site": s / np.maximum(n, 1), "seen": n / size, "ring": a / np.maximum(b, 1e-9)}


def growth(now: dict, before: dict, seen: float) -> tuple:
    g = {k: np.log1p(np.maximum(now[k], 0)) - np.log1p(np.maximum(before[k], 0)) for k in ("site", "ring")}
    return np.where((now["seen"] >= seen) & (before["seen"] >= seen), g["site"], np.nan), g["ring"]


def old_year(year: int, folder: Path, f: pd.DataFrame) -> pd.DataFrame:
    (now, t), (before, _) = (load(folder / f"old_{y}.tif", "old") for y in (year, year - 1))
    usable = ((now < BRIGHT) & (before < BRIGHT)).astype("f4")
    site, ring = growth(places(now, usable, t, f, 1), places(before, usable, t, f, 1), .5)
    return pd.DataFrame({"fid": f["fid"], "year": year, "site": site, "ring": ring})


def new_month(month: str, folder: Path, f: pd.DataFrame) -> dict:
    light, t = load(folder / f"new_{month}.tif", "new")
    nights, _ = load(folder / f"nights_{month}.tif", "nights")
    return places(light, (nights >= MIN_NIGHTS).astype("f4"), t, f, 4)


def measure(folder: str, factories: str, target: str) -> None:
    """The factories need a number (fid), coordinates (lat, lon) and nothing else."""
    folder, f = Path(folder), pd.read_parquet(factories)[["fid", "lat", "lon"]]
    f = f[f["lat"].between(24.7, 49.3) & f["lon"].between(-124.7, -66.8)].reset_index(drop=True)
    months = sorted(p.stem[4:] for p in folder.glob("new_*.tif") if (folder / f"nights_{p.stem[4:]}.tif").exists() and p.stem[4:8] <= str(LAST))
    with ProcessPoolExecutor(3) as pool:
        parts = list(pool.map(partial(old_year, folder=folder, f=f), range(1993, FIRST_NEW)))
        seen = dict(zip(months, pool.map(partial(new_month, folder=folder, f=f), months)))
    for y in range(FIRST_NEW, LAST + 1):
        pairs = [(f"{y}{m:02d}", f"{y - 1}{m:02d}") for m in range(1, 13)]
        g = [growth(seen[a], seen[b], .7) for a, b in pairs if a in seen and b in seen]          # the same month a year earlier
        site, ring = np.array([x[0] for x in g]), np.array([x[1] for x in g])
        with np.errstate(all="ignore"):
            middle = np.where(np.isfinite(site).sum(axis=0) >= MIN_MONTHS, np.nanmedian(site, axis=0), np.nan)
        parts.append(pd.DataFrame({"fid": f["fid"], "year": y, "site": middle, "ring": np.median(ring, axis=0)}))
    d = pd.concat(parts, ignore_index=True).dropna()
    d.to_parquet(target, index=False)
    print(d.groupby("year").size().to_string())


# ---------------------------------------------------------------- companies
def companies(lights: str, owners: str, target: str) -> None:
    d = pd.read_parquet(lights)
    d["net"] = d["site"] - d["ring"]
    d["net"] = (d["net"] / d.groupby("year")["net"].transform("std")).clip(-LIMIT, LIMIT)        # the old series is far noisier
    d["value"] = d["net"] - d.groupby("year")["net"].transform("mean")
    day = pd.to_datetime(d["year"].astype(str) + "-12-31")
    o = pd.read_csv(owners, dtype={"fid": str}, parse_dates=["start", "end"]).dropna(subset=["cik"])
    m = d.assign(day=day, known=pd.to_datetime((d["year"] + 1).astype(str) + READY)).merge(o, on="fid")
    m = m[(m["day"] >= m["start"]) & (m["day"] <= m["end"].fillna(pd.Timestamp("2100-01-01")))].drop_duplicates(["fid", "year", "cik"])
    documented = m[~m["route"].str.contains("|".join(GUESSED)) & (m["confidence"] != "low")]
    parts = []
    for name, rows in (("night_lights", m), ("night_lights_documented", documented)):
        g = rows.groupby(["cik", "known"]).agg(company=("company", "last"), value=("value", "mean")).reset_index()
        parts.append(g.assign(signal=name))
    out = pd.concat(parts, ignore_index=True).assign(sic="", valid_days=VALID).astype({"cik": "int64"})
    out[["cik", "company", "sic", "known", "signal", "value", "valid_days"]].to_parquet(target, index=False)
    print(out.groupby(["signal", out["known"].dt.year]).size().unstack(0).to_string())


if __name__ == "__main__":
    {"pictures": pictures, "measure": measure, "companies": companies}[sys.argv[1]](*sys.argv[2:])
