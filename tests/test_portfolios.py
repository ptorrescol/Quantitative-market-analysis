import numpy as np
import pandas as pd
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from edgetest.portfolios import SortSpec, nyse_breakpoints, run_sort, shift_signal, to_bins
from edgetest.synthetic import simulate_panel


def tiny():
    """Two months, four stocks, two bins: every number below can be checked by hand."""
    m = pd.to_datetime(["2000-01-31"] * 4 + ["2000-02-29"] * 4)
    return pd.DataFrame({
        "permno": [1, 2, 3, 4] * 2, "month": m, "ret_month": m + pd.offsets.MonthEnd(1),
        "cap": [100., 300, 100, 100, 110, 300, 100, 300], "exch": ["N"] * 4, "half_spread": .01, "investable": True,
        "x": [1., 2, 3, 4, 1, 3, 2, 4], "fwd_ret_skip": [.10, 0, .20, .40, 0, .1, .1, np.nan]} | {"exch": ["N"] * 8})


def test_sort_by_hand():
    r = run_sort(tiny(), SortSpec("x", n_bins=2))
    # month 1: low = (100*.1 + 300*0)/400, high = (.2+.4)/2. Month 2: high holds stocks 2 and 4; 4 has no return.
    np.testing.assert_allclose(r.returns.to_numpy(), [[.025, .30], [.1 * 100 / 210, .1]])
    np.testing.assert_allclose(r.ls, r.returns[2] - r.returns[1])
    # First month: buy $1 and short $1, so $2 traded at 1%.
    assert r.turnover.iloc[0] == pytest.approx(2) and r.cost.iloc[0] == pytest.approx(.02)
    # Second month. Long: 3 leaves (.5*1.2/1.3), 4 drifts to .5*1.4/1.3 and becomes .5, 2 enters at .5.
    long = .6 / 1.3 + abs(.5 - .7 / 1.3) + .5
    # Short: 1 drifts to .25*1.1/1.025 and becomes 110/210, 2 leaves at .75/1.025, 3 enters at 100/210.
    short = abs(110 / 210 - .275 / 1.025) + .75 / 1.025 + 100 / 210
    assert r.turnover.iloc[1] == pytest.approx(long + short)


def test_direction_and_breakpoint_rule():
    a, b = run_sort(tiny(), SortSpec("x", n_bins=2)), run_sort(tiny(), SortSpec("x", direction=-1, n_bins=2))
    np.testing.assert_allclose(a.ls, -b.ls)
    assert to_bins([0, 0, 0], [1., 2, np.nan], np.array([[1.]])).tolist() == [0, 1, -1]


def test_breakpoints_use_nyse_only():
    x = np.r_[np.arange(100.), np.full(500, -1e6)]
    bp = nyse_breakpoints(np.zeros(600, int), x, np.r_[np.ones(100, bool), np.zeros(500, bool)], [.5])
    assert bp[0, 0] == pytest.approx(49.5)


def test_shift_signal_uses_calendar_months():
    p = pd.DataFrame({"permno": 1, "month": pd.to_datetime(["2000-01-31", "2000-02-29", "2000-04-30"]), "x": [1., 2, 4]})
    assert shift_signal(p, "x", 1).tolist()[1] == 1
    assert np.isnan(shift_signal(p, "x", 1).iloc[2])          # March is missing, so no stale value
    assert shift_signal(p, "x", -1).tolist()[0] == 2


@settings(max_examples=25, deadline=None)
@given(st.integers(0, 10**6), st.sampled_from([2, 5, 10]), st.sampled_from(["vw", "ew"]), st.sampled_from(["all", "investable"]))
def test_invariants(protocol_seed, bins, weighting, universe):
    from edgetest.config import load_protocol
    p = simulate_panel(load_protocol(), protocol_seed, n_stocks=80, months=12)
    r = run_sort(p, SortSpec("signal", n_bins=bins, weighting=weighting, universe=universe))
    np.testing.assert_allclose(r.holdings.groupby(["month", "leg"])["w"].sum(), 1)
    assert (r.holdings["ret_month"] > r.holdings["month"]).all()
    assert (r.turnover >= 0).all() and (r.turnover <= 4 * 1.8).all() and (r.cost >= 0).all()
    lo, hi = p["fwd_ret_skip"].min(), p["fwd_ret_skip"].max()
    assert ((r.returns.stack() >= lo - 1e-12) & (r.returns.stack() <= hi + 1e-12)).all()


def test_ties_at_the_top_do_not_empty_the_top_group():
    # 40 NYSE stocks, a quarter of them exactly at the maximum: the 90% breakpoint is the maximum itself.
    x = np.r_[np.linspace(.2, .9, 30), np.ones(10)]
    code, nyse = np.zeros(40, int), np.ones(40, bool)
    bins = SortSpec("x").assign(code, x, nyse)
    assert (bins[x == 1] == 9).all() and (bins[x < 1] < 9).all() and (bins >= 0).all()
    y = np.linspace(0, 1, 40)                            # no ties: nothing changes
    np.testing.assert_array_equal(SortSpec("x").assign(code, y, nyse),
                                  to_bins(code, y, nyse_breakpoints(code, y, nyse, np.arange(1, 10) / 10)))
