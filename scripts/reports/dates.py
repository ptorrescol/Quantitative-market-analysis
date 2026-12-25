"""Step 1c: the day each later report was filed, its industry and its company name.

    python scripts/reports/dates.py        needs step 1b for all years; completes $REPORTS/tok/YEAR_m.parquet

The later texts have no filing date, but the SEC's film number, which counts filings in the order they arrive. A report is
signed on the day it is filed or shortly before. So a report was filed no earlier than the latest signature among the
reports with smaller numbers, and on all but quiet days that is the day itself.
"""
import glob
import os

import numpy as np
import pandas as pd
from words import META, ROOT

FIRST = 2021                                            # first year of the later source


def order(film: pd.Series) -> pd.Series:
    """Film numbers start with the year, and then count without a fixed number of digits: 22987449 comes before 221054924."""
    text = film.astype("Int64").astype("string")
    return text.str[:2].astype(float) * 1e8 + text.str[2:].astype(float)


def filed(film: pd.Series, signed: pd.Series, near: int = 15, late: int = 5, few: int = 3) -> pd.Series:
    """Filing day of each report. Signatures far from their neighbours' are misprints. A day that fewer than `few`
    signatures carry is not certain; one day is added there, because too late is safe and too early is not."""
    d = pd.DataFrame({"at": order(film), "day": pd.to_datetime(signed, errors="coerce")}).dropna(subset="at").sort_values("at", kind="stable")
    n = (d["day"] - pd.Timestamp("2000-01-01")).dt.days.astype(float)
    n = n.where(d["day"].dt.year.sub(2000).between(d["at"] // 1e8 - 1, d["at"] // 1e8))
    usual = n.rolling(2 * near + 1, center=True, min_periods=5).quantile(0.8)
    good = n.where((n - usual).abs() <= late)
    # one report dated in the future must not move all later ones: a new day counts once a second report confirms it
    top = good.rolling(2 * near + 1, center=True, min_periods=1).apply(lambda x: np.sort(x[~np.isnan(x)])[-2:][0], raw=True)
    day = np.minimum(good, top).cummax().ffill()
    day = day + (day.map(good.value_counts()).fillna(0) < few)
    own = good.where((good - day).between(0, late))     # never before its own signature
    day = np.fmax(day, own)
    after = day.where(good.notna()).bfill().where(good.isna())      # no usable signature: as late as the next report that has one
    day = np.fmax(day, after.where(after - day <= 2 * late))
    first = (pd.to_datetime((2000 + d["at"] // 1e8).astype(int).astype(str) + "-01-01") - pd.Timestamp("2000-01-01")).dt.days
    day = day.where(day.isna(), np.fmax(day, first))    # film numbers start again every year
    return (pd.Timestamp("2000-01-01") + pd.to_timedelta(day, unit="D")).reindex(film.index)


def main() -> None:
    years = sorted(int(os.path.basename(p)[:4]) for p in glob.glob(f"{ROOT}/tok/*_m.parquet"))
    old = pd.concat([pd.read_parquet(f"{ROOT}/tok/{y}_m.parquet") for y in years if y < FIRST])
    old = old.assign(filed=pd.to_datetime(old["filing_date"], errors="coerce")).sort_values("filed").drop_duplicates("cik", keep="last").set_index("cik")
    new = pd.concat([pd.read_parquet(f"{ROOT}/tok/{y}_m.parquet") for y in years if y >= FIRST], ignore_index=True)
    new["filing_date"] = filed(new["film"], new["signed"]).dt.strftime("%Y-%m-%d").astype("string")
    for c in ("sic", "state_of_inc", "fiscal_year_end"):
        new[c] = new["cik"].map(old[c]).astype("string")
    new["company"] = new["company"].fillna(new["cik"].map(old["company"])).astype("string")
    for y, m in new.groupby("folder"):
        m[[*META, "folder", "film", "signed", "characters"]].reset_index(drop=True).to_parquet(f"{ROOT}/tok/{y}_m.parquet")
    print(len(new), "reports;", new[["filing_date", "period_of_report", "sic", "company"]].notna().mean().round(3).to_dict())


if __name__ == "__main__":
    main()
