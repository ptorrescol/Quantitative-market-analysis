"""Step 1b: annual reports filed after the first archive ends, as whole texts, cut into the same sections.

    python scripts/reports/later.py YEAR        needs $REPORTS/later/YEAR.parquet (2021 to 2024), writes $REPORTS/tok/

Source: https://huggingface.co/datasets/PleIAs/SEC (CC0), one row per report, named by company and by the SEC's film
number. The texts carry no filing date. Film numbers are given out in the order of filing, so `dates.py` turns them into
dates with the help of the signature dates.
"""
import math
import re
import sys
from collections import Counter
from datetime import date

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from words import CUT, ITEMS, META, ROOT, WORD, Ids

NEW = ("1C", "9C")                                      # newer items: they only end the section before them
NAMES = "1 1A 1B 1C 2 3 4 5 6 7 7A 8 9 9A 9B 9C 10 11 12 13 14 15".split()
RANK = {n: k for k, n in enumerate(NAMES)}
JOINED = re.compile(r"\b[A-Za-z]*(?:[a-z][A-Z]|[A-Z]{2}(?:[a-rt-z]|s[a-z]))[A-Za-z]*")
SEAM = re.compile(r"(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z](?:[a-rt-z]|s[a-z]))")
TITLE = {"1": "business|description of business", "1A": "risk factors", "1B": "unresolved staff", "2": "propert|description of propert", "3": "legal proceeding",
         "4": "mine safety|submission of matters|\\(?removed|reserved|\\[", "5": "market for|market price", "6": "selected|\\(?reserved|\\[", "7": "management|md&a",
         "7A": "quantitative|qualitative", "8": "financial statements|consolidated financial", "9": "changes in|disagreements", "9A": "controls|control and",
         "9B": "other information", "10": "directors", "11": "executive comp", "12": "security ownership", "13": "certain relation",
         "14": "principal account|exhibits", "15": "exhibit|financial statement"}
HEAD = re.compile(r"(?i)items?[\s.]*(1[0-5]|1[abc]|7a|9[abc]|[1-9])(?![0-9]|\.\d)\s*(?:\([ab]\))?([\s.:;,|–—-]{0,12})(?:and\s+\d+a?\W+)?(?=([\s\S]{0,60}))")
POINTER = re.compile(r"(?i)(?:\b(?:see|in|under|to|of|and|or|with|by|our|the|this|also|entitled|titled|captioned|both|from|at|per|refer|read|on|caption|heading|section)"
                     r"|[\"“'‘(,/–—-])\s*$")
PART = re.compile(r"(?i)part\s+i{1,3}v?[\s.:|–—-]{0,8}$")
PAGE = re.compile(r"[-–—]\s?\d{1,3}\s?[-–—](?=\s*$)")    # a page number such as -62-
FORMAL = set("the inc incorporated corp corporation co company llc lp ltd limited plc sa nv trust holdings holding group commission file".split())
MONTHS = "January February March April May June July August September October November December".split()
DATE = re.compile(r"(?i)(" + "|".join(MONTHS) + r")\s{0,3}(\d{1,2})\s{0,2}(?:st|nd|rd|th)?\s{0,2},?\s{0,3}(20\d\d)(?!\d)")

NUMERIC = re.compile(r"\s*(\d{1,2})/(\d{1,2})/(20\d\d)")


def clean(text: str) -> str:
    """Tidy spaces, and part words that ran together where the source lost its line breaks ('OverviewThe company')."""
    text = text.replace("\xa0", " ").replace("’", "'").replace("\u200b", "")
    text = re.sub(r"[ \t]*\n[ \t]*", "\n", re.sub(r"[ \t]{2,}", " ", text))
    if text.count("\n") > len(text) / 1000:
        return text
    joined = Counter(JOINED.findall(text))              # a real name such as 'YouTube' comes back again and again
    return JOINED.sub(lambda m: m[0] if joined[m[0]] > 2 and not m[0].startswith("Item") else SEAM.sub(" ", m[0]), text)


def headings(text: str) -> list[tuple[int, int]]:
    """Places where a section starts, with the item's rank: 'Item', its number and its usual title, unless the words before
    show that a sentence only points to that section."""
    out = []
    for m in HEAD.finditer(text):
        name, title = m[1].upper(), " ".join(m[3].split()).lower()
        before = PAGE.sub("", text[max(0, m.start() - 24): m.start()])
        fresh = re.search(r"\n\W*(?:part\s+i{1,3}v?\W{1,8})?$", before, re.I)
        if fresh and "\n\n" not in fresh[0] and POINTER.search(before[:fresh.start()]):
            fresh = None                                # a sentence broken over two lines
        if not fresh and (before[-1:] == "\n" or POINTER.search(PART.sub("", before)) or not text[m.start()].isupper()):
            continue
        if name in NEW or not title and fresh or re.match(r"(?:combined |consolidated )?(?:" + TITLE.get(name, "") + ")", title.lstrip("\"'“”([ .:-–—")):
            if not out or out[-1][1] != RANK[name]:     # some reports repeat the heading on top of every page
                out.append((m.start(), RANK[name]))
    return out


def cut(text: str) -> dict[str, str]:
    """Sections by item. Headings also stand in the table of contents, so take the run of headings in the usual order whose
    sections are long: the one with the largest sum of log lengths. Each heading passed over costs a little; otherwise
    the first section would start in the table of contents."""
    heads = headings(text)
    if not heads:
        return {}
    last = max((m.start() for m in re.finditer(r"SIGNATURES?\b|Signatures?\s*\n", text)), default=0)
    end = last if last > heads[-1][0] else len(text)
    heads.append((end, 99))
    score, back = [0.0] * len(heads), [-1] * len(heads)
    for j in range(1, len(heads)):
        for i in range(j):
            if heads[i][1] < heads[j][1]:
                x = score[i] + math.log1p((heads[j][0] - heads[i][0]) / 100) - 0.1 * (j - i - 1)
                if x > score[j]:
                    score[j], back[j] = x, i
    out, j = {}, len(heads) - 1
    while back[j] >= 0:
        i, k = back[j], back[j]
        if sum(a < heads[i][0] + 800 for a, _ in heads[i + 1: j]) >= 3:     # it starts in the table of contents
            k = next((n for n in range(i + 1, j) if heads[n][1] == heads[i][1]), i)
        out[NAMES[heads[i][1]]] = text[heads[k][0]: heads[j][0]]
        j = i
    return {n: x for n, x in out.items() if n not in NEW}


def cover(text: str) -> dict:
    """What the first page says: the period, the name, and whether it is an amendment."""
    form = re.search(r"(?i)annual\s*report\s*(?:pursuant\s*to|under)\s*section", text)
    k = max(form.start() - 1200, 0) if form else 0      # before that, some texts list the tagged data
    top = text[k: k + 9000]
    found = [DATE.search(top, m.end(), m.end() + 60) or NUMERIC.match(top, m.end())
             for m in re.finditer(r"(?i)(?:years?|periods?)\s*(?:ended|ending)\W*|10-KT?\W+for\s+", top)]
    period = next((day(d) for d in found if d and day(d)), None)
    if not period:                                      # some texts open with the tagged data: form, amendment, year end
        m = re.search(r"\b(20\d\d-\d\d-\d\d)\s*(?:20\d\d\s*)?FY|FY\W*(20\d\d-\d\d-\d\d)", text[:3000])
        period = (m[1] or m[2]) if m else None
    n = re.search(r"(?i)\W{0,3}\s*exact\s+name\s+of\s+(?:the\s+)?(?:registrant|company|issuer)", top)
    company = None
    if n:                                               # the name stands between the file number and '(Exact name of ...'
        block = re.split(r"\d{1,3}[-–]\s?\d{3,}(?:-\d+)?|_{3,}|[☐☒⌧]|(?i:commission\s*file\s*(?:number|no\.?)?:?|file\s*(?:number|no\.?):?)", top[:n.start()])
        block = [x.strip(" _|:.()-\n") for x in block if re.search(r"[A-Za-z]{2}", x)]
        lines = [x.strip(" _|:.()-") for x in block[-1].split("\n") if re.search(r"[A-Za-z]{2}", x)] if block else []
        for take in (len(lines), 3, 2, 1):
            name = " ".join(lines[-take:])
            if lines and len(name) <= 80:
                company = name if set(re.findall(r"[a-z]+", name.lower())) - FORMAL else None
                break
    return {"period_of_report": period, "company": company,
            "filing_type": "10-K/A" if re.search(r"(?i)10-?\s?K\s?/\s?A\b|\(\s*amendment\s+no|amendment\s+no\.?\s*\d", top[:3000]) else "10-K"}


def day(m) -> str | None:
    try:
        if m and m[1].isdigit():
            return str(date(int(m[3]), int(m[1]), int(m[2])))
        return str(date(int(m[3]), 1 + [x.lower() for x in MONTHS].index(m[1].lower()), int(m[2]))) if m else None
    except ValueError:
        return None


def signed(text: str) -> str | None:
    """The date most often given in the signatures."""
    at = [m.start() for m in re.finditer(r"(?i)pursuant\s+to\s+the\s+requirements?\s+of", text[len(text) // 3:])]
    found = [day(m) for a in at[-6:] for m in DATE.finditer(text, len(text) // 3 + a, len(text) // 3 + a + 6000)]
    found = [x for x in found if x]
    return max(set(found), key=found.count) if found else None


def run(year: str) -> None:
    ids, rows, parts, lens, cuts, extra = Ids(), [], [], [], [], []
    for batch in pq.ParquetFile(f"{ROOT}/later/{year}.parquet").iter_batches(batch_size=50, columns=["filename", "cik", "text"]):
        for name, cik, text in zip(*(c.to_pylist() for c in batch.columns)):
            text = clean(text or "")
            s = cut(text)
            top, sign = cover(text), signed(text)
            rows.append({**dict.fromkeys(META), **top, "cik": cik, "filename": name})
            extra.append((int(name.split("_")[1]) if name.split("_")[1].isdigit() else None, sign, len(text)))
            rest = text                                 # text outside every section still says what was already there
            for x in s.values():
                rest = rest.replace(x, " ", 1)
            s["15"] = s.get("15", "") + " " + rest
            count = []
            for i in ITEMS:
                x = s.get(i.removeprefix("item_"), "")
                w = WORD.findall(x.lower().encode("ascii", "replace"))
                count.append(len(w))
                if w:
                    parts.append(np.fromiter(map(ids.__getitem__, w), np.uint32, len(w)))
            lens.append(count)
            cuts.append([bool(CUT.search(s.get(i.removeprefix("item_"), "")[-60:].rstrip())) for i in ITEMS])
    out = f"{ROOT}/tok/{year}"
    m = pd.DataFrame(rows)[META].astype("string")
    m["folder"] = int(year)
    m["film"], m["signed"], m["characters"] = zip(*extra)
    np.save(out + "_t.npy", np.concatenate(parts))
    np.save(out + "_n.npy", np.array(lens, np.int32))
    np.save(out + "_c.npy", np.array(cuts, bool))
    m.to_parquet(out + "_m.parquet")
    print(year, len(m), int(np.sum(lens)) // 10**6, "M words", flush=True)


if __name__ == "__main__":
    run(sys.argv[1])
