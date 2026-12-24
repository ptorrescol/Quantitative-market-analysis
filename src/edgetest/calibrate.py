"""Known-answer check: our factors against the published ones, 1990 to 2016."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from . import fundamentals as fnd
from . import published
from .config import Protocol, provenance
from .costs import cost_table
from .extra import add_extra
from .factors import build_factors
from .panel import build_panel, with_failure_return
from .portfolios import SortSpec, run_sort
from .report import md_table
from .signals import add_standard
from .stats import newey_west_ols


def compare(ours: pd.Series, theirs: pd.Series, protocol: Protocol) -> dict:
    """Same months only. Passes on correlation, slope and average difference together."""
    lags, c = protocol["tests"]["nw_lags"], protocol["calibration"]
    d = pd.concat([ours, theirs], axis=1, join="inner", keys=["o", "p"]).dropna()
    if len(d) < 24:
        return {"months": len(d), "pass": False}
    fit = newey_west_ols(d["o"], d["p"], lags)
    o, p, diff = (newey_west_ols(x, lags=lags) for x in (d["o"], d["p"], d["o"] - d["p"]))
    corr = float(np.corrcoef(d["o"], d["p"])[0, 1])
    ok = (corr >= c["min_corr"] and c["slope_range"][0] <= fit.coef[1] <= c["slope_range"][1]
          and (abs(diff.t[0]) <= c["max_abs_t_mean_diff"] or 100 * abs(diff.coef[0]) <= c["max_mean_diff_pct"]))
    return {"months": len(d), "corr": corr, "slope": fit.coef[1],
            "ours_pct": 100 * o.coef[0], "published_pct": 100 * p.coef[0],
            "ours_t": o.t[0], "published_t": p.t[0], "diff_pct": 100 * diff.coef[0], "diff_t": diff.t[0],
            "tracking_error_pct": 100 * (d["o"] - d["p"]).std(), "pass": bool(ok)}


@dataclass
class Prepared:
    """Everything later steps need, so nothing is built twice in one job."""
    checks: pd.DataFrame
    panel: pd.DataFrame
    statements: pd.DataFrame
    factors: pd.DataFrame
    published: pd.DataFrame | None


def diagnose(panel, statements, factors, theirs, protocol) -> dict[str, pd.DataFrame]:
    """Enough detail to find the cause of a mismatch without another run on the real data."""
    start = protocol.date("start")
    op_no_interest = ((statements["sale_ttm"] - statements[["cogs_ttm", "xsga_ttm"]].fillna(0).sum(axis=1))
                      / statements["be"]).where(statements["op"].notna())
    be = statements["ceqq"].where(statements["ceqq"] > 0)
    changed = {
        "no report-date rule": statements.assign(avail=statements["datadate"]),
        "book equity = common equity": statements.assign(be=be),
        "profit before interest": statements.assign(op=op_no_interest),
        "gross profit over assets": statements.assign(op=statements["gp"]),
        "only known report dates": statements[statements["rdq_known"] == 1]}
    rows = [{"build": "as used", "factor": f, **compare(factors[f], theirs[f], protocol)} for f in ("SMB", "HML", "RMW", "CMA")]
    for name, s in changed.items():
        alt = build_factors(panel, s)[0]
        alt = alt[alt.index >= start]
        rows += [{"build": name, "factor": f, **compare(alt[f], theirs[f], protocol)} for f in ("SMB", "HML", "RMW", "CMA")]
    both = factors.join(theirs, rsuffix="_pub", how="inner")
    yearly = pd.DataFrame([{"year": y, "factor": f, "corr": g[f].corr(g[f + "_pub"]),
                            "ours_pct": 100 * g[f].mean(), "published_pct": 100 * g[f + "_pub"].mean()}
                           for y, g in both.groupby(both.index.year) for f in factors])
    n = panel.groupby("month")["permco"].nunique().rename("companies").rename_axis("month").reset_index()
    return {"diagnosis_alternative_builds": pd.DataFrame(rows), "diagnosis_by_year": yearly, "diagnosis_companies": n}


def run(db, protocol: Protocol, out: Path, published_dir: Path, data_cfg: dict) -> Prepared:
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    start = protocol.date("start")
    print("building the monthly panel", flush=True)
    panel, delist = build_panel(db, protocol)
    raw = fnd.load(db)
    statements, cleaning = fnd.clean(raw, protocol)
    statements = fnd.add_ratios(statements)
    panel = add_extra(db, add_standard(panel, statements, protocol))
    print(f"panel: {len(panel):,} stock-months, {panel['permno'].nunique():,} stocks", flush=True)
    legs: dict = {}
    factors, deciles = build_factors(panel, statements, legs)
    # The two monthly sorts go through the general engine, exactly as a new edge would.
    for col in ("mom", "rev"):
        deciles[col] = run_sort(panel, SortSpec(col, ret="fwd_ret")).returns
    factors = factors[factors.index >= start]
    db.seal.check(factors.index)

    published.fetch(published_dir)
    pub = published.load(published_dir, db.seal)
    missing = [name for key, name in published.FILES.items() if key not in pub]
    tables = {"factors_ours": factors.rename_axis("month").reset_index(),
              "delisting_handling": delist, "fundamentals_cleaning": cleaning,
              "trading_costs": cost_table(panel, protocol["costs"]["min_stocks_per_cell"]),
              "universe_by_year": (panel.assign(year=panel["month"].dt.year).groupby(["year", "month"])
                                   .agg(stocks=("permno", "size"), investable=("investable", "sum"),
                                        **{f"with_{c}": (c, "count") for c in ("bm", "op", "inv", "mom")})
                                   .groupby("year").mean().round(1).reset_index())}
    checks, theirs_all = pd.DataFrame(), None
    for name, p in legs.items():
        tables[f"legs_{name}"] = p[p.index >= start].rename_axis("month").reset_index()
    if "factors5" in pub:
        theirs = theirs_all = published.factor_table(pub)
        tables["factors_published"] = theirs[theirs.index >= start].rename_axis("month").reset_index()
        rows = [{"factor": f, **compare(factors[f], theirs[f], protocol)} for f in factors]
        checks = pd.DataFrame(rows)
        tables["factor_check"] = checks
        # Does the assumption for missing delisting returns matter?
        harsh = []
        for v in protocol["delisting"]["harsher_returns"]:
            f2, _ = build_factors(with_failure_return(panel, protocol, v), statements)
            f2 = f2[f2.index >= start]
            harsh += [{"assumed_return": v, "factor": f, "mean_pct": 100 * f2[f].mean(),
                       "change_pct": 100 * (f2[f] - factors[f]).mean(),
                       "corr_published": compare(f2[f], theirs[f], protocol).get("corr")} for f in factors]
        tables["delisting_sensitivity"] = pd.DataFrame(harsh)
        tables |= diagnose(panel, statements, factors, theirs, protocol)
    dec_rows = []
    for col, d in deciles.items():
        d = d[d.index >= start]
        tables[f"deciles_{col}"] = d.rename_axis("month").reset_index()
        theirs = pub.get(f"dec_{col}")
        if theirs is not None:
            dec_rows += [{"sort": col, "decile": str(b), **compare(d[b], theirs[b], protocol)} for b in d]
            dec_rows.append({"sort": col, "decile": "10-1", **compare(d[10] - d[1], theirs[10] - theirs[1], protocol)})
    if dec_rows:
        tables["decile_check"] = pd.DataFrame(dec_rows)

    meta = provenance(protocol, data_cfg, data_snapshot=db.snapshot, last_month=str(panel["month"].max().date()), missing_published=missing)
    write_tables(out, tables, meta, checks)
    return Prepared(checks, panel, statements, factors, theirs_all)


def write_tables(out: Path, tables: dict[str, pd.DataFrame], meta: dict, checks: pd.DataFrame) -> None:
    for name, t in tables.items():
        t.to_csv(out / f"{name}.csv", index=False)
    (out / "run.json").write_text(json.dumps(meta, indent=2, default=str))
    text = ["# Calibration against published factors", ""]
    if len(checks):
        text += [f"{int(checks['pass'].sum())} of {len(checks)} factors pass.", "", md_table(checks), ""]
        if "decile_check" in tables:
            d = tables["decile_check"]
            text += ["## Decile portfolios, top minus bottom", "", md_table(d[d["decile"] == "10-1"]), ""]
    else:
        text += ["Published returns are missing, so nothing was compared.", ""]
    (out / "SUMMARY.md").write_text("\n".join(text))
