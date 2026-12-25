# Who is building?

Turns summer images of 42,000 American factories, 1984 to 2025, into one number per company and year: how much green ground around its factories
was built on. Used by H042. Public data only; no stock price is touched here.

```
pip install -e . rasterio pyproj
python scripts/factories/ground_images.py tiles.parquet scenes.parquet chips/        # 1984 to 2021, public Google bucket
python scripts/factories/ground_images.py tiles.parquet new recent/                  # 2018 to 2025, Microsoft Planetary Computer
python scripts/factories/construction.py measure chips/ old.parquet
python scripts/factories/construction.py measure recent/ recent.parquet new
python scripts/factories/construction.py companies old.parquet recent.parquet owners_listed.csv company_values.parquet
```

`tiles` says which factory is looked for on which Landsat tile: coordinates from the EPA Toxics Release Inventory. `scenes` lists the three
least cloudy images of June to September per tile and year. `owners_listed.csv` says which listed company owned a factory between
two dates, put together from factory filings of the time (EPA, Energy Information Administration) and names in SEC filings.

## Does it mean anything?
Rules first, then one look each, without stock prices.

| Check | Cases | t | Limit |
|---|---:|---:|---:|
| Output reported to the EPA grows more in the three years after building | 35,579 factories | **17.7** | 3 |
| Property and plant in the owner's accounts grow more | 888 companies | **3.9** | 2 |
| Yearly investment spending in the accounts (not deciding) | 769 companies | 0.5 | |
| Sales over the next two years (not deciding) | 865 companies | −0.1 | |

New factories show it best: building peaks in the year before a factory files its first report.
