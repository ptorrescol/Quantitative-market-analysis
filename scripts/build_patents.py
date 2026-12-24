"""Make extra/patents.parquet from the public patent files of Kogan, Papanikolaou, Seru and Stoffman (2017).

    git clone --depth 1 https://github.com/KPSS2017/Technological-Innovation-Resource-Allocation-and-Growth-Extended-Data
    unzip the three files into one folder, then
    python scripts/build_patents.py FOLDER extra/patents.parquet

One row per company (CRSP permco), year of grant and CPC main group. `known` is the last day of that year.
Section Y is left out: it holds labels added to patents that already have a class, some of them years later.
"""
import glob
import sys

import duckdb

folder, target = sys.argv[1:3]


def table(name: str) -> str:
    files = glob.glob(f"{folder}/{name}_20*.csv")
    if len(files) != 1:
        raise SystemExit(f"{name}: expected one yearly version in {folder}, found {len(files)}")
    return f"SELECT * FROM read_csv('{files[0]}', all_varchar = true)"


con = duckdb.connect()
con.execute(f"""
    COPY (
        WITH g AS (
            SELECT DISTINCT q.patent_num, regexp_extract(trim(u.c), '^([A-HJ-NP-X][0-9]{{2}}[A-Z][0-9]+)/', 1) AS code
            FROM ({table('Match_patent_cpc')}) q, unnest(string_split(q.cpc, ';')) AS u(c)),
        s AS (SELECT patent_num, code, 1.0 / count(*) OVER (PARTITION BY patent_num) AS n FROM g WHERE code <> '')
        SELECT CAST(m.permco AS BIGINT) AS permco, make_date(CAST(left(k.issue_date, 4) AS INT), 12, 31) AS known, s.code,
               CAST(sum(s.n) AS FLOAT) AS n
        FROM s JOIN ({table('KPSS')}) k USING (patent_num)
        JOIN ({table('Match_patent_permco_permno')}) m USING (patent_num)
        WHERE k.issue_date >= '1984' GROUP BY ALL ORDER BY known, permco, code
    ) TO '{target}' (FORMAT parquet, COMPRESSION zstd)""")
print(con.execute(f"SELECT count(*) AS lines, sum(n) AS patents, count(DISTINCT permco) AS companies, "
                  f"count(DISTINCT code) AS groups, min(known), max(known) FROM '{target}'").df().to_string(index=False))
