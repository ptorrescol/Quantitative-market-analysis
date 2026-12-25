"""The final exam: who may sit it, what keeps it sealed, and the complete job on simulated files."""
import json
import shutil
import zipfile

import numpy as np
import pandas as pd
import pytest
from test_calibration import write_published

from edgetest import batch, final, published, registry
from edgetest import fundamentals as fnd
from edgetest.batch import Batch, read_spec
from edgetest.config import REPO, Protocol, load_data_config
from edgetest.db import Database
from edgetest.factors import build_factors
from edgetest.panel import build_panel
from edgetest.portfolios import run_sort
from edgetest.seal import Seal, closed, find_registration
from edgetest.signals import add_beta_hedge, add_standard
from edgetest.stats import mean_test
from edgetest.synthetic import write_market

MONTHS = pd.date_range("1990-01-31", "2016-12-31", freq="ME")


def first_part(core=True, again=True, verdict="Open: passed so far, holdout still sealed", skipped=""):
    return Batch(pd.DataFrame({"id": ["H023"], "suggested_verdict": [verdict], "not_run": [skipped]}),
                 pd.DataFrame({"factor": ["MKT", "SMB"], "pass": [core, True]}),
                 pd.DataFrame({"id": ["H001", "H002"], "pass": ["rule changed", again]}), pd.DataFrame(),
                 {h: pd.Series(.01, MONTHS) for h in ("H017", "H023")}, 59)


HYP = {"H017": {"edge": "a", "judge": "later"}, "H023": {"edge": "b"}, "H018": {"edge": "c", "judge": "later"}}


def test_who_sits_the_exam():
    sits = lambda b: final.decide(b, HYP).set_index("id")["sits"].tolist()     # noqa: E731
    assert sits(first_part()) == [True, True, False]                          # H018 has no first result
    assert sits(first_part(verdict="Fragile")) == [True, False, False]
    assert not any(sits(first_part(core=False))) and not any(sits(first_part(again=False)))
    why = final.decide(first_part(skipped="Fama-MacBeth with controls"), HYP).set_index("id")["why"]["H023"]
    assert why.startswith("yes") and "not run: Fama-MacBeth with controls" in why


def test_same_before(protocol):
    r = np.random.default_rng(0)
    old = pd.Series(r.normal(0, .03, len(MONTHS)), MONTHS)
    new = old.copy()
    new.iloc[-1] = .5                                                         # December 2016 may differ
    assert final.same_before(old, new, protocol)[0]
    assert not final.same_before(old, new + .0002, protocol)[0]
    assert not final.same_before(old, new.drop(new.index[5]), protocol)[0]


def test_exam_stops_before_the_data_gets_thin(protocol):
    idx = pd.date_range("2014-12-31", "2025-12-31", freq="ME")
    p = pd.DataFrame({"ret_month": np.repeat(idx, 100), "fwd_ret_skip": .01, "x": 1.0})
    p.loc[np.tile(np.arange(100) < 50, len(idx)) & (p["ret_month"] >= "2025-03-01"), "x"] = np.nan
    end = final.last_good_month(p, "x", protocol)
    assert pd.Timestamp("2025-02-28") <= end <= pd.Timestamp("2025-04-30")
    p.loc[p["ret_month"] >= "2025-07-01", "fwd_ret_skip"] = np.nan
    assert final.last_good_month(p.assign(x=1.0), "x", protocol) == pd.Timestamp("2025-06-30")


@pytest.fixture(scope="module")
def world(tmp_path_factory, protocol):
    """Files up to 2025, published factors that match them, and a repository whose first batch comes out again."""
    root = tmp_path_factory.mktemp("full")
    light = Protocol({**protocol.raw, "tests": {**protocol["tests"], "permutations": 50, "bootstrap": 200},
                      "timing": {**protocol["timing"], "placebo": 200}}, "test")
    write_market(root / "data", seed=3, n_stocks=200, end="2025-12-31", overnight=.0008)
    cfg = load_data_config(root=root / "data")
    db = Database(cfg, Seal(None), protocol.date("history_start"))
    panel, _ = build_panel(db, protocol)
    statements = fnd.add_ratios(fnd.clean(fnd.load(db), protocol)[0])
    panel = add_standard(panel, statements, protocol)
    db.close()
    factors, deciles = build_factors(panel, statements)
    write_published(root / "published", factors.assign(STREV=-factors["STREV"]), deciles)      # its sign is flipped back there
    rf = published.factor_table(published.load(root / "published", Seal(None)))["RF"]
    p = add_beta_hedge(panel, rf)
    p = p[(p["ret_month"] >= "1990-01-01") & (p["ret_month"] < "2017-01-01")]
    rows = [{"id": h, "edge": "a", "variant": "primary", "sample": "s", "date": "d", "commit": "c", "notes": "",
             "t": f"{mean_test(run_sort(p, batch.make_specs(read_spec(find_registration(h)))[0]).ls)['t']:.2f}"} for h in batch.FIRST_BATCH]
    return root, light, cfg, rows


def run_all(world, name, ids, spoil=None, break_ids=()):
    root, light, cfg, rows = world
    out, repo = root / name / "out", root / name / "repo"
    (out / "_tmp").mkdir(parents=True)
    shutil.copytree(root / "published", out / "published")
    shutil.copytree(REPO / "hypotheses", repo / "hypotheses")
    (repo / "hypotheses" / "REGISTRY.md").write_text("# Registry\n")
    (repo / "hypotheses" / "UNSEAL_LOG.md").write_text("# Nothing opened yet in this copy\n")
    registry.add(rows, repo)
    opened = []

    def open_db(seal):
        opened.append(seal.is_open)
        return Database(cfg, seal, light.date("history_start"))

    specs = {h: read_spec(find_registration(h, repo)) for h in ids}
    b = batch.run(open_db(closed(light)), light, out, cfg, specs, repo=repo, workers=4)
    if spoil:
        spoil(b)
    table = final.run(open_db, light, out, cfg, specs, b, repo=repo, workers=4, break_ids=break_ids).set_index("id")["outcome"]
    return out, repo, b, table, opened


def test_full_job(world):
    out, repo, b, table, opened = run_all(world, "good", ["H017", "H019", "H020", "H022", "H023", "H035"])
    assert opened == [False, True]
    assert table["H022"].startswith("opened: Real")                           # planted: nights earn more
    assert table["H017"].startswith("opened: Not supported") and table["H019"].startswith("opened: ")
    assert table["H020"].startswith("sealed") and table["H023"].startswith("sealed")
    # The log holds exactly the edges that were opened, and nothing on later years exists for the others.
    log = {json.loads(x)["hypothesis"] for x in (out / "unseal_log.jsonl").read_text().splitlines()}
    assert log == {"H017", "H019", "H022"} == {f.name for f in (out / "final").iterdir() if f.is_dir()}
    # First part: nothing dated 2017 or later.
    for f in (out / "edges").rglob("series_*.csv"):
        assert pd.read_csv(f).iloc[:, 0].astype(str).max() < "2017", f
    # An idea judged on later years shows only those, and the mix does not show its parts.
    assert pd.read_csv(out / "final" / "H017" / "series_monthly.csv")["month"].min() >= "2017"
    assert list(pd.read_csv(out / "final" / "H019" / "series_monthly.csv")) == ["month", "ls"]
    assert not any("member" in f.name for f in (out / "final").rglob("*"))
    # Factor averages after 2016 belong to sealed edges and must not be written.
    assert "published_pct" not in (out / "final" / "factor_check_2017_onwards.csv").read_text()
    t = pd.read_csv(out / "final" / "all_trials_adjusted.csv")
    assert len(t) == 16 + 8 and set(t.loc[t["sample"] == "2017-latest", "id"]) == {"H017", "H019"}
    with zipfile.ZipFile(batch.pack(out, "p.zip", ["calibration", "edges", "final"])) as z:
        for n in z.namelist():
            if n.endswith(".csv"):
                assert "permno" not in z.read(n).decode().splitlines()[0], n


def test_nothing_opens_when_old_results_do_not_come_back(world):
    def spoil(b):
        b.recheck.loc[1, "pass"] = False
    out, _, _, table, opened = run_all(world, "bad", ["H017"], spoil, break_ids=("H023",))
    assert opened == [False] and table["H017"].startswith("sealed: the first batch")
    assert not (out / "unseal_log.jsonl").exists() and not (out / "final" / "H017").exists()
    assert not (out / "stress").exists()


def test_waiting_ideas_and_attempts_to_break(world):
    def spoil(b):                                                             # an edge with too little data has no t-statistic
        b.rows.append({**dict.fromkeys(registry.COLUMNS, "x"), "id": "H061", "t": "nan"})
    out, _, _, table, opened = run_all(world, "waiting", ["H018", "H019"], spoil, break_ids=("H023",))
    assert opened == [False, True] and table.str.startswith("opened: ").all()
    # They keep the limit they were registered with, although only two of the three are left.
    for h in ("H018", "H019"):
        assert json.loads((out / "final" / h / "numbers.json").read_text())["p_limit"] == pytest.approx(.05 / 3)
    assert len(pd.read_csv(out / "final" / "H019_parts_complete_until.csv")) == 16
    assert set(pd.read_csv(out / "final" / "coverage_by_year.csv")["signal"]) >= {"sue", "season"}
    a = pd.read_csv(out / "stress" / "H023" / "answers.csv")
    assert len(a) == 5 and not (out / "stress" / "H023" / "ERROR.txt").exists()
    s = pd.read_csv(out / "stress" / "H023" / "series_monthly.csv")
    assert s["month"].min() < "1990-03" and s["month"].max() > "2025-10"
    # The attempts to break H023 are not a second exam.
    assert "H023" not in (out / "unseal_log.jsonl").read_text() and not (out / "final" / "H023").exists()


def test_an_edge_that_changed_stays_sealed(world):
    def spoil(b):
        b.series["H017"] = b.series["H017"] + .001
    out, _, _, table, opened = run_all(world, "moved", ["H017"], spoil)
    assert opened == [False, True] and "did not come out the same" in table["H017"]
    assert not (out / "unseal_log.jsonl").exists() and not (out / "final" / "H017").exists()


def test_edges_from_outside_data_go_through_the_whole_job(world):
    def spoil(b):                                                             # as if four of them had passed 1990-2016
        assert b.card["id"].tolist() == ["H042", "H045", "H046", "H047", "H048", "H064"]
        b.card.loc[b.card["id"].isin(["H042", "H046", "H048", "H064"]), "suggested_verdict"] = "Open: passed so far, holdout still sealed"
    out, _, _, table, _ = run_all(world, "outside", ["H042", "H045", "H046", "H047", "H048", "H064"], spoil)
    assert all(table[h].startswith("opened: ") for h in ("H042", "H046", "H048", "H064"))
    assert table["H045"].startswith("sealed") and table["H047"].startswith("sealed")
    checks = pd.read_csv(out / "final" / "data_checks.csv")
    assert checks["same_1990_2016"].all() and (checks["months"] >= 100).all()
