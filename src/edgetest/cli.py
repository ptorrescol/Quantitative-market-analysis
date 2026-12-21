"""Command line.

    python -m edgetest calibrate --out DIR            factor check only
    python -m edgetest batch --out DIR                factor check, then every registered edge
    python -m edgetest batch H003 H010 --out DIR      the same for some edges
    python -m edgetest holdout H003 H010 --out DIR    final exam: opens 2017+ once for each edge
"""
from __future__ import annotations

import argparse
import re
import time
from pathlib import Path

import yaml

from . import batch, calibrate
from .config import REPO, load_data_config, load_protocol
from .db import Database
from .seal import closed, find_registration, unseal


def read_spec(path: Path) -> dict:
    """The machine-readable block of a registration (```yaml ... ```)."""
    m = re.search(r"```yaml\n(.*?)```", path.read_text(encoding="utf-8"), re.S)
    if not m:
        raise SystemExit(f"{path.name} has no ```yaml block with the test specification")
    return yaml.safe_load(m[1])


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="edgetest", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["calibrate", "batch", "holdout"])
    ap.add_argument("hypotheses", nargs="*", help="registered ids; batch without ids runs all of them")
    ap.add_argument("--out", required=True, type=Path, help="private results folder")
    ap.add_argument("--data-root", help="overrides EDGETEST_DATA_ROOT")
    ap.add_argument("--workers", type=int)
    a = ap.parse_args(argv)
    t0 = time.time()
    protocol, data, out = load_protocol(), load_data_config(root=a.data_root), a.out.resolve()
    ids = a.hypotheses or ([f.name[:4] for f in sorted((REPO / "hypotheses").glob("H[0-9][0-9][0-9]-*.md"))]
                           if a.command == "batch" else [])
    if a.command != "calibrate" and not ids:
        raise SystemExit("no registered hypothesis to run")
    specs = {h: read_spec(find_registration(h)) for h in ids}
    seal = closed(protocol)
    if a.command == "holdout":
        for raw in specs.values():
            batch.make_specs(raw)
        for h in ids:
            seal = unseal(protocol, h, out)
        out = out / "holdout"
    (out / "_tmp").mkdir(parents=True, exist_ok=True)
    batch.fresh(out)
    db = Database(data, seal, protocol.date("history_start"), temp_dir=str(out / "_tmp"))
    folders = ["calibration"]
    try:
        if a.command == "calibrate":
            print(calibrate.run(db, protocol, out / "calibration", out / "published", data).checks.to_string(index=False))
        else:
            folders.append("edges")
            card = batch.run(db, protocol, out, data, specs, workers=a.workers)
            print(card.to_string(index=False) if len(card) else "no edge was tested", flush=True)
    finally:                                      # whatever happens, keep what was produced
        target = batch.pack(out, f"{a.command}_pack.zip", [f for f in folders if (out / f).exists()])
        print(f"RESULT: {target}", flush=True)
    print(f"EDGETEST FINISHED in {(time.time() - t0) / 60:.1f} minutes", flush=True)


if __name__ == "__main__":
    main()
