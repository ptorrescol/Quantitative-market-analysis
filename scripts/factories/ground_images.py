"""Step 1 of the construction signal: how green was the ground around every factory in every summer?

    python scripts/factories/ground_images.py tiles.parquet scenes.parquet chips/          1984 to 2021, public Google bucket
    python scripts/factories/ground_images.py tiles.parquet new recent/                    2018 to 2025, Microsoft Planetary Computer

`tiles`: p, w (Landsat path and row), fid, lat, lon. `scenes`: PRODUCT_ID, WRS_PATH, WRS_ROW, y: the three least cloudy images of
June to September per tile and year. Per factory and summer this keeps the highest greenness (NDVI, in hundredths) of every
30 m point in a square of 2 km. A crop or a lawn is green at some time in a summer; a roof, a car park or a building site never is.
"""
import json
import os
import re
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

os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="4", GDAL_HTTP_RETRY_DELAY="1", GDAL_CACHEMAX="100",
                  CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".TIF", GDAL_HTTP_MULTIPLEX="YES", GDAL_INGESTED_BYTES_AT_OPEN="32768")
GOOGLE = "https://storage.googleapis.com/gcp-public-data-landsat"
PLANETARY = "https://planetarycomputer.microsoft.com/api"
RED_AND_INFRARED = {"LT05": (3, 4), "LE07": (3, 4), "LC08": (4, 5)}
HALF, EMPTY, AT_ONCE, MAX_CLOUD = 33, -128, 250, .6
RECENT = range(2018, 2026)


def ask(url: str, body: dict | None = None):
    for wait in range(6):
        try:
            q = urllib.request.Request(url, json.dumps(body).encode() if body else None,
                                       {"content-type": "application/json", "user-agent": "research-client"})
            text = urllib.request.urlopen(q, timeout=60).read().decode()
            return text if url.endswith(".txt") else json.loads(text)
        except OSError as exc:
            error = exc
            time.sleep(2 ** wait)
    raise error


def clouded(qa: np.ndarray, new: bool) -> np.ndarray:
    if new:
        return ((qa & 1) | ((qa >> 3) & 1) | ((qa >> 4) & 1)) > 0
    return ((qa & 1) | ((qa >> 4) & 1) | (((qa >> 7) & 3) == 3)) > 0


def greenness(files: tuple[str, str, str], scale: list[tuple[float, float]], plants: pd.DataFrame, new: bool) -> dict[int, np.ndarray]:
    """Plant number to picture. `files`: cloud mask, red, infrared. `scale`: gain and offset to reflectance."""
    window = lambda i, j: Window(j - HALF, i - HALF, 2 * HALF + 1, 2 * HALF + 1)              # noqa: E731
    seen, bands = [], []
    with rasterio.open(files[0]) as r:
        xs, ys = Transformer.from_crs(4326, r.crs, always_xy=True).transform(plants["lon"].to_numpy(), plants["lat"].to_numpy())
        for n, (x, y) in enumerate(zip(xs, ys)):
            i, j = r.index(x, y)
            if min(i, j) < HALF or i + HALF >= r.height or j + HALF >= r.width:
                continue
            bad = clouded(r.read(1, window=window(i, j)).astype(int), new)
            if bad.mean() < MAX_CLOUD:
                seen.append((n, i, j, bad))
    for file, (gain, offset) in zip(files[1:], scale):
        with rasterio.open(file) as r:
            bands.append([np.asarray(r.read(1, window=window(i, j)) * gain + offset, "f4") for _, i, j, _ in seen])
    out = {}
    for (n, _, _, bad), red, infrared in zip(seen, *bands):
        if new:
            red, infrared = np.maximum(red, 0), np.maximum(infrared, 0)
        g = (infrared - red) / np.maximum(infrared + red, .01)
        g[bad] = np.nan
        out[n] = np.where(np.isnan(g), EMPTY, np.clip(g * 100, -100, 100)).astype("i1")
    return out


def old_image(name: str, plants: pd.DataFrame) -> dict[int, np.ndarray]:
    base = f"{GOOGLE}/{name[:4]}/01/{name[10:13]}/{name[13:16]}/{name}/{name}"
    try:
        notes, bands = ask(base + "_MTL.txt"), RED_AND_INFRARED[name[:4]]
        value = lambda key, b: float(re.search(rf"{key}_BAND_{b} = (\S+)", notes)[1])                # noqa: E731
        files = tuple(f"/vsicurl/{base}_{b}.TIF" for b in ("BQA", *(f"B{b}" for b in bands)))
        return greenness(files, [(value("REFLECTANCE_MULT", b), value("REFLECTANCE_ADD", b)) for b in bands], plants, new=False)
    except Exception as exc:                          # a broken file costs one image, not the tile
        print("left out", name, repr(exc)[:100], flush=True)
        return {}


def new_image(assets: dict, key: str, plants: pd.DataFrame) -> dict[int, np.ndarray]:
    try:
        files = tuple(f"/vsicurl/{assets[a]['href']}?{key}" for a in ("qa_pixel", "red", "nir08"))
        return greenness(files, [(2.75e-5, -.2)] * 2, plants, new=True)
    except Exception as exc:
        print("left out", assets["red"]["href"][-60:], repr(exc)[:100], flush=True)
        return {}


def clearest(p: int, w: int, year: int) -> list[dict]:
    found = ask(f"{PLANETARY}/stac/v1/search", {
        "collections": ["landsat-c2-l2"], "limit": 100, "datetime": f"{year}-06-01/{year}-09-30",
        "query": {"landsat:wrs_path": {"eq": f"{p:03d}"}, "landsat:wrs_row": {"eq": f"{w:03d}"}, "eo:cloud_cover": {"lte": 50},
                  "platform": {"in": ["landsat-8", "landsat-9"]}}})["features"]
    found = [f for f in found if f["id"].endswith("T1") and "red" in f["assets"]]
    return [f["assets"] for f in sorted(found, key=lambda f: f["properties"]["eo:cloud_cover"])[:3]]


def one_tile(job: tuple) -> None:
    p, w, part, plants, scenes, folder = job
    target = Path(folder) / f"{p:03d}{w:03d}_{part}.npz"
    if target.exists():
        return
    with ThreadPoolExecutor(16) as pool:
        if scenes is None:
            key = ask(f"{PLANETARY}/sas/v1/token/landsat-c2-l2")["token"]
            wait = {y: [pool.submit(new_image, a, key, plants) for a in clearest(p, w, y)] for y in RECENT}
        else:
            wait = {y: [pool.submit(old_image, name, plants) for name in g] for y, g in scenes.groupby("y")["PRODUCT_ID"]}
        rows = []
        for year, images in wait.items():
            images = [x.result() for x in images]
            for n in range(len(plants)):
                seen = [x[n] for x in images if n in x]
                if seen:
                    rows.append((n, year, np.max(seen, axis=0)))
    if rows:
        part_file = target.with_suffix(".part.npz")
        np.savez_compressed(part_file, n=np.array([r[0] for r in rows]), y=np.array([r[1] for r in rows]), nd=np.stack([r[2] for r in rows]),
                            fid=np.array(list(plants["fid"]), "U20"))
        part_file.rename(target)
    print(p, w, f"factories {len(plants)}, summers {len(rows)}", flush=True)


def main(tiles: str, scenes: str, folder: str) -> None:
    t, jobs = pd.read_parquet(tiles), []
    s = None if scenes == "new" else pd.read_parquet(scenes)
    Path(folder).mkdir(parents=True, exist_ok=True)
    for (p, w), g in t.groupby(["p", "w"]):
        mine = None if s is None else s[(s["WRS_PATH"] == p) & (s["WRS_ROW"] == w)]
        jobs += [(int(p), int(w), i // AT_ONCE, g[i:i + AT_ONCE].reset_index(drop=True), mine, folder) for i in range(0, len(g), AT_ONCE)]
    with ProcessPoolExecutor() as pool:
        list(pool.map(one_tile, jobs))


if __name__ == "__main__":
    main(*sys.argv[1:])
