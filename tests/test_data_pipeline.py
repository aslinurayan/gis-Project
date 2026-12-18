"""
Tests of the data and feature pipeline (src/pipeline) on small SYNTHETIC
inputs: a circular "district", a fake Earth Engine stack and fake OSM layers.
No network access is needed. The results say nothing about real values.
"""
from __future__ import annotations

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
from affine import Affine
from pyproj import Transformer
from shapely.geometry import LineString, Point, Polygon

from src import config as C
from src.pipeline import settings as S
from src.pipeline.distances import NearestDistance, build_indexes
from src.pipeline.location_features import LocationFeatures
from src.pipeline.raster_features import RasterStack, buffer_mean, circular_kernel

TO_XY = Transformer.from_crs(C.CRS_GEOGRAPHIC, C.CRS_PROJECTED, always_xy=True)
CX, CY = TO_XY.transform(S.DISTRICT_CENTRE[1], S.DISTRICT_CENTRE[2])
RADIUS = 3000.0


@pytest.fixture(scope="module")
def boundary_utm():
    return gpd.GeoDataFrame({"name": ["synthetic"]}, geometry=[Point(CX, CY).buffer(RADIUS)],
                            crs=C.CRS_PROJECTED)


@pytest.fixture(scope="module")
def stack(boundary_utm):
    x0, y0, x1, y1 = S.grid_origin(boundary_utm.buffer(S.GEE_EXPORT_BUFFER_M).total_bounds)
    res = C.GRID_RESOLUTION_M
    w, h = int((x1 - x0) / res), int((y1 - y0) / res)
    xs = x0 + (np.arange(w) + 0.5) * res
    ys = y1 - (np.arange(h) + 0.5) * res
    X, Y = np.meshgrid(xs, ys)
    data = np.stack([
        np.clip((X - x0) / (x1 - x0), 0, 1),          # ndvi: increases eastwards
        np.full_like(X, 0.1),                          # ndbi: constant
        np.full_like(X, -0.3),                         # ndwi: constant
        900 + (Y - y0) * 0.01,                         # elevation_m: increases northwards
        np.full_like(X, 2.0),                          # slope_deg
    ]).astype(np.float32)
    data[0, 0:3, 0:3] = np.nan                         # a corner without data
    return RasterStack(data, list(S.RASTER_FEATURES), Affine(res, 0, x0, 0, -res, y1), C.CRS_PROJECTED)


@pytest.fixture(scope="module")
def layers():
    def g(geoms):
        return gpd.GeoDataFrame({"name": [None] * len(geoms)}, geometry=geoms, crs=C.CRS_PROJECTED)
    return {
        "main_road": g([LineString([(CX - 5000, CY), (CX + 5000, CY)])]),
        "motorway": g([LineString([(CX - 5000, CY + 2000), (CX + 5000, CY + 2000)])]),
        "school": g([Point(CX + 500, CY + 500)]),
        "hospital": g([Point(CX - 1000, CY)]),
        "park": g([Point(CX, CY - 800).buffer(200)]),
        "transit": g([Point(CX + 100, CY)]),
        "mogan_lake": g([Polygon([(CX - 2500, CY - 2500), (CX - 1500, CY - 2500),
                                  (CX - 1500, CY - 1500), (CX - 2500, CY - 1500)])]),
        "city_centre": g([Point(CX, CY + 15000)]),
        "district_centre": g([Point(CX, CY)]),
    }


@pytest.fixture(scope="module")
def location_features(stack, layers):
    return LocationFeatures(buffer_mean(stack), build_indexes(layers))


# ---------------------------------------------------------------------------
def test_grid_origin_is_snapped():
    assert S.grid_origin((488123.4, 4380011.0, 530002.1, 4421999.9)) == (488100, 4380000, 530010, 4422000)


def test_nearest_distance_lines_points_polygons():
    nd = NearestDistance([LineString([(0, 0), (1000, 0)]), Point(5000, 5000),
                          Polygon([(2000, 2000), (3000, 2000), (3000, 3000), (2000, 3000)])])
    d = nd([500, 5000, 2500, 3500], [100, 5003, 2500, 2500])
    np.testing.assert_allclose(d, [100, 3, 0, 500], atol=S.DENSIFY_M / 2)


def test_buffer_mean_keeps_constants_and_ignores_nan(stack):
    k = circular_kernel(S.RS_BUFFER_M, C.GRID_RESOLUTION_M)
    assert k.shape == (7, 7) and k[3, 3] == 1 and k[0, 0] == 0
    b = buffer_mean(stack)
    inner = b.data[:, 10:-10, 10:-10]
    assert np.allclose(inner[1], 0.1) and np.allclose(inner[4], 2.0)
    assert np.isfinite(b.data[0, 2, 2])       # NaN pixel filled from valid neighbours
    assert np.isnan(b.data[0, 0, 0])          # too little data at the very corner


def test_feature_grid_columns_and_cells(location_features, boundary_utm):
    from src.pipeline.feature_grid import build_grid
    grid = build_grid(location_features, boundary_utm)
    expected = [C.COL_GRID_ID, C.COL_LON, C.COL_LAT] + list(S.RASTER_FEATURES) + list(S.DISTANCE_FEATURES)
    assert list(grid.columns) == expected
    area = np.pi * RADIUS ** 2 / C.GRID_RESOLUTION_M ** 2
    assert abs(len(grid) - area) / area < 0.02
    assert grid[C.COL_GRID_ID].is_unique
    # cell centres sit on the 30 m pixel grid
    x, y = TO_XY.transform(grid[C.COL_LON].to_numpy(), grid[C.COL_LAT].to_numpy())
    frac = (x / C.GRID_RESOLUTION_M - 0.5) % 1
    assert np.all(np.minimum(frac, 1 - frac) < 0.02)   # float32 lon/lat: < 0.6 m
    assert grid["dist_mogan_lake_m"].min() == 0      # cells inside the lake
    assert (grid[list(S.DISTANCE_FEATURES)] >= 0).all().all()


def test_points_and_grid_agree(location_features, boundary_utm):
    """A listing at a cell centre gets the same features as that cell."""
    from src.pipeline.feature_grid import build_grid
    grid = build_grid(location_features, boundary_utm).sample(50, random_state=0)
    x, y = TO_XY.transform(grid[C.COL_LON].to_numpy(), grid[C.COL_LAT].to_numpy())
    pts = location_features.at_xy(x, y)
    raster = list(S.RASTER_FEATURES)
    dist = list(S.DISTANCE_FEATURES)
    np.testing.assert_allclose(pts[raster].to_numpy(), grid[raster].to_numpy(), atol=1e-3)
    # lon/lat are stored as float32 (~0.3 m), so a distance rounded to the metre may differ by 1 m
    np.testing.assert_allclose(pts[dist].to_numpy(), grid[dist].to_numpy(), atol=1.0)


# ---------------------------------------------------------------------------
# Listings: merge rules and the final dataset
# ---------------------------------------------------------------------------
def _listings(n: int, seed: int = 1) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    r = RADIUS * 0.9 * np.sqrt(rng.uniform(0, 1, n))
    a = rng.uniform(0, 2 * np.pi, n)
    lon, lat = Transformer.from_crs(C.CRS_PROJECTED, C.CRS_GEOGRAPHIC, always_xy=True).transform(
        CX + r * np.cos(a), CY + r * np.sin(a))
    area = rng.uniform(300, 5000, n).round()
    unit = np.exp(rng.normal(np.log(3000), 0.4, n))
    return pd.DataFrame({
        C.COL_ID: [str(100000 + i + seed * 10000) for i in range(n)],
        C.COL_URL: [f"https://www.example.com/ilan/{100000 + i + seed * 10000}" for i in range(n)],
        C.COL_PRICE: (unit * area).round(), C.COL_AREA: area, "zoning": "Residential", "kaks": 0.3,
        "gabari": 6.5, "title_deed": "Separate Parcel", "from_whom": "Owner",
        C.COL_LAT: lat, C.COL_LON: lon, C.COL_DATE: "2026-12-18",
        C.COL_TARGET: (unit * area).round() / area, "collector": f"c{seed}"})


def test_merge_rules():
    from src.pipeline.merge_listings import merge, normalise_url
    a, b = _listings(160, 1), _listings(160, 2)
    b.loc[0, C.COL_ID] = a.loc[0, C.COL_ID]                                    # same id
    b.loc[1, C.COL_URL] = a.loc[1, C.COL_URL].replace("https://www.", "http://") + "/?ref=x"  # same url
    for col in (C.COL_PRICE, C.COL_AREA, C.COL_LAT, C.COL_LON, C.COL_TARGET):  # same parcel, other agent
        b.loc[2, col] = a.loc[2, col]
    b.loc[3, [C.COL_PRICE, C.COL_TARGET]] = [b.loc[3, C.COL_AREA] * 1e6, 1e6]  # extreme unit price
    df = pd.concat([a, b], ignore_index=True)
    df[C.COL_DATE] = pd.to_datetime(df[C.COL_DATE])
    merged, removed, summary = merge(df)
    assert summary["removed_duplicate_listing_id"] == 1
    assert summary["removed_duplicate_url"] == 1
    assert summary["removed_near_duplicate"] == 1
    assert summary["removed_outliers"] >= 1
    assert len(merged) + len(removed) == 320 and len(merged) >= 300
    assert normalise_url("HTTPS://www.Site.com/a/?x=1#y") == "site.com/a"


def test_dataset_fits_the_modelling_code(location_features, boundary_utm, tmp_path):
    """The files load with the model code and give the expected ≥ 15 features."""
    from src.data_io import build_schema, load_features_grid, load_regression_dataset
    from src.pipeline.build_dataset import build, shapefile_names
    from src.pipeline.feature_grid import build_grid

    public, private = build(_listings(320, 3), location_features)
    assert not set(C.PRIVATE_COLUMNS) & set(public.columns)
    assert {C.COL_ID, C.COL_URL} <= set(private.columns)
    assert public["point_id"].tolist() == list(range(1, 321))
    shapefile_names(public.columns)                     # no collisions

    public.to_csv(tmp_path / "regression_dataset.csv", index=False)
    build_grid(location_features, boundary_utm).to_parquet(tmp_path / "features_grid.parquet", index=False)
    ds = load_regression_dataset(tmp_path / "regression_dataset.csv")
    grid = load_features_grid(tmp_path / "features_grid.parquet")
    schema = build_schema(ds, grid)
    assert set(schema.spatial) == set(S.RASTER_FEATURES) | set(S.DISTANCE_FEATURES)
    n_features = len(schema.spatial) + len(schema.parcel_numeric) + len(schema.categorical)
    assert n_features >= 15


# ---------------------------------------------------------------------------
# Spatial statistics
# ---------------------------------------------------------------------------
def test_moran_detects_clustered_values():
    from src.pipeline.spatial_stats import analyse
    rng = np.random.default_rng(0)
    n = 300
    x, y = rng.uniform(0, 20000, n), rng.uniform(0, 20000, n)
    clustered = np.exp(7 + x / 10000 + rng.normal(0, 0.1, n))     # smooth east-west trend
    df = pd.DataFrame({"point_id": np.arange(1, n + 1), C.COL_LON: 32.8, C.COL_LAT: 39.8,
                       C.COL_X: x, C.COL_Y: y, C.COL_TARGET: clustered})
    summary, sens, out, _ = analyse(df)
    g = summary["global_moran"]
    assert g["I"] > 0.5 and g["p_sim"] < 0.01
    assert {"HH", "LL"} <= set(out["cluster"])
    assert len(sens) == 8

    df[C.COL_TARGET] = np.exp(rng.normal(7, 0.4, n))               # spatially random
    summary, _, _, _ = analyse(df)
    assert summary["global_moran"]["p_sim"] > 0.01
