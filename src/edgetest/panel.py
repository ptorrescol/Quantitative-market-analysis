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
            SELECT c.permno, c.date, coalesce(c.ret, f.fill) AS ret, c.retx, c.cap, c.prc, c.close, c.high, c.low, c.vol,
                   c.bid, c.ask, c.open, c.divamt, c.ret IS NULL AND f.handling LIKE '%assumed' AS assumed
            FROM crsp_daily c LEFT JOIN delist_fix f ON f.permno = c.permno AND f.pay_date = c.date AND f.fill IS NOT NULL
            UNION ALL
            SELECT permno, pay_date, fill, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, handling LIKE '%assumed'
            FROM delist_fix WHERE fill IS NOT NULL AND NOT has_row)
        SELECT u.*, k.month, k.hold_month, k.month_end FROM u JOIN calendar k USING (date)""")
    return db.df("""SELECT handling, action, reason, count(*) AS n, avg(delret) AS mean_delret
                    FROM delist_fix GROUP BY ALL ORDER BY handling, n DESC""")


# Added up in date order: in any other order the last digit changes from run to run, and with it the ranks of tied stocks.
COMPOUND = "exp(sum(ln(greatest(1 + {0}, 1e-12)) ORDER BY date)) - 1"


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
        SELECT permno, month, {COMPOUND.format('ret')} AS ret, bool_or(assumed) AS assumed,
               {COMPOUND.format('retx')} AS retx
        FROM daily WHERE ret IS NOT NULL GROUP BY 1, 2""")
    db.execute(f"""
        CREATE OR REPLACE TABLE hold_ret AS
        SELECT permno, hold_month AS month, {COMPOUND.format('ret')} AS ret, bool_or(assumed) AS assumed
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
               r.ret, r.retx, coalesce(q.quoted, cs.cs) AS spread, q.quoted IS NOT NULL AS spread_is_quoted,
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
    panel = panel.merge(price_statistics(db, panel), on=["permno", "month"], how="left")
    panel = panel.merge(trading_statistics(db, panel), on=["permno", "month"], how="left")
    panel = events(db, panel)
    return finish_panel(panel, protocol), delist


def price_statistics(db: Database, panel: pd.DataFrame) -> pd.DataFrame:
    """Signals that need daily prices: idiosyncratic volatility, largest days, 52-week high."""
    db.con.register("_p", panel[["permno", "month", "cap"]])
    db.execute("""
        CREATE OR REPLACE TABLE market_daily AS
        SELECT d.date, sum(d.ret * p.cap) / sum(p.cap) AS mkt
        FROM daily d JOIN _p p ON p.permno = d.permno AND last_day(CAST(p.month AS DATE) + INTERVAL 1 MONTH) = d.month
        WHERE d.ret IS NOT NULL GROUP BY 1""")
    out = db.df("""
        WITH m AS (             -- residual spread around the market line, one month of daily returns
            SELECT d.permno, d.month,
                   sqrt(greatest(var_samp(d.ret) - coalesce(covar_samp(d.ret, k.mkt) ^ 2 / nullif(var_samp(k.mkt), 0), 0), 0)
                        * (count(*) - 1) / (count(*) - 2)) AS ivol,
                   max(d.ret) AS max1, list_avg(max(d.ret, 5)) AS max5
            FROM daily d JOIN market_daily k USING (date)
            WHERE d.ret IS NOT NULL AND d.permno IN (SELECT permno FROM _p)
            GROUP BY 1, 2 HAVING count(*) >= 15),
        c AS (                  -- price index without dividends, adjusted for splits
            SELECT permno, date, month, month_end, sum(ln(greatest(1 + retx, 1e-12))) OVER (PARTITION BY permno ORDER BY date) AS x
            FROM daily WHERE retx IS NOT NULL AND permno IN (SELECT permno FROM _p)),
        h AS (
            SELECT permno, date, month, month_end, exp(x - max(x) OVER w) AS hi52, count(*) OVER w AS n
            FROM c WINDOW w AS (PARTITION BY permno ORDER BY date ROWS BETWEEN 251 PRECEDING AND CURRENT ROW)),
        e AS (SELECT permno, month, hi52 FROM h WHERE date = month_end AND n >= 200)
        SELECT coalesce(m.permno, e.permno) AS permno, CAST(coalesce(m.month, e.month) AS TIMESTAMP) AS month,
               ivol, max1, max5, hi52
        FROM m FULL JOIN e ON m.permno = e.permno AND m.month = e.month""")
    db.con.unregister("_p")
    return out


def trading_statistics(db: Database, panel: pd.DataFrame) -> pd.DataFrame:
    """Monthly building blocks that need daily volumes and dividends.

    Dealers' trades were counted twice in Nasdaq volume, so it is divided by 2 until January 2001, by 1.8
    for the rest of 2001 and by 1.6 in 2002 and 2003 (Gao and Ritter 2010)."""
    db.con.register("_p", panel[["permno", "month", "exch"]])
    out = db.df("""
        WITH d AS (
            SELECT d.permno, d.date, d.month, d.month_end, d.ret, d.divamt, p.exch,
                   d.vol * abs(d.prc) / CASE WHEN p.exch <> 'Q' OR d.date >= DATE '2004-01-01' THEN 1
                       WHEN d.date < DATE '2001-02-01' THEN 2 WHEN d.date < DATE '2002-01-01' THEN 1.8 ELSE 1.6 END AS dollars,
                   CASE WHEN d.cap > 0 AND d.vol >= 0 THEN d.vol * abs(d.prc) / (d.cap * 1000) END AS turn
            FROM daily d LEFT JOIN _p p ON p.permno = d.permno AND CAST(p.month AS DATE) = d.month
            WHERE d.permno IN (SELECT permno FROM _p)),
        v AS (                  -- the last five days against the 45 before them
            SELECT permno, month, date, month_end,
                   avg(turn) OVER (PARTITION BY permno ORDER BY date ROWS BETWEEN 4 PRECEDING AND CURRENT ROW) AS new,
                   avg(turn) OVER w AS old, count(turn) OVER w AS n
            FROM d WINDOW w AS (PARTITION BY permno ORDER BY date ROWS BETWEEN 49 PRECEDING AND 5 PRECEDING)),
        s AS (SELECT permno, month, new / old AS volume_jump FROM v WHERE date = month_end AND n >= 40 AND old > 0),
        m AS (
            SELECT permno, month, sum(abs(ret) / dollars) FILTER (WHERE dollars > 0) AS illiq_sum,
                   count(ret) FILTER (WHERE dollars > 0) AS illiq_days, sum(ret ^ 2) AS ret2, count(ret) AS ret_days,
                   max(CASE WHEN divamt > 0 THEN 1 ELSE 0 END) AS paid
            FROM d GROUP BY 1, 2)
        SELECT m.permno, CAST(m.month AS TIMESTAMP) AS month, illiq_sum, CAST(illiq_days AS DOUBLE) AS illiq_days, ret2,
               CAST(ret_days AS DOUBLE) AS ret_days, CAST(paid AS DOUBLE) AS paid, volume_jump
        FROM m LEFT JOIN s USING (permno, month)""")
    db.con.unregister("_p")
    return out


def events(db: Database, panel: pd.DataFrame) -> pd.DataFrame:
    """Months since the first trading day, since the last split, and since joining or leaving the S&P 500."""
    p = panel.copy()
    month = pd.PeriodIndex(p["month"], freq="M")
    number = pd.Series(month.year * 12 + month.month, index=p.index)

    def since(sql: str) -> pd.Series:
        """Months from the latest event up to the end of the month, missing if there was none."""
        e = db.df(sql).dropna()
        e["date"] = e["date"].astype("datetime64[us]")
        left = pd.DataFrame({"permno": p["permno"], "month": p["month"].astype("datetime64[us]"), "_row": range(len(p))})
        out = pd.merge_asof(left.sort_values("month"), e.sort_values("date"), left_on="month", right_on="date",
                            by="permno").sort_values("_row")
        d = pd.DatetimeIndex(out["date"])
        return pd.Series(number.to_numpy() - (d.year * 12 + d.month).to_numpy(), index=p.index)

    p["age"] = since("SELECT permno, min(date) AS date FROM crsp_daily WHERE ret IS NOT NULL OR prc IS NOT NULL GROUP BY 1")
    have = {r[0] for r in db.execute("SELECT view_name FROM duckdb_views() WHERE NOT internal").fetchall()}
    if "distributions" in have:                 # at least five shares for every four, so no small stock dividends
        p["since_split"] = since("SELECT DISTINCT permno, date FROM distributions WHERE facshr >= 0.25 AND date IS NOT NULL")
    if "sp500" in have:
        # A stay cut in two rows of the file, with days in between, is not a change of the index.
        p["since_added"] = since("""SELECT DISTINCT permno, start AS date FROM sp500 s WHERE start IS NOT NULL AND NOT EXISTS (
            FROM sp500_ended e WHERE e.permno = s.permno AND date_diff('day', e."end", s.start) BETWEEN 0 AND 7)""")
        p["since_removed"] = since("""SELECT DISTINCT permno, "end" AS date FROM sp500_ended e WHERE NOT EXISTS (
            FROM sp500 s WHERE s.permno = e.permno AND date_diff('day', e."end", s.start) BETWEEN 0 AND 7)""")
    return p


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
        new = (1 + out.loc[f, ret]) / (1 + base) * (1 + value) - 1
        if ret + "_hedged" in out:
            out.loc[f, ret + "_hedged"] += new - out.loc[f, ret]
        out.loc[f, ret] = new
    return out
