# tide-lookup — one-time setup

## 1. Python venv

A clean venv with pyTMD (CPU-only; no GPU/dask needed):

```bash
python3 -m venv ~/.venvs/tide
~/.venvs/tide/bin/pip install -r requirements.txt   # from the repo root
```

Reproduces the validated environment (pyTMD 3.0.8, netCDF4, numpy, xarray, pyproj,
scipy, timescale, pytest). The venv is machine-specific; on a new machine just
re-run the above. `tide_predict()` finds it via `getOption("tide.venv", "~/.venvs/tide")`.

R needs the `reticulate` package: `install.packages("reticulate")`.

## 2. AVISO credentials

FES2022 grids require an AVISO+ account (free, https://www.aviso.altimetry.fr).
Put credentials in `~/.netrc` so they never appear in scripts/logs:

```
machine ftp-access.aviso.altimetry.fr
    login YOUR_AVISO_USERNAME
    password YOUR_AVISO_PASSWORD
```

```bash
chmod 600 ~/.netrc
```

## 3. Choose a data dir

All data (grids ~11 GB, plus an auto-built regional cache) live under one root,
read from the `TIDE_DATA_DIR` environment variable (default `~/tide-data`). Put it
on a data drive, and set it for both R and the shell:

```bash
echo 'TIDE_DATA_DIR=/path/to/tide-data' >> ~/.Renviron          # R
echo 'export TIDE_DATA_DIR=/path/to/tide-data' >> ~/.profile    # shell (downloader, pytest)
```

## 4. Download the FES2022 grids

```bash
cd path/to/tide-lookup
~/.venvs/tide/bin/python tide_fes2022_download.py verify     # check login + list files
~/.venvs/tide/bin/python tide_fes2022_download.py download   # ~11 GB; resumable (skips existing)
```

Downloads (and auto-decompresses) both `ocean_tide_20241025` and
`ocean_tide_extrapolated` into `$TIDE_DATA_DIR/fes2022b/`. The **extrapolated**
grids are the ones used (they fill shallow/coastal cells; without them coastal
points return NaN).

## 5. Paths

| what | default | override |
|------|---------|----------|
| model grids | `$TIDE_DATA_DIR/fes2022b/ocean_tide_extrapolated` | `options(tide.model_dir=)` or `model_dir=` arg |
| regional cache | `$TIDE_DATA_DIR/region_cache` | `options(tide.cache_dir=)` or `cache_dir=` arg |
| Python core (`tide_fes.py`) | folder `tide_predict.R` was sourced from | `options(tide.pydir=)` or `TIDE_PYDIR` env var |
| venv | `~/.venvs/tide` | `options(tide.venv=)` or `venv=` arg |

The regional cache is built automatically on first use per region (bbox-keyed
subdirs); it is safe to delete (`region_cache/`) to reclaim space — it rebuilds.
The grids dir is large; keep it on a data drive, not the OS disk.

## 6. Verify

From the repo root:

```bash
~/.venvs/tide/bin/python -m pytest test_tide_fes.py -v
Rscript test_tide_predict.R
Rscript test_tide_state.R
```

Expected: pytest 4 passed (skipped if the grids aren't found); the R test prints `PASS: state= ... height= ... m`.
