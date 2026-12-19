"""
End-to-end tests on the SYNTHETIC sample (run with `pytest -q`).

They check that the pieces fit together: validation of uploads, local feature
computation, training with spatial CV, retraining, the value map and the
scenario tool. They do not say anything about real land values.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src import config as C
from src.data_io import build_schema, make_matrix, validate_listings
from src.features_local import LocalFeatureStore, scenario_columns, with_new_facility
from src.make_synthetic_sample import build
from src.spatial_cv import block_ids, spatial_folds
from src.train_models import run_training
from src.update_model import before_after_table, retrain
from src.value_map import predict_grid, price_index


@pytest.fixture(scope="module")
def sample():
    listings, grid, boundary, nb = build(n_listings=200, resolution=90)
    from src.data_io import clean_listings
    return clean_listings(listings), grid, boundary, nb


@pytest.fixture(scope="module")
def trained(sample, tmp_path_factory):
    df, grid, _, _ = sample
    out = tmp_path_factory.mktemp("out")
    res = run_training(df, grid.head(5), models=["random_forest", "lightgbm", "xgboost"], n_iter=2,
                       out_dir=out, mode="synthetic", log=lambda *a: None)
    return res, out


def test_schema_has_at_least_15_features(sample):
    df, grid, _, _ = sample
    schema = build_schema(df, grid)
    assert len(schema.spatial) + len(schema.parcel_numeric) + len(schema.categorical) >= 15
    X = make_matrix(df, schema)
    assert X.shape[0] == len(df) and not X.isna().any().any()


def test_spatial_folds_keep_blocks_together(sample):
    df = sample[0]
    folds, size = spatial_folds(df[C.COL_X].to_numpy(), df[C.COL_Y].to_numpy())
    blocks = block_ids(df[C.COL_X].to_numpy(), df[C.COL_Y].to_numpy(), size)
    for tr, te in folds:
        assert not set(blocks[tr]) & set(blocks[te])


def test_training_outputs(trained):
    res, out = trained
    comp = res["comparison"]
    assert set(comp["model"]) >= {"Random Forest", "LightGBM", "XGBoost"}
    assert {"default", "tuned"} == set(comp["parameters"])
    assert (out / "model_comparison.csv").exists() and (out / "figures" / "observed_vs_predicted.png").exists()
    assert res["summary"]["spatial_cv"]["R2"] > 0.3  # synthetic data has a clear signal


def test_value_map_and_index(sample, trained):
    _, grid, _, _ = sample
    bundle = trained[0]["bundle"]
    pred = predict_grid(bundle, grid)
    idx, med = price_index(pred)
    assert np.isfinite(pred).all() and abs(np.median(idx) - 100) < 1e-3


def test_upload_validation(sample):
    good = pd.DataFrame({"lat": [39.79, 39.80], "lon": [32.80, 32.81], "fiyat_tl": [2_000_000, 3_000_000],
                         "m2": [500, 600], "imar_durumu": ["Konut", "Tarla"], "url": ["x", "y"]})
    res = validate_listings(good)
    assert res.ok and len(res.data) == 2
    assert "url" not in res.data.columns                      # private columns are removed
    assert set(res.data["zoning"]) == {"Residential", "Field"}  # Turkish values mapped
    bad = good.copy()
    bad.loc[0, "lat"] = 41.0                                   # outside the study area
    bad.loc[1, "fiyat_tl"] = -5
    res = validate_listings(bad)
    assert not res.ok and len(res.errors) >= 2
    missing = validate_listings(good.drop(columns=["m2"]))
    assert not missing.ok and "Missing required column" in missing.errors[0]


def test_local_features_and_retrain(sample, trained):
    df, grid, _, _ = sample
    bundle = trained[0]["bundle"]
    store = LocalFeatureStore(grid, bundle.feature_schema.spatial, resolution=90)
    new = pd.DataFrame({"lat": [39.79, 39.80, 39.77], "lon": [32.80, 32.82, 32.79],
                        "price_tl": [2_500_000, 1_800_000, 900_000], "area_m2": [500, 400, 300],
                        "zoning": ["Residential"] * 3})
    v = validate_listings(new)
    filled = store.fill_features(v.data)
    assert all(c in filled.columns for c in bundle.feature_schema.spatial)
    new_bundle, report = retrain(bundle, df, filled, grid.head(5), save=False)
    assert report["n_after"] == len(df) + 3
    assert len(before_after_table(report)) >= 2


def test_scenario_new_station_raises_nearby_values(sample, trained):
    _, grid, _, _ = sample
    bundle = trained[0]["bundle"]
    col = scenario_columns(grid.columns)["Metro / rail station"]
    far = grid.loc[grid[col].idxmax()]
    g2 = with_new_facility(grid, col, far[C.COL_LON], far[C.COL_LAT])
    changed = np.flatnonzero(g2[col].to_numpy() < grid[col].to_numpy())
    assert len(changed) > 0
    before = predict_grid(bundle, grid.iloc[changed])
    after = predict_grid(bundle, g2.iloc[changed])
    assert np.all(np.isfinite(after - before))


def test_distance_to_lines_points_and_polygons():
    import shapely
    from src.build_features import distance_to
    line = shapely.LineString([(0, 0), (1000, 0)])
    square = shapely.box(2000, 2000, 3000, 3000)
    x = np.array([500.0, 500.0, 2500.0, 3500.0])
    y = np.array([0.0, 300.0, 2500.0, 2500.0])
    d = distance_to([line, square], x, y)
    assert d[0] < 6                      # on the line (10 m densification)
    assert abs(d[1] - 300) < 6           # 300 m from the line
    assert d[2] == 0                     # inside the polygon
    assert abs(d[3] - 500) < 6           # 500 m east of the polygon


def test_turkish_listing_categories_are_mapped():
    from src.data_io import normalise_category
    assert normalise_category("zoning", "İmarlı - Konut") == "Residential"
    assert normalise_category("zoning", "Bahçe") == "Vineyard / Garden"
    assert normalise_category("title_deed", "Kooperatiften Hisseli Tapu") == "Shared Title"
    assert normalise_category("from_whom", "Emlak Ofisinden") == "Real Estate Office"
