"""FES2022 tide prediction via pyTMD, with low-memory regional cropping.

Global FES2022 grids (1/30 deg, 34 constituents) are too large to load whole on
modest RAM. ensure_region() slices each constituent to a small bbox off disk
(near-zero memory) into a cache that pyTMD's model="FES2022" reader can consume;
predict_heights() then runs the harmonic synthesis on the small regional grids.
"""
import pathlib
import numpy as np
import netCDF4
import pyTMD.compute as _C

# constituent filenames pyTMD's FES2022 database expects
_CONSTITUENTS = [
    "2n2", "eps2", "j1", "k1", "k2", "l2", "lambda2", "m2", "m3", "m4", "m6", "m8",
    "mf", "mks2", "mm", "mn4", "ms4", "msf", "msqm", "mtm", "mu2", "n2", "n4",
    "nu2", "o1", "p1", "q1", "r2", "s1", "s2", "s4", "sa", "ssa", "t2",
]


def _bounds_360(bounds):
    lon0, lon1, la0, la1 = bounds
    to360 = lambda x: x + 360.0 if x < 0 else x
    return to360(lon0), to360(lon1), la0, la1


def ensure_region(bounds, src_dir, cache_dir, buffer=0.5):
    """Crop each FES2022 constituent to `bounds` (lon_min, lon_max, lat_min, lat_max
    in -180..180 degrees) into <cache_dir>/fes2022b/ocean_tide_20241025/. Idempotent:
    skips constituents already present. Returns cache_dir."""
    src_dir = pathlib.Path(src_dir)
    out_dir = pathlib.Path(cache_dir) / "fes2022b" / "ocean_tide_20241025"
    out_dir.mkdir(parents=True, exist_ok=True)
    lon0, lon1, la0, la1 = _bounds_360(bounds)
    lon0 -= buffer; lon1 += buffer; la0 -= buffer; la1 += buffer
    for c in _CONSTITUENTS:
        name = f"{c}_fes2022.nc"
        src = src_dir / name
        dst = out_dir / name
        if not src.exists() or dst.exists():
            continue
        ds = netCDF4.Dataset(src)
        lon = ds.variables["lon"][:]; lat = ds.variables["lat"][:]
        ix = np.where((lon >= lon0) & (lon <= lon1))[0]
        iy = np.where((lat >= la0) & (lat <= la1))[0]
        sx = slice(int(ix.min()), int(ix.max()) + 1)
        sy = slice(int(iy.min()), int(iy.max()) + 1)
        out = netCDF4.Dataset(dst, "w")
        out.createDimension("lon", sx.stop - sx.start)
        out.createDimension("lat", sy.stop - sy.start)
        for vn, dims in (("lon", ("lon",)), ("lat", ("lat",)),
                         ("amplitude", ("lat", "lon")), ("phase", ("lat", "lon"))):
            sv = ds.variables[vn]
            fv = getattr(sv, "_FillValue", None)
            ov = out.createVariable(vn, sv.dtype, dims, fill_value=fv)
            for a in sv.ncattrs():
                if a != "_FillValue":
                    ov.setncattr(a, sv.getncattr(a))
            ov[:] = lon[sx] if vn == "lon" else lat[sy] if vn == "lat" else sv[sy, sx]
        out.close(); ds.close()
    return str(cache_dir)


def predict_heights(lon, lat, unix_seconds, model_dir, cache_dir):
    """Predict tide height (m, NaN where masked) at parallel arrays lon/lat/unix_seconds
    (drift mode: one time per point). Crops to the data bbox first, then synthesises."""
    lon = np.asarray(lon, float); lat = np.asarray(lat, float)
    t = np.asarray(unix_seconds, float)
    bounds = (float(lon.min()), float(lon.max()), float(lat.min()), float(lat.max()))
    ensure_region(bounds, model_dir, cache_dir)
    z = _C.tide_elevations(
        lon, lat, t, directory=str(cache_dir), model="FES2022",
        type="drift", epoch=(1970, 1, 1, 0, 0, 0), standard="UTC",
        extrapolate=False,
    )
    return np.ma.filled(np.asarray(z, float), np.nan).ravel()
