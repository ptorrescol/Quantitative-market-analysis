"""False alarms, planted edges, and the once-only holdout."""
import numpy as np
import pandas as pd
import pytest

from edgetest import registry
from edgetest.batch import summary
from edgetest.battery import concentration, run_battery, write_battery
from edgetest.config import Protocol
from edgetest.portfolios import SortSpec, run_sort
from edgetest.seal import SealError, unseal
from edgetest.stats import mean_test
from edgetest.synthetic import simulate_panel


def test_false_positive_rate_is_five_percent(protocol):
    p = np.array([mean_test(run_sort(simulate_panel(protocol, s, 150, months=240), SortSpec("signal")).ls)["p"]
                  for s in range(400)])
    print("rejections at 5%:", (p < .05).mean())
    assert .025 <= (p < .05).mean() <= .08          # 400 draws: two standard errors is about 2.2 points
    assert (p < .5).mean() == pytest.approx(.5, abs=.08)


def test_planted_edge_size_is_right(protocol):
    # Top and bottom tenth of a normal are 1.755 from the centre: gap = 2 * 1.755 * premium.
    got = [run_sort(simulate_panel(protocol, s, 1000, months=120, premium=.004), SortSpec("signal", weighting="ew")).ls.mean()
           for s in range(20)]
    assert np.mean(got) == pytest.approx(2 * 1.755 * .004, rel=.08)


@pytest.fixture(scope="module")
def light(protocol):
    raw = {**protocol.raw, "tests": {**protocol["tests"], "permutations": 200, "bootstrap": 500}}
    return Protocol(raw, "test")


def with_controls(p):
    r = np.random.default_rng(9)
    return p.assign(size=np.log(p["me"]), bm=r.standard_normal(len(p)), mom=r.standard_normal(len(p)))


def fake_factors(p):
    r = np.random.default_rng(3)
    idx = pd.DatetimeIndex(sorted(p["ret_month"].unique()))
    f = pd.DataFrame(r.normal(0, .03, (len(idx), 6)), idx, ["MKT", "SMB", "HML", "RMW", "CMA", "MOM"])
    f["MKT"] = p.groupby("ret_month")["fwd_ret"].mean()
    return f


def test_battery_on_a_real_edge_and_on_noise(light, tmp_path):
    good = with_controls(simulate_panel(light, 1, 400, "1989-12", 324, premium=.006))
    v = [SortSpec("signal", n_bins=5, label="quintiles"), SortSpec("signal", weighting="ew", label="equal weight")]
    B = run_battery(good, SortSpec("signal"), light, factors=fake_factors(good), variants=v, n_trials=5)
    bad = [c for c in B.checks if c["result"] == "FAIL"]
    assert not bad, bad
    assert B.verdict.startswith("Open: passed so far")
    write_battery(B, tmp_path / "good", {"commit": "x"}, "Planted edge")
    assert "Suggested verdict" in (tmp_path / "good" / "SUMMARY.md").read_text()

    noise = with_controls(simulate_panel(light, 2, 400, "1989-12", 324))
    assert run_battery(noise, SortSpec("signal"), light, factors=fake_factors(noise)).verdict == "False"


def test_edge_that_stops_working_is_called_decayed(light):
    p = with_controls(simulate_panel(light, 4, 400, "1989-12", 324, premium=.006))
    late = p["ret_month"] >= "2010-01-01"
    quiet = simulate_panel(light, 4, 400, "1989-12", 324)
    for c in ("fwd_ret", "fwd_ret_skip"):
        p.loc[late, c] = quiet.loc[late, c]
    assert run_battery(p, SortSpec("signal"), light, factors=fake_factors(p)).verdict == "Decayed"


def test_edge_that_is_a_known_factor_is_called_subsumed(light):
    p = with_controls(simulate_panel(light, 5, 400, "1989-12", 324, premium=.006))
    p["mom"], p["signal"] = p["signal"], p["signal"] + .3 * np.random.default_rng(1).standard_normal(len(p))
    f = fake_factors(p)
    f["MOM"] = run_sort(p, SortSpec("mom", n_bins=5)).ls
    assert run_battery(p, SortSpec("signal"), light, factors=f).verdict == "Subsumed"


def test_partly_seen_edge_cannot_be_called_real(light):
    p = with_controls(simulate_panel(light, 1, 400, "1989-12", 432, premium=.006))
    f = fake_factors(p)
    assert run_battery(p, SortSpec("signal"), light, factors=f).verdict.startswith("Real")
    seen = run_battery(p, SortSpec("signal"), light, factors=f, prior_exposure="calendar")
    assert "needs new data" in seen.verdict


def test_idea_from_earlier_results_is_judged_only_on_later_years(light):
    """The first years are made perfect for the noise panel. They must not help it."""
    def verdict(seed, premium):
        p = with_controls(simulate_panel(light, seed, 400, "1989-12", 432, premium=premium))
        early = p["ret_month"] < "2017-01-01"
        p.loc[early, ["fwd_ret", "fwd_ret_skip"]] += .02 * p.loc[early, ["signal"]].to_numpy()
        B = run_battery(p, SortSpec("signal"), light, factors=fake_factors(p), confirm={"earlier_mean": .015, "tests": 3})
        assert B.series["monthly"]["month"].min() == pd.Timestamp("2017-01-31")
        judged = {c["check"] for c in B.checks if c["result"] in ("pass", "FAIL")}
        assert len(judged) == 7, judged
        return B.verdict
    good = [verdict(s, .008) for s in range(3)]
    assert all(v.startswith("Supported") for v in good), good
    assert [verdict(s, 0) for s in range(3, 6)] == ["Not supported by new years"] * 3


def test_too_little_data_is_not_called_false(light):
    p = with_controls(simulate_panel(light, 2, 400, "1989-12", 324))
    p.loc[p["month"] < "2003-01-01", "signal"] = np.nan
    assert run_battery(p, SortSpec("signal"), light, factors=fake_factors(p)).verdict.startswith("Not testable")
    few = with_controls(simulate_panel(light, 2, 400, "1989-12", 324))
    few["signal"] = np.where(few["permno"] < 10007, 1.0, 0.0)
    assert run_battery(few, SortSpec("signal", cut=.5, min_leg=5), light, factors=fake_factors(few)).verdict.startswith("Not testable")


def test_holdout_opens_once(protocol, tmp_path):
    repo = tmp_path / "repo"
    (repo / "hypotheses").mkdir(parents=True)
    (repo / "hypotheses" / "UNSEAL_LOG.md").write_text("| Date | Hypothesis | Commit | Result |\n|---|---|---|---|\n")
    with pytest.raises(SealError):
        unseal(protocol, "H001", tmp_path / "state", repo)               # not registered
    (repo / "hypotheses" / "H001-test.md").write_text("x")
    assert unseal(protocol, "H001", tmp_path / "state", repo).is_open
    with pytest.raises(SealError):
        unseal(protocol, "H001", tmp_path / "state", repo)
    with pytest.raises(SealError):                                       # the repo log alone is enough
        unseal(protocol, "H001", tmp_path / "fresh", repo)


def test_registry(tmp_path):
    (tmp_path / "hypotheses").mkdir()
    f = tmp_path / "hypotheses" / "REGISTRY.md"
    f.write_text("| ID | Edge | Variant | Sample | Date run | Commit | Primary t | Notes |\n|---|---|---|---|---|---|---|---|\n")
    registry.add([{"id": "H001", "edge": "a", "variant": "primary", "sample": "dev", "date": "d", "commit": "c", "t": t, "notes": ""}
                  for t in (4.0, 1.0)], tmp_path)
    d = registry.adjusted(registry.read(tmp_path))
    assert len(d) == 2 and d["p_holm"].iloc[0] == pytest.approx(2 * d["p"].iloc[0])


def test_concentration_keeps_broad_edges_and_catches_a_few_firms(protocol):
    lags = protocol["tests"]["nw_lags"]

    def lowest_t(p):
        c = concentration(p, run_sort(p, SortSpec("signal", weighting="ew")), lags).set_index("case")["t"]
        return c[~c.index.str.startswith("reported only")].min()

    broad = simulate_panel(protocol, 4, 400, months=324, premium=.005)
    assert lowest_t(broad) > 2
    few = simulate_panel(protocol, 5, 400, months=324)   # no edge, except three stocks that always rank high
    lucky = few["permno"].isin(few["permno"].unique()[:3])
    few.loc[lucky, "signal"] = 5
    few.loc[lucky, ["fwd_ret", "fwd_ret_skip"]] += .15
    assert mean_test(run_sort(few, SortSpec("signal", weighting="ew")).ls, lags)["t"] > 3
    assert lowest_t(few) < 2


def test_a_variant_without_data_does_not_cost_the_edge(protocol):
    """One variant never has a signal and one starts late: the edge and the full variant are judged as if they were not there."""
    p = simulate_panel(protocol, seed=5, n_stocks=200, months=300, premium=.01)
    p["empty"], p["late"] = np.nan, p["signal"].where(p["month"] >= "2012-01-01")
    light = Protocol({**protocol.raw, "tests": {**protocol["tests"], "permutations": 50, "bootstrap": 200}}, "test")
    ew = SortSpec("signal", weighting="ew", label="equal weight")
    B = run_battery(p, SortSpec("signal"), light, variants=[SortSpec("empty", label="empty"), SortSpec("late", label="late"), ew])
    v = B.tables["variants"].set_index("variant")
    assert v.loc["primary", "months"] == v.loc["equal weight", "months"] == 300
    assert v.loc["empty", "months"] == 0 and np.isnan(v.loc["empty", "t"]) and 0 < v.loc["late", "months"] < 100
    assert v["romano_wolf_p"].notna().tolist() == [True, False, False, True]
    s = summary("H999", {"edge": "x"}, B)
    assert s["t_all"]["primary"] == B.numbers["full"]["t"]


def test_few_stocks_are_not_evidence_against_an_edge(light):
    """40 stocks: enough for the portfolios, too few for a regression with all controls or for dropping the main industry."""
    p = with_controls(simulate_panel(light, seed=3, n_stocks=40, premium=.03))
    p["siccd"] = np.where(p["permno"] % 5 > 0, 3312, 2911)
    B = run_battery(p, SortSpec("signal", weighting="ew", n_bins=3, min_leg=10), light, factors=fake_factors(p))
    c = pd.DataFrame(B.checks).set_index("check")
    assert c.loc["Fama-MacBeth with controls", "result"] == "not run"
    assert "Fama-MacBeth with controls" in B.not_run() and "holdout" not in B.not_run()
    assert c.loc["not a few firms or one industry", "result"] == "not run" and "too few stocks left: without" in c.loc[
        "not a few firms or one industry", "detail"]


def test_other_weighting_stays_sealed_when_only_later_years_are_judged(light):
    p = with_controls(simulate_panel(light, seed=3, n_stocks=300, months=432))
    B = run_battery(p, SortSpec("signal", weighting="ew"), light, factors=fake_factors(p), confirm={"earlier_mean": .001, "tests": 3})
    assert set(B.tables["sorts"]["weighting"]) == {"ew"}


def test_later_slopes_of_other_signals_are_not_shown(light):
    p = with_controls(simulate_panel(light, seed=3, n_stocks=300, months=432))
    B = run_battery(p, SortSpec("signal"), light, factors=fake_factors(p))
    assert set(B.tables["fama_macbeth"]["variable"]) == {"signal"}
    B = run_battery(p[p["ret_month"] < "2017-01-01"], SortSpec("signal"), light, factors=fake_factors(p))
    assert len(set(B.tables["fama_macbeth"]["variable"])) > 3
