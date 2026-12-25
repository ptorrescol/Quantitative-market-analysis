"""Attempts to break an edge: the cost model against known answers, and whether each question can be answered both ways."""
import numpy as np
import pandas as pd
import pytest

from edgetest import batch, cli, final, stress
from edgetest.portfolios import SortSpec, run_sort
from edgetest.synthetic import simulate_panel

SPEC = SortSpec("noa", direction=-1)


def simulated(protocol, premium, seed=1, stocks=600, months=432):
    p = simulate_panel(protocol, seed=seed, n_stocks=stocks, months=months, premium=premium).rename(columns={"signal": "noa"})
    p["industry"] = np.where(p["siccd"] == 3570, "BusEq", "Other")
    p = p.assign(volatility=.02, dollars=p["cap"] * .005, debt_known=1.0, all_known=1.0, noa_debt_known=p["noa"], noa_all_known=p["noa"],
                 noa_debt_missing=np.nan)
    p["noa_in_industry"] = p["noa_in_narrow_industry"] = p.groupby(["month", "industry"])["noa"].rank(pct=True)
    return p


def factors(p):
    idx = pd.DatetimeIndex(sorted(p["ret_month"].unique()))
    r = np.random.default_rng(0)
    return pd.DataFrame(r.normal(0, .02, (len(idx), 6)), idx, ["MKT", "SMB", "HML", "RMW", "CMA", "MOM"])


def answers(p, protocol):
    return stress.analyse(p, SPEC, factors(p), protocol)[1].set_index("question")["result"]


@pytest.fixture(scope="module")
def real(protocol):
    return simulated(protocol, premium=-.012)


def test_spread_cost_is_the_one_used_everywhere(real, protocol):
    r = run_sort(real, SPEC)
    c = stress.costs(real, r.holdings, 1e8, protocol).reindex(r.cost.index)
    assert np.allclose(c["long_spread"] + c["short_spread"], r.cost)
    assert np.allclose(c["long_size"] + c["short_size"], r.turnover)


def test_costs_by_hand(protocol):
    """One stock bought in month one and sold after month two."""
    m = pd.date_range("2016-11-30", periods=4, freq="ME")
    p = pd.DataFrame({"permno": 1, "month": m, "ret_month": m + pd.offsets.MonthEnd(1), "cap": 1e9, "prc": 20.0, "size_q": 5,
                      "half_spread": .001, "volatility": .02, "dollars": 4e6})
    h = p[["permno", "month", "ret_month"]].iloc[[0, 1]].assign(leg=1, w=1.0, r=0.0)
    other = p[["permno", "month", "ret_month"]].assign(leg=-1, w=1.0, r=0.0)
    c = stress.costs(p, pd.concat([h, other], ignore_index=True), 1e6, protocol)
    assert c["long_spread"].tolist() == pytest.approx([.001, 0, .001, 0])
    assert c["long_commission"].tolist() == pytest.approx([.001, 0, .001, 0])                 # 2 cents on 20 dollars
    assert c["long_impact"].tolist() == pytest.approx([.01, 0, .01, 0])                       # 2% x sqrt(1 / 4)
    assert c["borrow_fee"].tolist() == pytest.approx([.003 / 12] * 4)
    assert (stress.costs(p, h, 4e6, protocol)["long_impact"].iloc[0]) == pytest.approx(.02)   # four times the size, twice the impact
    # In a month when the market is twice as large, so is the portfolio.
    p.loc[p.index > 1, "cap"] = 2e9
    assert stress.costs(p, other, 1e6, protocol)["short_impact"].iloc[0] == pytest.approx(.01)


def test_a_real_edge_survives_and_noise_does_not(real, protocol):
    a = answers(real, protocol)
    assert (a.drop("How much money fits in it?") == "survives").all(), a
    b = answers(simulated(protocol, premium=0.0, seed=2), protocol)
    assert (b.drop("How much money fits in it?") == "BROKEN").all(), b


def test_each_question_finds_its_own_flaw(real, protocol):
    noise = np.random.default_rng(3).standard_normal(len(real))
    # Only technology companies carry the edge.
    p = simulated(protocol, premium=0.0, seed=4)
    p["fwd_ret_skip"] -= np.where(p["industry"] == "BusEq", .05 * p["noa"], 0)
    assert answers(p, protocol)["Only a bet on technology companies?"] == "BROKEN"
    # The edge sits in missing debt figures: with reported ones the signal is noise.
    p = real.assign(noa_debt_known=noise, noa_all_known=noise)
    a = answers(p, protocol)
    assert a["Made by missing debt figures?"] == "BROKEN" and a["Gone after real costs?"] == "survives"
    # Hardly any trading volume.
    a = answers(real.assign(dollars=real["dollars"] / 1e5), protocol)
    assert a["Gone after real costs?"] == "BROKEN" and a["Made by missing debt figures?"] == "survives"


def test_an_error_is_written_down(real, protocol, tmp_path):
    assert stress.run(real.drop(columns="dollars"), "H023", SPEC, factors(real), protocol, tmp_path, 4.0).empty
    assert "dollars" in (tmp_path / "stress" / "H023" / "ERROR.txt").read_text()


def test_prepare_uses_reported_debt_only(market_with_gaps, protocol):
    p, statements = market_with_gaps
    assert p["noa"].notna().mean() > .5 and 0 < (p["debt_known"] == 0).mean() < .5
    assert p.loc[p["debt_known"] == 0, "noa_debt_known"].isna().all()
    both = p["noa_debt_known"].notna()
    assert np.allclose(p.loc[both, "noa_debt_known"], p.loc[both, "noa"])
    assert (p["dollars"] > 0).mean() > .95 and p["volatility"].between(.005, .2).mean() > .95


@pytest.fixture(scope="module")
def market_with_gaps(market, protocol):
    s = market.statements.copy()
    s.loc[np.random.default_rng(0).random(len(s)) < .3, "dlcq"] = np.nan
    return stress.prepare(market.db, market.panel, s, protocol), s


def test_only_edges_with_a_spent_exam_can_be_broken(tmp_path, monkeypatch):
    """With an empty record of past tests, so that new results in the repository cannot change the answer."""
    monkeypatch.setenv("EDGETEST_DATA_ROOT", str(tmp_path))
    monkeypatch.setattr(cli.registry, "read", lambda: pd.DataFrame(columns=["id"]))
    monkeypatch.setattr(cli, "opened", set)
    with pytest.raises(SystemExit, match="only for edges whose final exam was taken: H018"):
        cli.main(["full", "H018", "--break", "H018", "--out", str(tmp_path / "o")])


def test_waiting_ideas_count_only_stocks_that_are_old_enough(protocol):
    """A wave of new listings lowers the share of stocks with a signal, but no data is missing."""
    idx = pd.date_range("2014-12-31", "2025-11-30", freq="ME")
    old = pd.DataFrame({"month": np.repeat(idx, 100), "stock": np.tile(np.arange(100), len(idx)), "age": 200.0, "sue": 1.0})
    wave = pd.DataFrame({"month": np.repeat(idx, 60), "stock": np.tile(np.arange(100, 160), len(idx))})
    wave["age"] = (wave["month"].dt.year - 2021) * 12 + wave["month"].dt.month
    wave = wave[wave["age"] >= 0]
    wave["sue"] = np.where(wave["age"] >= 34, 1.0, np.nan)
    p = pd.concat([old, wave]).assign(ret_month=lambda d: d["month"] + pd.offsets.MonthEnd(1), fwd_ret_skip=.01)
    assert final.last_good_month(p, "sue", protocol) < pd.Timestamp("2021-06-01")
    assert final.last_good_month(final.old_enough(p, "sue", protocol), "sue", protocol) == pd.Timestamp("2025-12-31")
    # Data that is really missing still ends the exam.
    p.loc[(p["month"] >= "2023-01-01") & (p["stock"] < 40), "sue"] = np.nan
    assert final.last_good_month(final.old_enough(p, "sue", protocol), "sue", protocol) < pd.Timestamp("2023-06-01")
    c = batch.coverage_by_year(p, ["sue"], protocol)
    assert c.query("listed == 'all' and year == 2016")["share"].item() == 1 and "under 1 year" in set(c["listed"])


def test_too_little_data_gives_no_verdict(real, protocol):
    p = real.assign(noa_all_known=real["noa"].where(real["ret_month"] >= "2017-06-01"))
    assert answers(p, protocol)["Made by missing debt figures?"] == stress.NO_ANSWER
    few = real["noa"].where(real["permno"] % 20 == 0)                                         # 30 of 600 stocks, 3 on a side
    assert answers(real.assign(noa_all_known=few), protocol)["Made by missing debt figures?"] == stress.NO_ANSWER
    assert answers(real.assign(noa_debt_known=np.nan), protocol)["Made by missing debt figures?"] == stress.NO_ANSWER


def test_how_much_money_fits(real, protocol):
    """Price impact grows with the size, so an edge that pays in small sizes stops at some size."""
    text = lambda p: stress.analyse(p, SPEC, factors(p), protocol)[1].set_index("question")["detail"]["How much money fits in it?"]      # noqa: E731
    assert text(real.assign(dollars=real["dollars"] / 1e6)) == "fails the cost rule at the smallest size"
    sizes = [int(text(real.assign(dollars=real["dollars"] / k)).split("with ")[1].split()[0]) for k in (1, 10)]
    assert sizes[0] > sizes[1] >= 10
