"""The complete job, as it runs on the cluster, on simulated files."""
import os
import shutil
import signal
import time
import zipfile
from pathlib import Path

import pandas as pd
import pytest
from test_calibration import write_published

from edgetest import batch
from edgetest.batch import read_spec
from edgetest.config import REPO, Protocol, load_data_config
from edgetest.db import Database
from edgetest.factors import build_factors
from edgetest.seal import closed, find_registration
from edgetest.signals import add_beta_hedge

FILES = sorted((REPO / "hypotheses").glob("H[0-9][0-9][0-9]-*.md"))


def test_every_registration_can_run(market):
    panel = add_beta_hedge(market.panel, pd.Series(0.0, pd.date_range("1984-01-31", "2017-01-31", freq="ME")))
    for f in FILES:
        raw = read_spec(f)
        batch.validate(raw)
        if batch.kind(raw) != "stocks":
            continue
        spec, variants = batch.make_specs(raw)
        rare = raw.get("coverage") or raw["signal"] == "research"          # signals that only some stocks can have
        for s in [spec, *variants]:
            assert s.signal in panel and s.ret in panel, f.name
            few = rare or s.signal in ("rewrite_fresh", "echo_missing")    # three months of the year; half of the stocks
            assert panel.loc[panel["month"] >= "1990-01-01", s.signal].notna().mean() > (.004 if few else .3), (f.name, s.signal)
        assert raw.get("coverage", "size") in panel


def test_gate():
    c = pd.DataFrame({"factor": ["MKT", "SMB", "HML"], "pass": [True, True, False]})
    assert batch.gate(c, []) == [] and batch.gate(c, ["HML"]) == ["HML"]
    assert batch.gate(c, ["MOM"]) == ["MOM"]                             # not compared counts as not passed
    assert batch.gate(pd.DataFrame(), []) == ["MKT", "SMB"]


def test_bad_registrations_are_refused():
    with pytest.raises(ValueError):
        batch.make_specs({"signal": "mom", "directon": -1})
    with pytest.raises(ValueError):
        batch.make_specs({"signal": "mom", "variants": [{"weighting": "ew"}]})
    for bad in ({"edge": "x", "kind": "timing", "strategy": "tuesday", "index": "nasdaq"}, {"edge": "x", "signal": "mom", "judge": "now"},
                {"edge": "x", "kind": "mix", "family": {}}):
        with pytest.raises(ValueError):
            batch.validate(bad)


def test_whole_job(market, protocol, tmp_path, monkeypatch):
    light = Protocol({**protocol.raw, "tests": {**protocol["tests"], "permutations": 50, "bootstrap": 200}}, "test")
    repo = tmp_path / "repo"
    shutil.copytree(REPO / "hypotheses", repo / "hypotheses")
    (repo / "hypotheses" / "REGISTRY.md").write_text("# Registry\n")
    out = tmp_path / "out"
    (out / "_tmp").mkdir(parents=True)
    write_published(out / "published", *build_factors(market.panel, market.statements))      # reversal has the wrong sign
    db = Database(load_data_config(root=market.root), closed(protocol), protocol.date("history_start"))
    chosen = {f.name[:4]: read_spec(f) for f in FILES if f.name[:4] in ("H001", "H005", "H010", "H011", "H040", "H041")}
    chosen["H099"] = {"edge": "broken", "signal": "mom", "own_factor": "MOM", "published_sample": ["bad", "date"]}
    chosen["H098"] = {"edge": "broken daily data", "signal": "size"}
    real = batch.daily_results

    def daily_results(db, panel, spec, start):
        if spec.signal == "size":
            raise RuntimeError("no daily data")
        return real(db, panel, spec, start)

    monkeypatch.setattr(batch, "daily_results", daily_results)
    card = batch.run(db, light, out, load_data_config(root="x"), chosen, repo=repo, workers=2).card
    assert card["id"].tolist() == ["H001", "H010", "H011", "H040"]
    text = (out / "edges" / "SCORECARD.md").read_text()
    assert "no returns used: " in text and (out / "edges" / "H041" / "sales.csv").exists() and (out / "edges" / "H041" / "SUMMARY.md").exists()
    assert "not run: STREV missed" in text and not (out / "edges" / "H005").exists()
    assert text.count("ERROR") == 2 and (out / "edges" / "H099_error.txt").exists()
    assert "no daily data" in (out / "edges" / "H098_error.txt").read_text()
    assert len(pd.read_csv(out / "edges" / "registry_rows.csv")) == 2 + 3 + 2 + 3 + 1                         # primaries and variants, all counted
    s = pd.read_csv(out / "edges" / "H010" / "series_monthly.csv")
    assert s["month"].min() >= "1990-01" and s["month"].max() < "2017"
    assert pd.read_csv(out / "edges" / "H010" / "series_daily.csv")["date"].max() < "2017"
    assert "Q4" in (out / "edges" / "H010" / "alphas.csv").read_text()

    with zipfile.ZipFile(batch.pack(out, "p.zip", ["calibration", "edges"])) as z:
        for n in z.namelist():                                           # no stock-level data leaves the cluster
            if n.endswith(".csv"):
                assert "permno" not in z.read(n).decode().splitlines()[0]
    batch.fresh(out)
    assert (out / "previous_1" / "edges").exists() and not (out / "edges").exists()


def killed_once(hyp, raw, files, *rest, **more):
    """Stands in for a full test: the second edge is killed the first time, as when memory runs out."""
    mark = Path(files["window"]).with_suffix(".seen")
    if hyp == "H046" and not mark.exists():
        mark.touch()
        os.kill(os.getpid(), signal.SIGKILL)
    time.sleep(.5)
    return {"hyp": hyp}


def test_a_killed_worker_costs_no_edge(protocol, tmp_path, monkeypatch):
    monkeypatch.setattr(batch, "_one", killed_once)
    monkeypatch.setattr(batch, "daily_results", lambda *a: (None, pd.DataFrame({"a": [1]})))
    specs = {h: read_spec(find_registration(h)) for h in ("H045", "H046", "H047")}
    results, failed = batch.run_edges(None, pd.DataFrame({"ret_month": [1]}), pd.DataFrame({"a": [1]}), {h: {} for h in specs}, specs, protocol,
                                      tmp_path, tmp_path, {}, 5, 2, close=False)
    assert sorted(r["hyp"] for r in results) == sorted(specs) and not failed
