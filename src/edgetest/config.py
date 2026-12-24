"""Configuration files, their hashes, and the provenance stamp of a run."""
from __future__ import annotations

import hashlib
import os
import platform
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import yaml

REPO = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Protocol:
    raw: dict
    sha: str

    def __getitem__(self, key):
        return self.raw[key]

    def date(self, key: str) -> pd.Timestamp:
        return pd.Timestamp(self.raw["sample"][key])

    def splits(self) -> dict[str, tuple[pd.Timestamp, pd.Timestamp]]:
        """Return-month windows, as [start, end) pairs."""
        far = pd.Timestamp("2262-01-01")
        s, v, h = (self.date(k) for k in ("start", "validation_start", "holdout_start"))
        return {"development": (s, v), "validation": (v, h), "holdout": (h, far), "full": (s, far)}


def _read(path) -> tuple[dict, str]:
    text = Path(path).read_text(encoding="utf-8")
    return yaml.safe_load(text), hashlib.sha256(text.encode()).hexdigest()[:12]


def load_protocol(path=None) -> Protocol:
    raw, sha = _read(path or REPO / "configs" / "protocol.yaml")
    return Protocol(raw, sha)


def load_data_config(path=None, root=None) -> dict:
    raw, sha = _read(path or REPO / "configs" / "data.yaml")
    root = str(root) if root else os.path.expandvars(raw["root"])
    if "$" in root:
        raise RuntimeError("Set EDGETEST_DATA_ROOT to the folder that holds the data.")
    raw["root"], raw["sha"] = root, sha
    for src in raw["sources"].values():             # outside data: its own folder, or extra/ inside the data folder
        if "root" in src:
            own = os.path.expandvars(src["root"])
            src["root"] = own if own and "$" not in own else f"{root.rstrip('/')}/extra"
    return raw


def code_version() -> str:
    """Git commit of the code; a COMMIT file replaces it in exported copies."""
    stamp = REPO / "COMMIT"
    if stamp.exists():
        return stamp.read_text().strip()
    try:
        out = subprocess.run(["git", "-C", str(REPO), "describe", "--always", "--dirty", "--abbrev=12"],
                             capture_output=True, text=True, check=True)
        return out.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def provenance(protocol: Protocol, data_cfg: dict | None = None, **extra) -> dict:
    import duckdb
    import numpy
    return {
        "run_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "commit": code_version(),
        "protocol_sha": protocol.sha,
        "data_config_sha": (data_cfg or {}).get("sha"),
        "seed": protocol["tests"]["seed"],
        "python": platform.python_version(),
        "numpy": numpy.__version__, "pandas": pd.__version__, "duckdb": duckdb.__version__,
        "slurm_job": os.environ.get("SLURM_JOB_ID"),
        **extra,
    }
