"""Put a planted edge and a useless one through the full exam, on simulated markets. No licensed data needed.

    python scripts/demo.py

The planted signal really does move next month's returns. The useless one is pure noise, so it must fail.
The same code judges real edges. Only the number of random draws is smaller here, to keep it short.
"""
import numpy as np
import pandas as pd

from edgetest.battery import Battery, run_battery
from edgetest.config import Protocol, load_protocol
from edgetest.portfolios import SortSpec
from edgetest.synthetic import simulate_panel

STOCKS, MONTHS = 400, 324                           # 27 years, like 1990 to 2016
MARKETS = {"Planted edge": 0.006, "Useless signal": 0.0}    # extra return a month for each unit of the signal


def quick_protocol() -> Protocol:
    """The real rules, with fewer random draws."""
    rules = load_protocol()
    return Protocol({**rules.raw, "tests": {**rules["tests"], "permutations": 200, "bootstrap": 500}}, "demo")


def simulated_market(protocol: Protocol, seed: int, premium: float) -> pd.DataFrame:
    """One row per stock and month. The control variables are noise, except for company size."""
    rng = np.random.default_rng(seed + 100)
    panel = simulate_panel(protocol, seed, STOCKS, "1989-12", MONTHS, premium=premium)
    return panel.assign(size=np.log(panel["me"]), bm=rng.standard_normal(len(panel)), mom=rng.standard_normal(len(panel)))


def simulated_factors(panel: pd.DataFrame, seed: int) -> pd.DataFrame:
    """A real market factor for this market, and five others that are noise."""
    rng = np.random.default_rng(seed + 200)
    months = pd.DatetimeIndex(sorted(panel["ret_month"].unique()))
    factors = pd.DataFrame(rng.normal(0, 0.03, (len(months), 6)), months, ["MKT", "SMB", "HML", "RMW", "CMA", "MOM"])
    factors["MKT"] = panel.groupby("ret_month")["fwd_ret"].mean()
    return factors


def show(name: str, result: Battery) -> None:
    print(f"\n{name}\n{'-' * len(name)}")
    for check in result.checks:
        print(f"  {check['result']:<8} {check['check']:<42} {check['detail']}")
    print(f"  Verdict: {result.verdict}")


def main() -> None:
    protocol = quick_protocol()
    for seed, (name, premium) in enumerate(MARKETS.items(), start=1):
        panel = simulated_market(protocol, seed, premium)
        show(name, run_battery(panel, SortSpec("signal"), protocol, factors=simulated_factors(panel, seed)))


if __name__ == "__main__":
    main()
