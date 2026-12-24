# Annual reports, compared with the year before

Turns 28 years of annual reports into one row per report: how much was added, removed and slipped in since last year.
Used by H055 to H058. Public filings only; no stock data is touched here.

```
pip install -e . numba pysentiment2
export REPORTS=/path/with/60GB
# put 1993.zip to 2020.zip from https://zenodo.org/records/5589195 in $REPORTS/zips, and make $REPORTS/tok
for y in $(seq 1993 2020); do python scripts/reports/words.py $y; done        # text to word numbers
for y in $(seq 1994 2021); do python scripts/reports/compare.py $y; done      # by filing year; 3 GB of memory each
python scripts/reports/finish.py report_changes.parquet                       # for the folder EDGETEST_EXTRA_ROOT
```

The archive is EDGAR-CORPUS (Loukas, Fergadiotis, Androutsopoulos and Malakasiotis 2021, CC BY 4.0). The word lists are
those of Loughran and McDonald (2011).
