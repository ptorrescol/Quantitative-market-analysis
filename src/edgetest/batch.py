"""One job: check our factors, then test every registered edge whose inputs passed.

An edge states in its registration which factors its data depends on (`needs`).
If one of those misses its calibration limit, the edge is not run and no number
about it is produced. This part never sees 2017 or later; `final` does, afterwards.

Four kinds of registration: stocks ranked on a signal (the default), `timing` for
index strategies, `mix` for one edge made of others, and `sales` for a check against
reported sales that uses no returns. `judge: later` marks an idea
taken from 1990-2016 results: here it only gets its background number.
"""
from __future__ import annotations

import os
import re
import traceback
import zipfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from concurrent.futures.process import BrokenProcessPool
from dataclasses import dataclass, field
from datetime import date
from multiprocessing import get_context
from pathlib import Path

import pandas as pd
import yaml

from . import calibrate, factory_heat, mix, registry, stats, timing
from .battery import Battery, daily_results, run_battery, write_battery
from .config import REPO, Protocol, provenance
from .factors import build_q_factors
from .portfolios import SortSpec, run_sort
from .report import md_table
from .seal import find_registration
from .signals import CONTROLS, add_beta_hedge

FIELDS = {"signal", "direction", "n_bins", "weighting", "universe", "label", "cut", "ret", "breakpoints", "min_leg"}
KNOWN = FIELDS | {"edge", "variants", "needs", "own_factor", "timing_specific", "uses_accounts", "prior_exposure",
                  "published_sample", "judge", "coverage", "coverage_among"}
TIMING = {"edge", "kind", "strategy", "index", "variants", "prior_exposure", "published_sample"}
MIX = {"edge", "kind", "judge", "families", "needs"}
SALES = {"edge", "kind"}
CORE = ["MKT", "SMB"]
KEEP = ["permno", "month", "ret_month", "cap", "me", "exch", "siccd", "size_q", "investable", "half_spread",
        "fwd_ret_skip", "fwd_ret_skip_hedged", "fwd_assumed", "fwd_assumed_skip", "fwd_ret", "rdq_known"]


def read_spec(path: Path) -> dict:
    """The machine-readable block of a registration (```yaml ... ```)."""
    m = re.search(r"```yaml\n(.*?)```", Path(path).read_text(encoding="utf-8"), re.S)
    if not m:
        raise SystemExit(f"{path.name} has no ```yaml block with the test specification")
    return yaml.safe_load(m[1])


def kind(raw: dict) -> str:
    return raw.get("kind", "stocks")


def is_later(raw: dict) -> bool:
    return raw.get("judge") == "later"


def validate(raw: dict) -> None:
    """A typo must stop the job at once, not after the long part."""
    if raw.get("judge") not in (None, "later"):
        raise ValueError(f"unknown judge {raw['judge']}")
    if kind(raw) == "stocks":
        make_specs(raw)
        return
    allowed = {"timing": TIMING, "mix": MIX, "sales": SALES}[kind(raw)]
    if set(raw) - allowed:
        raise ValueError(f"unknown fields in the registration: {sorted(set(raw) - allowed)}")
    if kind(raw) == "timing" and (raw["strategy"] not in timing.UNIT or raw["index"] not in INDEXES):
        raise ValueError(f"unknown strategy or index in {raw['edge']}")


def trials(raw: dict) -> int:
    return 1 + len(raw.get("variants") or [])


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


def _one(hyp: str, raw: dict, files: dict, protocol: Protocol, n_trials: int, out: str, meta: dict,
         confirm: dict | None = None, end: pd.Timestamp | None = None) -> dict:
    """Runs in its own process, without the database."""
    spec, variants = make_specs(raw)
    cols = {c for c in KEEP + CONTROLS} | {v.signal for v in [spec, *variants]}
    panel = pd.read_parquet(files["panel"], columns=sorted(cols))
    if end is not None:
        panel = panel[panel["ret_month"] <= end].reset_index(drop=True)
    factors = pd.read_parquet(files["factors"])
    window = pd.read_parquet(files["window"])
    daily = pd.read_parquet(files["daily"])["ls"] if Path(files["daily"]).exists() else None
    B = run_battery(panel, spec, protocol, factors=factors, variants=variants, n_trials=n_trials, daily=daily,
                    earnings_window=window, prior_exposure=raw.get("prior_exposure"), own_factor=raw.get("own_factor"),
                    published_sample=raw.get("published_sample"), timing_specific=raw.get("timing_specific", False),
                    uses_accounts=raw.get("uses_accounts", False), confirm=confirm)
    write_battery(B, Path(out) / hyp, meta, f"{hyp} {raw['edge']}")
    return summary(hyp, raw, B)


def summary(hyp: str, raw: dict, B: Battery) -> dict:
    """One scorecard line, whatever the kind of edge."""
    n, nan = B.numbers, float("nan")
    full, net = n.get("full") or {}, n.get("investable_net") or {}
    a = B.tables["alphas"].set_index("model") if "alphas" in B.tables else pd.DataFrame()
    a = a.loc["FF5+MOM"] if "FF5+MOM" in a.index else a.iloc[0] if len(a) else {}
    t = B.tables["variants"]["t"].tolist() if "variants" in B.tables else [full.get("t", nan)]
    names = B.tables["variants"]["variant"].tolist() if "variants" in B.tables else ["primary"]
    pct = lambda k: 100 * (n.get(k) or {}).get("mean", nan)                 # noqa: E731
    t_all = {**dict(zip(names, t)), names[0]: full.get("t", nan)}           # the deciding test counts with all its months
    return {"hyp": hyp, "t_all": t_all, "row": {
        "id": hyp, "edge": raw["edge"], "mean_pct": 100 * full.get("mean", nan), "t": full.get("t", nan),
        "development_pct": pct("development"), "validation_pct": pct("validation"),
        "alpha_pct": a.get("alpha_pct", nan), "alpha_t": a.get("t", nan),
        "net_investable_pct": 100 * net.get("mean", nan), "net_investable_t": net.get("t", nan),
        "failed": sum(c["result"] == "FAIL" for c in B.checks), "not_run": B.not_run(), "suggested_verdict": B.verdict}}


INDEXES = ("nasdaq", "market")


def index_data(db, panel: pd.DataFrame, protocol: Protocol, rf: pd.Series) -> dict[str, pd.DataFrame]:
    """Daily data of every index used by the timing strategies. The fund is left out if it cannot be found."""
    out = {"nasdaq": timing.index_days(db, panel, "Q", protocol),
           "nasdaq without its ten largest": timing.index_days(db, panel, "Q", protocol, skip_largest=10),
           "market": timing.index_days(db, panel, None, protocol)}
    fund = timing.fund_days(db, protocol)
    if fund is not None:
        out["QQQ fund"] = fund
    return {k: timing.add_cash(v, rf) for k, v in out.items()}


def pick_indexes(raw: dict, days: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """The deciding index first, then declared variants, then the check without the largest stocks."""
    names = [raw["index"], *(v["index"] for v in raw.get("variants") or [])]
    if raw["index"] == "nasdaq":
        names.append("nasdaq without its ten largest")
    return {k: days[k] for k in names if k in days}


def members_of(raw: dict, repo: Path) -> dict[str, SortSpec]:
    """The first registered version of every member of a mix."""
    return {h: make_specs(read_spec(find_registration(h, repo)))[0] for f in raw["families"].values() for h in f}


FIRST_BATCH = [f"H{i:03d}" for i in range(1, 17)]
CHANGED = {"H001", "H014"}                          # their engine rules were changed after the first batch (changelog)


def recheck_first_batch(panel: pd.DataFrame, repo: Path, protocol: Protocol) -> pd.DataFrame:
    """The recorded t-statistics of the first batch must come out again, or something in the code or data moved."""
    old = registry.read(repo).drop_duplicates("id").set_index("id")
    p, rows = panel[panel["ret_month"] >= protocol.date("start")], []
    for h in FIRST_BATCH:
        if h not in old.index:
            continue
        spec, _ = make_specs(read_spec(find_registration(h, repo)))
        ls = run_sort(p, spec).ls
        t = stats.mean_test(ls[ls.index < protocol.date("holdout_start")], protocol["tests"]["nw_lags"])["t"]
        gap = abs(t - old.loc[h, "t"])
        ok = None if h in CHANGED else bool(gap <= protocol["final_exam"]["first_batch_max_t_gap"])
        rows.append({"id": h, "recorded_t": old.loc[h, "t"], "t_now": t, "pass": "rule changed" if ok is None else ok})
    return pd.DataFrame(rows)


def scorecard(results: list[dict]) -> pd.DataFrame:
    s = pd.DataFrame([r["row"] for r in results]).sort_values("id", ignore_index=True)
    p = 2 * stats.sps.norm.sf(s["t"].abs().fillna(0))
    s.insert(4, "p_holm", stats.holm(p))
    s.insert(5, "p_bhy", stats.bhy(p))
    return s


def run_edges(db, panel: pd.DataFrame, factors: pd.DataFrame, jobs: dict[str, dict], hypotheses: dict[str, dict],
              protocol: Protocol, tmp: Path, out: Path, meta: dict, n_trials: int, workers: int | None,
              start: str = "1990-01-01", close: bool = True) -> tuple[list[dict], dict[str, str]]:
    """Full tests for edges that rank stocks, several at a time. `jobs`: id to {"confirm", "end"}.

    Returns (results, errors). One broken edge must not cost the others. With `close`, the
    database is closed before the workers start, to free its memory."""
    results, failed, files = [], {}, {}
    panel.to_parquet(tmp / "panel.parquet")
    factors.to_parquet(tmp / "factors.parquet")
    for h, job in jobs.items():
        files[h] = {"panel": str(tmp / "panel.parquet"), "factors": str(tmp / "factors.parquet"),
                    "window": str(tmp / f"{h}_window.parquet"), "daily": str(tmp / f"{h}_daily.parquet")}
        try:
            part = panel if job.get("end") is None else panel[panel["ret_month"] <= job["end"]]
            daily, window = daily_results(db, part, make_specs(hypotheses[h])[0], start)
            window.to_parquet(files[h]["window"])
            Path(files[h]["daily"]).unlink(missing_ok=True)
            if daily is not None:
                daily.rename("ls").to_frame().to_parquet(files[h]["daily"])
        except Exception:
            failed[h] = traceback.format_exc()
    if close:
        db.close()
    todo = [h for h in jobs if h not in failed]
    if not todo:
        return results, failed
    workers = workers or min(len(todo), max(1, int(os.environ.get("SLURM_CPUS_PER_TASK") or os.cpu_count() or 1) // 4))
    print(f"testing {len(todo)} edges ({n_trials} trials) with {workers} workers", flush=True)
    def test(ids: list[str], workers: int) -> list[str]:
        """Returns the edges that were lost because a worker was killed, by themselves or by another edge."""
        lost = []
        with ProcessPoolExecutor(workers, mp_context=get_context("spawn")) as pool:
            wait = {pool.submit(_one, h, hypotheses[h], files[h], protocol, n_trials, str(out),
                                {**meta, "hypothesis": h, "spec": hypotheses[h]}, jobs[h].get("confirm"), jobs[h].get("end")): h for h in ids}
            for job in as_completed(wait):
                h = wait[job]
                try:
                    results.append(job.result())
                    failed.pop(h, None)
                except BrokenProcessPool:
                    lost.append(h)
                    failed[h] = traceback.format_exc()
                except Exception:
                    failed[h] = traceback.format_exc()
                print(h, "ERROR" if h in failed else "done", flush=True)
        return lost

    # A later year is opened only once, so an edge must not lose its test because another one ran out of memory.
    for h in sorted(test(todo, workers)):
        print(h, "again, alone: a worker was killed", flush=True)
        test([h], 1)
    return results, failed


@dataclass
class Batch:
    """What the first part leaves for the final exam."""
    card: pd.DataFrame
    checks: pd.DataFrame
    recheck: pd.DataFrame
    status: pd.DataFrame
    series: dict[str, pd.Series]                    # tested number per month, 1990-2016
    n_trials: int
    rows: list[dict] = field(default_factory=list)  # for the registry; added to it by hand, with the results


def registry_rows(results: list[dict], hypotheses: dict[str, dict], sample: str, protocol: Protocol) -> list[dict]:
    rows = []
    for r in sorted(results, key=lambda r: r["hyp"]):
        raw = hypotheses[r["hyp"]]
        keep = ["primary", *(v["label"] for v in raw.get("variants") or [])]
        if kind(raw) == "timing":
            keep = [raw["index"], *(v["index"] for v in raw.get("variants") or [])]
        rows += [{"id": r["hyp"], "edge": raw["edge"], "variant": "primary" if i == 0 else n, "sample": sample, "date": date.today(),
                  "commit": provenance(protocol)["commit"], "t": f"{r['t_all'][n]:.2f}", "notes": ""}
                 for i, n in enumerate(keep) if n in r["t_all"]]
    return rows


def prepare(prep: calibrate.Prepared, protocol: Protocol, signals: set[str]) -> pd.DataFrame:
    """The stock panel with the beta hedge, cut to what the tests use. `signals` missing from it are left out."""
    panel = add_beta_hedge(prep.panel, prep.published["RF"])
    panel = panel[panel["ret_month"] >= protocol.date("start") - pd.offsets.MonthEnd(2)]
    return panel[[c for c in panel if c in {*KEEP, *CONTROLS, *signals}]].reset_index(drop=True)


def signals_used(hypotheses: dict[str, dict], repo: Path) -> set[str]:
    used = {make_specs(read_spec(find_registration(h, repo)))[0].signal for h in FIRST_BATCH
            if list((repo / "hypotheses").glob(f"{h}-*.md"))}
    for raw in hypotheses.values():
        if kind(raw) == "stocks":
            spec, variants = make_specs(raw)
            used |= {v.signal for v in [spec, *variants]} | {raw[k] for k in ("coverage", "coverage_among") if raw.get(k)}
    return used


def write_coverage(panel: pd.DataFrame, signals: list[str], protocol: Protocol, file: Path) -> None:
    """The table only explains results, so an error in it must not stop the job."""
    try:
        coverage_by_year(panel, signals, protocol).to_csv(file, index=False)
    except Exception:
        print("coverage by year could not be written\n" + traceback.format_exc(), flush=True)


def coverage_by_year(panel: pd.DataFrame, signals: list[str], protocol: Protocol) -> pd.DataFrame:
    """Share of stocks with each signal, by year and time since listing. No returns: this only explains
    why an edge had too little data, or why its exam ended early or stayed sealed."""
    p = panel[panel["ret_month"] >= protocol.date("start")]
    band = pd.cut(p["age"].fillna(-1), [-2, 11, 23, 35, 59, 1e9], labels=["under 1 year", "1 to 2", "2 to 3", "3 to 5", "over 5 years"])
    p = p.assign(year=p["ret_month"].dt.year, listed=band.astype(str))
    rows = [pd.DataFrame(columns=["year", "listed", "mean", "size", "signal"])] if not signals else []
    for name in signals:
        p["has"] = p[name].notna()
        everyone = p.groupby("year")["has"].agg(["mean", "size"]).reset_index().assign(listed="all")
        rows.append(pd.concat([everyone, p.groupby(["year", "listed"])["has"].agg(["mean", "size"]).reset_index()]).assign(signal=name))
    return pd.concat(rows, ignore_index=True).rename(columns={"mean": "share", "size": "stock_months"})[
        ["signal", "listed", "year", "share", "stock_months"]]


def run(db, protocol: Protocol, out: Path, data_cfg: dict, hypotheses: dict[str, dict], repo: Path = REPO,
        workers: int | None = None) -> Batch:
    out = Path(out)
    if db.seal.is_open:
        raise ValueError("this part must not see the holdout")
    for raw in hypotheses.values():
        validate(raw)
    prep = calibrate.run(db, protocol, out / "calibration", out / "published", data_cfg)
    print(prep.checks.to_string(index=False) if len(prep.checks) else "no published returns", flush=True)
    edges, tmp = out / "edges", out / "_tmp"
    edges.mkdir(parents=True, exist_ok=True)
    blocked = {h: gate(prep.checks, raw.get("needs") or []) for h, raw in hypotheses.items()}
    go = [h for h in hypotheses if not blocked[h]]
    status = {h: "to run" if not b else "not run: " + ", ".join(b) + " missed" for h, b in blocked.items()}
    n_trials = len(registry.read(repo)) + sum(trials(hypotheses[h]) for h in go)
    results, card, recheck, series, errors, rows, checked = [], pd.DataFrame(), pd.DataFrame(), {}, {}, [], []
    if go:
        factors, swapped = alpha_factors(prep)
        factors.rename_axis("month").to_csv(edges / "alpha_factors.csv")
        meta = provenance(protocol, data_cfg, data_snapshot=db.snapshot, trials=n_trials, published_factors_used=swapped)
        rf = prep.published["RF"]
        days = {}
        if any(kind(hypotheses[h]) == "timing" for h in go):
            try:
                days = index_data(db, prep.panel, protocol, rf)
            except Exception:
                errors |= {h: traceback.format_exc() for h in go if kind(hypotheses[h]) == "timing"}
        for h in (h for h in go if kind(hypotheses[h]) == "sales"):
            try:
                first = factory_heat.write_sales_check(db, prep.statements, protocol, edges / h, f"{h} {hypotheses[h]['edge']}")
                status[h] = f"done, no returns used: {first['verdict']}"
                checked.append({"id": h, "edge": hypotheses[h]["edge"], "variant": "primary", "sample": "1990-2016", "date": date.today(),
                                "commit": provenance(protocol)["commit"], "t": f"{first['t']:.2f}", "notes": "sales, not returns"})
            except Exception:
                errors[h] = traceback.format_exc()
        panel = prepare(prep, protocol, signals_used(hypotheses, repo) | {"age"})
        del prep.panel, prep.statements
        used = {v.signal for h in go if kind(hypotheses[h]) == "stocks" for spec, more in [make_specs(hypotheses[h])] for v in [spec, *more]}
        write_coverage(panel, sorted(used & set(panel)), protocol, edges / "coverage_by_year.csv")
        recheck = recheck_first_batch(panel, repo, protocol)
        recheck.to_csv(edges / "first_batch_again.csv", index=False)
        jobs = {h: {} for h in go if kind(hypotheses[h]) == "stocks" and not is_later(hypotheses[h])}
        results, failed = run_edges(db, panel, factors, jobs, hypotheses, protocol, tmp, edges, meta, n_trials, workers)
        errors |= failed
        for h in (h for h in go if h not in jobs and h not in errors and kind(hypotheses[h]) != "sales"):
            raw = hypotheses[h]
            m = {**meta, "hypothesis": h, "spec": raw}
            try:
                if kind(raw) == "timing":
                    B = timing.run_timing(pick_indexes(raw, days), raw["strategy"], raw["index"], protocol, n_trials=n_trials,
                                          prior_exposure=raw.get("prior_exposure"), published_sample=raw.get("published_sample"))
                    write_battery(B, edges / h, m, f"{h} {raw['edge']}")
                    results.append(summary(h, raw, B))
                elif kind(raw) == "mix":
                    B, series[h] = background_mix(panel, raw, repo, protocol, factors, n_trials)
                    write_battery(B, edges / h, m, f"{h} {raw['edge']} (background, not evidence)")
                else:
                    x = run_sort(panel[panel["ret_month"] >= protocol.date("start")], make_specs(raw)[0]).ls
                    series[h] = x
                    x.rename("ls").rename_axis("month").to_csv(edges / f"{h}_background.csv")
                status[h] = "done" if not is_later(raw) else "background only, judged on 2017 onwards"
            except Exception:
                errors[h] = traceback.format_exc()
            print(h, "ERROR" if h in errors else "done", flush=True)
        for r in results:
            status[r["hyp"]] = "done"
            f = edges / r["hyp"] / "series_monthly.csv"
            if f.exists():
                series[r["hyp"]] = pd.read_csv(f, index_col="month", parse_dates=True)["ls"].dropna()
        for h, why in errors.items():
            status[h] = "ERROR"
            (edges / f"{h}_error.txt").write_text(why)
    if results:
        card = scorecard(results)
        card.to_csv(edges / "scorecard.csv", index=False)
        ls = pd.DataFrame({r["hyp"]: series[r["hyp"]] for r in results if r["hyp"] in series}).sort_index(axis=1)
        ls.rename_axis("month").to_csv(edges / "all_long_short.csv")
        ls.corr().rename_axis("id").to_csv(edges / "correlations.csv")
        rows = registry_rows(results, hypotheses, "1990-2016", protocol)
    rows += checked
    if rows:
        pd.DataFrame(rows).to_csv(edges / "registry_rows.csv", index=False)
    table = pd.DataFrame([{"id": h, "edge": hypotheses[h]["edge"], "status": s} for h, s in status.items()])
    text = ["# Edges", "", "Returns 1990 to 2016. Nothing here has seen 2017 or later.", "", md_table(table), ""]
    if len(card):
        text += [md_table(card), ""]
    (edges / "SCORECARD.md").write_text("\n".join(text))
    return Batch(card, prep.checks, recheck, table, series, n_trials, rows)


def background_mix(panel, raw, repo, protocol, factors, n_trials) -> tuple[Battery, pd.Series]:
    members, fam = members_of(raw, repo), raw["families"]
    p = panel[panel["ret_month"] >= protocol.date("start")]
    gross, cost = mix.member_returns(p, members)
    s = mix.combine(gross, cost, fam, protocol["mix"]["risk_months"])
    B = mix.run_mix(s, mix.harsher_mixes(p, members, fam, protocol), protocol, factors=factors, n_trials=n_trials, confirm=None)
    lags = protocol["tests"]["nw_lags"]
    net = (gross - cost).loc[s.index]
    B.tables["members"] = pd.DataFrame([{"member": h, "family": f, "net_pct": 100 * net[h].mean(), "t": stats.mean_test(net[h], lags)["t"],
                                         "sharpe": stats.mean_test(net[h], lags)["sharpe"]} for f, g in fam.items() for h in g])
    B.tables["member_correlations"] = net.corr().rename_axis("id").reset_index()
    return B, s["net"]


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
    old = [d for d in ("calibration", "edges", "final", "stress") if (Path(out) / d).exists()]
    if old:
        k = 1
        while (Path(out) / f"previous_{k}").exists():
            k += 1
        for d in old:
            (Path(out) / f"previous_{k}").mkdir(exist_ok=True)
            (Path(out) / d).rename(Path(out) / f"previous_{k}" / d)


