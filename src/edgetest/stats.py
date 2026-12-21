"""Statistical tests. Every function has a known-answer test in tests/."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations

import numpy as np
from scipy import stats as sps

EULER = 0.5772156649015329


def _clean(x) -> np.ndarray:
    x = np.asarray(x, float)
    return x[np.isfinite(x)]


# ---------------------------------------------------------------- regression
@dataclass(frozen=True)
class Fit:
    coef: np.ndarray
    se: np.ndarray
    t: np.ndarray
    p: np.ndarray          # two-sided
    r2: float
    n: int


def newey_west_ols(y, X=None, lags: int = 12) -> Fit:
    """OLS with an intercept first and Newey-West (Bartlett) standard errors.

    p-values use a t distribution with 1.5*T/(lags+1) degrees of freedom (Lazarus
    et al. 2018), because the normal rejects too often in short samples.
    """
    y = np.asarray(y, float)
    Z = np.ones((len(y), 1)) if X is None else np.column_stack([np.ones(len(y)), np.asarray(X, float)])
    ok = np.isfinite(y) & np.isfinite(Z).all(axis=1)
    y, Z = y[ok], Z[ok]
    n, k = Z.shape
    nan = np.full(k, np.nan)
    if n < k + 3:
        return Fit(nan, nan, nan, nan, np.nan, n)
    lags = min(lags, n - 1)
    inv = np.linalg.pinv(Z.T @ Z)
    b = inv @ Z.T @ y
    e = y - Z @ b
    u = Z * e[:, None]
    S = u.T @ u
    for j in range(1, lags + 1):
        G = u[j:].T @ u[:-j]
        S += (1 - j / (lags + 1)) * (G + G.T)
    se = np.sqrt(np.maximum(np.diag(inv @ S @ inv) * n / (n - k), 0))
    with np.errstate(divide="ignore", invalid="ignore"):
        t = b / se
    p = 2 * sps.t.sf(np.abs(t), max(1.5 * n / (lags + 1), 1))
    tss = ((y - y.mean()) ** 2).sum()
    return Fit(b, se, t, p, 1 - (e @ e) / tss if tss > 0 else np.nan, n)


def mean_test(x, lags: int = 12) -> dict:
    x = _clean(x)
    f = newey_west_ols(x, lags=lags)
    sd = x.std(ddof=1) if len(x) > 1 else np.nan
    return {"mean": float(f.coef[0]), "t": float(f.t[0]), "p": float(f.p[0]), "n": len(x),
            "sharpe": float(x.mean() / sd * np.sqrt(12)) if sd and sd > 0 else np.nan}


# ---------------------------------------------------------------- bootstrap
def stationary_indices(n: int, reps: int, block: float, rng) -> np.ndarray:
    """Politis-Romano indices [reps, n] with geometric blocks of mean length `block`."""
    new = rng.random((reps, n)) < 1 / block
    new[:, 0] = True
    start = rng.integers(0, n, (reps, n))
    pos = np.arange(n)
    last = np.maximum.accumulate(np.where(new, pos, 0), axis=1)
    return (np.take_along_axis(start, last, axis=1) + pos - last) % n


def max_drawdown(r) -> np.ndarray:
    """Largest fall from a previous peak of compounded returns (positive number); last axis is time."""
    wealth = np.cumprod(1 + np.maximum(np.asarray(r, float), -0.999999), axis=-1)
    peak = np.maximum(np.maximum.accumulate(wealth, axis=-1), 1)
    return (1 - wealth / peak).max(axis=-1)


def bootstrap_summary(x, reps: int, block: float, rng, level: float = 0.95) -> dict:
    x = _clean(x)
    s = x[stationary_indices(len(x), reps, block, rng)]
    q = [(1 - level) / 2, (1 + level) / 2]
    mean = s.mean(axis=1)
    return {"mean_ci": np.quantile(mean, q).tolist(),
            "sharpe_ci": np.quantile(mean / s.std(axis=1, ddof=1) * np.sqrt(12), q).tolist(),
            "max_drawdown": float(max_drawdown(x)),
            "max_drawdown_ci": np.quantile(max_drawdown(s), q).tolist()}


def drawdown_vs_shuffled(x, reps: int, rng) -> float:
    """Share of random reorderings whose worst drawdown is at least as deep as the real one."""
    x = _clean(x)
    return float((max_drawdown(rng.permuted(np.tile(x, (reps, 1)), axis=1)) >= max_drawdown(x) - 1e-12).mean())


def monotonic_test(returns, direction: int, reps: int, block: float, rng) -> float:
    """Patton-Timmermann (2010) test, studentised. Small p = returns rise bin by bin."""
    R = np.asarray(returns, float)
    d = np.diff(R[np.isfinite(R).all(axis=1)], axis=1) * direction
    n = len(d)
    if n < 24:
        return np.nan
    idx = stationary_indices(n, reps, block, rng)
    boot = np.stack([d[:, j][idx].mean(axis=1) for j in range(d.shape[1])], axis=1)
    mu, sd = d.mean(axis=0), boot.std(axis=0, ddof=1)
    return float((((boot - mu) / sd).min(axis=1) >= (mu / sd).min()).mean())


# ---------------------------------------------------------------- many tests
def holm(p) -> np.ndarray:
    p = np.asarray(p, float)
    o = np.argsort(p)
    adj = np.minimum(np.maximum.accumulate(p[o] * (len(p) - np.arange(len(p)))), 1)
    out = np.empty_like(adj)
    out[o] = adj
    return out


def bhy(p) -> np.ndarray:
    """Benjamini-Hochberg-Yekutieli adjusted p-values (valid under any dependence)."""
    p = np.asarray(p, float)
    m = len(p)
    c = (1 / np.arange(1, m + 1)).sum()
    o = np.argsort(p)
    adj = np.minimum(np.minimum.accumulate((p[o] * m * c / np.arange(1, m + 1))[::-1])[::-1], 1)
    out = np.empty_like(adj)
    out[o] = adj
    return out


def _boot_t(X, reps, block, rng):
    """t-statistics of the column means and their recentred bootstrap draws."""
    X = np.asarray(X, float)
    X = X[np.isfinite(X).all(axis=1)]
    idx = stationary_indices(len(X), reps, block, rng)
    boot = np.stack([X[:, j][idx].mean(axis=1) for j in range(X.shape[1])], axis=1)
    mu, se = X.mean(axis=0), boot.std(axis=0, ddof=1)
    return mu / se, (boot - mu) / se, len(X)


def romano_wolf(X, reps: int, block: float, rng) -> np.ndarray:
    """Step-down adjusted p-values for 'column mean > 0' across all columns."""
    t, b, _ = _boot_t(X, reps, block, rng)
    o = np.argsort(-t)
    out, running = np.empty(len(t)), 0.0
    for i, j in enumerate(o):
        p = (1 + (b[:, o[i:]].max(axis=1) >= t[j]).sum()) / (reps + 1)
        running = max(running, p)
        out[j] = running
    return out


def spa_test(X, reps: int, block: float, rng) -> float:
    """Hansen (2005) SPA, consistent version. H0: no column has a positive mean."""
    t, b, n = _boot_t(X, reps, block, rng)
    centre = np.where(t >= -np.sqrt(2 * np.log(np.log(n))), 0, t)
    return float((np.maximum((b + centre).max(axis=1), 0) >= max(t.max(), 0)).mean())


# ---------------------------------------------------------------- Sharpe ratios
def probabilistic_sharpe(x, benchmark: float = 0.0) -> float:
    """Probability that the true per-period Sharpe ratio exceeds `benchmark`."""
    x = _clean(x)
    sr = x.mean() / x.std(ddof=1)
    g3, g4 = sps.skew(x), sps.kurtosis(x, fisher=False)
    return float(sps.norm.cdf((sr - benchmark) * np.sqrt(len(x) - 1) /
                              np.sqrt(1 - g3 * sr + (g4 - 1) / 4 * sr**2)))


def expected_max_sharpe(n_trials: int, var_sr: float) -> float:
    if n_trials < 2:
        return 0.0
    z = sps.norm.ppf
    return float(np.sqrt(var_sr) * ((1 - EULER) * z(1 - 1 / n_trials) + EULER * z(1 - 1 / (n_trials * np.e))))


def deflated_sharpe(x, n_trials: int, var_sr: float | None = None) -> float:
    """Bailey and Lopez de Prado (2014). `var_sr`: variance of per-period Sharpe ratios across trials;
    without it, the sampling variance under zero skill (1/T) is used."""
    x = _clean(x)
    return probabilistic_sharpe(x, expected_max_sharpe(n_trials, var_sr if var_sr is not None else 1 / len(x)))


def backtest_overfitting(X, blocks: int = 12) -> float:
    """Probability of backtest overfitting (CSCV): how often the in-sample winner is below the
    out-of-sample median."""
    X = np.asarray(X, float)
    X = X[np.isfinite(X).all(axis=1)]
    parts = np.array_split(np.arange(len(X)), blocks)
    s1 = np.array([X[i].sum(axis=0) for i in parts])
    s2 = np.array([(X[i] ** 2).sum(axis=0) for i in parts])
    n = np.array([len(i) for i in parts])

    def sharpe(sel):
        m, N = s1[sel].sum(axis=0), n[sel].sum()
        return (m / N) / np.sqrt(np.maximum(s2[sel].sum(axis=0) / N - (m / N) ** 2, 1e-18))

    worse, every = [], np.arange(blocks)
    for c in combinations(range(blocks), blocks // 2):
        inside = np.isin(every, c)
        best = int(np.argmax(sharpe(inside)))
        rank = sps.rankdata(sharpe(~inside))[best] / (X.shape[1] + 1)
        worse.append(rank <= 0.5)
    return float(np.mean(worse))
