"""Published factor and portfolio returns from Kenneth French's data library."""
from __future__ import annotations

import io
import re
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from .seal import Seal

BASE = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
FILES = {
    "factors5": "F-F_Research_Data_5_Factors_2x3_CSV.zip",
    "mom": "F-F_Momentum_Factor_CSV.zip",
    "strev": "F-F_ST_Reversal_Factor_CSV.zip",
    "dec_me": "Portfolios_Formed_on_ME_CSV.zip",
    "dec_bm": "Portfolios_Formed_on_BE-ME_CSV.zip",
    "dec_op": "Portfolios_Formed_on_OP_CSV.zip",
    "dec_inv": "Portfolios_Formed_on_INV_CSV.zip",
    "dec_mom": "10_Portfolios_Prior_12_2_CSV.zip",
    "dec_rev": "10_Portfolios_Prior_1_0_CSV.zip",
}


def fetch(folder: Path) -> list[str]:
    """Download what is not in `folder` yet. Returns the files that could not be fetched."""
    folder.mkdir(parents=True, exist_ok=True)
    failed = []
    for name in FILES.values():
        target = folder / name
        if target.exists() and zipfile.is_zipfile(target):
            continue
        try:
            req = urllib.request.Request(BASE + name, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            zipfile.ZipFile(io.BytesIO(data)).testzip()
            target.write_bytes(data)
        except Exception as exc:                    # network errors come in many types
            print(f"could not download {name}: {exc}", flush=True)
            failed.append(name)
    return failed


def parse(text: str) -> pd.DataFrame:
    """First monthly table of a data-library CSV (value-weighted in every file used here), in decimals."""
    lines = text.splitlines()
    row = re.compile(r"^\s*\d{6}\s*,")
    first = next(i for i, x in enumerate(lines) if row.match(x))
    head = next(x for x in reversed(lines[:first]) if x.strip().startswith(","))
    title = " ".join(lines[:first]).lower()
    if "equal weight" in title and "value weight" not in title:
        raise ValueError("first table is not value-weighted")
    body = []
    for x in lines[first:]:
        if not row.match(x):
            break
        body.append([c.strip() for c in x.split(",")])
    cols = [c.strip() for c in head.split(",")][1:]
    d = pd.DataFrame([r[1:len(cols) + 1] for r in body], columns=cols).astype(float)
    d.index = pd.to_datetime([r[0] for r in body], format="%Y%m") + pd.offsets.MonthEnd(0)
    return d.mask(d <= -99) / 100


def load(folder: Path, seal: Seal) -> dict[str, pd.DataFrame]:
    """All available files, cut at the seal."""
    out = {}
    for key, name in FILES.items():
        path = Path(folder) / name
        if not path.exists():
            continue
        with zipfile.ZipFile(path) as z:
            member = next(n for n in z.namelist() if n.lower().endswith((".csv", ".txt")))
            text = z.read(member).decode("latin-1")
        try:
            d = parse(text)
        except (StopIteration, ValueError) as exc:
            print(f"could not read {name} ({exc!r}); it starts with:\n{text[:1500]}", flush=True)
            continue
        if not seal.is_open:
            d = d[d.index < seal.cutoff]
        if key.startswith("dec_"):
            d = d.iloc[:, -10:].set_axis(range(1, 11), axis=1)
        out[key] = d
    return out


def factor_table(pub: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Published factors with our names. MKT is the total market return, not the excess return."""
    f = pub["factors5"]
    out = f[["SMB", "HML", "RMW", "CMA", "RF"]].copy()
    out["MKT"] = f["Mkt-RF"] + f["RF"]
    for key, name in (("mom", "MOM"), ("strev", "STREV")):
        out[name] = pub[key].iloc[:, 0] if key in pub else np.nan
    return out
