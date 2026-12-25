"""Heat of furnace factories, measured from satellite images (H040, H041).

The images are measured beforehand by `scripts/heat/`. One row per factory and image: how much hotter the furnaces were
than in the same season of the three years before, seen by the same satellite, and the listed company that owned the
factory on that day. An image counts from 30 days after it was taken. Here each owner is given to its stock.

    factory_heat        average heat change over the company's factories, images known in the last 120 days
    factory_heat_within the same, compared with the other factories of the same industry in the same month
    factory_owner       yes for companies with factory heat at some time in the last 400 days

`sales_check` asks the question that comes before any return: does the heat of a quarter follow the sales of that quarter?
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from .company_links import link
from .report import md_table

WINDOW = (-120, 0)              # an image counts for 120 days from the day it was known
IN_QUARTER = (-61, 15)          # days around the quarter end: images of the quarter that were known 15 days after it
MIN_IMAGES = 3                  # per company
MIN_SHARE = 0.2                 # smaller stakes in a factory say little about the company
OWNER_DAYS = 400                # an owner is a company with an image of its factories in this time
SIGNALS = ["factory_heat", "factory_heat_within", "factory_count"]
INDUSTRY = {3312: "steel", 2911: "refineries", 3211: "glass", 3241: "cement", 3274: "lime"}


def owner_heat(images: pd.DataFrame, days: pd.DatetimeIndex, window: tuple[int, int] = WINDOW) -> pd.DataFrame:
    """One row per owner (cik) and day, from the images that became known inside the window around that day."""
    images = images[images["share"] >= MIN_SHARE].sort_values("known")
    known, parts = images["known"].to_numpy("datetime64[us]"), []
    for day in days:
        lo, hi = (np.searchsorted(known, np.datetime64(day + pd.Timedelta(days=k), "us"), side="right") for k in window)
        f = (images.iloc[lo:hi].groupby(["cik", "fid"])
             .agg(heat=("dh", "mean"), n=("dh", "size"), share=("share", "last"), sic=("sic", "last"), company=("company", "last")).reset_index())
        plant = f.drop_duplicates("fid")
        f["within"] = f["heat"] - f["sic"].map(plant.groupby("sic")["heat"].mean())
        f["a"], f["b"] = f["heat"] * f["share"], f["within"] * f["share"]
        g = f.groupby("cik").agg(company=("company", "last"), sic=("sic", lambda x: x.mode().iloc[0]), a=("a", "sum"), b=("b", "sum"),
                                 share=("share", "sum"), images=("n", "sum"), factory_count=("fid", "size")).reset_index()
        g = g[g["images"] >= MIN_IMAGES]
        if len(g):
            parts.append(g.assign(day=day, factory_heat=g["a"] / g["share"], factory_heat_within=g["b"] / g["share"]))
    if not parts:
        raise ValueError("no company has enough images")
    return pd.concat(parts, ignore_index=True).drop(columns=["a", "b", "share"])


def by_stock(db, days: pd.DatetimeIndex, window: tuple[int, int] = WINDOW) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The same with the company number of the stock (permco), and how many were found per year."""
    images = db.df("SELECT * FROM factory_heat")
    db.seal.check(images["known"])
    f = owner_heat(images, days, window)
    f, counts = link(db, f.assign(filed=f["day"], period=f["day"]))
    f = f[f["linked"]].sort_values(["factory_count", "cik"])
    return f.drop_duplicates(["permco", "day"], keep="last").reset_index(drop=True), counts


def available(db) -> bool:
    return bool(db.execute("SELECT count(*) FROM duckdb_views() WHERE view_name = 'factory_heat'").fetchone()[0])


def add(db, panel: pd.DataFrame) -> pd.DataFrame:
    if not available(db):
        return panel
    f, counts = by_stock(db, pd.DatetimeIndex(np.sort(panel["month"].unique())))
    print("company months with factory heat, and how their stock was found\n" + counts.to_string(index=False), flush=True)
    f["month"] = f["day"].astype(panel["month"].dtype)
    out = panel[["month", "permco"]].merge(f[["month", "permco", *SIGNALS]], on=["month", "permco"], how="left")
    out["factory_owner"] = recent_image(out, f)
    return panel.join(out[[*SIGNALS, "factory_owner"]].set_index(panel.index))


def recent_image(rows: pd.DataFrame, f: pd.DataFrame) -> pd.Series:
    """Did the company have factory heat at some month end of the last 400 days? The exam's coverage rule counts only these."""
    last = f[["permco", "month"]].assign(last=f["month"]).sort_values("month")
    left = rows[["permco", "month"]].assign(_row=np.arange(len(rows))).sort_values("month")
    m = pd.merge_asof(left, last.astype({"permco": left["permco"].dtype}), on="month", by="permco").sort_values("_row")
    return pd.Series(((m["month"] - m["last"]).dt.days <= OWNER_DAYS).to_numpy(), index=rows.index)


# ---- does heat follow the owner's sales? No returns from here on.

def sales_growth(statements: pd.DataFrame) -> pd.DataFrame:
    """Growth of quarterly sales over the same quarter of the year before (log), and that of the quarter before."""
    s = statements.loc[statements["saleq"] > 0, ["permno", "datadate", "avail", "saleq"]].copy()
    s["q"] = s["datadate"].dt.year * 12 + s["datadate"].dt.month
    s = s.sort_values("datadate").drop_duplicates(["permno", "q"], keep="last")
    old = s[["permno", "q", "saleq"]].assign(q=s["q"] + 12).rename(columns={"saleq": "old"})
    s = s.merge(old, on=["permno", "q"], how="left")
    s["growth"] = np.log(s["saleq"] / s["old"]).clip(-1, 1)
    for name, k in (("growth_before", 3), ("growth_next", -3)):
        s = s.merge(s[["permno", "q", "growth"]].assign(q=s["q"] + k).rename(columns={"growth": name}), on=["permno", "q"], how="left")
    return s.drop(columns=["old", "q"])


def sales_sample(db, statements: pd.DataFrame) -> pd.DataFrame:
    """One row per company and quarter, with heat that was known before the sales were."""
    s = sales_growth(statements).dropna(subset=["growth"])
    s = s.merge(db.df("SELECT permno, any_value(permco) AS permco FROM security GROUP BY 1"), on="permno")
    s = s.sort_values("permno").drop_duplicates(["permco", "datadate"])
    s["day"] = s["datadate"] + pd.offsets.MonthEnd(0)
    s = s[s["avail"] > s["day"] + pd.Timedelta(days=IN_QUARTER[1])]
    images = db.df("SELECT min(known) AS a, max(known) AS b FROM factory_heat").iloc[0]
    days = pd.date_range(images["a"], images["b"] + pd.Timedelta(days=62), freq="ME")
    f, _ = by_stock(db, days, IN_QUARTER)
    s["day"], f["day"] = s["day"].astype("datetime64[us]"), f["day"].astype("datetime64[us]")
    s = s.merge(f[["permco", "day", "sic", *SIGNALS]], on=["permco", "day"])
    s["industry"] = s["sic"].map(INDUSTRY)
    s["when"] = s["day"].dt.to_period("Q").astype(str)
    return s


def clustered(d: pd.DataFrame, y: str, xs: list[str]) -> dict:
    """Slope of `y` on the first of `xs`, inside industry and calendar quarter. Errors clustered by company and by quarter."""
    d = d.dropna(subset=[y, *xs])
    cell = [d["industry"], d["when"]]
    d = d[d.groupby(cell)[y].transform("size") >= 2]
    n, firms, whens = len(d), d["permco"].nunique(), d["when"].nunique()
    empty = {"rows": n, "companies": firms, "quarters": whens, "slope_pct": np.nan, "t": np.nan}
    if n < 100 or min(firms, whens) < 10:
        return empty
    g = d.groupby([d["industry"], d["when"]])
    inside = lambda c: (d[c] - g[c].transform("mean")).to_numpy()          # noqa: E731
    X, Y = np.column_stack([inside(c) for c in xs]), inside(y)
    bread = np.linalg.pinv(X.T @ X)
    b = bread @ X.T @ Y
    score = pd.DataFrame(X * (Y - X @ b)[:, None])

    def meat(keys):
        s = score.groupby(keys).sum().to_numpy()
        return s.T @ s * len(s) / (len(s) - 1)
    who, when = d["permco"].to_numpy(), d["when"].to_numpy()
    one = [bread @ meat(k) @ bread for k in (who, when)]
    both = one[0] + one[1] - bread @ meat([who, when]) @ bread
    var = max(both[0, 0], one[0][0, 0], one[1][0, 0])                        # never smaller than with one kind of cluster
    return {**empty, "slope_pct": 100 * b[0], "t": b[0] / np.sqrt(var)}


def sales_check(db, statements: pd.DataFrame, protocol) -> dict[str, pd.DataFrame]:
    s = sales_sample(db, statements)
    s = s[(s["day"] < protocol.date("holdout_start")) & (s["avail"] < protocol.date("holdout_start"))]
    s["heat"], s["heat_within"] = s["factory_heat"].clip(-5, 5), s["factory_heat_within"].clip(-5, 5)
    main, early = ["heat", "growth_before"], s["day"] < protocol.date("validation_start")
    rows = [("primary", s, "growth", main), ("1990-2009", s[early], "growth", main), ("2010-2016", s[~early], "growth", main),
            ("without last quarter's growth", s, "growth", ["heat"]),
            ("heat compared inside the industry", s, "growth", ["heat_within", "growth_before"]),
            ("sales of the next quarter", s, "growth_next", ["heat", "growth"]),
            ("companies with 3 or more factories", s[s["factory_count"] >= 3], "growth", main),
            ("without refineries", s[s["industry"] != "refineries"], "growth", main)]
    rows += [(name, s[s["industry"] == name], "growth", main) for name in INDUSTRY.values()]
    table = pd.DataFrame([{"test": name, **clustered(d, y, x)} for name, d, y, x in rows])
    counts = s.groupby([s["day"].dt.year.rename("year"), "industry"])["permco"].nunique().unstack(fill_value=0).reset_index()
    return {"sales": table, "companies": counts}


def write_sales_check(db, statements: pd.DataFrame, protocol, out: Path, title: str) -> dict:
    """Tables and a short summary in `out`. Returns the main line."""
    tables = sales_check(db, statements, protocol)
    out.mkdir(parents=True, exist_ok=True)
    for name, t in tables.items():
        t.to_csv(out / f"{name}.csv", index=False)
    first = tables["sales"].iloc[0]
    hurdle = protocol["tests"]["hurdle_t"]
    verdict = "too little data" if np.isnan(first["t"]) else f"heat follows sales (t of {hurdle} or more)" if first["t"] >= hurdle else "not shown"
    text = [f"# {title}", "", "No stock return is used here, and nothing dated 2017 or later.", "", f"**{verdict}**", "",
            "`slope_pct`: extra sales growth, in percent, per degree of extra heat.", "", md_table(tables["sales"]), ""]
    (out / "SUMMARY.md").write_text("\n".join(text))
    return {**first.to_dict(), "verdict": verdict}
