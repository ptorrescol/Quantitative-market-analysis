"""Read-only access to the Parquet files through DuckDB, already cut at the seal.

Every source becomes a table or view with standard column names. Rows dated at
or after the cutoff are removed here, so no later code can see them.
"""
from __future__ import annotations

import glob
import os
import re

import duckdb
import pandas as pd

from .seal import Seal

DATES = {"date", "start", "end", "datadate", "rdq", "retdate", "known", "filed", "period"}
TEXT = {"gvkey", "sharetype", "securitytype", "securitysubtype", "usincflg", "issuertype", "exch",
        "action", "reason", "ticker", "code", "signal", "company", "name", "fid", "region"}
IDS = {"permno", "permco"}


def _expr(col: str, std: str, dtype: str) -> str:
    c = f'"{col}"'
    if std in DATES:
        if dtype == "VARCHAR":
            return f"coalesce(TRY_CAST({c} AS DATE), CAST(try_strptime({c}, '%Y%m%d') AS DATE)) AS \"{std}\""
        return f'CAST({c} AS DATE) AS "{std}"'
    if std in TEXT:
        return f'TRIM(CAST({c} AS VARCHAR)) AS "{std}"'
    if std in IDS:
        return f'TRY_CAST({c} AS BIGINT) AS "{std}"'
    return f'TRY_CAST({c} AS DOUBLE) AS "{std}"'


def slurm_memory_gb() -> float | None:
    m = re.fullmatch(r"(\d+)([KMGT]?)", os.environ.get("SLURM_MEM_PER_NODE", ""))
    if not m:
        return None
    return int(m[1]) * {"": 2**-10, "K": 2**-20, "M": 2**-10, "G": 1, "T": 2**10}[m[2]]


class Database:
    def __init__(self, data_cfg: dict, seal: Seal, history_start: pd.Timestamp, threads: int | None = None,
                 temp_dir: str | None = None):
        self.cfg, self.seal = data_cfg, seal
        self.reader: dict[str, str] = {}
        self.snapshot: dict[str, str] = {}         # newest file date of every source, stored with results
        self.con = duckdb.connect(":memory:")
        threads = threads or int(os.environ.get("SLURM_CPUS_PER_TASK") or os.cpu_count() or 1)
        self.con.execute(f"SET threads = {threads}")
        mem = slurm_memory_gb()
        if mem:
            self.con.execute(f"SET memory_limit = '{int(mem * 0.7)}GB'")
        if temp_dir:
            self.con.execute(f"SET temp_directory = '{temp_dir}'")
        lo = f"DATE '{pd.Timestamp(history_start).date()}'"
        hi = "TRUE" if seal.is_open else "{} < DATE '" + str(seal.cutoff.date()) + "'"
        self._register("crsp_daily", f"date >= {lo} AND {hi.format('date')}")
        self._register("security", "TRUE")
        self._register("security_history", hi.format("start"))
        self._register("delistings", f"date >= {lo} AND {hi.format('coalesce(retdate, date)')}")
        self._register("fundamentals", f"datadate >= {lo} AND {hi.format('datadate')}")
        for name, date in (("distributions", "date"), ("sp500", "start"), ("patents", "known"),
                           ("report_changes", "filed"), ("company_ids", "datadate"), ("security_names", "start"),
                           ("weather", "known"), ("factory_heat", "known"), ("accounts", "datadate"),
                           ("company_values", "known")):
            try:
                since = f"{date} >= {lo} AND " if name == "accounts" else ""        # like the fundamentals
                self._register(name, since + hi.format(date))
            except Exception as exc:                # an edge that needs it will fail alone, the rest go on
                if not data_cfg["sources"].get(name, {"optional": True}).get("optional"):
                    raise
                print(f"{name} is not available: {exc!r}", flush=True)
                continue
            if name == "sp500":                     # members of today carry the last date of the file as their end
                last = self.execute(f"SELECT max(\"end\") FROM ({self.reader['sp500']})").fetchone()[0]
                self.con.execute(f"CREATE OR REPLACE VIEW sp500_ended AS SELECT permno, \"end\" FROM ({self.reader['sp500']}) "
                                 f"WHERE \"end\" < DATE '{last}' AND {hi.format(chr(34) + 'end' + chr(34))}")
        self._register_signal_files(hi.format("known"))
        # A report date after the cutoff is itself future information.
        for name in ("fundamentals", "accounts"):
            if f"src_{name}" not in self.reader:
                continue
            rdq, late = "", "FALSE"
            if not seal.is_open:
                rdq = f"REPLACE (CASE WHEN {hi.format('rdq')} THEN rdq END AS rdq)"
                late = f"rdq IS NOT NULL AND NOT ({hi.format('rdq')})"
            self.con.execute(f"CREATE OR REPLACE VIEW {name} AS SELECT * {rdq}, {late} AS reported_after_cutoff FROM src_{name}")

    def _path(self, name: str) -> str:
        src = self.cfg["sources"][name]
        return f"{src.get('root', self.cfg['root']).rstrip('/')}/{src['path']}"

    def _register_signal_files(self, where: str) -> None:
        """One view per file, so a broken file costs only the edges that use it."""
        src = self.cfg["sources"].get("outside_signals")
        for path in sorted(glob.glob(self._path("outside_signals"))) if src else []:
            view = "outside_signals_" + re.sub(r"\W", "_", os.path.basename(path).removesuffix(".parquet"))
            try:
                self._register("outside_signals", where, path, view)
            except Exception as exc:
                if not src.get("optional"):
                    raise
                print(f"{path} is not available: {exc!r}", flush=True)

    def _register(self, name: str, where: str, path: str | None = None, view: str | None = None) -> None:
        src, path = self.cfg["sources"][name], path or self._path(name)
        if not glob.glob(path):
            raise FileNotFoundError(f"{name}: no file matches {path}")
        newest = max(os.path.getmtime(f) for f in glob.glob(path))
        self.snapshot[view or name] = str(pd.Timestamp(newest, unit="s").date())
        reader = f"read_parquet('{path}', union_by_name=true, hive_partitioning=false)"
        actual = {r[0].lower(): (r[0], r[1]) for r in
                  self.con.execute(f"DESCRIBE SELECT * FROM {reader}").fetchall()}
        lacks = {std: c for std, c in src["columns"].items() if c.lower() not in actual}
        missing = [c for std, c in lacks.items() if not src.get("may_lack_items") or std in DATES | TEXT | IDS]
        if missing:
            raise KeyError(f"{name}: columns not found: {missing}")
        if lacks:
            print(f"{name}: these items are not in the file and stay empty: {list(lacks.values())}", flush=True)
        cols = [f'CAST(NULL AS DOUBLE) AS "{std}"' if std in lacks else _expr(actual[c.lower()][0], std, actual[c.lower()][1])
                for std, c in src["columns"].items()]
        view = view or (f"src_{name}" if name in ("fundamentals", "accounts") else name)
        self.reader[view] = f"SELECT {', '.join(cols)} FROM {reader}"
        self.con.execute(f"CREATE OR REPLACE VIEW {view} AS SELECT * FROM ({self.reader[view]}) "
                         f"WHERE {where}")

    def df(self, sql: str) -> pd.DataFrame:
        return self.con.execute(sql).df()

    def execute(self, sql: str, values=None):
        return self.con.execute(sql, values)

    def close(self) -> None:
        self.con.close()
