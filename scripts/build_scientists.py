"""Make extra/signals/scientists.parquet: the flow of scientists into and out of listed companies (H050).

    python scripts/build_scientists.py WORK extra/signals/scientists.parquet

WORK is a folder for the open inputs. DISCERN 2 (Arora, Belenzon, Cioaca, Sheer, Shin and Shvadron 2024, O-UDA-1.0,
https://zenodo.org/records/13619821) links papers to listed companies; put its zip there as discern.zip, or let the script
fetch it. Shared patents with Kogan, Papanikolaou, Seru and Stoffman (2017), see build_patents.py, tell which CRSP number a
company had. The authors come from the OpenAlex snapshot (CC0). Its author files hold 50 GB, but only the columns with the
author and the places of work are read, about 2 GB.
"""
import io
import re
import sys
import time
import urllib.parse
import urllib.request
import zipfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

BUCKET = "https://openalex.s3.amazonaws.com/"
DISCERN = "https://zenodo.org/api/records/13619821/files/DISCERN%202_0_1.zip/content"
KPSS = "https://raw.githubusercontent.com/KPSS2017/Technological-Innovation-Resource-Allocation-and-Growth-Extended-Data/HEAD/"
YEARS = range(1985, 2026)


# ---- Fetch the open inputs ----
def fetch(url: str, headers: dict | None = None) -> bytes:
    for attempt in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers or {}), timeout=120) as r:
                return r.read()
        except OSError:
            if attempt == 5:
                raise
            time.sleep(2 ** attempt)


def files_of(entity: str) -> list[tuple[str, int]]:
    out, more = [], ""
    while True:
        x = fetch(f"{BUCKET}?list-type=2&prefix=data/parquet/{entity}/{more}").decode()
        out += [(k, int(n)) for k, n in re.findall(r"<Key>([^<]*\.parquet)</Key>.*?<Size>(\d+)", x)]
        m = re.search("<NextContinuationToken>([^<]*)", x)
        if not m:
            return out
        more = "&continuation-token=" + urllib.parse.quote(m[1], safe="")


class Remote(io.RawIOBase):
    """A file on the web, read piece by piece."""

    def __init__(self, url, size):
        self.url, self.size, self.at = url, size, 0

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.at

    def seek(self, offset, whence=0):
        self.at = {0: 0, 1: self.at, 2: self.size}[whence] + offset
        return self.at

    def read(self, n=-1):
        n = self.size - self.at if n is None or n < 0 else min(n, self.size - self.at)
        if n <= 0:
            return b""
        data = fetch(self.url, {"Range": f"bytes={self.at}-{self.at + n - 1}"})
        if len(data) != n:
            raise OSError(f"asked for {n} bytes, got {len(data)}: {self.url}")
        self.at += n
        return data


def number(x: pa.Array) -> np.ndarray:
    """https://openalex.org/A123 -> 123"""
    return pc.cast(pc.replace_substring_regex(x, r"^.*/[A-Z]", ""), pa.int64()).to_numpy(zero_copy_only=False)


def whole(x: pd.Series) -> pd.Series:
    """Text such as 10107 or 10107.0 -> 10107"""
    return x.astype(float).astype("int64")


def institutions(work: Path) -> pd.DataFrame:
    target = work / "institutions.parquet"
    if not target.exists():
        cols = ["id", "display_name", "display_name_alternatives", "display_name_acronyms", "type", "lineage"]
        parts = [pq.read_table(io.BytesIO(fetch(BUCKET + k)), columns=cols) for k, _ in files_of("institutions")]
        pq.write_table(pa.concat_tables(parts), target)
    d = pd.read_parquet(target)
    d["inst"] = number(pa.array(d["id"]))
    lists = zip(d["display_name"], d["display_name_alternatives"], d["display_name_acronyms"])
    d["names"] = [[n, *(() if a is None else a), *(() if b is None else b)] for n, a, b in lists]
    company = set(d.loc[d["type"] == "company", "id"])
    d["company"] = [t == "company" or bool(company.intersection(x)) for t, x in zip(d["type"], d["lineage"])]
    return d


def author_files(work: Path, companies: np.ndarray, known: np.ndarray, threads: int = 8) -> None:
    """Every (author, place of work, year) of authors who ever worked at a company or are in DISCERN."""
    folder = work / "authors"
    folder.mkdir(exist_ok=True)
    cols = ["id", "affiliations.list.element.institution.id", "affiliations.list.element.years.list.element"]

    def one(job):
        key, size = job
        target = folder / (key.split("authors/")[1].replace("/", "_"))
        if target.exists():
            return
        f, parts, seen, found = pq.ParquetFile(Remote(BUCKET + key, size)), [], 0, []
        for g in range(f.metadata.num_row_groups):
            t = f.read_row_group(g, columns=cols).combine_chunks()
            author, seen = number(t["id"].combine_chunks()), seen + len(t)
            found.append(author[np.isin(author, known)])
            aff = t["affiliations"].combine_chunks()
            who = author[pc.list_parent_indices(aff).to_numpy()]
            job_, years = pc.struct_field(pc.list_flatten(aff), [0, 0]), pc.struct_field(pc.list_flatten(aff), [1])
            if not len(job_):
                continue
            ok = job_.is_valid().to_numpy(zero_copy_only=False)
            inst = np.zeros(len(job_), "int64")
            inst[ok] = number(job_.drop_null())
            keep = np.isin(who, np.union1d(who[np.isin(inst, companies)], known)) & ok
            row = pc.list_parent_indices(years).to_numpy()
            year = pc.list_flatten(years).to_numpy(zero_copy_only=False)
            d = pd.DataFrame({"author": who[row], "inst": inst[row], "year": year})
            parts.append(d[keep[row]])
        d = pd.concat(parts) if parts else pd.DataFrame({"author": [], "inst": [], "year": []})
        meta = {b"authors": str(seen).encode()}
        found = np.concatenate(found) if found else np.empty(0, "int64")
        np.save(target.with_suffix(".found.npy"), found)
        t = pa.Table.from_pandas(d.astype({"author": "int64", "inst": "int64", "year": "int32"}), preserve_index=False)
        pq.write_table(t.replace_schema_metadata(meta), target.with_suffix(".part"), compression="zstd")
        target.with_suffix(".part").rename(target)

    with ThreadPoolExecutor(threads) as pool:
        for i, _ in enumerate(pool.map(one, files_of("authors"))):
            if i % 50 == 0:
                print("author files read:", i + 1, flush=True)


# ---- Who owns which place of work ----
# Owners that DISCERN or the vote gives and that are wrong: two companies with a similar name (Delphi Information Systems and
# the car supplier), partners, customers and shareholders. Found by reading every place that makes up a large part of a company
# and does not carry its name. Place of work: listed companies that do not own it.
NOT_THE_OWNER = {
    1283103587: [83332], 66855515: [34833], 164928964: [22752], 4210104304: [61508], 4210149716: [61508], 159548981: [32942],
    4405265148: [85567], 4210114283: [56899], 34656685: [56899], 4210121266: [56899], 4210140930: [56899], 4210114956: [82261],
    4210104019: [63125], 4210117535: [84020], 4210135298: [28134], 869633025: [26518], 4210107804: [84040], 2970213756: [25005],
    4210128269: [25005], 4210143979: [87430, 90532], 4210137162: [78955], 4210136567: [61241], 4210114039: [60687],
    4210132748: [86368], 185298739: [86368], 4210093910: [91668], 187540659: [18428], 4210145972: [18428], 910623958: [91594],
    99978038: [26294], 4210090399: [82521], 4210087307: [82521], 4210112894: [83391, 88171], 4405275793: [87793],
    4210157178: [22103], 4210155686: [22103], 4210148098: [42200], 4210130816: [42200], 4210162681: [88867], 4210159858: [13901],
    1279686153: [68494], 20720010: [77768], 4210140187: [77768], 4405263775: [18542], 105695857: [52813], 4210147467: [79144],
    4405260975: [26681], 4210109044: [88458], 9679517: [11600], 4210160130: [90400], 4210101414: [23318], 2802607104: [35051],
    4405263551: [39087], 4210163239: [81241], 4210089961: [84624], 4210090401: [83383], 4210148785: [77338], 4210111149: [76871],
    4210105869: [37196], 4210164116: [44329], 4210148507: [78077, 62092], 4210129466: [85685], 193170854: [62092],
    864413598: [20248], 4210134052: [68161], 4210137866: [92172], 4210123492: [88439, 79799]}
# Whole companies that DISCERN took for a namesake: Ebix (Delphi), Skye International (Valeo).
NAMESAKES = {11481, 93791}
# The first year without a place that the vote keeps too long: Precigen sold Oxitec in January 2020, and AT&T parted with Bell Labs
# in 1996 (OpenAlex files some of its old papers under Nokia, a later owner).
SOLD = {(4210134087, 14072): 2020, (72090969, 10401): 1997, (4387152956, 10401): 1997}


def words(name: str) -> list[str]:
    return re.sub(r"[^A-Z0-9 ]", " ", re.sub(r"\(.*?\)", " ", str(name)).upper().replace("'", "")).split()


def strangers(places: pd.DataFrame, papers: pd.DataFrame, pairs: pd.DataFrame) -> set:
    """Pairs (inst, firm) whose names have nothing in common.

    places: inst and names (a list). papers: firm and name, every name under which DISCERN knows a part of the firm. A common
    word such as PHARM or TECH does not count, nor does the legal form. DISCERN shortens words: APPL MAT is Applied Materials."""
    called = papers[["firm", "name"]].drop_duplicates()
    called = called.assign(name=called["name"].map(words)).groupby("firm")["name"].agg(list)
    listed = places.set_index("inst")["names"].map(lambda x: [words(n) for n in x])
    often = Counter(w for x in papers["name"].drop_duplicates() for w in set(words(x)))
    common = {w for w, n in often.items() if n >= 25}
    often = Counter(w for x in listed for w in set(x[0]))
    common |= {w for w, n in often.items() if n >= 60} | {"INC", "CO", "CORP", "LTD"}

    def same(a, b):
        k = min(len(a), len(b))
        return a == b or (k >= 4 and a[:k] == b[:k])

    def alike(p, q):
        if any(same(x, y) for x in p for y in q if len(x) > 1 and len(y) > 1 and not {x, y} & common):
            return True
        short = [y for y in q if y not in ("INC", "CO", "CORP", "LTD")]
        if len(short) > 1 and len(p) >= len(short) and all(len(y) > 1 and x.startswith(y) for x, y in zip(p, short)):
            return True
        return bool(p) and p == q or any(len(x) > 2 and x == "".join(y[0] for y in q[:len(x)]) for x in p)

    pairs = pairs[["inst", "firm"]].drop_duplicates()
    return {(i, f) for i, f in zip(pairs["inst"], pairs["firm"])
            if not any(alike(p, q) for p in listed.get(i, []) for q in called.get(f, []))}


def owners(work: pd.DataFrame, papers: pd.DataFrame, companies: np.ndarray, votes: int = 3, places: pd.DataFrame | None = None,
           years: int = 3) -> pd.DataFrame:
    """Listed owner (`firm`) of every company institution, year by year.

    work: author, inst, year from OpenAlex. papers: author, firm, year from DISCERN, which knows who owned which subsidiary
    in which year. The people of a place vote for the owner their papers of that year have in DISCERN. Somebody at several
    companies splits the vote: OpenAlex often gives one lab two names, so such people cannot be left out. An owner needs
    `votes` people, 60% of the votes and 10% of everybody working there. A place with 20 or more people and nearly no votes
    (under 5%) belongs to nobody we know. In all other cases the last answer stands, and so it does after DISCERN ends.

    A joint project of one year can win such a vote at a customer or a contract lab. With `places` (inst, names) and names in
    `papers`, an owner that shares no name with the place counts only from the third year (`years`) in which it wins.
    """
    w = work[work["inst"].isin(companies)].drop_duplicates()
    w = w[w["year"] <= papers["year"].max()]
    w = w.assign(part=1 / w.groupby(["author", "year"])["inst"].transform("size"))
    size = w.groupby(["inst", "year"]).size().rename("size")
    v = w.merge(papers[["author", "firm", "year"]].drop_duplicates(), on=["author", "year"])
    v = v[[f not in NAMESAKES and f not in NOT_THE_OWNER.get(i, ()) for i, f in zip(v["inst"], v["firm"])]]
    v = v.groupby(["inst", "year", "firm"]).agg(n=("part", "size"), part=("part", "sum")).reset_index()
    v["share"] = v["part"] / v.groupby(["inst", "year"])["part"].transform("sum")
    v = v.sort_values(["part", "firm"]).drop_duplicates(["inst", "year"], keep="last").set_index(["inst", "year"])
    d = size.to_frame().join(v).reset_index().sort_values(["inst", "year"])
    n = d["n"].fillna(0)
    found = (n >= votes) & (d["share"] >= .6) & (n >= .1 * d["size"])
    if places is not None:
        won = d[found]
        strange = strangers(places, papers, won)
        early = won.groupby(["inst", "firm"]).cumcount() + 1 < years
        found[won.index[early & np.array([x in strange for x in zip(won["inst"], won["firm"])], bool)]] = False
    d["state"] = np.where(found, d["firm"], np.where((d["size"] >= 20) & (n < .05 * d["size"]), -1.0, np.nan))
    d = d.dropna(subset="state")[["inst", "year", "state"]]
    d["until"] = d.groupby("inst")["year"].shift(-1).fillna(9999).astype(int)
    d = d[d["state"] >= 0]
    d = d.assign(firm=d["state"].astype("int64")).rename(columns={"year": "since"})
    d["until"] = np.minimum(d["until"], [SOLD.get(x, 9999) for x in zip(d["inst"], d["firm"])])
    return d.loc[d["since"] < d["until"], ["inst", "firm", "since", "until"]].reset_index(drop=True)


# ---- Moves ----
def group_moves(work: pd.DataFrame, companies: np.ndarray, year: int, window: int, block: float, least: int) -> pd.DataFrame:
    """People who changed places as a group in `year`: author, inst_from, inst_to.

    Many people (at least `least`) went from one place to the same new place, and they are a share of `block` or more of
    the active people of the old place or of everybody at the new one: a reorganisation, a spin-off or a new name."""
    now = work.loc[work["year"] == year, ["author", "inst"]]
    recent = work.loc[work["year"].between(year - window, year - 1), ["author", "inst"]].drop_duplicates()
    pair = recent.merge(now, on="author", suffixes=("_from", "_to"))
    active = pair.drop_duplicates(["author", "inst_from"]).groupby("inst_from").size()
    pair = pair[pair["inst_from"] != pair["inst_to"]]
    pair = pair.merge(recent.rename(columns={"inst": "inst_to"}), how="left", indicator=True)
    pair = pair[pair.pop("_merge") == "left_only"]                                     # only places new to this person
    n = pair.groupby(["inst_from", "inst_to"])["author"].transform("size")
    # Only companies have all their people in the table. Elsewhere it holds those who some day worked at a company, so a
    # count of them would know the future.
    old = pair["inst_from"].map(active).where(pair["inst_from"].isin(companies))
    new = pair["inst_to"].map(now.groupby("inst").size()).where(pair["inst_to"].isin(companies))
    return pair[(n >= least) & (n >= block * np.fmin(old, new))]


def moves(work: pd.DataFrame, own: pd.DataFrame, companies: np.ndarray, year: int, window: int = 3, block: float = .25,
          least: int = 5) -> pd.DataFrame:
    """Scientists who joined and left each firm in `year`: firm, staff, joined, left. Later years are never looked at.

    Many names on a firm's papers are professors and guests who also sign with their university. A person belongs to a firm
    only from the first year in which the firm is the only place on that year's papers. That is the year of joining, if the
    person was seen elsewhere before. Leaving is the first year with papers in which the firm is on none of them, at most
    `window` years after the last one with the firm. So everybody joins once, and leaves once per stay.

    A firm is everything it owns in `year`, also in the years before. A lab that is bought or sold therefore brings no
    moves: its people did not change their place of work. People who changed places as a group, in this year or the
    `window` years before, are not counted either.
    """
    work = work.loc[work["year"] <= year, ["author", "inst", "year"]].drop_duplicates()
    firm_of = own[(own["since"] <= year) & (own["until"] > year)].set_index("inst")["firm"]
    work = work.assign(firm=work["inst"].map(firm_of))
    work = work[work["author"].isin(work.loc[work["firm"].notna(), "author"])]          # people who were at a firm by now
    d = work.assign(firm=work["firm"].fillna(-1).astype("int64")).drop_duplicates(["author", "year", "firm"])
    only = d[~d.duplicated(["author", "year"], keep=False) & (d["firm"] >= 0)]
    member = only.groupby(["author", "firm"])["year"].min().rename("since").reset_index()
    at = d[d["firm"] >= 0].merge(member, on=["author", "firm"])                          # every year with the firm, guests left out
    before = at[at["year"] < year].groupby(["author", "firm"])["year"].max().rename("last").reset_index()
    staff = before[before["last"] >= year - window].merge(member[member["since"] < year], on=["author", "firm"])

    past = d[d["year"] < year]
    elsewhere = past[["author", "firm"]].drop_duplicates().rename(columns={"firm": "other"})
    new = member[member["since"] == year].merge(elsewhere, on="author")
    joined = new.loc[new["other"] != new["firm"], ["author", "firm"]].drop_duplicates()
    seen = past.groupby("author")["year"].max().rename("seen").reset_index()
    gone = staff.merge(seen, on="author")
    gone = gone[(gone["seen"] == gone["last"]) & gone["author"].isin(d.loc[d["year"] == year, "author"])]
    left = without(gone, d.loc[d["year"] == year, ["author", "firm"]])

    group = [group_moves(work, companies, y, window, block, least) for y in range(year - window, year + 1)]
    group = pd.concat(group, ignore_index=True)
    joined = without(joined, pd.DataFrame({"author": group["author"], "firm": group["inst_to"].map(firm_of)}).dropna())
    left = without(left, pd.DataFrame({"author": group["author"], "firm": group["inst_from"].map(firm_of)}).dropna())
    out = pd.DataFrame({"staff": staff.groupby("firm").size()})
    for name, x in (("joined", joined), ("left", left)):
        out[name] = x.groupby("firm").size().reindex(out.index, fill_value=0)
    return out.rename_axis("firm").reset_index().assign(year=year)


def without(d: pd.DataFrame, others: pd.DataFrame) -> pd.DataFrame:
    """Pairs of author and firm that are not in `others`."""
    d = d[["author", "firm"]].drop_duplicates().merge(others.astype("int64").drop_duplicates(), how="left", indicator=True)
    return d[d.pop("_merge") == "left_only"]


def score(m: pd.DataFrame, least: int = 10) -> pd.DataFrame:
    """Arrivals minus departures, as a share of the scientists of the last three years."""
    m = m[m["staff"] >= least]
    return m.assign(value=(m["joined"] - m["left"]) / (m["staff"] + 5))


# ---- From DISCERN's firm number to the stock that traded ----
# Shared patents that point to another company, a subsidiary or a partner. Found by reading the owners' names on the
# patents of every pair that the rule below proposes.
NOT_THE_SAME = {(10460, 90978), (11081, 81055), (11081, 92257), (13035, 16145), (13047, 24272), (21338, 17209), (26542, 92640),
                (56899, 87446), (61508, 89475), (90520, 54579), (90849, 59555), (91579, 81621)}


def traded(firms: pd.DataFrame, patents: pd.DataFrame, last: pd.Series, votes: int = 3) -> pd.DataFrame:
    """CRSP permno of each (firm, year), for a value that is used in the year after.

    DISCERN keeps one number per company, also when CRSP gave it a new permno (General Motors and Kodak after their
    bankruptcies). patents: firm, permno, year, from patents that both DISCERN and Kogan et al. matched. last: the
    last year in which Kogan et al. give a permno any patent. The number changes only when it seems to trade no longer (no
    patent from that year on) and most shared patents of the last years name one other stock.
    Who a company is, is not a forecast: no patent count enters the signal.
    """
    n = patents.groupby(["firm", "year", "permno"]).size().rename("n").reset_index()
    n["share"] = n["n"] / n.groupby(["firm", "year"])["n"].transform("sum")
    n = n[(n["n"] >= votes) & (n["share"] > .5) & (n["permno"] != n["firm"])]
    n = n[n["year"] > n["firm"].map(last).fillna(0)]
    n = n[[x not in NOT_THE_SAME for x in zip(n["firm"], n["permno"])]]
    out = firms.assign(after=firms["year"] + 1).sort_values("after")
    out = pd.merge_asof(out, n[["firm", "year", "permno"]].rename(columns={"year": "after"}).sort_values("after"),
                        on="after", by="firm")
    out["permno"] = out["permno"].fillna(out["firm"]).astype("int64")
    # Two firms on one stock: the firm that carries the number itself, then the larger one.
    out["own"] = out["permno"] == out["firm"]
    out = out.sort_values(["year", "permno", "own", "staff", "firm"], ascending=[True, True, False, False, True])
    return out.drop_duplicates(["permno", "year"]).drop(columns=["after", "own"]).reset_index(drop=True)


def signal_file(m: pd.DataFrame) -> pd.DataFrame:
    """The value of year y is used from 30 June of y+1: papers are in the index within weeks, so this is late on purpose."""
    known = pd.to_datetime(dict(year=m["year"] + 1, month=6, day=30))
    out = pd.DataFrame({"permno": m["permno"].astype("int64"), "known": known, "value": m["value"], "valid_days": 396})
    parts = [out.assign(signal="scientist_flow"), out[m["staff"] >= 30].assign(signal="scientist_flow_30")]
    return pd.concat(parts, ignore_index=True)[["permno", "known", "signal", "value", "valid_days"]]


def table(work: Path, name: str, url: str, member: str, **kw) -> pd.DataFrame:
    """A csv inside a zip that is fetched once."""
    if not (work / name).exists():
        (work / name).write_bytes(fetch(url))
    with zipfile.ZipFile(work / name) as z, z.open(next(n for n in z.namelist() if n.endswith(member))) as f:
        return pd.read_csv(f, **kw)


def main(folder: str, target: str) -> None:
    work = Path(folder)
    work.mkdir(parents=True, exist_ok=True)
    papers = table(work, "discern.zip", DISCERN, "discern_pub_1980_2021.csv",
                   usecols=["earliest_pub_date", "permno_adj", "name_std", "author_id"])
    papers = pd.DataFrame({"author": number(pa.array(papers["author_id"])), "firm": papers["permno_adj"].astype("int64"),
                           "year": papers["earliest_pub_date"].str[:4].astype(int), "name": papers["name_std"]}).drop_duplicates()
    places = institutions(work)
    companies = places.loc[places["company"], "inst"].to_numpy()
    known = np.sort(papers["author"].unique())
    author_files(work, companies, known)
    found = np.unique(np.concatenate([np.load(f) for f in sorted((work / "authors").glob("*.found.npy"))]))
    print(f"DISCERN authors whose number still exists in OpenAlex: {np.isin(known, found).mean():.1%} of {len(known)}")
    people = pd.concat([pd.read_parquet(f) for f in sorted((work / "authors").glob("*.parquet"))], ignore_index=True)
    people = people.drop_duplicates()

    # 2022 is only half covered by DISCERN, so its last year for owners is 2021.
    own = owners(people, papers[papers["year"] <= 2021], companies, places=places)
    m = score(pd.concat([moves(people, own, companies, y) for y in YEARS], ignore_index=True))

    a = table(work, "discern.zip", DISCERN, "discern_pat_grant_1980_2021.csv",
              usecols=["patent_id", "patent_date", "permno_adj"], dtype=str)
    b = table(work, "kpss_permno.zip", KPSS + "Match_patent_permco_permno_2025.zip", ".csv",
              usecols=["patent_num", "permno"], dtype=str)
    a = a.merge(b, left_on="patent_id", right_on="patent_num")
    patents = pd.DataFrame({"firm": whole(a["permno_adj"]), "permno": whole(a["permno"]),
                            "year": a["patent_date"].str[:4].astype(int)})
    c = table(work, "kpss.zip", KPSS + "KPSS_2025.zip", ".csv", usecols=["permno", "issue_date"], dtype=str)
    last = pd.to_datetime(c["issue_date"]).dt.year.groupby(whole(c["permno"])).max()
    m = traded(m, patents, last)
    m.to_parquet(work / "scientist_moves.parquet", index=False)
    out = signal_file(m)
    if out.isna().any().any() or out.duplicated(["permno", "known", "signal"]).any():
        raise SystemExit("blank or double values")
    out.to_parquet(target, index=False)

    third = m.groupby("year")["value"].rank(pct=True, method="average")
    m = m.assign(big=m["staff"] >= 30, zero=m["value"] == 0, low=third <= 1 / 3, renumbered=m["permno"] != m["firm"])
    print(m.groupby("year").agg(
        firms=("permno", "size"), big=("big", "sum"), third=("low", "sum"), renumbered=("renumbered", "sum"), zero=("zero", "mean"),
        p10=("value", lambda x: x.quantile(.1)), median=("value", "median"), p90=("value", lambda x: x.quantile(.9)),
        staff=("staff", "sum"), joined=("joined", "sum"), left=("left", "sum")).round(3).to_string())
    print(out.groupby("signal").size().to_string())


if __name__ == "__main__":
    main(*sys.argv[1:3])
