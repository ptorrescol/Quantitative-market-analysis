"""Factor construction and the comparison with published returns."""
import zipfile

import numpy as np
import pandas as pd
import pytest

from edgetest import calibrate, published
from edgetest.calibrate import compare
from edgetest.config import load_data_config, load_protocol
from edgetest.factors import build_factors
from edgetest.seal import closed

FACTORS = """This file was created using the 202510 CRSP database.
The 1-month TBill rate data are from Ibbotson.

,Mkt-RF,SMB,HML,RMW,CMA,RF
201611,    4.86,   7.04,   8.19,  -0.45,   3.70,   0.01
201612,    1.81,   0.04,   3.53,   1.09,  -0.29,   0.03
201701,    1.94, -99.99,  -2.76,  -0.08,  -0.99,   0.04

 Annual Factors: January-December
,Mkt-RF,SMB,HML,RMW,CMA,RF
  2016,   13.3,   6.7,   22.7,  1.0,  9.4,  0.2
"""


def test_parse_reads_only_the_first_monthly_table():
    d = published.parse(FACTORS)
    assert len(d) == 3 and d.loc["2016-12-31", "HML"] == pytest.approx(.0353) and np.isnan(d["SMB"].iloc[-1])


def write_published(folder, ours: pd.DataFrame, deciles):
    """Published-format files made from our own factors plus small noise."""
    folder.mkdir(parents=True)
    r = np.random.default_rng(0)

    def put(key, frame):
        rows = [",".join([d.strftime("%Y%m")] + [f"{100 * v:.4f}" for v in x]) for d, x in zip(frame.index, frame.to_numpy())]
        text = "Value Weight Returns -- Monthly\n\n," + ",".join(map(str, frame.columns)) + "\n" + "\n".join(rows) + "\n\n"
        with zipfile.ZipFile(folder / published.FILES[key], "w") as z:
            z.writestr("x.csv", text)

    x = ours.dropna() + r.normal(0, .0005, ours.dropna().shape)
    f5 = x[["MKT", "SMB", "HML", "RMW", "CMA"]].rename(columns={"MKT": "Mkt-RF"}).assign(RF=0.0)
    put("factors5", f5)
    put("mom", x[["MOM"]].rename(columns={"MOM": "Mom"}))
    put("strev", -x[["STREV"]])                                          # wrong sign on purpose
    for col, d in deciles.items():
        put(f"dec_{col}", d.dropna())


def test_calibration_passes_matches_and_catches_a_wrong_factor(market, protocol, tmp_path):
    factors, deciles = build_factors(market.panel, market.statements)
    write_published(tmp_path / "pub", factors, deciles)
    checks = calibrate.run(market.db, protocol, tmp_path / "calibration", tmp_path / "pub", load_data_config(root="x")).checks
    ok = checks.set_index("factor")["pass"]
    assert ok.drop("STREV").all() and not ok["STREV"]
    assert (checks["months"] <= 324).all()
    diag = pd.read_csv(tmp_path / "calibration" / "diagnosis_alternative_builds.csv")
    assert set(diag["build"]) >= {"as used", "no report-date rule"}
    dec = pd.read_csv(tmp_path / "calibration" / "decile_check.csv")
    assert dec.query("sort in ['me', 'bm']")["corr"].min() > .999


def test_june_portfolios_use_last_years_accounts(market):
    from edgetest.factors import companies, june_characteristics
    permco = market.panel.drop_duplicates("permno").set_index("permno")["permco"]
    j = june_characteristics(companies(market.panel), market.statements, permco)
    s = market.statements[market.statements["datadate"].dt.month == 12]
    s = s.assign(june=s["datadate"].dt.year + 1)
    m = j.merge(s, on=["permno", "june"], suffixes=("", "_true")).dropna(subset=["op_true"])
    assert len(m) > 1000
    np.testing.assert_allclose(m["op"], m["op_true"])
    assert (m["avail"] <= m["month"]).all()


def test_missing_downloads_are_reported(protocol, tmp_path, monkeypatch):
    def no_network(*a, **k):
        raise OSError("blocked")
    monkeypatch.setattr(published.urllib.request, "urlopen", no_network)
    assert len(published.fetch(tmp_path / "p")) == len(published.FILES)
    assert published.load(tmp_path / "p", closed(protocol)) == {}


def test_unreadable_file_is_skipped(protocol, tmp_path):
    with zipfile.ZipFile(tmp_path / published.FILES["mom"], "w") as z:
        z.writestr("x.csv", "not a table")
    assert published.load(tmp_path, closed(protocol)) == {}


def test_company_return_covers_every_share_class():
    from edgetest.factors import companies
    p = pd.DataFrame({"month": pd.Timestamp("2000-01-31"), "permco": [1, 1, 2, 3, 3], "permno": [1, 2, 3, 4, 5],
                      "cap": [300., 100, 50, 10, 30], "me": [400., 400, 50, 40, 40], "fwd_ret": [.1, -.1, .2, .5, np.nan]})
    c = companies(p).set_index("permco")
    assert c["permno"].tolist() == [1, 3, 5]
    np.testing.assert_allclose(c["firm_ret"], [.05, .2, .5])


@pytest.mark.parametrize("gap_pct, noise_pct, ok", [(0.003, 0.01, True), (0.04, 0.05, True), (0.06, 0.05, False),
                                                    (-0.06, 0.05, False), (0.06, 1.0, True)])
def test_gap_fails_only_when_significant_and_large(gap_pct, noise_pct, ok):
    rng = np.random.default_rng(3)
    idx = pd.date_range("1990-01-31", periods=324, freq="ME")
    theirs = pd.Series(rng.normal(0.005, 0.045, 324), index=idx)
    noise = rng.normal(0, 1, 324)
    noise = (noise - noise.mean()) / noise.std()
    r = compare(theirs + (gap_pct + noise_pct * noise) / 100, theirs, load_protocol())
    assert abs(r["diff_pct"] - gap_pct) < 1e-9
    assert (abs(r["diff_t"]) > 2) == (noise_pct < 1)
    assert r["pass"] is ok
