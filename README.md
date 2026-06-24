# tide-lookup

Predict tide height and tidal state (`Low` / `Rising` / `High` / `Falling`) for
**any coordinates and datetime, anywhere on Earth**, from the global FES2022 ocean
tide model — no nearby tide station required.

Built because coastal study sites (e.g. the Bahamas) often have **no usable tide
station**: NOAA's nearest to Andros is ~283 km away (Florida), giving only ~37%
agreement with observed tide. FES2022 predicts from harmonic constituents at the
exact location instead. Validated against authoritative NOAA predictions at
Virginia Key: high/low **phase matches within ~8–23 minutes**.

## Quick start (R)

```r
source("/home/simon/Dropbox/Galway/Analysis/R/tide-lookup/tide_predict.R")

df <- data.frame(
  lat      = 24.42976,
  lon      = -77.70591,
  datetime = as.POSIXct("2023-03-20 12:00:00", tz = "America/New_York")
)
out <- tide_predict(df)          # adds the columns below
```

Column-name overrides: `tide_predict(df, lat = "latitude", lon = "longitude", datetime = "event_ts")`.

### Output columns

| column | meaning |
|--------|---------|
| `tide_height_m` | predicted height (m, mean-sea-level datum) at the event time |
| `tide_slope` | `rising` / `falling` (sign of dz/dt) |
| `hours_to_nearest_extreme` | hours to nearest predicted High/Low |
| `nearest_extreme_type` | `H` / `L` |
| `tidal_state` | factor `Low`/`Rising`/`High`/`Falling` (within ±93.125 min of an extreme → High/Low, else Rising/Falling) |

## How it works

`datetime` is converted to UTC; for each point a ±6.5 h grid is predicted to locate
the nearest tide extreme and the slope at the event. The global FES2022 grids are
huge (1/30°, 34 constituents ≈ 34 GB in memory), so the Python core
(`tide_fes.py`) **crops each constituent to a small bbox off disk** (NetCDF
slicing, ~0 MB) into a bbox-keyed cache under the model data dir, then runs
pyTMD's harmonic synthesis on the tiny regional grids (sub-second, low memory).
Run it for a new region and it auto-crops a fresh regional cache from the global
master grids — hence "anywhere".

## Files

- `tide_predict.R` — R interface (reticulate → pyTMD) + tidal-state logic
- `tide_fes.py` — Python core: regional crop + FES2022 prediction
- `tide_fes2022_download.py` — one-time AVISO FES2022 downloader
- `requirements.txt` — pinned Python deps
- `SETUP.md` — one-time setup (venv, AVISO download, paths)
- `test_tide_fes.py`, `test_tide_predict.R` — tests

## Setup

One-time only — see [SETUP.md](SETUP.md). Needs an AVISO+ account for the FES2022
grids and a Python venv with pyTMD.
