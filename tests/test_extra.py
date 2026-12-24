"""Outside data and the invention map, against slow, separate calculations."""
import numpy as np
import pandas as pd
import pytest

from edgetest import inventions
from edgetest.config import load_data_config
from edgetest.db import Database
from edgetest.extra import add_extra, as_of_value
from edgetest.portfolios import SortSpec, run_sort
from edgetest.seal import Seal, closed
from edgetest.stats import mean_test
from edgetest.synthetic import simulate_panel, write_market

MONTH = pd.Timestamp("2006-03-31")


def by_hand(panel, patents, month, fine=False, outside=False, column="ret"):
    """Every pair of companies, one at a time."""
    p = panel[(panel["month"] == month) & ~panel["siccd"].between(6000, 6999) & (panel["prc"] >= 1)]
    d = patents[patents["year"].between(month.year - 5, month.year - 1)].copy()
    d["code"] = d["code"] if fine else d["code"].str[:4]
    use = d.groupby("permco")["n"].sum()
    use = use.index[use >= 5]
    table = d[d["permco"].isin(use)].pivot_table(index="permco", columns="code", values="n", aggfunc="sum", fill_value=0.0)
    if fine:
        table = table * np.log(len(table) / (table > 0).sum())
    one = p.set_index("permco")
    out = {}
    for a in table.index.intersection(one.index):
        num = den = peers = 0
        for b in table.index.intersection(one.index):
            if a == b or (outside and one.loc[a, "siccd"] // 100 == one.loc[b, "siccd"] // 100) or np.isnan(one.loc[b, column]):
                continue
            x, y = table.loc[a].to_numpy(), table.loc[b].to_numpy()
            s = x @ y / np.sqrt((x @ x) * (y @ y))
            num, den, peers = num + s * one.loc[b, column], den + s, peers + (s > 0)
        out[one.loc[a, "permno"]] = num / den if peers >= 10 else np.nan
    return pd.Series(out)


def patent_table(root):
    f = pd.read_parquet(root / "extra" / "patents.parquet")
    return f.assign(year=f["known"].dt.year)


@pytest.mark.parametrize("name, how", [("tech_peers", {}), ("tech_peers_fine", {"fine": True}),
                                       ("tech_peers_outside", {"outside": True}), ("tech_peers_year", {"column": "mom"})])
def test_signals_by_hand(market, name, how):
    want = by_hand(market.panel, patent_table(market.root), MONTH, **how)
    got = market.panel[market.panel["month"] == MONTH].set_index("permno")[name]
    assert want.notna().sum() > 40 and set(got.dropna().index) == set(want.dropna().index)
    np.testing.assert_allclose(got.reindex(want.index), want, rtol=1e-9)


def test_map_never_uses_patents_of_the_same_year(market):
    f = patent_table(market.root)
    before = inventions.peer_signals(market.panel, f)
    changed = f.assign(n=np.where(f["year"] >= 2006, f["n"] * np.random.default_rng(0).integers(1, 50, len(f)), f["n"]))
    after = inventions.peer_signals(market.panel, changed)
    early = market.panel["month"] < "2007-01-01"
    pd.testing.assert_frame_equal(before[early], after[early])
    assert not before[~early].equals(after[~early])


def test_later_returns_do_not_move_the_signal(market):
    p = market.panel
    later = p["month"] > MONTH
    changed = p.assign(ret=np.where(later, 9.0, p["ret"]), mom=np.where(later, 9.0, p["mom"]), fwd_ret=9.0, fwd_ret_skip=9.0)
    f = patent_table(market.root)
    pd.testing.assert_frame_equal(inventions.peer_signals(p, f)[~later], inventions.peer_signals(changed, f)[~later])


def test_two_share_classes_are_one_company(market):
    """A second share class changes nobody else's peers, and is not its own peer."""
    p = market.panel[market.panel["month"] == MONTH]
    row = p[p["tech_peers"].notna()].iloc[[0]]
    f = patent_table(market.root)
    both = pd.concat([p, row.assign(permno=99999)], ignore_index=True)
    old, new = inventions.peer_signals(p, f), inventions.peer_signals(both, f)
    np.testing.assert_allclose(new["tech_peers"].to_numpy()[:-1], old["tech_peers"].to_numpy(), rtol=1e-12)
    assert new["tech_peers"].iloc[-1] == pytest.approx(row["tech_peers"].iloc[0])


def test_outside_file_is_used_from_the_day_it_is_known(market):
    s = pd.read_parquet(market.root / "extra" / "signals" / "example.parquet")
    p = market.panel[(market.panel["month"] >= "2005-01-01") & (market.panel["month"] <= "2005-12-31")]
    want = []
    for permno, month in zip(p["permno"], p["month"]):
        x = s[(s["permno"] == permno) & (s["known"] <= month) & (s["known"] >= month - pd.Timedelta(days=100))]
        want.append(x.sort_values("known")["value"].iloc[-1] if len(x) else np.nan)
    np.testing.assert_allclose(p["outside_example"], want)
    assert np.isfinite(want).sum() > 100


def test_an_empty_value_withdraws_the_old_one():
    p = pd.DataFrame({"permno": 1, "month": pd.to_datetime(["2001-01-31", "2001-02-28", "2001-03-31"])})
    s = pd.DataFrame({"permno": 1, "known": pd.to_datetime(["2001-01-31", "2001-03-05"]), "value": [2.0, np.nan], "valid_days": 60})
    np.testing.assert_array_equal(as_of_value(p, s), [2.0, 2.0, np.nan])


def test_outside_data_is_sealed(protocol, tmp_path):
    write_market(tmp_path, n_stocks=60, end="2017-12-29", poison=True)
    cfg = load_data_config(root=tmp_path)
    for seal, last in ((closed(protocol), 2016), (Seal(None), 2017)):
        db = Database(cfg, seal, protocol.date("history_start"))
        for name in ("patents", "outside_signals_example"):
            assert db.df(f"SELECT max(known) AS d FROM {name}")["d"].iloc[0].year == last


def test_a_missing_or_broken_file_only_costs_its_own_edge(protocol, tmp_path, capsys):
    write_market(tmp_path, n_stocks=60)
    (tmp_path / "extra" / "patents.parquet").unlink()
    folder = tmp_path / "extra" / "signals"
    (folder / "scientists.parquet").unlink()
    good = pd.read_parquet(folder / "example.parquet").assign(signal="good")
    good.to_parquet(folder / "good.parquet")
    pd.concat([good.assign(signal="double")] * 2).to_parquet(folder / "double.parquet")            # two values on one day
    good.drop(columns="valid_days").to_parquet(folder / "column.parquet")
    (folder / "broken.parquet").write_text("not a table")
    db = Database(load_data_config(root=tmp_path), closed(protocol), protocol.date("history_start"))
    panel = pd.DataFrame({"permno": [1], "month": [MONTH]})
    assert list(add_extra(db, panel)) == ["permno", "month", "outside_example", "good"]
    said = capsys.readouterr().out
    assert "two values on one day" in said and "column.parquet" in said and "broken.parquet" in said


@pytest.mark.parametrize("strength", [0.0, 0.5])
def test_finds_a_planted_edge_and_nothing_else(protocol, strength):
    """Stocks repeat part of what their technology peers did last month, or do not."""
    p = simulate_panel(protocol, 5, n_stocks=300, start="1995-01", months=180)
    p["retx"], p["mom"] = p["ret"], 0.0
    rng = np.random.default_rng(1)
    home = pd.Series(rng.integers(0, 12, 300), p["permco"].unique())
    f = pd.DataFrame([(c, y, f"G{h:02d}F{rng.integers(1, 6)}", 4.0) for c, h in home.items() for y in range(1990, 2010) for _ in range(2)],
                     columns=["permco", "year", "code", "n"])
    group = p["permco"].map(home)
    shock = pd.Series(rng.normal(0, .05, 181 * 12), pd.MultiIndex.from_product([range(181), range(12)]))
    t = pd.factorize(p["month"], sort=True)[0]
    news = lambda k: shock.reindex(pd.MultiIndex.from_arrays([k, group])).to_numpy()      # noqa: E731
    p["ret"] += news(t)
    p["retx"] = p["ret"]
    p["fwd_ret_skip"] += news(t + 1) + strength * news(t)
    s = pd.concat([p, inventions.peer_signals(p, f)], axis=1)
    got = mean_test(run_sort(s, SortSpec("tech_peers", n_bins=5, weighting="ew")).ls, 12)
    if strength:
        # Best and worst fifth of 12 group shocks of 5%, half of it repeated: roughly 2.5 * 5% * 0.5.
        assert got["t"] > 6 and .035 < got["mean"] < .085
    else:
        assert abs(got["t"]) < 3


def test_unknown_industries_are_never_called_other_industries(market):
    p, f = market.panel[market.panel["month"] == MONTH].copy(), patent_table(market.root)
    some = p.index[p["tech_peers"].notna()][:3]
    for code in (np.nan, 0, 9999):
        p.loc[some, "siccd"] = code
        got = inventions.peer_signals(p, f)
        assert got.loc[some, "tech_peers_outside"].isna().all() and got.loc[some, "tech_peers"].notna().all()


def test_no_map_when_last_years_patents_are_missing(market):
    f = patent_table(market.root)
    got = inventions.peer_signals(market.panel, f[f["year"] <= 2004])["tech_peers"].notna().groupby(market.panel["month"].dt.year).any()
    assert got[2005] and not got[2006]


def test_coverage_counts_only_the_named_group(protocol):
    """New companies that cannot have the signal must not end the exam."""
    months = pd.date_range("2015-01-31", "2020-12-31", freq="ME")
    old = pd.DataFrame([(m, 1.0 if i < 50 else np.nan, True) for m in months for i in range(100)], columns=["ret_month", "x", "old"])
    new = pd.DataFrame([(m, np.nan, False) for m in months[months >= "2019-01-01"] for i in range(80)], columns=["ret_month", "x", "old"])
    p = pd.concat([old, new], ignore_index=True).assign(fwd_ret_skip=0.0)
    from edgetest.final import last_good_month
    assert last_good_month(p, "x", protocol, "old") == months[-1]
    assert last_good_month(p, "x", protocol) < pd.Timestamp("2019-06-01")
