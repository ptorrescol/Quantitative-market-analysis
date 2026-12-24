"""The final exam: 2017 onwards, opened once per edge, in the same job as the first part.

The order is fixed and every step is written to disk before the next one starts:

1. Decide who sits the exam, from 1990-2016 results only.
2. Open the later years for data checks: factors against published ones, how many stocks have a
   signal, and whether 1990-2016 comes out the same as before. No edge result is computed.
3. Log the opening for each edge that is still in, then run its tests.

An edge that fails a check keeps its later years sealed. Results of edges that did not sit the
exam, and of the parts of a mix, are never computed on those years.
"""
from __future__ import annotations

import traceback
from pathlib import Path

import pandas as pd

from . import calibrate, mix, published, registry, stress, timing
from . import fundamentals as fnd
from .batch import (Batch, alpha_factors, gate, index_data, is_later, kind, make_specs, members_of, pick_indexes, prepare, read_spec,
                    registry_rows, run_edges, signals_used, summary)
from .battery import write_battery
from .config import REPO, Protocol, provenance
from .extra import add_extra
from .factors import build_factors
from .panel import build_panel
from .portfolios import run_sort
from .report import md_table
from .seal import Seal, SealError, find_registration, unseal
from .signals import add_standard

BY_ACCOUNTS = ["SMB", "HML", "RMW", "CMA"]


def nothing_opens(b: Batch) -> str | None:
    """The reason why no later year may be opened for any edge, or None."""
    core = gate(b.checks, [])
    if core:
        return "sealed: the factor check failed for " + ", ".join(core)
    broken = b.recheck.loc[b.recheck["pass"] == False, "id"].tolist() if len(b.recheck) else ["nothing to compare"]     # noqa: E712
    return "sealed: the first batch did not come out again: " + ", ".join(broken) if broken else None


def decide(b: Batch, hypotheses: dict[str, dict]) -> pd.DataFrame:
    """Who may sit the exam. Uses nothing dated 2017 or later."""
    closed_for_all = nothing_opens(b)
    verdict = b.card.set_index("id")["suggested_verdict"] if len(b.card) else pd.Series(dtype=object)
    rows = []
    for h, raw in hypotheses.items():
        if closed_for_all:
            why = closed_for_all
        elif h not in b.series:
            why = "sealed: no result for 1990-2016"
        elif is_later(raw):
            why = "yes: judged on these years from the start"
        elif str(verdict.get(h, "")).startswith("Open: passed so far"):
            why = "yes: passed every check on 1990-2016"
        else:
            why = f"sealed: {verdict.get(h, 'no verdict')} on 1990-2016"
        rows.append({"id": h, "edge": raw["edge"], "sits": why.startswith("yes"), "why": why})
    return pd.DataFrame(rows)


def last_good_month(panel: pd.DataFrame, column: str, protocol: Protocol, among: str | None = None) -> pd.Timestamp:
    """Last return month before the share of stocks with a value falls too far below its 2015-2016 level.
    `among`: a yes/no column; only stocks with a yes are counted, for signals that many stocks can never have."""
    panel = panel[panel[among].astype(bool)] if among else panel
    share = panel[column].notna().groupby(panel["ret_month"]).mean()
    share = share[panel.groupby("ret_month")["fwd_ret_skip"].count() > 0]
    usual = share["2015-01-01":"2016-12-31"].mean()
    later = share[share.index >= protocol.date("holdout_start")].rolling(3, min_periods=1).mean()
    bad = later[later < protocol["final_exam"]["min_coverage"] * usual]
    return bad.index[0] - pd.offsets.MonthEnd(1) if len(bad) else share.index[-1]


def old_enough(panel: pd.DataFrame, signal: str, protocol: Protocol) -> pd.DataFrame:
    """Only stocks listed long enough to have the signal (waiting ideas, see configs/protocol.yaml)."""
    return panel[panel["age"] >= protocol["final_exam"]["waiting"]["listed_months"].get(signal, 0)]


def coverage_by_year(panel: pd.DataFrame, signals: list[str], protocol: Protocol) -> pd.DataFrame:
    """Share of stocks with each signal, by year and time since listing. No returns: this only explains
    why an exam ended early or stayed sealed."""
    p = panel[panel["ret_month"] >= protocol.date("start")]
    band = pd.cut(p["age"].fillna(-1), [-2, 11, 23, 35, 59, 1e9], labels=["under 1 year", "1 to 2", "2 to 3", "3 to 5", "over 5 years"])
    p = p.assign(year=p["ret_month"].dt.year, listed=band.astype(str))
    rows = []
    for name in signals:
        p["has"] = p[name].notna()
        everyone = p.groupby("year")["has"].agg(["mean", "size"]).reset_index().assign(listed="all")
        rows.append(pd.concat([everyone, p.groupby(["year", "listed"])["has"].agg(["mean", "size"]).reset_index()]).assign(signal=name))
    return pd.concat(rows, ignore_index=True).rename(columns={"mean": "share", "size": "stock_months"})[
        ["signal", "listed", "year", "share", "stock_months"]]


def same_before(old: pd.Series, new: pd.Series, protocol: Protocol) -> tuple[bool, str]:
    """1990 to November 2016 (December's last day falls in 2017) must not depend on opening the later years."""
    old = old[old.index < pd.Timestamp("2016-12-01")]
    d = pd.concat([old, new], axis=1, keys=["o", "n"]).loc[old.index]
    f = protocol["final_exam"]
    if d["n"].isna().any() or len(d) < 24:
        return False, f"{int(d['n'].isna().sum())} of {len(d)} months are missing"
    corr, gap = d["o"].corr(d["n"]), 100 * abs((d["o"] - d["n"]).mean())
    return bool(corr >= f["same_result_corr"] and gap <= f["same_result_gap_pct"]), f"correlation {corr:.5f}, gap {gap:.4f}% a month"


def factor_check(factors: pd.DataFrame, theirs: pd.DataFrame, end_accounts: pd.Timestamp, protocol: Protocol) -> pd.DataFrame:
    """Do the later years of the data still give the published factors? Correlation and slope decide, the
    gap is reported. Average returns are left out: they belong to sealed edges."""
    c = protocol["final_exam"]
    rows = []
    for f in factors:
        x = factors.loc[factors.index >= protocol.date("holdout_start"), f]
        x = x[x.index <= end_accounts] if f in BY_ACCOUNTS else x
        r = calibrate.compare(x, theirs[f], protocol)
        ok = r.get("corr", 0) >= c["min_factor_corr"] and c["factor_slope"][0] <= r["slope"] <= c["factor_slope"][1]
        rows.append({"factor": f, **{k: r.get(k) for k in ("months", "corr", "slope", "diff_pct", "diff_t")}, "pass": bool(ok)})
    return pd.DataFrame(rows)


def run(open_db, protocol: Protocol, out: Path, data_cfg: dict, hypotheses: dict[str, dict], b: Batch, repo: Path = REPO,
        workers: int | None = None, break_ids: tuple[str, ...] = ()) -> pd.DataFrame:
    """`open_db`: function that opens the database with a given seal. Returns one line per hypothesis.
    `break_ids`: edges whose exam is spent and that get the attempts to break them (`stress`)."""
    final, tmp = Path(out) / "final", Path(out) / "_tmp"
    final.mkdir(parents=True, exist_ok=True)
    plan = decide(b, hypotheses)
    plan.to_csv(final / "who_sits_the_exam.csv", index=False)
    print(plan.to_string(index=False), flush=True)
    sits = plan.loc[plan["sits"], "id"].tolist()
    note = dict(zip(plan["id"], plan["why"]))
    break_ids = () if nothing_opens(b) else tuple(break_ids)
    if not sits and not break_ids:
        return _report(final, plan, note, [], [])

    # ---- data checks: no edge result on the later years is computed in this block
    db = open_db(Seal(None, "data checks"))
    panel, _ = build_panel(db, protocol)
    statements = fnd.add_ratios(fnd.clean(fnd.load(db), protocol)[0])
    panel = add_extra(db, add_standard(panel, statements, protocol))
    factors, _ = build_factors(panel, statements)
    factors = factors[factors.index >= protocol.date("start")]
    theirs = published.factor_table(published.load(Path(out) / "published", db.seal))
    end_accounts = last_good_month(panel, "bm", protocol)
    checks = factor_check(factors, theirs, end_accounts, protocol)
    checks.to_csv(final / "factor_check_2017_onwards.csv", index=False)
    prep = calibrate.Prepared(checks, panel, statements, factors, theirs)
    alphas, swapped = alpha_factors(prep)
    days = {}
    if any(kind(hypotheses[h]) == "timing" for h in sits):
        days = index_data(db, panel, protocol, theirs["RF"])
    for h in break_ids:
        try:
            stress.prepare(db, panel, statements, protocol).to_parquet(tmp / f"{h}_stress.parquet")
        except Exception:
            (final / f"{h}_stress_error.txt").write_text(traceback.format_exc())
    used = signals_used({h: hypotheses[h] for h in sits}, repo)
    panel = prepare(prep, protocol, signals_used(hypotheses, repo) | {"age"})
    coverage_by_year(panel, sorted(s for s in used if s in panel), protocol).to_csv(final / "coverage_by_year.csv", index=False)
    del prep, statements
    before = panel[(panel["ret_month"] >= protocol.date("start")) & (panel["ret_month"] < protocol.date("holdout_start"))]
    window, rows, ends = protocol["final_exam"]["min_months"], [], {}
    waiting = protocol["final_exam"]["waiting"]
    good = lambda h, s: last_good_month(old_enough(panel, s, protocol) if h in waiting["ids"] else panel, s, protocol)     # noqa: E731
    for h in sits:
        raw = hypotheses[h]
        try:
            missed = gate(checks, raw.get("needs") or [])
            if kind(raw) == "timing":
                missed = [f for f in missed if f == "MKT"]
                again = timing.build(raw["strategy"], days[raw["index"]].loc[:"2016-12-31"], 1, _rng(), protocol.date("start")).gap
                end = days[raw["index"]][["ret"] if raw["strategy"] == "turn_of_month" else ["day"]].dropna().index[-1] + pd.offsets.MonthEnd(0)
            elif kind(raw) == "mix":
                members = members_of(raw, repo)
                again = mix.combine(*mix.member_returns(before, members), raw["families"], protocol["mix"]["risk_months"])["net"]
                each = {m: good(h, s.signal) for m, s in members.items()}
                pd.Series(each, name="complete_until").rename_axis("member").to_csv(final / f"{h}_parts_complete_until.csv")
                end = min(each.values())
            else:
                again = run_sort(before, make_specs(raw)[0]).ls
                end = good(h, raw["signal"]) if h in waiting["ids"] else last_good_month(
                    panel, raw.get("coverage") or raw["signal"], protocol, raw.get("coverage_among"))
            same, text = same_before(b.series[h], again, protocol)
            months = (end.year - 2017) * 12 + end.month
            ok = same and not missed and months >= window
            rows.append({"id": h, "same_1990_2016": same, "detail": text, "factors_missed": ", ".join(missed) or "none",
                         "exam_ends": end.date(), "months": months, "pass": ok})
            ends[h] = end
            if not ok:
                note[h] = "sealed: " + ("a factor missed: " + ", ".join(missed) if missed else
                                        "1990-2016 did not come out the same" if not same else f"only {months} complete months")
        except Exception:
            (final / f"{h}_error.txt").write_text(traceback.format_exc())
            rows.append({"id": h, "pass": False, "detail": "ERROR"})
            note[h] = "sealed: ERROR in the data checks"
    ready = pd.DataFrame(rows, columns=["id", "same_1990_2016", "detail", "factors_missed", "exam_ends", "months", "pass"])
    ready.to_csv(final / "data_checks.csv", index=False)
    print(checks.to_string(index=False), ready.to_string(index=False), sep="\n", flush=True)

    # ---- the exam
    go = []
    for h in ready.loc[ready["pass"].astype(bool), "id"]:
        try:
            unseal(protocol, h, Path(out), repo)              # written down before anything is computed
            go.append(h)
        except SealError as exc:
            note[h] = f"sealed: {exc}"
    later = [h for h in hypotheses if is_later(hypotheses[h])]             # the count is fixed by the registrations
    fresh = sum(h not in waiting["ids"] for h in later)
    confirm = {h: {"earlier_mean": float(b.series[h].mean()), "tests": waiting["ideas"] if h in waiting["ids"] else fresh}
               for h in go if h in later}
    meta = provenance(protocol, data_cfg, data_snapshot=db.snapshot, trials=b.n_trials, published_factors_used=swapped)
    jobs = {h: {"confirm": confirm.get(h), "end": ends[h]} for h in go if kind(hypotheses[h]) == "stocks"}
    results, errors = [], {}
    if jobs:
        ranked = {h: j for h, j in jobs.items() if j["confirm"]}
        full = {h: j for h, j in jobs.items() if not j["confirm"]}
        for group, start in ((ranked, "2017-01-01"), (full, "1990-01-01")):
            if group:
                r, e = run_edges(db, panel, alphas, group, hypotheses, protocol, tmp, final, meta, b.n_trials, workers, start,
                                 close=group is full or not full)
                results += r
                errors |= e
    for h in (h for h in go if h not in jobs):
        raw = hypotheses[h]
        try:
            if kind(raw) == "timing":
                B = timing.run_timing(pick_indexes(raw, days), raw["strategy"], raw["index"], protocol, n_trials=b.n_trials,
                                      prior_exposure=raw.get("prior_exposure"), published_sample=raw.get("published_sample"), end=ends[h])
            else:
                p = panel[(panel["ret_month"] >= protocol.date("start")) & (panel["ret_month"] <= ends[h])]
                members, fam = members_of(raw, repo), raw["families"]
                s = mix.combine(*mix.member_returns(p, members), fam, protocol["mix"]["risk_months"])
                B = mix.run_mix(s, mix.harsher_mixes(p, members, fam, protocol), protocol, factors=alphas, n_trials=b.n_trials, confirm=confirm[h])
            write_battery(B, final / h, {**meta, "hypothesis": h, "spec": raw}, f"{h} {raw['edge']}")
            results.append(summary(h, raw, B))
        except Exception:
            errors[h] = traceback.format_exc()
        print(h, "ERROR" if h in errors else "done", flush=True)
    for h in break_ids:
        if (tmp / f"{h}_stress.parquet").exists():
            old = registry.read(repo).query("id == @h and variant == 'primary'")["t"]
            stress.run(pd.read_parquet(tmp / f"{h}_stress.parquet"), h, make_specs(read_spec(find_registration(h, repo)))[0], alphas, protocol, out,
                       float(old.iloc[0]) if len(old) else float("nan"))
            print(h, "stress tests finished", flush=True)
    for h, why in errors.items():
        (final / f"{h}_error.txt").write_text(why)
        note[h] = "OPENED, but the tests stopped with an ERROR"
    for r in results:
        note[r["hyp"]] = "opened: " + r["row"]["suggested_verdict"]
    new = registry_rows([r for r in results if r["hyp"] in later], hypotheses, "2017-latest", protocol)
    everything = pd.concat([registry.read(repo), pd.DataFrame([*b.rows, *new], columns=registry.COLUMNS)], ignore_index=True)
    everything["t"] = pd.to_numeric(everything["t"])
    return _report(final, plan, note, results, new, registry.adjusted(everything))


def _rng():
    import numpy as np
    return np.random.default_rng(0)


def _report(final: Path, plan: pd.DataFrame, note: dict, results: list[dict], new: list[dict], everything=None) -> pd.DataFrame:
    table = plan[["id", "edge"]].assign(outcome=plan["id"].map(note))
    table.to_csv(final / "outcome.csv", index=False)
    text = ["# Final exam: 2017 onwards", "", md_table(table), ""]
    if results:
        # For ideas judged only on these years the columns before 2017 are empty.
        card = pd.DataFrame([r["row"] for r in results]).sort_values("id", ignore_index=True)
        card.to_csv(final / "scorecard.csv", index=False)
        text += [md_table(card), ""]
    if new:
        pd.DataFrame(new).to_csv(final / "registry_rows.csv", index=False)
    if everything is not None:
        everything.sort_values("p").to_csv(final / "all_trials_adjusted.csv", index=False)
    (final / "FINAL_EXAM.md").write_text("\n".join(text))
    return table
