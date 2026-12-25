# How bright are the factories at night?

Turns 33 years of satellite pictures of the United States at night into one number per company and year: did its factories get brighter than the area
around them? Used by H067. Public data only; no stock price is touched here.

```
pip install -e . rasterio
python scripts/lights/lights.py pictures pictures/                                      # about 10 GB, half an hour
python scripts/lights/lights.py measure pictures/ factories.parquet lights.parquet      # a few minutes
python scripts/lights/lights.py companies lights.parquet owners_listed.csv company_values.parquet
```

| What | Where it comes from |
|---|---|
| Light 1992 to 2013, one picture a year | DMSP satellites, corrected by Zhao and others (2022), [Zenodo 6644980](https://zenodo.org/records/6644980) |
| Light 2012 to 2024, one picture a month | VIIRS satellites, Earth Observation Group, public bucket `globalnightlight` of the World Bank |
| Factories and their coordinates | EPA Toxics Release Inventory, 58,192 factories (`fid`, `lat`, `lon`) |
| Who owned the factory, by date | `owners_listed.csv`, the same file as for H042 |

The two series measure light on different scales. Light is only compared with the year before in the same series, so the change of satellite leaves no step.

`company_values.parquet` holds the signals of several edges. For a run, put the rows of this script and those of `scripts/factories/` in one file.

## Does it mean anything?
Rules first, then one look at the half that had not been used, without stock prices.

| Check | Cases | t | Limit |
|---|---:|---:|---:|
| Output reported to the EPA in the same year | 175,382 factory-years | **5.8** | 3 |
| Sales in the owner's accounts in the same year | 451 companies | **2.06** | 2 |
| The wider area (5 to 25 km) against the owner's sales: dropped | 473 companies | 0.3 | 2 |

The second line is a narrow pass, and it comes from the new satellite only. See section 3 of [H067](../../hypotheses/H067-night-lights.md).
