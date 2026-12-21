"""Statistics against independent implementations and closed-form answers."""
import numpy as np
import pytest
import statsmodels.api as sm
from arch.bootstrap import SPA
from statsmodels.stats.multitest import multipletests

from edgetest import stats


@pytest.mark.parametrize("lags", [0, 3, 12])
def test_newey_west_matches_statsmodels(rng, lags):
    X = rng.standard_normal((300, 3))
    y = X @ [.5, 0, -1] + np.convolve(rng.standard_normal(311), np.ones(12), "valid")
    ref = sm.OLS(y, sm.add_constant(X)).fit(cov_type="HAC", cov_kwds={"maxlags": lags, "use_correction": True})
    got = stats.newey_west_ols(y, X, lags)
    np.testing.assert_allclose(got.coef, ref.params, rtol=1e-9)
    np.testing.assert_allclose(got.t, ref.tvalues, rtol=1e-9)
    assert got.r2 == pytest.approx(ref.rsquared)


def test_multiple_testing_matches_statsmodels(rng):
    p = rng.random(40) ** 3
    np.testing.assert_allclose(stats.holm(p), multipletests(p, method="holm")[1])
    np.testing.assert_allclose(stats.bhy(p), multipletests(p, method="fdr_by")[1])


def test_stationary_bootstrap_block_length(rng):
    idx = stats.stationary_indices(500, 400, 10, rng)
    runs_on = ((idx[:, 1:] - idx[:, :-1]) % 500 == 1).mean()
    assert runs_on == pytest.approx(.9, abs=.01)
    assert np.bincount(idx.ravel(), minlength=500).std() / 400 < .1


def test_bootstrap_interval_covers_the_truth():
    hits = 0
    for s in range(200):
        r = np.random.default_rng(s)
        lo, hi = stats.bootstrap_summary(r.normal(.01, .05, 240), 400, 4, r)["mean_ci"]
        hits += lo <= .01 <= hi
    assert .89 <= hits / 200 <= .99


def test_spa_agrees_with_arch(rng):
    X = rng.normal(0, 1, (400, 6)) + np.array([.12, 0, 0, -.1, -.3, 0])
    ref = SPA(np.zeros(400), -X, reps=3000, block_size=5, seed=1)
    ref.compute()
    assert stats.spa_test(X, 3000, 5, rng) == pytest.approx(ref.pvalues["consistent"], abs=.03)


def test_romano_wolf_finds_only_the_real_one(rng):
    p = stats.romano_wolf(rng.normal(0, 1, (500, 8)) + np.array([.3] + [0] * 7), 2000, 1, rng)
    assert p[0] < .01 and (p[1:] > .05).all()


def test_romano_wolf_controls_family_error():
    bad = 0
    for s in range(200):
        r = np.random.default_rng(s)
        bad += stats.romano_wolf(r.standard_normal((200, 5)), 400, 1, r).min() < .05
    assert bad / 200 < .10


def test_monotonic_test(rng):
    noise = rng.normal(0, .02, (400, 5))
    assert stats.monotonic_test(noise + np.arange(5) * .004, 1, 1000, 5, rng) < .05
    assert stats.monotonic_test(noise - np.arange(5) * .004, 1, 1000, 5, rng) > .5
    assert stats.monotonic_test(noise + np.array([0, 2, 0, 2, 4]) * .004, 1, 1000, 5, rng) > .3


def test_probabilistic_sharpe_normal_case(rng):
    x = rng.standard_normal(1000)
    x = (x - x.mean()) / x.std(ddof=1) + .1
    assert stats.probabilistic_sharpe(x) == pytest.approx(.99919, abs=.0005)     # Phi(.1*sqrt(999)/sqrt(1+.005))


def test_deflated_sharpe_benchmark_is_the_expected_maximum(rng):
    best = rng.standard_normal((4000, 50)).max(axis=1).mean()
    assert stats.expected_max_sharpe(50, 1.0) == pytest.approx(best, rel=.03)
    x = rng.normal(.1, 1, 300)
    assert stats.deflated_sharpe(x, 100) < stats.deflated_sharpe(x, 1)


def test_backtest_overfitting(rng):
    noise = [stats.backtest_overfitting(np.random.default_rng(s).standard_normal((240, 20)), 8) for s in range(40)]
    assert np.mean(noise) == pytest.approx(.5, abs=.12)
    assert stats.backtest_overfitting(rng.standard_normal((240, 20)) + np.eye(20)[0] * .5, 8) < .02


def test_max_drawdown():
    assert stats.max_drawdown([.1, -.5, .2, -.1]) == pytest.approx(.5)
    assert stats.max_drawdown([.1, -.5, .2, -.4]) == pytest.approx(1 - .5 * 1.2 * .6)
    assert stats.max_drawdown([.1, .1]) == 0
    assert stats.max_drawdown([-.2]) == pytest.approx(.2)
