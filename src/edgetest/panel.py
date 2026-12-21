"""The monthly stock panel.

One row per stock and *formation month* t, holding only what was known at the
close of the last trading day of t, plus the return earned afterwards:

    fwd_ret       return of calendar month t+1 (academic convention)
    fwd_ret_skip  return from the close of the FIRST trading day of t+1 to the
                  close of the first trading day of t+2. A signal known at the
                  close of t can really be traded this way.

Delisting returns are inserted at the daily level, so both returns and every
daily series use the same treatment.
"""
from __future__ import annotations

import pandas as pd

from .config import Protocol
from .db import Database


def _in(vals) -> str:
    return "(" + ", ".join(f"'{v}'" for v in vals) + ")"


def build_daily(db: Database, protocol: Protocol) -> pd.DataFrame:
    """Create `calendar` and `daily`; return how each delisting was handled."""
    p = protocol["delisting"]
    failure = f"d.action IN {_in(p['failure_actions'])} AND coalesce(d.reason, '') NOT IN {_in(p['not_failure_reasons'])}"
    db.execute("""
        CREATE OR REPLACE TABLE calendar AS
        SELECT date, last_day(date) AS month,
               CASE WHEN row_number() OVER (PARTITION BY last_day(date) ORDER BY date) = 1
                    THEN last_day(date - INTERVAL 1 MONTH) ELSE last_day(date) END AS hold_month,
               max(date) OVER (PARTITION BY last_day(date)) AS month_end
        FROM (SELECT DISTINCT date FROM crsp_daily WHERE ret IS NOT NULL)""")
    db.execute(f"""
        CREATE OR REPLACE TABLE delist_fix AS
        WITH d AS (
            SELECT DISTINCT ON (permno, date) * FROM delistings
            WHERE permno IS NOT NULL ORDER BY permno, date, delret NULLS LAST),
        e AS (
            SELECT d.permno, d.date AS delist_date, d.action, d.reason, d.delret, ({failure}) AS failure,
                   coalesce(d.retdate, (SELECT min(c.date) FROM calendar c WHERE c.date > d.date)) AS pay_date
            FROM d)
        SELECT DISTINCT ON (e.permno, e.pay_date) e.*, c.permno IS NOT NULL AS has_row,
               CASE WHEN c.ret IS NOT NULL THEN 'already in daily returns'
                    WHEN e.delret IS NOT NULL THEN 'added from delisting table'
                    WHEN e.failure THEN 'missing, failure: assumed'
                    ELSE 'missing, not a failure: last price' END AS handling,
               CASE WHEN c.ret IS NOT NULL THEN NULL
                    WHEN e.delret IS NOT NULL THEN e.delret
                    WHEN e.failure THEN {float(p['failure_return'])} END AS fill
        FROM e LEFT JOIN crsp_daily c ON c.permno = e.permno AND c.date = e.pay_date
        WHERE e.pay_date IS NOT NULL""")
    db.execute("""
        CREATE OR REPLACE TABLE daily AS
        WITH u AS (
            SELECT c.permno, c.date, coalesce(c.ret, f.fill) AS ret, c.cap, c.prc, c.close, c.high, c.low, c.vol,
                   c.bid, c.ask, c.ret IS NULL AND f.handling LIKE '%assumed' AS assumed
            FROM crsp_daily c LEFT JOIN delist_fix f ON f.permno = c.permno AND f.pay_date = c.date AND f.fill IS NOT NULL
            UNION ALL
            SELECT permno, pay_date, fill, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, handling LIKE '%assumed'
            FROM delist_fix WHERE fill IS NOT NULL AND NOT has_row)
        SELECT u.*, k.month, k.hold_month, k.month_end FROM u JOIN calendar k USING (date)""")
    return db.df("""SELECT handling, action, reason, count(*) AS n, avg(delret) AS mean_delret
                    FROM delist_fix GROUP BY ALL ORDER BY handling, n DESC""")


COMPOUND = "exp(sum(ln(greatest(1 + ret, 1e-12)))) - 1"


def build_panel(db: Database, protocol: Protocol) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (panel, delisting report)."""
    delist = build_daily(db, protocol)
    common = " AND ".join(f"h.{c} IN {_in(v)}" for c, v in db.cfg["common_stock"].items())
    # Corwin and Schultz (2012) high-low spread, used where quotes are missing.
    k = "(3 - 2 * sqrt(2))"
    db.execute(f"""
        CREATE OR REPLACE TABLE cs_spread AS
        WITH a AS (
            SELECT permno, month, high, low, vol,
                   lag(high) OVER w AS h0, lag(low) OVER w AS l0, lag(close) OVER w AS c0
            FROM daily WHERE high > 0 AND low > 0 AND high >= low WINDOW w AS (PARTITION BY permno ORDER BY date)),
        b AS (
            SELECT *, CASE WHEN low > c0 THEN c0 - low WHEN high < c0 THEN c0 - high ELSE 0 END AS gap
            FROM a WHERE h0 > 0 AND c0 > 0 AND vol > 0),
        g AS (
            SELECT permno, month, ln(h0 / l0) ^ 2 + ln(high / low) ^ 2 AS beta,
                   ln(greatest(h0, high + gap) / least(l0, low + gap)) ^ 2 AS gamma
            FROM b WHERE low + gap > 0),
        s AS (SELECT permno, month, (sqrt(2 * beta) - sqrt(beta)) / {k} - sqrt(gamma / {k}) AS alpha FROM g)
        SELECT permno, month, avg(greatest(2 * (exp(alpha) - 1) / (1 + exp(alpha)), 0)) AS cs
        FROM s GROUP BY 1, 2 HAVING count(*) >= 10""")
    db.execute(f"""
        CREATE OR REPLACE TABLE month_ret AS
        SELECT permno, month, {COMPOUND} AS ret, bool_or(assumed) AS assumed FROM daily WHERE ret IS NOT NULL GROUP BY 1, 2""")
    db.execute(f"""
        CREATE OR REPLACE TABLE hold_ret AS
        SELECT permno, hold_month AS month, {COMPOUND} AS ret, bool_or(assumed) AS assumed
        FROM daily WHERE ret IS NOT NULL GROUP BY 1, 2""")
    panel = db.df(f"""
        WITH snap AS (          -- alive and priced on the last trading day of the month
            SELECT permno, month, date, cap * 1000.0 AS cap, abs(prc) AS prc
            FROM daily WHERE date = month_end AND cap > 0 AND prc <> 0),
        q AS (
            SELECT permno, month, median((ask - bid) / ((ask + bid) / 2)) AS quoted
            FROM daily WHERE bid > 0 AND ask > bid GROUP BY 1, 2 HAVING count(*) >= 10),
        j AS (
            SELECT s.*, h.exch, h.siccd, coalesce({common}, FALSE) AND s.date <= coalesce(h."end", s.date) AS common
            FROM snap s ASOF JOIN security_history h ON s.permno = h.permno AND s.date >= h.start)
        SELECT j.permno, x.permco, CAST(j.month AS TIMESTAMP) AS month, j.cap, j.prc, j.exch, j.siccd,
               r.ret, coalesce(q.quoted, cs.cs) AS spread, q.quoted IS NOT NULL AS spread_is_quoted,
               f.ret AS fwd_ret, coalesce(f.assumed, FALSE) AS fwd_assumed,
               g.ret AS fwd_ret_skip, coalesce(g.assumed, FALSE) AS fwd_assumed_skip
        FROM j
        LEFT JOIN (SELECT permno, any_value(permco) AS permco FROM security GROUP BY 1) x ON x.permno = j.permno
        LEFT JOIN month_ret r ON r.permno = j.permno AND r.month = j.month
        LEFT JOIN month_ret f ON f.permno = j.permno AND f.month = last_day(j.month + INTERVAL 1 MONTH)
        LEFT JOIN hold_ret g ON g.permno = j.permno AND g.month = last_day(j.month + INTERVAL 1 MONTH)
        LEFT JOIN q ON q.permno = j.permno AND q.month = j.month
        LEFT JOIN cs_spread cs ON cs.permno = j.permno AND cs.month = j.month
        WHERE j.common AND j.exch IN {_in(protocol['universe']['exchanges'])}
        ORDER BY j.month, j.permno""")
    db.seal.check(panel["month"])
    return finish_panel(panel, protocol), delist


def finish_panel(panel: pd.DataFrame, protocol: Protocol) -> pd.DataFrame:
    """Add company size, NYSE size groups, the investable flag and trading costs."""
    from .costs import attach_costs
    from .portfolios import month_codes, nyse_breakpoints, to_bins
    p = panel.sort_values(["month", "permno"], ignore_index=True)
    p["permco"] = p["permco"].fillna(-p["permno"]).astype("int64")
    p["me"] = p.groupby(["month", "permco"])["cap"].transform("sum")
    p["ret_month"] = p["month"] + pd.offsets.MonthEnd(1)
    code, _ = month_codes(p["month"])
    nyse = (p["exch"] == "N").to_numpy()
    u = protocol["universe"]
    floor = nyse_breakpoints(code, p["me"].to_numpy(), nyse, [u["size_floor_nyse_pct"] / 100])
    p["size_q"] = to_bins(code, p["me"].to_numpy(), nyse_breakpoints(code, p["me"].to_numpy(), nyse,
                                                                     [.2, .4, .6, .8])) + 1
    p["investable"] = (p["prc"] >= u["min_price"]) & (p["me"].to_numpy() > floor[code, 0])
    return attach_costs(p, protocol)


def with_failure_return(panel: pd.DataFrame, protocol: Protocol, value: float) -> pd.DataFrame:
    """Same panel, with a different return for failures whose delisting return is missing."""
    base = float(protocol["delisting"]["failure_return"])
    out = panel.copy()
    for ret, flag in (("fwd_ret", "fwd_assumed"), ("fwd_ret_skip", "fwd_assumed_skip")):
        f = out[flag].to_numpy(bool)
        out.loc[f, ret] = (1 + out.loc[f, ret]) / (1 + base) * (1 + value) - 1
    return out
