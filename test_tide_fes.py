import os, tempfile, datetime, resource
import numpy as np, netCDF4
import pytest
import tide_fes

SRC = os.path.join(os.path.expanduser(os.environ.get("TIDE_DATA_DIR", "~/tide-data")),
                   "fes2022b", "ocean_tide_extrapolated")
pytestmark = pytest.mark.skipif(not os.path.isdir(SRC),
                                reason=f"FES2022 grids not found at {SRC}; set TIDE_DATA_DIR")


def test_ensure_region_crops_small():
    cache = tempfile.mkdtemp()
    base = tide_fes.ensure_region((-78.5, -77.0, 24.0, 25.0), SRC, cache)
    m2 = os.path.join(base, "fes2022b", "ocean_tide_20241025", "m2_fes2022.nc")
    assert os.path.exists(m2)
    ds = netCDF4.Dataset(m2)
    assert ds.variables["lon"].size < 200 and ds.variables["lat"].size < 200
    assert {"lon", "lat", "amplitude", "phase"} <= set(ds.variables)


def test_predict_heights_bahamas():
    cache = tempfile.mkdtemp()
    ep = datetime.datetime(1970, 1, 1, tzinfo=datetime.timezone.utc)
    t0 = datetime.datetime(2023, 3, 20, 0, 0, tzinfo=datetime.timezone.utc)
    secs = np.array([(t0 + datetime.timedelta(hours=h) - ep).total_seconds() for h in range(25)])
    lon = np.full(25, -77.70591); lat = np.full(25, 24.42976)  # BRUV 070
    z = tide_fes.predict_heights(lon, lat, secs, SRC, cache)
    assert np.isfinite(z).all()
    rng = np.nanmax(z) - np.nanmin(z)
    assert 0.6 < rng < 1.6, f"tide range {rng:.3f} m out of expected band"
    assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6 < 2000


def test_seam_crossing_errors():
    import pytest, tempfile
    cache = tempfile.mkdtemp()
    with pytest.raises(ValueError):
        tide_fes.ensure_region((-0.5, 0.5, 50.0, 51.0), SRC, cache)  # crosses 0 deg


def test_cache_coverage_widening():
    # Regression: a narrow region must not stale-cache and starve a later wider call.
    import numpy as np, datetime
    cache = tempfile.mkdtemp()
    ep = datetime.datetime(1970, 1, 1, tzinfo=datetime.timezone.utc)
    t = (datetime.datetime(2023, 3, 20, 16, 0, tzinfo=datetime.timezone.utc) - ep).total_seconds()
    # narrow call near BRUV 070
    tide_fes.predict_heights([-77.7], [24.43], [t], SRC, cache)
    # wider call: a point ~1.3 deg away (different Andros corner) must be finite
    z = tide_fes.predict_heights([-77.7, -78.6], [24.43, 25.4], [t, t], SRC, cache)
    assert np.isfinite(z).all(), f"widened bbox returned NaN: {z}"
