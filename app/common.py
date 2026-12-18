"""
Shared state, cached loaders and helpers for the Streamlit app.

All data and processing are local: the feature grid, the listings, the model
and every computation (prediction, upload, retraining, mapping) run inside
this backend. No Google Earth Engine, Google Maps or other data API is called.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd
import streamlit as st

from src import config as C
from src import registry
from src.data_io import (dataset_paths, drop_private_columns, load_boundary, load_features_grid,
                         load_regression_dataset)
from src.features_local import LocalFeatureStore
from src.models import from_target, make_estimator, out_of_fold, to_target
from src.spatial_cv import spatial_folds
from src.value_map import predict_grid, price_index

UPLOADED_LISTINGS = C.UPLOAD_DIR / "uploaded_listings.csv"
UPDATED_GRID = C.UPLOAD_DIR / "features_grid_updated.parquet"


def _mtime(p) -> float:
    return Path(p).stat().st_mtime if p and Path(p).exists() else 0.0


# ---------------------------------------------------------------------------
# Bootstrap: make sure there is data and a model (first start on a new host)
# ---------------------------------------------------------------------------
def ensure_ready():
    paths = dataset_paths()
    if paths["mode"] == "synthetic" and (not paths["regression"].exists() or paths["grid"] is None):
        with st.spinner("First start: generating the SYNTHETIC test data ..."):
            from src.make_synthetic_sample import build
            C.SAMPLE_DIR.mkdir(parents=True, exist_ok=True)
            listings, grid, boundary, nb = build()
            listings.to_csv(C.SAMPLE_DIR / "SYNTHETIC_regression_dataset.csv", index=False)
            grid.to_parquet(C.SAMPLE_DIR / "SYNTHETIC_features_grid.parquet", index=False)
            boundary.to_file(C.SAMPLE_DIR / "SYNTHETIC_study_area.geojson", driver="GeoJSON")
            nb.to_file(C.SAMPLE_DIR / "SYNTHETIC_neighbourhoods.geojson", driver="GeoJSON")
    if registry.load() is None:
        with st.spinner("First start: training the model (quick settings) ..."):
            from src.train_models import run_training
            paths = dataset_paths()
            df = load_regression_dataset(paths["regression"])
            res = run_training(df, load_features_grid(paths["grid"]).head(5), n_iter=5, mode=paths["mode"],
                               log=lambda *a: None)
            registry.save(res["bundle"])


# ---------------------------------------------------------------------------
# Cached loaders
# ---------------------------------------------------------------------------
@st.cache_resource(show_spinner="Loading the feature grid ...")
def _grid(path: str, mtime: float) -> pd.DataFrame:
    return load_features_grid(Path(path))


def grid() -> pd.DataFrame:
    p = UPDATED_GRID if UPDATED_GRID.exists() else dataset_paths()["grid"]
    return _grid(str(p), _mtime(p))


@st.cache_data(show_spinner=False)
def _listings(path: str, mtime: float, up_mtime: float) -> pd.DataFrame:
    df = load_regression_dataset(Path(path))
    if UPLOADED_LISTINGS.exists():
        up = pd.read_csv(UPLOADED_LISTINGS)
        df = pd.concat([df.assign(source="original"), up.assign(source="upload")], ignore_index=True, sort=False)
    else:
        df["source"] = "original"
    return df


def listings_full() -> pd.DataFrame:
    """All listings (including private columns, never shown or downloaded)."""
    p = dataset_paths()["regression"]
    return _listings(str(p), _mtime(p), _mtime(UPLOADED_LISTINGS))


def listings_public() -> pd.DataFrame:
    return drop_private_columns(listings_full())


@st.cache_resource(show_spinner=False)
def _bundle(version: str, mtime: float):
    return registry.load(version)


def bundle():
    v = registry.current_version()
    return _bundle(v, _mtime(C.MODELS_DIR / f"model_{v}.joblib"))


@st.cache_resource(show_spinner=False)
def _boundary(path: str, mtime: float):
    return load_boundary(path)


def boundary():
    p = dataset_paths()["boundary"]
    return _boundary(str(p) if p else "", _mtime(p))


def neighbourhoods():
    p = dataset_paths()["neighbourhoods"]
    return _boundary(str(p) if p else "", _mtime(p))


@st.cache_resource(show_spinner=False)
def _store(grid_key: str, features: tuple):
    return LocalFeatureStore(grid(), list(features))


def store() -> LocalFeatureStore:
    b = bundle()
    p = UPDATED_GRID if UPDATED_GRID.exists() else dataset_paths()["grid"]
    return _store(f"{p}:{_mtime(p)}", tuple(b.feature_schema.spatial))


@st.cache_data(show_spinner="Predicting the value of every grid cell ...")
def _grid_prediction(version: str, grid_key: str):
    pred = predict_grid(bundle(), grid())
    idx, median = price_index(pred)
    return pred, idx, median


def grid_prediction():
    """(predicted TL/m², price index, median) for every grid cell."""
    p = UPDATED_GRID if UPDATED_GRID.exists() else dataset_paths()["grid"]
    return _grid_prediction(registry.current_version(), f"{p}:{_mtime(p)}")


@st.cache_data(show_spinner="Computing out-of-fold predictions for the listings ...")
def _listing_predictions(version: str, data_key: str) -> pd.DataFrame:
    """Prediction for every listing *without* that listing's spatial block in
    the training data (spatial out-of-fold), so the fair-price label of a
    listing is not flattered by the model having seen it."""
    b = bundle()
    df = listings_full()
    df = store().fill_features(df)
    X = b.matrix(df)
    y_t = to_target(df[C.COL_TARGET].to_numpy(float))
    folds, _ = spatial_folds(df[C.COL_X].to_numpy(), df[C.COL_Y].to_numpy())
    oof = out_of_fold(make_estimator(b.model_name, **b.params), X, y_t, folds)
    pred = from_target(oof, b.smearing)
    out = drop_private_columns(df).copy()
    out["predicted_tl_m2"] = pred
    out["ratio_ask_to_pred"] = out[C.COL_TARGET] / out["predicted_tl_m2"]
    out["value_class"] = out["ratio_ask_to_pred"].map(value_class)
    med = grid_prediction()[2]
    out["price_index"] = 100 * out["predicted_tl_m2"] / med
    out["predicted_total_tl"] = out["predicted_tl_m2"] * out[C.COL_AREA]
    return out


def listing_predictions() -> pd.DataFrame:
    p = dataset_paths()["regression"]
    return _listing_predictions(registry.current_version(), f"{_mtime(p)}:{_mtime(UPLOADED_LISTINGS)}")


def value_class(ratio: float, tol: float = C.FAIR_PRICE_TOLERANCE) -> str:
    if pd.isna(ratio):
        return "unknown"
    if ratio < 1 - tol:
        return "Underpriced"
    if ratio > 1 + tol:
        return "Overpriced"
    return "Fair"


CLASS_COLORS = {"Underpriced": "#1a9850", "Fair": "#4575b4", "Overpriced": "#d73027", "unknown": "#999999"}


def predict_point(lon: float, lat: float, parcel: dict) -> dict:
    """Predict one parcel at lon/lat with the given parcel attributes."""
    b = bundle()
    feats = store().features_at([lon], [lat])
    row = feats.iloc[0].to_dict()
    df = pd.DataFrame([{**row, **parcel, C.COL_LON: lon, C.COL_LAT: lat}])
    unit = float(b.predict_tl(df)[0])
    return {"unit_tl_m2": unit, "index": 100 * unit / grid_prediction()[2], "features": row,
            "inside": bool(row["inside_grid"])}


def clear_caches():
    st.cache_data.clear()
    st.cache_resource.clear()


def fmt_tl(v: float) -> str:
    return f"{v:,.0f} TL".replace(",", ".")
