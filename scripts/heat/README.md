# How hot are the furnaces?

Turns 32 years of Landsat images into one row per factory and image: how much hotter its furnaces were than usual.
Used by H040 and H041. Public data only; no stock price is touched here.

```
pip install -e . rasterio pyproj
python scripts/heat/images.py tiles.parquet scenes.parquet chips/                    # a small picture per factory and image
python scripts/heat/heat.py chips/ plants.parquet owners.csv factory_heat.parquet    # for the folder EDGETEST_EXTRA_ROOT
```

## Inputs
| What | Where it comes from |
|---|---|
| Factories and their coordinates | EPA Toxics Release Inventory, 1987 to 2024: 1,016 steel mills, refineries, cement, lime and glass plants |
| Images 1990 to 2021 | Landsat 5, 7 and 8, Collection 1, public Google bucket `gcp-public-data-landsat` |
| Images 2022 to 2025 | Landsat 8 and 9, Collection 2, Microsoft Planetary Computer |
| Real output, for the check below | "production ratio" that factories report to the EPA: output of this year over last year |
| Who owned the factory, by date | factory filings of the time (EPA, Energy Information Administration) and lists of SEC filings |

The owner column in the EPA files is **not** usable: it shows today's owner all the way back to 1987. A steel mill bought in 2003
would count for its buyer in 1995. So owners were rebuilt from what was filed at the time, with a start and an end date.

## Does the heat mean anything?
The rule was written down first: in the same year, heat must follow reported output in factories that had not been looked at, with t of at least 2.

| Factories with furnaces, 1992 to 2016 | Factories | t |
|---|---:|---:|
| All, not looked at before | 469 | **5.5** |
| Steel | | 3.1 |
| Cement | | 2.9 |
| Lime | | 2.7 |
| Glass | | 2.3 |
| Refineries | | 1.6 |
| Wrong year on purpose: output two years earlier / one year earlier / one year later / two years later | 469 | 0.6 / −0.2 / −2.0 / −0.6 |

- **It is real but weak.** Output explains about 1% of the yearly changes of one factory. Weather, clouds and the time of the
  image explain far more. Averages over several factories and images are needed.
- **It works only where something burns.** Nothing was found in chemicals, foundries, aluminium, paper and tyres, and a first good
  sign in car plants did not hold in new factories. They are left out.
- That check chose the hottest points with the whole history of a factory. The signal itself uses earlier winters only, and
  follows output as well: t = 7.0 over all furnace factories, 1994 to 2016.
- Of four known shutdowns of steel mills, three are clearly visible and one is not.
