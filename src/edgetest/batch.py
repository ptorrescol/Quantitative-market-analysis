"""One job: check our factors, then test every registered edge whose inputs passed.

An edge states in its registration which factors its data depends on (`needs`).
If one of those misses its calibration limit, the edge is not run and no number
about it is produced. The holdout stays sealed.
"""
from __future__ import annotations

import os
import traceback
import zipfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import date
from multiprocessing import get_context
from pathlib import Path

import pandas as pd

from . import calibrate, registry, stats
from .battery import daily_results, run_battery, write_battery
from .config import REPO, Protocol, provenance
from .factors import build_q_factors
from .portfolios import SortSpec
from .report import md_table
from .signals import CONTROLS, add_beta_hedge

FIELDS = {"signal", "direction", "n_bins", "weighting", "universe", "label", "cut", "ret"}
KNOWN = FIELDS | {"edge", "variants", "needs", "own_factor", "timing_specific", "uses_accounts", "prior_exposure",
                  "published_sample"}
CORE = ["MKT", "SMB"]
KEEP = ["permno", "month", "ret_month", "cap", "me", "exch", "siccd", "size_q", "investable", "half_spread",
        "fwd_ret_skip", "fwd_ret_skip_hedged", "fwd_assumed", "fwd_assumed_skip", "fwd_ret", "rdq_known"]


def make_specs(raw: dict) -> tuple[SortSpec, list[SortSpec]]:
    unknown = set(raw) - KNOWN
    if unknown:
        raise ValueError(f"unknown fields in the registration: {sorted(unknown)}")
    variants = raw.get("variants") or []
    if len(variants) > 5:
        raise ValueError("the protocol allows at most 5 variants")
    base = {k: v for k, v in raw.items() if k in FIELDS}
    specs = [SortSpec(**{**base, "label": "", **v}) for v in variants]
    if any(not v.label for v in specs):
        raise ValueError("every variant needs a label")
    return SortSpec(**base), specs


def gate(checks: pd.DataFrame, needs: list[str]) -> list[str]:
    """Factors that this edge depends on and that did not pass."""
    ok = dict(zip(checks["factor"], checks["pass"])) if len(checks) else {}
    return [f for f in dict.fromkeys([*CORE, *needs]) if not ok.get(f, False)]


def alpha_factors(prep: calibrate.Prepared) -> tuple[pd.DataFrame, list[str]]:
    """Our factors; a factor that missed its limit is replaced by the published one. MKT is in excess of cash."""
    f, swapped = prep.factors.copy(), []
    for name, ok in zip(prep.checks["factor"], prep.checks["pass"]):
        if not ok:
            f[name] = prep.published[name].reindex(f.index)
            swapped.append(name)
    f["MKT"] = f["MKT"] - prep.published["RF"].reindex(f.index)
    return f.join(build_q_factors(prep.panel, prep.statements)), swapped


def _one(hyp: str, raw: dict, tmp: str, protocol: Protocol, n_trials: int, out: str, meta: dict) -> dict:
    """Runs in its own process, without the database."""
    spec, variants = make_specs(raw)
    cols = {c for c in KEEP + CONTROLS} | {v.signal for v in [spec, *variants]}
    panel = pd.read_parquet(f"{tmp}/panel.parquet", columns=sorted(cols))
    factors = pd.read_parquet(f"{tmp}/factors.parquet")
    window = pd.read_parquet(f"{tmp}/{hyp}_window.parquet")
    daily = Path(f"{tmp}/{hyp}_daily.parquet")
    daily = pd.read_parquet(daily)["ls"] if daily.exists() else None
    B = run_battery(panel, spec, protocol, factors=factors, variants=variants, n_trials=n_trials, daily=daily,
                    earnings_window=window, prior_exposure=raw.get("prior_exposure"), own_factor=raw.get("own_factor"),
                    published_sample=raw.get("published_sample"), timing_specific=raw.get("timing_specific", False),
                    uses_accounts=raw.get("uses_accounts", False))
    write_battery(B, Path(out) / hyp, meta, f"{hyp} {raw['edge']}")
    t = B.tables["variants"]["t"].tolist() if variants else [B.numbers["full"]["t"]]
    a = B.tables["alphas"].set_index("model").loc["FF5+MOM"]
    split = B.tables["sorts"].query("universe == @spec.universe and weighting == @spec.weighting and bins == @spec.bins")
    split = split.set_index("sample")["mean_pct"]
    return {"hyp": hyp, "t_all": t, "row": {
        "id": hyp, "edge": raw["edge"], "mean_pct": 100 * B.numbers["full"]["mean"], "t": B.numbers["full"]["t"],
        "development_pct": split.get("development"), "validation_pct": split.get("validation"),
        "alpha_pct": a["alpha_pct"], "alpha_t": a["t"],
        "net_investable_pct": 100 * B.numbers["investable_net"]["mean"], "net_investable_t": B.numbers["investable_net"]["t"],
        "failed": sum(c["result"] == "FAIL" for c in B.checks), "suggested_verdict": B.verdict}}


def scorecard(results: list[dict], out: Path) -> pd.DataFrame:
    s = pd.DataFrame([r["row"] for r in results]).sort_values("id", ignore_index=True)
    p = 2 * stats.sps.norm.sf(s["t"].abs())
    s.insert(4, "p_holm", stats.holm(p))
    s.insert(5, "p_bhy", stats.bhy(p))
    ls = {r["hyp"]: pd.read_csv(out / r["hyp"] / "series_monthly.csv", index_col="month")["ls"] for r in results}
    ls = pd.DataFrame(ls).sort_index(axis=1)
    ls.to_csv(out / "all_long_short.csv")
    ls.corr().rename_axis("id").to_csv(out / "correlations.csv")
    return s


def run(db, protocol: Protocol, out: Path, data_cfg: dict, hypotheses: dict[str, dict], repo: Path = REPO,
        workers: int | None = None) -> pd.DataFrame:
    out, sealed = Path(out), not db.seal.is_open
    for raw in hypotheses.values():               # a typo must stop the job here, not after the long part
        make_specs(raw)
    prep = calibrate.run(db, protocol, out / "calibration", out / "published", data_cfg)
    print(prep.checks.to_string(index=False) if len(prep.checks) else "no published returns", flush=True)
    edges = out / "edges"
    edges.mkdir(parents=True, exist_ok=True)
    blocked = {h: gate(prep.checks, raw.get("needs") or []) for h, raw in hypotheses.items()}
    go = [h for h in hypotheses if not blocked[h]]
    status = [{"id": h, "edge": hypotheses[h]["edge"], "status": "to run" if not b else "not run: " + ", ".join(b) + " missed"}
              for h, b in blocked.items()]
    results, card = [], pd.DataFrame()
    if go:
        tmp = out / "_tmp"
        factors, swapped = alpha_factors(prep)
        panel = add_beta_hedge(prep.panel, prep.published["RF"])
        panel = panel[panel["ret_month"] >= protocol.date("start") - pd.offsets.MonthEnd(2)]
        used = {c for h in go for v in [make_specs(hypotheses[h])[0], *make_specs(hypotheses[h])[1]] for c in [v.signal]}
        panel = panel[sorted({*KEEP, *CONTROLS, *used})].reset_index(drop=True)
        panel.to_parquet(tmp / "panel.parquet")
        factors.to_parquet(tmp / "factors.parquet")
        factors.rename_axis("month").to_csv(edges / "alpha_factors.csv")
        n_trials = len(registry.read(repo)) + sum(1 + len(hypotheses[h].get("variants") or []) for h in go)
        failed = {}                               # one broken edge must not cost the others
        for h in go:
            try:
                daily, window = daily_results(db, panel, make_specs(hypotheses[h])[0])
            except Exception:
                failed[h] = traceback.format_exc()
                continue
            window.to_parquet(tmp / f"{h}_window.parquet")
            if daily is not None:
                daily.rename("ls").to_frame().to_parquet(tmp / f"{h}_daily.parquet")
            else:
                (tmp / f"{h}_daily.parquet").unlink(missing_ok=True)
        snapshot = db.snapshot
        db.close()                                # frees its memory before the workers start
        del panel, prep.panel, prep.statements
        workers = workers or min(len(go), max(1, int(os.environ.get("SLURM_CPUS_PER_TASK") or os.cpu_count() or 1) // 4))
        print(f"testing {len(go)} edges ({n_trials} trials) with {workers} workers", flush=True)
        with ProcessPoolExecutor(workers, mp_context=get_context("spawn")) as pool:
            jobs = {}
            for h in (h for h in go if h not in failed):
                meta = provenance(protocol, data_cfg, data_snapshot=snapshot, hypothesis=h, spec=hypotheses[h],
                                  trials=n_trials, published_factors_used=swapped)
                jobs[pool.submit(_one, h, hypotheses[h], str(tmp), protocol, n_trials, str(edges), meta)] = h
            for job in as_completed(jobs):
                h = jobs[job]
                row = next(s for s in status if s["id"] == h)
                try:
                    results.append(job.result())
                    row["status"] = "done"
                except Exception:
                    failed[h] = traceback.format_exc()
                    row["status"] = "ERROR"
                print(h, row["status"], flush=True)
        for h, why in failed.items():
            next(s for s in status if s["id"] == h)["status"] = "ERROR"
            (edges / f"{h}_error.txt").write_text(why)
    sample = "1990-2016" if sealed else "with holdout"
    if results:
        card = scorecard(results, edges)
        card.to_csv(edges / "scorecard.csv", index=False)
        rows = []
        for r in sorted(results, key=lambda r: r["hyp"]):
            raw = hypotheses[r["hyp"]]
            labels = ["primary"] + [v["label"] for v in raw.get("variants") or []]
            rows += [{"id": r["hyp"], "edge": raw["edge"], "variant": n, "sample": sample, "date": date.today(),
                      "commit": provenance(protocol)["commit"], "t": f"{t:.2f}", "notes": ""} for n, t in zip(labels, r["t_all"])]
        registry.add(rows, repo)
        pd.DataFrame(rows).to_csv(edges / "registry_rows.csv", index=False)
    text = ["# Edges", "", "Returns 1990 to 2016. 2017 onwards is sealed." if sealed else "Holdout opened: returns from 1990 to the latest month.", "", md_table(pd.DataFrame(status)), ""]
    if len(card):
        text += [md_table(card), ""]
    (edges / "SCORECARD.md").write_text("\n".join(text))
    return card


def pack(out: Path, name: str, folders: list[str]) -> Path:
    """Zip the small result files (portfolio level only, never the stock panel)."""
    target = Path(out) / name
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for folder in folders:
            for f in sorted((Path(out) / folder).rglob("*")):
                if f.suffix in (".csv", ".json", ".md", ".txt"):
                    z.write(f, f.relative_to(out))
    return target


def fresh(out: Path) -> None:
    """Move results of an earlier job aside, so a pack never mixes two runs."""
    old = [d for d in ("calibration", "edges") if (Path(out) / d).exists()]
    if old:
        k = 1
        while (Path(out) / f"previous_{k}").exists():
            k += 1
        for d in old:
            (Path(out) / f"previous_{k}").mkdir(exist_ok=True)
            (Path(out) / d).rename(Path(out) / f"previous_{k}" / d)


