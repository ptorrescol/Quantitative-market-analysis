"""Counting trials: reading hypotheses/REGISTRY.md and adjusting across all of them."""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
from scipy import stats as sps

from .config import REPO
from .stats import bhy, holm

COLUMNS = ["id", "edge", "variant", "sample", "date", "commit", "t", "notes"]


def read(repo: Path = REPO) -> pd.DataFrame:
    rows = []
    for line in (repo / "hypotheses" / "REGISTRY.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if re.fullmatch(r"H\d{3}", cells[0]) and len(cells) == len(COLUMNS):
            rows.append(cells)
    d = pd.DataFrame(rows, columns=COLUMNS)
    d["t"] = pd.to_numeric(d["t"], errors="coerce")
    return d


def add(rows: list[dict], repo: Path = REPO) -> None:
    with open(repo / "hypotheses" / "REGISTRY.md", "a", encoding="utf-8") as fh:
        for r in rows:
            fh.write("| " + " | ".join(str(r[c]).replace("|", "/") for c in COLUMNS) + " |\n")


def adjusted(d: pd.DataFrame) -> pd.DataFrame:
    """Holm and Benjamini-Hochberg-Yekutieli p-values across every trial ever run."""
    d = d.copy()
    d["p"] = 2 * sps.norm.sf(d["t"].abs().fillna(0))            # a trial without enough data for a t-statistic still counts
    d["p_holm"], d["p_bhy"] = holm(d["p"]), bhy(d["p"])
    return d
