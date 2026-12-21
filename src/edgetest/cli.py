"""Command line: `python -m edgetest calibrate` and `python -m edgetest edge H001`."""
from __future__ import annotations

import argparse
import re
import time
from datetime import date
from pathlib import Path

import yaml

from . import calibrate, registry
from . import fundamentals as fnd
from .battery import run_battery, write_battery
from .config import load_data_config, load_protocol, provenance
from .db import Database
from .factors import build_factors
from .panel import build_panel
from .portfolios import SortSpec
from .seal import closed, find_registration, unseal
from .signals import add_standard


def read_spec(path: Path) -> dict:
    """The machine-readable block of a registration (```yaml ... ```)."""
    m = re.search(r"```yaml\n(.*?)```", path.read_text(encoding="utf-8"), re.S)
    if not m:
        raise SystemExit(f"{path.name} has no ```yaml block with the test specification")
    return yaml.safe_load(m[1])


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="edgetest")
    ap.add_argument("command", choices=["calibrate", "edge"])
    ap.add_argument("hypothesis", nargs="?", help="registered id, e.g. H001 (edge only)")
    ap.add_argument("--out", required=True, type=Path, help="private results folder")
    ap.add_argument("--data-root", help="overrides EDGETEST_DATA_ROOT")
    ap.add_argument("--open-holdout", action="store_true", help="final test; possible once per hypothesis")
    a = ap.parse_args(argv)
    t0 = time.time()
    protocol, data = load_protocol(), load_data_config(root=a.data_root)
    seal = closed(protocol)
    if a.command == "edge":
        spec_raw = read_spec(find_registration(a.hypothesis or ""))
        if a.open_holdout:
            seal = unseal(protocol, a.hypothesis, a.out)
    elif a.open_holdout:
        raise SystemExit("calibration never opens the holdout")
    tmp = a.out / "_tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    db = Database(data, seal, protocol.date("history_start"), temp_dir=str(tmp))
    if a.command == "calibrate":
        checks = calibrate.run(db, protocol, a.out / "calibration", a.out / "published", data)
        print(checks.to_string(index=False) if len(checks) else "no published returns to compare with")
    else:
        fields = {"signal", "direction", "n_bins", "weighting", "universe", "label"}
        make = lambda d: SortSpec(**{k: v for k, v in d.items() if k in fields})     # noqa: E731
        spec = make(spec_raw)
        variants = [make({**spec_raw, "label": "", **v}) for v in spec_raw.get("variants", [])]
        if len(variants) > 5:
            raise SystemExit("the protocol allows at most 5 variants")
        panel, _ = build_panel(db, protocol)
        st = fnd.add_ratios(fnd.clean(fnd.load(db), protocol)[0])
        panel = add_standard(panel, st, protocol)
        factors, _ = build_factors(panel, st)
        n = len(registry.read()) + 1 + len(variants)
        B = run_battery(panel, spec, protocol, factors=factors, variants=variants, n_trials=n, db=db,
                        prior_exposure=spec_raw.get("prior_exposure"), published_sample=spec_raw.get("published_sample"))
        meta = provenance(protocol, data, data_snapshot=db.snapshot, hypothesis=a.hypothesis, spec=spec_raw)
        sample = "with holdout" if seal.is_open else "to 2016"
        write_battery(B, a.out / a.hypothesis, meta, f"{a.hypothesis} {spec_raw.get('edge', spec.signal)}")
        ts = B.tables["variants"]["t"].tolist() if variants else [B.numbers["full"]["t"]]
        registry.add([{"id": a.hypothesis, "edge": spec_raw.get("edge", spec.signal), "sample": sample,
                       "variant": "primary" if i == 0 else variants[i - 1].label, "date": date.today(),
                       "commit": meta["commit"], "t": f"{t:.2f}", "notes": ""} for i, t in enumerate(ts)])
        print("suggested verdict:", B.verdict)
    db.close()
    print(f"EDGETEST FINISHED in {(time.time() - t0) / 60:.1f} minutes", flush=True)
