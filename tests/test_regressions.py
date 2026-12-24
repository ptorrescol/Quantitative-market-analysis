"""Fama-MacBeth slopes and the drawdown check, against answers worked out separately."""
import numpy as np
import pandas as pd
import pytest
from scipy.stats import rankdata

from edgetest.regressions import fama_macbeth
from edgetest.stats import drawdown_vs_shuffled, mean_test

STOCKS, MONTHS = 80, 36


@pytest.fixture
def panel(rng):
    """Returns that depend on two variables, with different slopes every month."""
    months = pd.date_range("2000-01-31", periods=MONTHS, freq="ME")
    d = pd.DataFrame({"month": np.repeat(months, STOCKS), "a": rng.standard_normal(STOCKS * MONTHS)})
    d["b"] = 0.5 * d["a"] + rng.standard_normal(len(d))
    d["ret"] = 0.01 * d["a"] - 0.02 * d["b"] + 0.05 * rng.standard_normal(len(d))
    return d


def test_fama_macbeth_matches_a_regression_per_month(panel):
    slopes = []
    for _, g in panel.groupby("month"):
        ranks = [(rankdata(g[c]) - 0.5) / STOCKS - 0.5 for c in ("a", "b")]
        X = np.column_stack([np.ones(STOCKS), *ranks])
        slopes.append(np.linalg.solve(X.T @ X, X.T @ g["ret"].to_numpy())[1:])
    got = fama_macbeth(panel, "ret", ["a", "b"], lags=3).set_index("variable")
    for k, name in enumerate(("a", "b")):
        want = mean_test(np.array(slopes)[:, k], 3)
        assert got.loc[name, "slope"] == pytest.approx(want["mean"])
        assert got.loc[name, "t"] == pytest.approx(want["t"])


def test_fama_macbeth_recovers_an_exact_slope(panel):
    """If returns are 3% times the rank of `a`, the slope is 3% and the control gets nothing."""
    rank = (panel.groupby("month")["a"].rank() - 0.5) / STOCKS - 0.5
    got = fama_macbeth(panel.assign(ret=0.03 * rank), "ret", ["a", "b"]).set_index("variable")
    assert got.loc["a", "slope"] == pytest.approx(0.03)
    assert got.loc["b", "slope"] == pytest.approx(0, abs=1e-12)


def test_fama_macbeth_skips_months_with_few_stocks(panel):
    first = panel["month"] == panel["month"].min()
    few = pd.concat([panel[first].head(20), panel[~first]])
    assert (fama_macbeth(few, "ret", ["a"])["months"] == MONTHS - 1).all()


def test_drawdown_check_on_known_orders(rng):
    """All losses in a row is the deepest fall possible, so only orders just as bad can match it."""
    falling_then_rising = np.r_[np.full(6, -0.1), np.full(30, 0.05)]
    assert drawdown_vs_shuffled(falling_then_rising, 2000, rng) < 0.01
    spread_out = np.where(np.arange(36) % 6 == 0, -0.1, 0.05)
    assert drawdown_vs_shuffled(spread_out, 2000, rng) > 0.9
