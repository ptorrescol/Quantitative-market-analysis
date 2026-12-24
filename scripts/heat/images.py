"""Step 1: cut a small thermal picture around every factory out of every usable Landsat image.

    python scripts/heat/images.py tiles.parquet scenes.parquet chips/ [PATH ROW]

`tiles`: p, w (Landsat path and row), fid, lat, lon: which factory is looked for on which tile.
`scenes`: PRODUCT_ID, WRS_PATH, WRS_ROW: images of 1990 to 2021, Collection 1, tier 1, at most 30% cloud, from the public
Google bucket. Its index has no Landsat 5 image of 1997 and no Landsat 8 image of 2018, although the images are there, so
those were listed from the bucket itself. Images from 2022 on are looked up here, at the Microsoft Planetary Computer.

One picture is 67 x 67 points of 60 metres, in hundredths of a degree above the median of the 8 km around it. Comparing
with the surroundings takes out weather, season and most differences between satellites. Points under cloud are empty.
"""
import json
import os
import sys
import time
import urllib.request
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer
from rasterio.windows import Window

os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="4", GDAL_HTTP_RETRY_DELAY="1",
                  CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".TIF", GDAL_HTTP_MULTIPLEX="YES", GDAL_INGESTED_BYTES_AT_OPEN="32768")
GOOGLE = "https://storage.googleapis.com/gcp-public-data-landsat"
PLANETARY = "https://planetarycomputer.microsoft.com/api"
# thermal band, K1 and K2 (radiance to temperature), gain and offset (stored number to radiance)
OLD = {"LT05": ("_B6", 607.76, 1260.56, .055375, 1.18243), "LE07": ("_B6_VCID_1", 666.09, 1282.71, .067087, -.06709),
       "LC08": ("_B10", 774.8853, 1321.0789, 3.342e-4, .1)}
NEW = {"LC08": (774.8853, 1321.0789), "LC09": (799.0284, 1329.2405)}
HALF, MIDDLE, EMPTY = 133, slice(66, 200), -32768              # 30 m points: 8 km across, the middle 4 km are kept
MAX_CLOUD_MIDDLE, MAX_CLOUD, MAX_EMPTY_RING = .35, .5, .8


def clouded(qa: np.ndarray, new: bool) -> np.ndarray:
    """No data, cloud or cloud shadow."""
    if new:
        return ((qa & 1) | ((qa >> 3) & 1) | ((qa >> 4) & 1)) > 0
    return ((qa & 1) | ((qa >> 4) & 1) | (((qa >> 7) & 3) == 3)) > 0


def cut(qa_url: str, heat_url: str, plants: pd.DataFrame, k1: float, k2: float, gain: float, offset: float, new: bool) -> list[tuple]:
    """(plant number, median and spread of the surroundings, picture) for every factory that can be seen."""
    window = lambda i, j: Window(j - HALF, i - HALF, 2 * HALF, 2 * HALF)                  # noqa: E731
    seen, out = [], []
    with rasterio.open(qa_url) as r:
        xs, ys = Transformer.from_crs(4326, r.crs, always_xy=True).transform(plants["lon"].to_numpy(), plants["lat"].to_numpy())
        for n, (x, y) in enumerate(zip(xs, ys)):
            i, j = r.index(x, y)
            if min(i, j) < HALF or i + HALF > r.height or j + HALF > r.width:
                continue
            bad = clouded(r.read(1, window=window(i, j)).astype(int), new)
            if bad[MIDDLE, MIDDLE].mean() <= MAX_CLOUD_MIDDLE and bad.mean() <= MAX_CLOUD:
                seen.append((n, i, j, bad))
    if not seen:
        return out
    with rasterio.open(heat_url) as r:
        for n, i, j, bad in seen:
            v = r.read(1, window=window(i, j)).astype("f4")
            heat = k2 / np.log(k1 / np.maximum(gain * v + offset, .01) + 1)
            heat[bad | (v <= 0)] = np.nan
            ring = heat.copy()
            ring[MIDDLE, MIDDLE] = np.nan
            if np.isnan(ring).mean() > MAX_EMPTY_RING:
                continue
            middle = np.nanmedian(ring)
            picture = np.nanmean((heat[MIDDLE, MIDDLE] - middle).reshape(67, 2, 67, 2), axis=(1, 3))
            out.append((n, middle, np.nanstd(ring), np.where(np.isnan(picture), EMPTY, np.clip(picture * 100, -9000, 20000)).astype("i2")))
    return out


def ask(url: str, body: dict | None = None) -> dict:
    for wait in range(6):
        try:
            q = urllib.request.Request(url, json.dumps(body).encode() if body else None,
                                       {"content-type": "application/json", "user-agent": "research-client"})
            return json.load(urllib.request.urlopen(q, timeout=60))
        except OSError as exc:
            error = exc
            time.sleep(2 ** wait)
    raise error


def new_images(p: int, w: int) -> list[tuple[str, str, str]]:
    """(name, cloud file, thermal file) of every image from 2022 to 2025."""
    key = ask(f"{PLANETARY}/sas/v1/token/landsat-c2-l2")["token"]
    page = ask(f"{PLANETARY}/stac/v1/search", {
        "collections": ["landsat-c2-l2"], "limit": 500, "datetime": "2022-01-01/2025-12-31",
        "query": {"landsat:wrs_path": {"eq": f"{p:03d}"}, "landsat:wrs_row": {"eq": f"{w:03d}"}, "eo:cloud_cover": {"lte": 30},
                  "platform": {"in": ["landsat-8", "landsat-9"]}}})
    found = []
    while page["features"]:
        for f in page["features"]:
            if "L2SP" in f["id"] and f["id"].endswith("T1") and "trad" in f["assets"]:
                qa, heat = (f["assets"][a]["href"] for a in ("qa_pixel", "trad"))
                found.append((heat.split("/")[-2], f"/vsicurl/{qa}?{key}", f"/vsicurl/{heat}?{key}"))
        more = [x for x in page["links"] if x["rel"] == "next"]
        if not more:
            break
        page = ask(more[0]["href"], more[0].get("body"))
    return found


def one_image(job: tuple) -> tuple[str, list, str | None]:
    name, qa, heat, plants = job
    try:
        if qa:
            return name, cut(qa, heat, plants, *NEW[name[:4]], .001, 0, new=True), None
        band, *numbers = OLD[name[:4]]
        base = f"/vsicurl/{GOOGLE}/{name[:4]}/01/{name[10:13]}/{name[13:16]}/{name}/{name}"
        return name, cut(f"{base}_BQA.TIF", f"{base}{band}.TIF", plants, *numbers, new=False), None
    except Exception as exc:                          # a broken file costs one image, not the tile
        return name, [], repr(exc)[:100]


def one_tile(job: tuple) -> None:
    p, w, plants, old, folder = job
    target = Path(folder) / f"{p:03d}{w:03d}.npz"
    if target.exists():
        return
    jobs = [(name, None, None, plants) for name in old] + [(*x, plants) for x in new_images(p, w)]
    with ThreadPoolExecutor(32) as pool:
        done = list(pool.map(one_image, jobs))
    rows = [(name, *r) for name, found, _ in done for r in found]
    errors = [e for *_, e in done if e]
    part = target.with_suffix(".part.npz")
    np.savez_compressed(part, chip=np.stack([r[4] for r in rows]) if rows else np.zeros((0, 67, 67), "i2"),
                        n=np.array([r[1] for r in rows], int), pid=np.array([r[0] for r in rows], "U60"),
                        fid=np.array(list(plants["fid"]), "U20"))
    part.rename(target)
    print(p, w, f"factories {len(plants)}, images {len(jobs)}, pictures {len(rows)}, errors {len(errors)}", errors[:1], flush=True)


def main(tiles: str, scenes: str, folder: str, *only: str) -> None:
    t, s = pd.read_parquet(tiles), pd.read_parquet(scenes)
    Path(folder).mkdir(parents=True, exist_ok=True)
    names = s[s["PRODUCT_ID"].str[:4].isin(list(OLD))].groupby(["WRS_PATH", "WRS_ROW"])["PRODUCT_ID"].apply(list)
    jobs = [(int(p), int(w), g.reset_index(drop=True), names.get((p, w), []), folder) for (p, w), g in t.groupby(["p", "w"])]
    if only:
        jobs = [j for j in jobs if j[:2] == tuple(map(int, only))]
    with ProcessPoolExecutor() as pool:
        list(pool.map(one_tile, jobs))


if __name__ == "__main__":
    main(*sys.argv[1:])
