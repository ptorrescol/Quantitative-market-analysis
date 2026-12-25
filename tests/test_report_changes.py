"""Links between SEC filers and stocks, and the report signals, against slow, separate calculations."""
import numpy as np
import pandas as pd
import pytest

from edgetest.company_links import alike, by_accounts, by_name, link, one_filer, tokens
from edgetest.report_changes import MAX_AGE, SIGNALS, add


@pytest.mark.parametrize("a, b, same", [
    ("INTERNATIONAL BUSINESS MACHINES CORP", "INTERNATIONAL BUSINESS MACHS COR; COM NONE; CONS", True),
    ("AT&T CORP", "A T & T CORP; COM NONE", True), ("ALLIED WASTE INDUSTRIES INC /DE/", "ALLIED WASTE INDS INC", True),
    ("PACIFIC GAS & ELECTRIC CO", "PACIFIC GAS & ELEC CO", True), ("U.S. PHYSICAL THERAPY INC /NV", "U S PHYSICAL THERAPY INC", True),
    ("AMAZON COM INC", "AMAZON.COM INC", True), ("FIRST UNION CORP", "FIRST UNITED CORP", False), ("FACEBOOK INC", "META PLATFORMS INC", False),
    ("FIRST FINANCIAL CORP", "FIRST FINANCIAL BANCORP", False), ("FIRST CITIZENS BANC CORP", "FIRST CITIZENS BANCSHARES INC", False),
    ("KBS REIT III", "KBS REIT II", False), ("VERTEX PHARMACEUTICALS INC / MA", "VERTEX PHARMACEUTICALS INC", True),
    ("BERKSHIRE HATHAWAY INC", "BERKSHIRE HATHAWAY INC DEL", True), ("UNITED STATES STEEL CORP", "UNITED STATES SURGICAL CORP", False)])
def test_names(a, b, same):
    x, y = tokens(a), tokens(b)
    assert (x == y or alike(x, y)) is same


def names(rows):
    d = pd.DataFrame(rows, columns=["permco", "name", "start", "end", "siccd"])
    return d.assign(start=pd.to_datetime(d["start"]), end=pd.to_datetime(d["end"]))


def filing(company, filed, sic="1000"):
    return pd.DataFrame({"row": [0], "company": [company], "filed": pd.to_datetime([filed]), "sic": [sic]})


def test_name_counts_only_on_its_dates():
    n = names([(1, "GOLDEN APPLE INC", "1990-01-01", "1999-12-31", 1000), (2, "GOLDEN APPLE INC", "2005-01-01", "2016-12-31", 1000)])
    assert by_name(filing("Golden Apple Inc", "1998-03-01"), n)["permco"].tolist() == [1]
    assert by_name(filing("Golden Apple Inc", "2006-03-01"), n)["permco"].tolist() == [2]
    assert by_name(filing("Golden Apple Inc", "2002-03-01"), n).empty


def test_name_of_two_companies_is_not_used():
    n = names([(1, "GOLDEN APPLE INC", "1990-01-01", "1999-12-31", 1000), (2, "GOLDEN APPLE CORP", "1990-01-01", "1999-12-31", 1000)])
    assert by_name(filing("Golden Apple", "1998-03-01"), n).empty
    assert by_name(filing("Golden Apple Corp.", "1998-03-01"), n)["permco"].tolist() == [2]       # the legal form decides


def test_exact_name_beats_a_similar_one():
    n = names([(1, "GOLDEN ELECTRIC INC", "1990-01-01", "1999-12-31", 1000), (2, "GOLDEN ELEC INC", "1990-01-01", "1999-12-31", 1000)])
    assert by_name(filing("Golden Electric Inc", "1998-03-01"), n)["permco"].tolist() == [1]


def test_later_name_is_not_known_before_the_change():
    n = names([(1, "OLD THING INC", "2000-01-01", "2014-06-30", 1000), (1, "GOLDEN APPLE INC", "2014-07-01", "2016-12-31", 1000)])
    assert by_name(filing("Golden Apple Inc", "2014-02-20"), n).empty
    assert by_name(filing("Golden Apple Inc", "2014-07-20"), n)["permco"].tolist() == [1]
    assert by_name(filing("Old Thing Inc", "1999-09-01"), n)["permco"].tolist() == [1]          # before the first trading day


def test_one_word_names_need_the_industry_or_the_full_name():
    n = names([(1, "TARGET CORP", "1990-01-01", "2016-12-31", 5331)])
    assert by_name(filing("Target Group Inc.", "2010-03-01", "2833"), n).empty
    assert len(by_name(filing("Target Corp", "2010-03-01", "9999"), n)) == len(by_name(filing("Target Inc", "2010-03-01", "5300"), n)) == 1


def test_a_subsidiary_does_not_take_the_stock_of_its_parent():
    day = pd.to_datetime
    f = pd.DataFrame([(1, 10, day("2010-03-01"), True, 2), (1, 11, day("2010-03-20"), False, 1), (1, 11, day("2011-02-20"), False, 1),
                      (1, 10, day("2011-03-01"), True, 2),
                      (2, 20, day("2010-03-01"), False, 2), (2, 21, day("2010-03-01"), False, 1),        # the full name wins
                      (3, 30, day("2010-03-01"), False, 2), (3, 31, day("2011-03-01"), True, 2),        # a new parent replaces the old filer
                      (3, 30, day("2011-03-05"), False, 2)], columns=["permco", "cik", "filed", "accounts", "same"])
    assert one_filer(f).tolist() == [True, False, False, True, True, False, True, True, False]


def test_links_find_the_true_stock(market):
    f = market.db.df("SELECT * FROM report_changes")
    got, counts = link(market.db, f)
    market_end = got.loc[~got["linked"], "permco"].map(market.panel.groupby("permco")["month"].max())
    assert (got.loc[~got["linked"], "filed"] > market_end).all()             # only reports filed after the stock was gone
    got = got[got["linked"]]
    assert (got["permco"] == got["cik"] - 1_000_000 + 50000).all()
    assert {"both", "accounts", "name"} <= set(got["route"]) and "disagree" not in counts
    index = (got["cik"] - 1_010_001).astype(int)
    assert (got.loc[index % 3 == 0, "route"] == "name").all()                # no CIK in the accounts
    assert not ((index % 30) == 9).any()                                     # neither a CIK nor the name


def test_disagreement_is_left_out(market):
    f = market.db.df("SELECT * FROM report_changes WHERE filed BETWEEN DATE '2006-01-01' AND DATE '2006-12-31'")
    f["cik"] = f["cik"].sample(frac=1, random_state=0).to_numpy()
    got, counts = link(market.db, f)
    assert counts["disagree"].sum() > 20
    assert not got.loc[got["route"] == "disagree", "linked"].any()
    by = got[got["route"] == "both"]
    assert (by["permco"] == by["cik"] - 1_000_000 + 50000).all()


@pytest.mark.parametrize("month", ["1996-04-30", "2006-02-28", "2006-03-31", "2015-12-31"])
def test_signals_by_hand(market, month):
    month, p, truth = pd.Timestamp(month), market.panel, market.truth["reports"]
    linked = set(link(market.db, market.db.df("SELECT * FROM report_changes"))[0]["cik"])
    now, checked = p[p["month"] == month].set_index("permno"), 0
    for permno, row in now.iterrows():
        f = truth[(truth["permno"] == permno) & (truth["filed"] < month)]
        r = f.sort_values("filed").iloc[-1] if len(f) and permno + 1_000_000 in linked else None
        age = (month - r["filed"]).days - 1 if r is not None else None
        ok = r is not None and age <= MAX_AGE and np.isfinite(r["jaccard"])
        for name, value in (() if not ok else (("rewrite", 1 - r["jaccard"]), ("rewrite_own", (r["own_added"] + r["own_removed"]) / 2),
                                              ("bad_words", 1000 * (r["bad_added"] - r["bad_removed"]) / r["n_new"]))):
            assert row[name] == pytest.approx(value)
        if ok and age > 92 or not ok:
            assert np.isnan(row["rewrite_fresh"])
        if not ok:
            assert row[["rewrite", "rewrite_own", "bad_words", "rewrite_quiet"]].isna().all()
        checked += ok
    assert checked > 50


def test_quiet_part_is_unrelated_to_what_the_numbers_show(market):
    p = market.panel[market.panel["month"] == "2006-06-30"].dropna(subset=["rewrite_quiet"])
    assert len(p) > 60
    for x in (p["inv"].abs(), p["mom"].abs(), p["roe"].abs(), p["size"]):
        assert abs(np.corrcoef(p["rewrite_quiet"], x.rank())[0, 1]) < .05


def test_later_reports_do_not_move_the_signal(market):
    db, base = market.db, market.panel.drop(columns=SIGNALS)
    view = db.execute("SELECT sql FROM duckdb_views() WHERE view_name = 'report_changes'").fetchone()[0]
    before = add(db, base)
    try:
        db.execute(view.replace("CREATE VIEW", "CREATE OR REPLACE VIEW").rstrip(";") + " AND filed < DATE '2007-01-01'")
        after = add(db, base)
    finally:
        db.execute(view.replace("CREATE VIEW", "CREATE OR REPLACE VIEW"))
    early = base["month"] < "2007-01-01"
    pd.testing.assert_frame_equal(before.loc[early, SIGNALS], after.loc[early, SIGNALS])
    assert after.loc[base["month"] >= "2008-06-01", "rewrite"].isna().all() and before.loc[~early, "rewrite"].notna().any()


def test_nothing_after_the_seal(make_market):
    m = make_market(poison=True)
    assert m.db.df("SELECT max(filed) AS d FROM report_changes")["d"].iloc[0] < pd.Timestamp("2017-01-01")
    assert m.panel["rewrite"].max() <= 1 and m.panel["bad_words"].abs().max() < 100


def test_a_report_without_a_stock_ends_the_one_before(market):
    f = market.truth["reports"].drop(columns="permno")
    f = f[f["filed"] < "2007-01-01"].copy()
    one = f["cik"].min()                                                     # known by its name only
    f.loc[(f["cik"] == one) & (f["filed"] >= "2006-01-01"), "company"] = "Something Else Ltd"
    got, _ = link(market.db, f)
    last = got[got["cik"] == one].sort_values("filed").iloc[-1]
    assert last["filed"] >= pd.Timestamp("2006-01-01") and not last["linked"] and last["permco"] == one - 1_000_000 + 50000


def test_text_comparison_against_plain_python():
    pytest.importorskip("numba")
    pytest.importorskip("pysentiment2")
    import sys
    from edgetest.config import REPO
    sys.path.insert(0, str(REPO / "scripts" / "reports"))
    import compare as c
    c.BITS = 30
    rng = np.random.default_rng(0)
    old = {i: np.empty(0, np.uint32) for i in range(len(c.ITEMS))}
    new = dict(old)
    text = rng.integers(0, 400, 3000).astype(np.uint32)
    old[0], old[8], old[10] = text[:1500], text[1500:2500], text[2500:]
    changed = np.concatenate([text[:700], rng.integers(1000, 2000, 90).astype(np.uint32), text[800:1500], text[2500:2700]])
    new[0], new[8] = changed, text[1500:2500]                                # 100 words dropped, 90 new, 200 moved here from item 8
    no = np.zeros(len(c.ITEMS), bool)
    seen = c.Seen()
    got = c.compare(new, old, seen, no, no)

    def runs(t):
        return {tuple(t[i:i + 5]) for i in range(len(t) - 4)}

    def lost(t, other):
        t, kept = list(t), set()
        for i in range(len(t) - 4):
            if tuple(t[i:i + 5]) in other:
                kept |= set(range(i, i + 5))
        return 1 - len(kept) / len(t)

    a, b = np.concatenate([new[0], new[8]]), np.concatenate([old[0], old[8]])
    assert got["added"] == pytest.approx(lost(a, runs(list(old[0])) | runs(list(old[8])) | runs(list(old[10]))))
    assert got["removed"] == pytest.approx(lost(b, runs(list(new[0])) | runs(list(new[8]))))
    assert got["added"] == pytest.approx(90 / len(a), abs=.005) and got["own_added"] == got["added"]
    for _ in range(3):                                                       # three earlier reports with the same new text
        seen.add(np.unique(c.grams(changed[690:800], c.BOILER)))
    assert c.compare(new, old, seen, no, no)["own_added"] == 0
    cut = no.copy()
    cut[0] = True
    assert c.compare(new, old, seen, cut, no) is None                        # broken off in one year: less than half is left


def test_two_names_in_one_are_both_tried():
    n = names([(1, "SUNOCO INC", "1998-11-01", "2012-10-05", 2911), (2, "OTHER THING INC", "1990-01-01", "2016-12-31", 2911)])
    assert by_name(filing("Sun Co Inc / Sunoco Inc", "2005-03-01", "2911"), n)["permco"].tolist() == [1]
    assert by_name(filing("Sunoco Inc / Other Thing Inc", "2005-03-01", "2911"), n).empty                      # two companies: neither
    assert by_name(filing("Sunoco Inc / DE", "2005-03-01", "2911"), n)["permco"].tolist() == [1]


def test_a_number_first_seen_in_later_accounts_does_not_change_the_years_before():
    day = pd.Timestamp
    f = pd.DataFrame({"row": [0, 1], "cik": [7, 7], "filed": [day("2015-03-01"), day("2018-03-01")], "period": [day("2014-12-31"), day("2017-12-31")]})
    a = pd.DataFrame({"gvkey": ["a", "a"], "cik": [None, "0000000007"], "datadate": [day("2014-12-31"), day("2017-12-31")], "permno": [1, 1]})
    permco = pd.Series({1: 50})
    assert by_accounts(f, a, permco)["row"].tolist() == [0, 1]
    assert by_accounts(f, a, permco, day("2017-01-01"))["row"].tolist() == [1]


def test_an_old_filer_does_not_wipe_out_its_new_parent(market):
    """After a reorganisation the holding company reports for the stock, but the old operating company keeps filing.
    The accounts hold only the number of the new one, so the old one cannot be found any more."""
    f = market.db.df("SELECT * FROM report_changes")
    linked = link(market.db, f)[0]
    cik = linked.loc[linked["route"] == "name"].groupby("cik")["filed"].nunique().idxmax()
    own = f[f["cik"] == cik].sort_values("filed")
    change = own["filed"].iloc[len(own) // 2]
    parent = own.assign(cik=np.where(own["filed"] >= change, 99_000_000, cik))
    subsidiary = own[own["filed"] >= change].assign(company="UNRELATED WORDS LLC", filed=lambda x: x["filed"] + pd.Timedelta(days=5), jaccard=np.nan)
    got = link(market.db, pd.concat([f[f["cik"] != cik], parent, subsidiary], ignore_index=True))[0]
    company = linked.loc[linked["cik"] == cik, "permco"].iloc[0]
    got = got[(got["permco"] == company) & (got["filed"] > change + pd.Timedelta(days=5))]
    assert len(got) and (got["cik"] == 99_000_000).all() and got["linked"].all()


def test_later_listings_and_accounts_do_not_change_the_years_before():
    day = pd.Timestamp
    n = names([(1, "GOLDEN APPLE INC", "1990-01-01", "2020-12-31", 1000), (2, "GOLDEN APPLE INC", "2017-02-01", "2020-12-31", 1000)])
    assert by_name(filing("Golden Apple Inc", "2016-11-01"), n).empty
    assert by_name(filing("Golden Apple Inc", "2016-11-01"), n, day("2017-01-01"))["permco"].tolist() == [1]
    f = pd.DataFrame({"row": [0], "cik": [7], "filed": [day("2016-12-31")], "period": [day("2016-12-31")]})
    a = pd.DataFrame({"gvkey": "a", "cik": "7", "datadate": [day("2016-10-31"), day("2017-01-31")], "permno": [1, 2]})
    permco = pd.Series({1: 50, 2: 60})
    assert by_accounts(f, a, permco)["permco"].tolist() == [60] and by_accounts(f, a, permco, day("2017-01-01"))["permco"].tolist() == [50]


def test_a_yearly_filer_keeps_its_company():
    """Found by name only. Another filer with the same words comes a few days earlier every year."""
    day = pd.to_datetime
    f = pd.DataFrame([(1, 10, day("2010-03-01"), False, 1), (1, 11, day("2011-02-20"), False, 1), (1, 10, day("2011-03-01"), False, 1)],
                     columns=["permco", "cik", "filed", "accounts", "same"])
    assert one_filer(f).tolist() == [True, False, True]
