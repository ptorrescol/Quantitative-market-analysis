"""The flow of scientists (H050) on small hand-made careers."""
import sys

import numpy as np
import pandas as pd
import pytest

from edgetest.config import REPO
from edgetest.extra import as_of_value
from edgetest.portfolios import SortSpec, run_sort
from edgetest.stats import mean_test
from edgetest.synthetic import simulate_panel

sys.path.insert(0, str(REPO / "scripts"))
from build_scientists import moves, owners, score, signal_file, strangers, traded  # noqa: E402

UNI, LAB, LAB2, RIVAL, STARTUP = 1, 10, 11, 20, 30          # places of work
COMPANIES = np.array([LAB, LAB2, RIVAL, STARTUP])
F, G = 100, 200                                             # listed companies
OWN = pd.DataFrame([(LAB, F, 1990, 9999), (LAB2, F, 1990, 9999), (RIVAL, G, 1990, 9999)], columns=["inst", "firm", "since", "until"])


def career(author, *stays):
    return [(author, inst, y) for inst, years in stays for y in years]


def people(*careers):
    return pd.DataFrame([x for c in careers for x in c], columns=["author", "inst", "year"])


def one(work, own=OWN, year=2000):
    return moves(work, own, COMPANIES, year).set_index("firm")


def crowd(n=20, place=LAB, first=1000):
    """People who stay, so that no single move is a large part of a place."""
    return [career(first + i, (place, range(1995, 2010))) for i in range(n)]


def test_who_joins_and_who_leaves():
    work = people(*crowd(), *crowd(20, RIVAL, 2000),
                  career(1, (UNI, [1998]), (LAB, [2000])),                         # joins from a university
                  career(2, (LAB, [2000])),                                        # first job: nowhere before, so no arrival
                  career(3, (RIVAL, [1999]), (LAB, [2000])),                       # leaves the rival for us
                  career(4, (LAB, [1994]), (UNI, [1998]), (LAB, [2000])),          # comes back: not a new face
                  career(5, (LAB, [1997]), (UNI, [2000])),                         # leaves, last seen three years ago
                  career(6, (LAB, [1996]), (UNI, [2000])),                         # left too long ago to count now
                  career(7, (LAB, [1999])),                                        # no paper this year: not a departure
                  career(8, (LAB, [1999]), (LAB2, [2000]), (UNI, [2000])),         # moves between our own labs
                  career(9, (LAB, [1999]), (LAB, [2000]), (UNI, [2000])))          # here and at a university
    m = one(work)
    assert m.loc[F, ["staff", "joined", "left"]].tolist() == [20 + 4, 2, 1]
    assert m.loc[G, ["staff", "joined", "left"]].tolist() == [21, 0, 1]


def test_a_takeover_brings_no_moves():
    """F buys the rival in 2000. Its people keep their place of work, or already sign as F."""
    work = people(*crowd(), *crowd(8, RIVAL, 2000),
                  *[career(3000 + i, (RIVAL, range(1995, 2000)), (LAB, range(2000, 2003))) for i in range(12)])
    bought = pd.DataFrame([(LAB, F, 1990, 9999), (RIVAL, G, 1990, 2000), (RIVAL, F, 2000, 9999)], columns=OWN.columns)
    m = one(work, bought)
    assert m.index.tolist() == [F] and m.loc[F, ["staff", "joined", "left"]].tolist() == [40, 0, 0]
    assert one(work, bought, 2001).loc[F, ["joined", "left"]].tolist() == [0, 0]
    sold = one(work, bought, 1999)
    assert sold.loc[G, "staff"] == 20 and sold.loc[G, "left"] == 0


def test_a_whole_group_that_changes_its_name_does_not_count():
    """Half of a lab turns up at one new address in one year. Four single moves to the same place do count."""
    rest = crowd(12)
    group = people(*rest, *crowd(20, RIVAL, 2000), *[career(3000 + i, (LAB, [1998, 1999]), (RIVAL, [2000])) for i in range(12)])
    m = one(group)
    assert m.loc[F, "left"] == 0 and m.loc[G, "joined"] == 0
    few = people(*rest, *crowd(20, RIVAL, 2000), *[career(3000 + i, (LAB, [1998, 1999]), (RIVAL, [2000])) for i in range(4)])
    m = one(few)
    assert m.loc[F, "left"] == 4 and m.loc[G, "joined"] == 4


def test_a_group_does_not_count_as_leavers_in_later_years_either():
    group = people(*crowd(12), *crowd(20, RIVAL, 2000),
                   *[career(3000 + i, (LAB, [1998, 1999]), (RIVAL, range(2000, 2005))) for i in range(12)])
    for y in (2000, 2001, 2002, 2003):
        m = one(group, year=y)
        assert m.loc[F, "left"] == 0 and m.loc[G, "joined"] == 0


def test_everybody_joins_once_and_leaves_once():
    work = people(*crowd(), *crowd(20, RIVAL, 2000), career(1, (UNI, [1995]), (LAB, [1997, 1998]), (UNI, [2000, 2001, 2002])))
    got = {y: one(work, year=y).loc[F, ["joined", "left"]].tolist() for y in range(1996, 2003)}
    assert got == {1996: [0, 0], 1997: [1, 0], 1998: [0, 0], 1999: [0, 0], 2000: [0, 1], 2001: [0, 0], 2002: [0, 0]}


def test_guests_who_never_had_only_the_company_do_not_count():
    """A professor who signs with the university and the lab is no staff, no arrival and no departure."""
    guest = career(1, (UNI, range(1994, 2003)), (LAB, [1998, 1999]))
    for y in (1998, 1999, 2000, 2001):
        assert one(people(*crowd(), guest), year=y).loc[F, ["staff", "joined", "left"]].tolist() == [20, 0, 0]
    hired = career(1, (UNI, range(1994, 2000)), (LAB, range(1998, 2003)))           # signs with both, then only with the lab
    got = [one(people(*crowd(), hired), year=y).loc[F, "joined"] for y in range(1998, 2003)]
    assert got == [0, 0, 1, 0, 0]


def random_careers(seed=0):
    rng = np.random.default_rng(seed)
    rows = [(a, int(inst), y) for a in range(400) for y in range(1990, 2010) if rng.random() < .3
            for inst in rng.choice([UNI, LAB, LAB2, RIVAL, STARTUP, 40, 41], 1 + (rng.random() < .2), replace=False)]
    return people(rows), rng


def test_later_years_change_nothing():
    work, rng = random_careers()
    later = work["year"] > 2000
    new = work[later].assign(inst=rng.integers(1, 50, later.sum()), author=rng.integers(0, 900, later.sum()))
    changed = pd.concat([work[~later], new])
    for y in (1995, 2000):
        want = moves(work, OWN, COMPANIES, y)
        assert want["joined"].sum() > 5 and want["left"].sum() > 5
        pd.testing.assert_frame_equal(want, moves(work[~later], OWN, COMPANIES, y))
        pd.testing.assert_frame_equal(want, moves(changed, OWN, COMPANIES, y))
    assert not moves(work, OWN, COMPANIES, 2002).equals(moves(changed, OWN, COMPANIES, 2002))


def test_people_who_never_worked_at_a_company_do_not_matter():
    """The download keeps only people who some day worked at a company. That choice knows the future, so it may not count."""
    work = people(*crowd(), *[career(1 + i, (UNI, [1999]), (LAB, [2000])) for i in range(6)])
    more = pd.concat([work, people(*crowd(200, UNI, 5000))])
    pd.testing.assert_frame_equal(moves(work, OWN, COMPANIES, 2000), moves(more, OWN, COMPANIES, 2000))
    assert one(work).loc[F, "joined"] == 6


def test_later_papers_do_not_change_earlier_owners():
    work, rng = random_careers(1)
    papers = work[work["inst"].isin([LAB, RIVAL])].assign(firm=lambda d: d["inst"].map({LAB: F, RIVAL: G}))[["author", "firm", "year"]]
    later = papers["year"] > 2000
    other = papers.assign(firm=np.where(later, 999, papers["firm"]))
    alive = lambda o, y: o[(o["since"] <= y) & (o["until"] > y)].set_index("inst")["firm"].sort_index()      # noqa: E731
    a, b = owners(work, papers, COMPANIES), owners(work, other, COMPANIES)
    for y in range(1990, 2001):
        pd.testing.assert_series_equal(alive(a, y), alive(b, y))
    assert alive(a, 2000)[LAB] == F and alive(a, 2000)[RIVAL] == G and alive(b, 2005)[LAB] == 999


def test_owners_follow_a_sale_and_stay_after_the_last_paper():
    work = people(*crowd(30), *crowd(30, RIVAL, 2000))
    f = work[(work["author"] % 2 == 0) & (work["year"] <= 2005)]                   # half of the people are in DISCERN
    papers = f.assign(firm=np.where(f["inst"] == RIVAL, G, np.where(f["year"] < 2000, F, 300)))[["author", "firm", "year"]]
    o = owners(work, papers, COMPANIES)
    at = lambda inst, y: o.loc[(o["inst"] == inst) & (o["since"] <= y) & (o["until"] > y), "firm"].tolist()   # noqa: E731
    assert at(LAB, 1999) == [F] and at(LAB, 2000) == [300] and at(LAB, 2009) == [300] and at(RIVAL, 1994) == []
    gone = owners(work, papers[(papers["firm"] != 300) | (papers["year"] > 2001)], COMPANIES)
    assert gone[(gone["inst"] == LAB) & (gone["since"] <= 2000) & (gone["until"] > 2000)].empty                # sold to somebody unlisted


def test_an_owner_with_another_name_must_win_three_times():
    """Contract labs and customers write papers with a company for a year. That does not make them its property."""
    work = people(*crowd(30), *crowd(30, RIVAL, 2000))
    papers = work[work["author"] % 2 == 0].assign(name=lambda d: np.where(d["inst"] == LAB, "ACME PHARM INC", "OTHER CORP"))
    papers = papers.assign(firm=papers["inst"].map({LAB: F, RIVAL: G}))[["author", "firm", "year", "name"]]
    places = pd.DataFrame({"inst": [LAB, RIVAL], "names": [["Acme Pharmaceuticals (United States)"], ["Travel Agency (Spain)"]]})
    free, strict = owners(work, papers, COMPANIES), owners(work, papers, COMPANIES, places=places)
    first = lambda o, inst: o.loc[o["inst"] == inst, "since"].min()             # noqa: E731
    assert first(strict, LAB) == first(free, LAB) and first(strict, RIVAL) == first(free, RIVAL) + 2


def test_names_that_belong_together():
    papers = pd.DataFrame({"firm": [1, 2, 3, 4], "name": ["APPL MAT INC", "INTL BUSINESS MACH CORP", "NOVELL PHARM INC", "PHARM TECH INC"]})
    places = pd.DataFrame({"inst": [1, 2, 3, 4], "names": [["Applied Materials (Israel)"], ["Big Blue", "IBM"], ["Micro Focus", "Novell"],
                                                           ["Aptiv (Germany)"]]})
    assert strangers(places, papers, pd.DataFrame({"inst": [1, 2, 3, 4, 1], "firm": [1, 2, 3, 4, 3]})) == {(4, 4), (1, 3)}


def test_small_groups_get_no_score():
    m = pd.DataFrame({"firm": [1, 2], "staff": [9, 15], "joined": [5, 4], "left": [0, 1], "year": 2000})
    s = score(m)
    assert s["firm"].tolist() == [2] and s["value"].iloc[0] == pytest.approx(3 / 20)


def test_new_stock_number_after_a_bankruptcy():
    firms = pd.DataFrame({"firm": [F, F, G, G], "year": [2007, 2011, 2007, 2011], "staff": 50, "value": .1})
    patents = pd.DataFrame([(F, F, y) for y in range(2005, 2009) for _ in range(5)] + [(F, 555, y) for y in range(2009, 2013) for _ in range(5)]
                           + [(G, F, y) for y in range(2005, 2013) for _ in range(5)], columns=["firm", "permno", "year"])
    out = traded(firms, patents, pd.Series({F: 2008, 555: 2012, G: 2012})).set_index(["firm", "year"])["permno"]
    assert out.to_dict() == {(F, 2007): F, (F, 2011): 555, (G, 2007): G, (G, 2011): G}


def test_links_to_another_company_are_refused():
    firms = pd.DataFrame({"firm": [11081], "year": [2020], "staff": 50, "value": .1})             # Dell, whose patents name VMware
    patents = pd.DataFrame([(11081, 92257, 2019)] * 9, columns=["firm", "permno", "year"])
    assert traded(firms, patents, pd.Series({11081: 2015}))["permno"].tolist() == [11081]


def test_a_year_is_used_from_june_of_the_next():
    m = pd.DataFrame({"permno": [7, 8], "year": 2000, "staff": [30, 29], "value": [.2, -.1]})
    f = signal_file(m)
    assert f["known"].unique().tolist() == [pd.Timestamp("2001-06-30")]
    assert f.groupby("signal")["permno"].apply(list).to_dict() == {"scientist_flow": [7, 8], "scientist_flow_30": [7]}
    p = pd.DataFrame({"permno": 7, "month": pd.to_datetime(["2001-05-31", "2001-06-29", "2001-06-30", "2002-06-30", "2002-07-31", "2002-08-31"])})
    got = as_of_value(p, f[f["signal"] == "scientist_flow"])
    np.testing.assert_array_equal(got, [np.nan, np.nan, .2, .2, .2, np.nan])


@pytest.mark.parametrize("strength", [0.0, .15])
def test_finds_a_planted_edge_and_nothing_else(protocol, strength):
    """Careers in, returns out: companies that lose people earn less in the year after 30 June, or nothing happens."""
    p = simulate_panel(protocol, 11, n_stocks=200, start="1995-01", months=180)
    permno = np.sort(p["permno"].unique())
    rng, rows = np.random.default_rng(2), []
    for k, firm in enumerate(permno):
        where = np.where(np.arange(40) < 20, k + 10, -(k + 10))                   # half inside, half elsewhere
        for y in range(1993, 2011):
            pull = rng.uniform(0, .35, 2)
            move = rng.random(40) < np.where(where > 0, pull[0], pull[1])
            where = np.where(move, -where, where)
            rows.append(pd.DataFrame({"author": 40 * k + np.arange(40), "inst": where, "year": y}))
    work = pd.concat(rows, ignore_index=True)
    own = pd.DataFrame({"inst": np.arange(len(permno)) + 10, "firm": permno, "since": 1990, "until": 9999})
    m = score(pd.concat([moves(work, own, own["inst"].to_numpy(), y, least=100) for y in range(1994, 2010)]))
    f = signal_file(m.assign(permno=m["firm"]))
    p["scientist_flow"] = as_of_value(p, f[f["signal"] == "scientist_flow"])
    p["fwd_ret_skip"] += strength * p["scientist_flow"].fillna(0)
    got = mean_test(run_sort(p, SortSpec("scientist_flow", n_bins=3, breakpoints="all")).ls, 12)
    assert got["t"] > 4 if strength else abs(got["t"]) < 3
