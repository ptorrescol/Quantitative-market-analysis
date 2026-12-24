"""Step 1: every annual report of one archive year as a list of word numbers, by section.

    python scripts/reports/words.py YEAR        needs $REPORTS/zips/YEAR.zip, writes $REPORTS/tok/

The archive is EDGAR-CORPUS (Loukas and others 2021, https://zenodo.org/records/5589195): one JSON file per
annual report (10-K, 10-K405, 10-KT), split into its items. A word is two or more letters; numbers are left out.
"""
import json
import os
import re
import sys
import zipfile
import zlib

import numpy as np
import pandas as pd

ROOT = os.environ.get("REPORTS", "reports")
ITEMS = [f"item_{i}" for i in "1 1A 1B 2 3 4 5 6 7 7A 8 9 9A 9B 10 11 12 13 14 15".split()]
WORD = re.compile(rb"[a-z]{2,}")
# The archive sometimes ends a section at a reference to another one: '... for more, see "Item 1A'.
CUT = re.compile(r"""(\b(see|under|in|to|also|and|or|the|of|for|with|by|at|from|section|item|part|titled|entitled|captioned?|headings?|refer|please)
                      [\s,:(]* ["“'‘(]* | [\s(]["“‘(])$""", re.X | re.I)
META = ["cik", "company", "filing_type", "filing_date", "period_of_report", "sic", "state_of_inc", "fiscal_year_end", "filename"]


class Ids(dict):
    def __missing__(self, w):
        self[w] = v = zlib.crc32(w)
        return v


def run(year):
    out = f"{ROOT}/tok/{year}"
    ids, rows, parts, lens, cuts = Ids(), [], [], [], []
    with zipfile.ZipFile(f"{ROOT}/zips/{year}.zip") as z:
        for n in z.namelist():
            if not n.endswith(".json"):
                continue
            d = json.loads(z.read(n))
            rows.append([d.get(k) for k in META])
            L = []
            for i in ITEMS:
                w = WORD.findall((d.get(i) or "").lower().encode("ascii", "replace"))
                L.append(len(w))
                if w:
                    parts.append(np.fromiter(map(ids.__getitem__, w), np.uint32, len(w)))
            lens.append(L)
            cuts.append([bool(CUT.search((d.get(i) or "")[-60:].rstrip())) for i in ITEMS])
    np.save(out + "_t.npy", np.concatenate(parts))
    np.save(out + "_n.npy", np.array(lens, np.int32))
    np.save(out + "_c.npy", np.array(cuts, bool))
    m = pd.DataFrame(rows, columns=META).astype("string")
    m["folder"] = int(year)
    m.to_parquet(out + "_m.parquet")
    print(year, len(m), int(np.sum(lens)) // 10**6, "M words", flush=True)


if __name__ == "__main__":
    run(sys.argv[1])
