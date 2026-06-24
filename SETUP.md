# tide-lookup — one-time setup

## 1. Python venv

A clean venv with pyTMD (CPU-only; no GPU/dask needed):

```bash
python3 -m venv ~/.venvs/tide
~/.venvs/tide/bin/pip install -r /home/simon/Dropbox/Galway/Analysis/R/tide-lookup/requirements.txt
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

## 3. Download the FES2022 grids

```bash
cd /home/simon/Dropbox/Galway/Analysis/R/tide-lookup
~/.venvs/tide/bin/python tide_fes2022_download.py verify     # check login + list files
~/.venvs/tide/bin/python tide_fes2022_download.py download   # ~11 GB; resumable (skips existing)
```

Downloads (and auto-decompresses) both `ocean_tide_20241025` and
`ocean_tide_extrapolated` into the data dir below. The **extrapolated** grids are
the ones used (they fill shallow/coastal cells; without them coastal points return
NaN). Edit `DEST` in `tide_fes2022_download.py` to change the location.

## 4. Paths

| what | default | override |
|------|---------|----------|
| model grids | `/home/simon/Documents/Si Work/Data/Tide/fes2022b/ocean_tide_extrapolated` | `options(tide.model_dir=)` or `model_dir=` arg |
| regional cache | `/home/simon/Documents/Si Work/Data/Tide/region_cache` | `options(tide.cache_dir=)` or `cache_dir=` arg |
| venv | `~/.venvs/tide` | `options(tide.venv=)` or `venv=` arg |

The regional cache is built automatically on first use per region (bbox-keyed
subdirs); it is safe to delete (`region_cache/`) to reclaim space — it rebuilds.
The grids dir is large; keep it on a data drive, not the OS disk.

## 5. Verify

```bash
~/.venvs/tide/bin/python -m pytest /home/simon/Dropbox/Galway/Analysis/R/tide-lookup/test_tide_fes.py -v
cd /home/simon/Dropbox/Galway/Analysis/R/tide-lookup && Rscript test_tide_predict.R
```

Expected: pytest 3 passed; the R test prints `PASS: state= ... height= ... m`.
