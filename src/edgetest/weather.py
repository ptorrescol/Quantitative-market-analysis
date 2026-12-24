"""Weather in the accounts: which companies did the weather help, before they report it?

Weather news of a month is its value minus the average of the same calendar month over the 15 years before,
for ten numbers: heating and cooling degree days in four regions, precipitation and cold precipitation in the
country. News adds up over months, so the news of any fiscal quarter is the sum over its three months.

Learning, at the end of every December from the statements public that day: the change of quarterly profit on the
same quarter a year earlier, over the assets of that earlier quarter, is explained by the change of the quarter's
weather. Coefficients of an industry are pulled toward those of all companies, coefficients of a company toward
those of its industry. How hard they are pulled is chosen by how well earlier models predicted later reports.

    weather_news     coefficients times the weather news of the months after the last reported quarter: weather
                     that already happened and is in no report yet
    weather_sales    the same, learned from sales instead of profit

Source `weather`: one row per month and region, made by scripts/build_weather.py.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import fundamentals as fnd
from . import stats
from .config import load_protocol

NORMAL_YEARS = 15                   # length of the average that news is measured against
SCALE_UNTIL = "1989-12-31"          # each number is divided by one fixed spread, measured up to here
FIRST_FIT = 1986                    # models before December 1989 serve to choose the penalties
MAX_AGE_DAYS = 200                  # of the last reported quarter; leaves at most six months of weather
TAILS = .05                         # profit changes are cut at these quantiles of their calendar quarter
SHARED = .1                         # companies of one industry and quarter share shocks: 100 of them count as about 9
PULL_INDUSTRY = (100., 1000., 10000.)
PULL_COMPANY = (30., 300., 3000.)
PULLS = [(a, b) for a in range(3) for b in range(3)]
MIN_REPORTS = 30                    # in a quarter, to measure skill
TARGETS = {"weather_news": "ibq", "weather_sales": "saleq"}


def number(dates) -> np.ndarray:
    """Months counted from year zero."""
    d = pd.DatetimeIndex(dates)
    return (d.year * 12 + d.month - 1).to_numpy()


@dataclass
class News:
    """`total[k]` is the sum of the news of the first k months, `first` the number of the month in total[1]."""
    first: int
    total: np.ndarray

    def between(self, after, until) -> np.ndarray:
        """News of the months later than `after` up to and including `until`; missing if a month is not covered."""
        a, b = np.asarray(after) + 1 - self.first, np.asarray(until) + 1 - self.first
        ok = (a >= 0) & (b >= a) & (b < len(self.total))
        out = np.full((len(a), self.total.shape[1]), np.nan)
        out[ok] = self.total[b[ok]] - self.total[a[ok]]
        return out


def news(weather: pd.DataFrame) -> News:
    """Ten numbers a month, each against its own past only."""
    w = weather.assign(m=number(weather["known"]))
    if w.duplicated(["m", "region"]).any():
        raise ValueError("weather: a region has two rows for one month")
    people = w["pop"] / w.groupby("m")["pop"].transform("sum")
    x = pd.concat([w.pivot(index="m", columns="region", values="hdd").add_prefix("hdd "),
                   w.pivot(index="m", columns="region", values="cdd").add_prefix("cdd "),
                   w[["prcp", "snow"]].mul(people, axis=0).groupby(w["m"]).sum()], axis=1).sort_index()
    if x.isna().any(axis=None) or len(x) != x.index[-1] - x.index[0] + 1:
        raise ValueError("weather: months or regions are missing")
    n = (x - x.groupby(x.index % 12).transform(lambda s: s.rolling(NORMAL_YEARS).mean().shift(1))).iloc[12 * NORMAL_YEARS:]
    early = n[n.index <= number([SCALE_UNTIL])[0]]
    if len(early) < 60:
        raise ValueError("weather: too few months before 1990 to measure its usual size")
    n = (n / early.std()).to_numpy()
    return News(int(x.index[12 * NORMAL_YEARS]), np.vstack([np.zeros(n.shape[1]), np.cumsum(n, axis=0)]))


def reports(statements: pd.DataFrame, panel: pd.DataFrame, item: str) -> pd.DataFrame:
    """One row per company and quarter: the yearly change of `item` over assets, and when it was public.

    The industry is the one the stock had on the last month end before that day."""
    f = statements[["gvkey", "permno", "datadate", "avail", "atq", item]].sort_values("avail", kind="stable")
    sic = pd.DataFrame({"permno": panel["permno"].astype("int64"), "seen": panel["month"].astype("datetime64[us]"),
                        "industry": (panel["siccd"] // 100).fillna(-1).astype(int)}).sort_values("seen", kind="stable")
    f = pd.merge_asof(f.assign(permno=f["permno"].astype("int64")), sic, left_on="avail", right_on="seen", by="permno")
    f = f.dropna(subset=["industry"]).sort_values(["gvkey", "datadate", "permno"]).drop_duplicates(["gvkey", "datadate"])
    f["month"] = number(f["datadate"])
    f = f.drop_duplicates(["gvkey", "month"], keep="last").reset_index(drop=True)
    # The same quarter a year earlier, found by its date: a missing quarter must not shift the ones after it.
    old = f[["gvkey", "month"]].merge(f.assign(month=f["month"] + 12)[["gvkey", "month", "datadate", "atq", item, "avail"]], how="left")
    f["y"] = ((f[item] - old[item]) / old["atq"]).where((old["atq"] > 0) & (f["datadate"] - old["datadate"]).dt.days.between(350, 380))
    f["public"] = f["avail"].where(f["avail"] >= old["avail"], old["avail"])
    f = f[np.isfinite(f["y"])]
    return f[["gvkey", "industry", "month", "public", "y"]].reset_index(drop=True)


def trimmed(y: np.ndarray, quarter: np.ndarray) -> np.ndarray:
    """Extreme values cut within each calendar quarter, then minus the quarter's median."""
    q = pd.Series(y).groupby(quarter).quantile([TAILS, .5, 1 - TAILS]).unstack()
    lo, mid, hi = (q[c].to_numpy()[np.searchsorted(q.index, quarter)] for c in q)
    return np.clip(y, lo, hi) - mid


def moments(row: np.ndarray, month: np.ndarray, w: np.ndarray, y: np.ndarray, X: np.ndarray, n: int) -> tuple[np.ndarray, np.ndarray]:
    """Weighted X'X and X'y for each of n groups. All companies share the weather of a month, so rows are first
    added up by month. X: weather change by month."""
    T, k = X.shape
    cell = row * T + month
    W = np.bincount(cell, w, n * T).reshape(n, T)
    S = np.bincount(cell, w * y, n * T).reshape(n, T)
    return (W @ (X[:, :, None] * X[:, None, :]).reshape(T, k * k)).reshape(n, k, k), S @ X


def pull(A: np.ndarray, b: np.ndarray, strength: float, toward: np.ndarray) -> np.ndarray:
    """Ridge coefficients of each group, pulled toward `toward` instead of zero."""
    return toward + np.linalg.solve(A + strength * np.eye(A.shape[-1]), (b - np.einsum("gij,gj->gi", A, toward))[..., None])[..., 0]


@dataclass
class Model:
    everyone: np.ndarray            # pull x number
    industries: np.ndarray          # names, sorted
    by_industry: np.ndarray         # pull x industry x number
    companies: np.ndarray
    own: np.ndarray                 # (pull, pull) x company x number: distance from the industry's coefficients

    def predict(self, k: int, company: np.ndarray, industry: np.ndarray, x: np.ndarray) -> np.ndarray:
        """Without a history the industry speaks for the company, and all companies for an unknown industry."""
        a = PULLS[k][0]
        i, known = _find(self.industries, industry)
        out = np.where(known, np.einsum("ij,ij->i", self.by_industry[a][i], x), x @ self.everyone[a])
        c, known = _find(self.companies, company)
        return out + np.where(known, np.einsum("ij,ij->i", self.own[k][c], x), 0)


def _find(names: np.ndarray, x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    i = np.minimum(np.searchsorted(names, x), len(names) - 1)
    return i, names[i] == x


def fit(d: pd.DataFrame, change: np.ndarray, first: int) -> Model:
    """All pulls of the grid at once. `d`: only reports that are public. `change`: weather change by month."""
    month, quarter = d["month"].to_numpy(), d["month"].to_numpy() // 3
    y, X, at = trimmed(d["y"].to_numpy(), quarter), np.nan_to_num(change), month - first
    industries, j = np.unique(d["industry"].to_numpy(), return_inverse=True)
    companies, i = np.unique(d["company"].to_numpy(), return_inverse=True)

    def weight(cell):               # n companies together count as n / (1 + SHARED (n - 1)) independent ones
        n = np.bincount(cell)[cell]
        return 1 / (1 + SHARED * (n - 1))

    k = X.shape[1]
    A, b = moments(np.zeros(len(d), int), at, weight(quarter - quarter.min()), y, X, 1)
    everyone = np.stack([pull(A, b, s, np.zeros((1, k)))[0] for s in PULL_INDUSTRY])
    A, b = moments(j, at, weight(j * (quarter.max() + 1) + quarter), y, X, len(industries))
    by_industry = np.stack([pull(A, b, s, np.tile(e, (len(industries), 1))) for s, e in zip(PULL_INDUSTRY, everyone)])
    A, b = moments(i, at, np.ones(len(d)), y, X, len(companies))
    last = np.zeros(len(companies), int)
    order = np.argsort(month, kind="stable")
    last[i[order]] = j[order]                                               # industry at the newest report
    own = np.stack([pull(A, b, PULL_COMPANY[f], by_industry[a][last]) - by_industry[a][last] for a, f in PULLS])
    return Model(everyone, industries, by_industry, companies, own)


def skill(pred: np.ndarray, y: np.ndarray, when: np.ndarray) -> pd.Series:
    """Rank correlation of prediction and outcome among the reports of each quarter `when`."""
    r = pd.DataFrame({"p": pred, "y": y}).groupby(when).rank()
    r = r - r.groupby(when).transform("mean")
    s = pd.DataFrame({"py": r["p"] * r["y"], "pp": r["p"] ** 2, "yy": r["y"] ** 2}).groupby(when).agg(["sum", "size"])
    size = (s["pp"]["sum"] * s["yy"]["sum"]) ** .5
    return (s["py"]["sum"] / size.where(size > 0)).fillna(0)[s["py"]["size"] >= MIN_REPORTS]


def learn(d: pd.DataFrame, n: News, years: range) -> tuple[dict[int, tuple[Model, int]], pd.DataFrame]:
    """The model fitted at the end of each year with its chosen pull, and how well it did in the year after.

    Skill sets the news of the reported quarter against the change in profit. The weather *change* would flatter
    the model: weather changes and profit changes both tend to reverse after a year, so even with pure noise the
    coefficients learned from last year's report would seem to predict this year's."""
    first, last = d["month"].min(), d["month"].max()
    m = np.arange(first, last + 1)
    quarter_news = n.between(m - 3, m)
    change = quarter_news - n.between(m - 15, m - 12)
    d = d[np.isfinite(change).all(axis=1)[d["month"] - first]].reset_index(drop=True)
    public, when = d["public"], number(d["public"]) // 3
    models, past, rows = {}, [], []
    for year in years:
        train = d[public <= pd.Timestamp(year, 12, 31)]
        if train["month"].nunique() < 6:
            continue
        model = fit(train, change, first)
        score = np.mean(np.concatenate(past), axis=0).round(9) if past else np.zeros(len(PULLS))
        k = int(np.argmax(score)) if past else PULLS.index((1, 1))
        models[year] = model, k
        test = ((public > pd.Timestamp(year, 12, 31)) & (public <= pd.Timestamp(year + 1, 12, 31))).to_numpy()
        if not test.any():
            continue
        t, x = d[test], quarter_news[d["month"].to_numpy()[test] - first]
        got = pd.concat([skill(model.predict(q, t["company"].to_numpy(), t["industry"].to_numpy(), x), t["y"].to_numpy(), when[test])
                         for q in range(len(PULLS))], axis=1)
        if len(got):
            past.append(got.to_numpy())
            rows.append(pd.DataFrame({"year": year + 1, "quarter": got.index, "skill": got.iloc[:, k].to_numpy(), "reports": test.sum(),
                                      "pull_industry": PULL_INDUSTRY[PULLS[k][0]], "pull_company": PULL_COMPANY[PULLS[k][1]]}))
    table = pd.concat(rows, ignore_index=True) if rows else pd.DataFrame(columns=["year", "quarter", "skill", "reports"])
    return models, table


def show(tables: dict[str, pd.DataFrame], start: int = 1990, end: int = 2016) -> None:
    """Skill for the log. It uses no returns, and years from 2017 on are never printed."""
    for name, t in tables.items():
        t = t[t["year"].between(start, end)]
        if not len(t):
            print(f"[weather] {name}: no reports to judge", flush=True)
            continue
        print(f"[weather] {name}: rank correlation of predicted and later reported changes of {TARGETS[name]}")
        for year, g in t.groupby("year"):
            print(f"[weather] {year}  {g['skill'].mean():+.4f}  {g['reports'].iloc[0]:6d} reports  pulls "
                  f"{g['pull_industry'].iloc[0]:.0f}, {g['pull_company'].iloc[0]:.0f}")
        r = stats.mean_test(t.set_index("quarter")["skill"], 4)
        print(f"[weather] {start}-{end}  mean {r['mean']:+.4f}, t = {r['t']:.2f} over {len(t)} quarters (Newey-West, 4 lags)", flush=True)


def weather_signals(panel: pd.DataFrame, statements: pd.DataFrame, weather: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    """(signals for each row of the panel, skill tables). `statements`: cleaned and dated, from `fundamentals.clean`."""
    n = news(weather)
    names = np.unique(statements["gvkey"].astype(str))
    s = statements.assign(company=np.searchsorted(names, statements["gvkey"].astype(str)).astype(float))
    last = fnd.as_of(panel, s, ["company"], MAX_AGE_DAYS)
    has = last["company"].notna().to_numpy()
    month = number(panel["month"])
    x = n.between(number(last["datadate"][has]), month[has])                # weather that is in no report yet
    company, industry = last["company"].to_numpy()[has].astype(int), (panel["siccd"] // 100).fillna(-1).to_numpy()[has].astype(int)
    model_year = (month[has] + 1) // 12 - 1                                 # December already uses the model fitted that day
    out, tables = pd.DataFrame(np.nan, panel.index, list(TARGETS)), {}
    for name, item in TARGETS.items():
        d = reports(s, panel, item)
        d["company"] = np.searchsorted(names, d["gvkey"].astype(str))
        models, tables[name] = learn(d, n, range(FIRST_FIT, panel["month"].max().year + 1))
        v = np.full(has.sum(), np.nan)
        for year, (model, k) in models.items():
            r = model_year == year
            v[r] = model.predict(k, company[r], industry[r], x[r])
        out.loc[has, name] = v
    return out, tables


def add(db, panel: pd.DataFrame) -> pd.DataFrame:
    if not db.execute("SELECT count(*) FROM duckdb_views() WHERE view_name = 'weather'").fetchone()[0]:
        return panel
    weather = db.df("SELECT * FROM weather")
    db.seal.check(weather["known"])
    statements, _ = fnd.clean(fnd.load(db), load_protocol())
    signals, tables = weather_signals(panel, statements, weather)
    show(tables)
    return panel.join(signals)
