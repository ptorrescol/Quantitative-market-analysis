"""Command line.

    python -m edgetest calibrate --out DIR            factor check only
    python -m edgetest batch H017 H020 --out DIR      factor check, then these edges on 1990-2016
    python -m edgetest full H017 H020 --out DIR       the same, then the final exam on 2017 onwards for
                                                      the edges that earned it (once per edge, protocol 5.8)
"""
from __future__ import annotations

import argparse
import time
import traceback
from pathlib import Path

from . import batch, calibrate, final, registry
from .batch import read_spec
from .config import REPO, load_data_config, load_protocol
from .db import Database
from .seal import closed, find_registration, opened


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="edgetest", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["calibrate", "batch", "full"])
    ap.add_argument("hypotheses", nargs="*", help="registered ids")
    ap.add_argument("--out", required=True, type=Path, help="private results folder")
    ap.add_argument("--data-root", help="overrides EDGETEST_DATA_ROOT")
    ap.add_argument("--workers", type=int)
    ap.add_argument("--break", dest="break_ids", nargs="*", default=[], metavar="ID",
                    help="with full: try to break these edges, whose final exam was already taken (docs/STRESS_TESTS.md)")
    a = ap.parse_args(argv)
    t0 = time.time()
    protocol, data, out = load_protocol(), load_data_config(root=a.data_root), a.out.resolve()
    ids = list(dict.fromkeys(a.hypotheses))
    if a.command != "calibrate" and not ids:
        raise SystemExit("name the registered hypotheses to run")
    specs = {h: read_spec(find_registration(h)) for h in ids}
    done = set(registry.read()["id"]) & set(ids)
    if done:
        raise SystemExit(f"already tested, a second run would not count as evidence: {', '.join(sorted(done))}")
    for raw in specs.values():
        batch.validate(raw)
    spent = opened()
    if set(a.break_ids) - spent:
        raise SystemExit(f"only for edges whose final exam was taken: {', '.join(sorted(set(a.break_ids) - spent))}")
    (out / "_tmp").mkdir(parents=True, exist_ok=True)
    batch.fresh(out)
    open_db = lambda seal: Database(data, seal, protocol.date("history_start"), temp_dir=str(out / "_tmp"))    # noqa: E731
    db = open_db(closed(protocol))
    folders = ["calibration"]
    try:
        if a.command == "calibrate":
            print(calibrate.run(db, protocol, out / "calibration", out / "published", data).checks.to_string(index=False))
        else:
            folders += ["edges", "final", "stress"]
            b = batch.run(db, protocol, out, data, specs, workers=a.workers)
            print(b.card.to_string(index=False) if len(b.card) else "no edge was tested", flush=True)
            if a.command == "full":
                try:
                    table = final.run(open_db, protocol, out, data, specs, b, workers=a.workers, break_ids=tuple(a.break_ids))
                    print(table.to_string(index=False), flush=True)
                except Exception:                 # the first part is finished and must be kept
                    (out / "final").mkdir(exist_ok=True)
                    (out / "final" / "ERROR.txt").write_text(traceback.format_exc())
                    print("FINAL EXAM STOPPED:\n" + traceback.format_exc(), flush=True)
    finally:                                      # whatever happens, keep what was produced
        target = batch.pack(out, f"{a.command}_pack.zip", [f for f in folders if (out / f).exists()])
        print(f"RESULT: {target}", flush=True)
    print(f"EDGETEST FINISHED in {(time.time() - t0) / 60:.1f} minutes", flush=True)


if __name__ == "__main__":
    main()
