"""Step 3: one file for the testing engine. python scripts/reports/finish.py OUT.parquet

Reports that could not be compared stay in it without measures, because they end the use of the report before them.
"""
import glob
import sys

import pandas as pd
from words import ROOT

KEEP = ["cik", "company", "sic", "form", "filed", "period", "file", "file_old", "words", "sections", "share", "n_new", "n_old",
        "jaccard", "cosine", "added", "removed", "own_added", "own_removed", "copied_new", "bad_added", "bad_removed", "neg_added",
        "neg_removed"]

if __name__ == "__main__":
    d = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f"{ROOT}/pairs_*.parquet"))], ignore_index=True)[KEEP]
    if d.duplicated(["cik", "period"]).any():
        d = d.sort_values("filed").drop_duplicates(["cik", "period"])
    d.sort_values(["filed", "cik"], ignore_index=True).to_parquet(sys.argv[1], index=False)
    print(d.groupby(d["filed"].dt.year)[["words", "jaccard"]].count().rename(columns={"words": "reports", "jaccard": "compared"}))
