"""Fama-French style factors built from our own data.

Follows the construction published in Kenneth French's data library: NYSE
breakpoints, 2x3 sorts on size and a characteristic, value weights, annual
portfolios formed at the end of June (monthly for momentum and reversal).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .portfolios import bin_returns, month_codes, nyse_breakpoints, to_bins

ANNUAL = {"bm": 1, "op": 1, "inv": -1}          # +1: factor is high minus low
MONTHLY = {"mom": 1, "rev": -1}


def companies(panel: pd.DataFrame) -> pd.DataFrame:
    """One row per company: its largest share class, with the size and return of all classes together."""
    w = panel["cap"].where(panel["fwd_ret"].notna())
    key = [panel["month"], panel["permco"]]
    both = (w * panel["fwd_ret"]).groupby(key).transform("sum") / w.groupby(key).transform("sum")
    p = panel.assign(firm_ret=both).sort_values(["month", "permco", "cap", "permno"], ascending=[True, True, False, True])
    return p.drop_duplicates(["month", "permco"]).reset_index(drop=True)


def june_characteristics(firms: pd.DataFrame, statements: pd.DataFrame, permco: pd.Series) -> pd.DataFrame:
    """Company characteristics at the end of June of year J, from fiscal years ending in J-1."""
    s = statements[statements["fqtr"] == 4].copy()
    s["permco"] = s["permno"].map(permco)
    s = s[s["permco"].notna()]
    s["june"] = s["datadate"].dt.year + 1
    s = s[s["avail"] <= pd.to_datetime(s["june"].astype(str) + "-06-30")]
    s = s.sort_values(["permco", "june", "datadate", "be"]).drop_duplicates(["permco", "june"], keep="last")
    j = firms[firms["month"].dt.month == 6].copy()
    j["june"] = j["month"].dt.year
    dec = firms.loc[firms["month"].dt.month == 12, ["permco", "month", "me"]]
    dec = pd.DataFrame({"permco": dec["permco"], "june": dec["month"].dt.year + 1, "me_dec": dec["me"]})
    j = (j[["permno", "permco", "month", "june", "exch", "me"]]
         .merge(s[["permco", "june", "be", "op", "inv"]], on=["permco", "june"], how="left")
         .merge(dec, on=["permco", "june"], how="left"))
    j["bm"] = (j["be"] * 1e6 / j["me_dec"]).where((j["be"] > 0) & (j["me_dec"] > 0))
    return j


def _hold_june_bins(firms: pd.DataFrame, june: pd.DataFrame, bins: np.ndarray) -> pd.DataFrame:
    """Carry June's portfolio numbers through the following May (returns July to June)."""
    f = firms.assign(june=firms["month"].dt.year - (firms["month"].dt.month < 6))
    return f.merge(june[["permno", "june"]].assign(bin=bins), on=["permno", "june"], how="inner")


def _vw(held: pd.DataFrame, n_bins: int, ret: str = "firm_ret") -> pd.DataFrame:
    code, months = month_codes(held["month"])
    r, _ = bin_returns(code, held["bin"], held["me"], held[ret], len(months), n_bins)
    return pd.DataFrame(r, months + pd.offsets.MonthEnd(1), range(1, n_bins + 1))


def sort_bins(d: pd.DataFrame, col: str, quantiles) -> np.ndarray:
    code, _ = month_codes(d["month"])
    return to_bins(code, d[col], nyse_breakpoints(code, d[col], d["exch"] == "N", quantiles))


def _two_by_three(d: pd.DataFrame, col: str) -> np.ndarray:
    size, x = sort_bins(d, "me", [.5]), sort_bins(d, col, [.3, .7])
    return np.where((size >= 0) & (x >= 0), size * 3 + x, -1)       # 0-2 small low..high, 3-5 big


def _factor(p: pd.DataFrame, sign: int) -> pd.Series:
    return sign * ((p[3] + p[6]) - (p[1] + p[4])) / 2


def build_factors(panel: pd.DataFrame, statements: pd.DataFrame, legs: dict | None = None) -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    """Return (monthly factors, decile portfolios). `panel` needs columns mom and rev.

    `legs`, if given, receives the six portfolios behind each factor (1-3 small, 4-6 big)."""
    firms = companies(panel)
    permco = panel.drop_duplicates("permno").set_index("permno")["permco"]
    june = june_characteristics(firms, statements, permco)
    out, deciles, smb = {}, {}, []
    market = _vw(firms.assign(bin=0), 1)[1]
    out["MKT"] = market
    for col, name in (("bm", "HML"), ("op", "RMW"), ("inv", "CMA")):
        p = _vw(_hold_june_bins(firms, june, _two_by_three(june, col)), 6)
        out[name] = _factor(p, ANNUAL[col])
        if legs is not None:
            legs[name] = p
        smb.append((p[1] + p[2] + p[3] - p[4] - p[5] - p[6]) / 3)
    out["SMB"] = sum(smb) / 3
    for col, name in (("mom", "MOM"), ("rev", "STREV")):
        out[name] = _factor(_vw(firms.assign(bin=_two_by_three(firms, col)), 6, "fwd_ret"), MONTHLY[col])
    tenths = np.arange(1, 10) / 10
    for col in ("me", "bm", "op", "inv"):
        deciles[col] = _vw(_hold_june_bins(firms, june, sort_bins(june, col, tenths)), 10)
    return pd.DataFrame(out)[["MKT", "SMB", "HML", "RMW", "CMA", "MOM", "STREV"]].dropna(how="all"), deciles


def build_q_factors(panel: pd.DataFrame, statements: pd.DataFrame) -> pd.DataFrame:
    """Size, investment and return-on-equity factors of Hou, Xue and Zhang (2015): 2x3x3 sorts."""
    firms = companies(panel)
    june = june_characteristics(firms, statements, panel.drop_duplicates("permno").set_index("permno")["permco"])
    held = _hold_june_bins(firms, june, _two_by_three(june, "inv"))
    held["bin_roe"] = sort_bins(held, "roe", [.3, .7])
    held["bin"] = np.where((held["bin"] >= 0) & (held["bin_roe"] >= 0), held["bin"] * 3 + held["bin_roe"], -1)
    p = _vw(held, 18).to_numpy().reshape(-1, 2, 3, 3)                       # month, size, investment, roe
    months = pd.DatetimeIndex(sorted(held["month"].unique())) + pd.offsets.MonthEnd(1)
    return pd.DataFrame({"Q_ME": p[:, 0].mean(axis=(1, 2)) - p[:, 1].mean(axis=(1, 2)),
                         "Q_IA": p[:, :, 0].mean(axis=(1, 2)) - p[:, :, 2].mean(axis=(1, 2)),
                         "Q_ROE": p[:, :, :, 2].mean(axis=(1, 2)) - p[:, :, :, 0].mean(axis=(1, 2))}, months).dropna()
