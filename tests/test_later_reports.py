"""Reports filed since mid 2021 come as whole texts, partly without line breaks and without a filing date."""
import sys

import pandas as pd
import pytest

from edgetest.config import REPO

sys.path.insert(0, str(REPO / "scripts" / "reports"))
later, dates = pytest.importorskip("later"), pytest.importorskip("dates")

FILL = "We sell engines to farms in many countries and our costs may rise. "
PARTS = [("Item 1. Business", "Overview\n" + FILL * 30), ("Item 1A. Risk Factors", FILL * 40 + "See Item 7. Management's Discussion and Analysis for more."),
         ("Item 2. Properties", FILL * 5), ("Item 7. Management's Discussion and Analysis", FILL * 25), ("Item 8. Financial Statements", FILL * 60)]
COVER = ("ANNUAL REPORT PURSUANT TO SECTION 13 OF THE SECURITIES EXCHANGE ACT\nFor the fiscal year ended December 31, 2022\n"
         "Commission file number 001-12345\nACME ENGINES, INC.\n(Exact name of registrant as specified in its charter)\n")
SIGN = "\nSIGNATURES\nPursuant to the requirements of Section 13, signed on March 1, 2023\nBy: A. Smith"


def report(breaks: bool) -> str:
    index = "\n".join(f"{h}\n{i + 3}" for i, (h, _) in enumerate(PARTS))
    text = COVER + "PART I\n" + index + "\n" + "\n".join(f"{h}\n{t}" for h, t in PARTS) + SIGN
    return text if breaks else text.replace("\n", "")


@pytest.mark.parametrize("breaks", [True, False])
def test_sections_with_and_without_line_breaks(breaks):
    text = later.clean(report(breaks))
    found = later.cut(text)
    assert list(sorted(found)) == ["1", "1A", "2", "7", "8"]
    for head, body in PARTS:
        name = head.split()[1].rstrip(".")
        assert abs(len(found[name].split()) - len((head + " " + body).split())) <= 3, name     # not the table of contents, not cut at 'See Item 7'
    top = later.cover(text)
    assert top == {"period_of_report": "2022-12-31", "company": "ACME ENGINES, INC", "filing_type": "10-K"}
    assert later.signed(text) == "2023-03-01"


def test_amendments_are_seen():
    assert later.cover("Form 10-K/A " + COVER)["filing_type"] == "10-K/A"


def test_words_run_together_are_parted_but_names_are_kept():
    text = later.clean("OverviewThe company runs YouTube. YouTube grows. YouTube pays. PROPERTIESWe own land.")
    assert text == "Overview The company runs YouTube. YouTube grows. YouTube pays. PROPERTIES We own land."


def test_filing_days_from_film_numbers():
    days = pd.bdate_range("2022-09-19", periods=16)
    true = pd.Series(days.repeat(20))
    count = list(range(990, 990 + len(true)))                   # goes from three to four digits, like the real numbers
    film = pd.Series([int(f"22{i}") for i in count])
    signed = true.dt.strftime("%Y-%m-%d")
    signed[5::7] = (true[5::7] - pd.Timedelta(days=2)).dt.strftime("%Y-%m-%d")      # signed earlier
    signed[33], signed[90], signed[150] = "2022-12-01", "2020-09-30", None          # misprints and a gap
    mixed = pd.DataFrame({"film": film, "signed": signed}).sample(frac=1, random_state=0)
    got = dates.filed(mixed["film"], mixed["signed"]).sort_index()
    assert (got == true).mean() > 0.97 and (got >= true).mean() > 0.99     # the first of a day may have signed earlier


def test_headings_over_two_lines_and_after_page_numbers():
    text = later.clean(report(True)).replace("Item 1A. Risk Factors\nWe", "- 12 -\nITEM 1A.\nRISK\nFACTORS\nWe").replace("Item 2. Properties\nWe", "-13-Item 2. Properties\nWe")
    assert "RISK\nFACTORS" in text and len(later.cut(text)["1A"].split()) > 500 and len(later.cut(text)["2"].split()) < 80


def test_names_over_several_lines():
    top = COVER.replace("ACME ENGINES, INC.", "ACME\nENGINES,\nINC.")
    assert later.cover(top)["company"] == "ACME ENGINES, INC"
    assert later.cover(COVER.replace("ACME ENGINES, INC.", "INC."))["company"] is None
