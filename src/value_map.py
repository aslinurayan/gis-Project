"""
Land value map and price index.

The best model predicts the unit value (TL/m²) of a *reference parcel* (see
``config.REFERENCE_PARCEL``) in every cell of the ~30 m feature grid. Using the
same parcel everywhere means the map shows how much the location alone adds
or removes, which is what valuation, taxation and planning maps need.

The price index expresses each cell relative to the study-area median:
    index = 100 * predicted TL/m² / median(predicted TL/m²)
so 100 is a typical location, 150 is 50 % above it.

Outputs (outputs/value_map/):
    value_map_tl_m2.tif          GeoTIFF, EPSG:32636, 30 m, float32 TL/m²
    price_index.tif              GeoTIFF, same grid, index (median = 100)
    grid_predictions.parquet     grid_id, lon, lat, predicted_tl_m2, price_index
    value_map.png, price_index.png
    neighbourhood_index.geojson / .csv   (if a neighbourhood layer exists)
    value_map_summary.json

Usage:
    python -m src.value_map [--version v1]
"""
from __future__ import annotations

import argparse
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from . import config as C
from . import registry
from .data_io import dataset_paths, load_boundary, load_features_grid

INDEX_BREAKS = [0, 70, 90, 110, 130, 160, np.inf]
INDEX_LABELS = ["< 70 (much lower)", "70-90 (lower)", "90-110 (typical)", "110-130 (higher)",
                "130-160 (much higher)", "> 160 (premium)"]
INDEX_COLORS = ["#2c7bb6", "#abd9e9", "#ffffbf", "#fdae61", "#f46d43", "#a50026"]


def reference_frame(grid: pd.DataFrame, parcel: dict | None = None) -> pd.DataFrame:
    """Grid rows with the reference parcel attributes attached."""
    parcel = {**C.REFERENCE_PARCEL, **(parcel or {})}
    df = grid.copy()
    for k, v in parcel.items():
        df[k] = v
    return df


def predict_grid(bundle, grid: pd.DataFrame, parcel: dict | None = None, chunk: int = 200_000) -> np.ndarray:
    df = reference_frame(grid, parcel)
    out = np.empty(len(df), dtype=np.float32)
    for s in range(0, len(df), chunk):
        out[s:s + chunk] = bundle.predict_tl(df.iloc[s:s + chunk])
    return out


def price_index(values: np.ndarray, median: float | None = None) -> tuple[np.ndarray, float]:
    median = float(np.nanmedian(values)) if median is None else float(median)
    return (100.0 * values / median).astype(np.float32), median


def index_class(index_values) -> pd.Series:
    return pd.cut(pd.Series(index_values), INDEX_BREAKS, labels=INDEX_LABELS, right=False)


def rasterize_points(x: np.ndarray, y: np.ndarray, values: np.ndarray, res: float):
    """Bin point values onto a regular raster (mean per cell). Returns
    (array with NaN for empty cells, affine transform)."""
    from rasterio.transform import from_origin
    xmin, ymax = x.min() - res / 2, y.max() + res / 2
    cols = np.floor((x - xmin) / res).astype(int)
    rows = np.floor((ymax - y) / res).astype(int)
    h, w = rows.max() + 1, cols.max() + 1
    s = np.zeros((h, w), np.float64)
    n = np.zeros((h, w), np.int32)
    np.add.at(s, (rows, cols), values)
    np.add.at(n, (rows, cols), 1)
    arr = np.where(n > 0, s / np.maximum(n, 1), np.nan).astype(np.float32)
    return arr, from_origin(xmin, ymax, res, res)


def write_geotiff(path, arr, transform, crs=C.CRS_PROJECTED, description=""):
    import rasterio
    path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(path, "w", driver="GTiff", height=arr.shape[0], width=arr.shape[1], count=1,
                       dtype="float32", crs=crs, transform=transform, nodata=np.nan,
                       compress="deflate", predictor=3, tiled=True) as dst:
        dst.write(arr, 1)
        dst.set_band_description(1, description)


def neighbourhood_index(grid_pred: pd.DataFrame, neighbourhoods, median: float):
    """Median predicted TL/m² and index per neighbourhood (mahalle)."""
    import geopandas as gpd
    nb = neighbourhoods.to_crs(C.CRS_GEOGRAPHIC).copy()
    name_col = "name" if "name" in nb.columns else nb.columns[0]
    pts = gpd.GeoDataFrame(grid_pred[["predicted_tl_m2"]],
                           geometry=gpd.points_from_xy(grid_pred[C.COL_LON], grid_pred[C.COL_LAT]),
                           crs=C.CRS_GEOGRAPHIC)
    joined = gpd.sjoin(pts, nb[[name_col, "geometry"]], predicate="within", how="inner")
    stats = joined.groupby(name_col)["predicted_tl_m2"].agg(["median", "count"]).reset_index()
    stats.columns = ["name", "median_tl_m2", "n_cells"]
    stats["price_index"] = 100 * stats["median_tl_m2"] / median
    nb = nb.rename(columns={name_col: "name"}).merge(stats, on="name", how="left")
    return nb


def build_value_map(bundle, grid: pd.DataFrame, out_dir=None, neighbourhoods=None, parcel=None,
                    res: float = C.GRID_RESOLUTION_M) -> dict:
    out_dir = out_dir or (C.OUTPUTS_DIR / "value_map")
    out_dir.mkdir(parents=True, exist_ok=True)
    pred = predict_grid(bundle, grid, parcel)
    idx, median = price_index(pred)
    gp = pd.DataFrame({C.COL_GRID_ID: grid[C.COL_GRID_ID].to_numpy(), C.COL_LON: grid[C.COL_LON].to_numpy(),
                       C.COL_LAT: grid[C.COL_LAT].to_numpy(), "predicted_tl_m2": pred, "price_index": idx})
    gp.to_parquet(out_dir / "grid_predictions.parquet", index=False)

    x, y = grid[C.COL_X].to_numpy(), grid[C.COL_Y].to_numpy()
    arr_v, tr = rasterize_points(x, y, pred, res)
    arr_i, _ = rasterize_points(x, y, idx, res)
    write_geotiff(out_dir / "value_map_tl_m2.tif", arr_v, tr, description="predicted unit value (TL/m2)")
    write_geotiff(out_dir / "price_index.tif", arr_i, tr, description="price index (study-area median = 100)")

    extent = [tr.c, tr.c + tr.a * arr_v.shape[1], tr.f + tr.e * arr_v.shape[0], tr.f]
    _plot(arr_v, extent, out_dir / "value_map.png", f"Predicted land value (TL/m²), {bundle.label} {bundle.version}",
          "TL/m²", cmap="magma_r", vmin=np.nanpercentile(arr_v, 2), vmax=np.nanpercentile(arr_v, 98))
    from matplotlib.colors import BoundaryNorm, ListedColormap
    _plot(arr_i, extent, out_dir / "price_index.png", "Land price index (study-area median = 100)",
          "Index", cmap=ListedColormap(INDEX_COLORS), norm=BoundaryNorm([0, 70, 90, 110, 130, 160, 220], 6),
          cbar_kw={"ticks": [0, 70, 90, 110, 130, 160, 220], "format": lambda v, _: ">160" if v > 200 else f"{v:.0f}"})

    nb_out = None
    if neighbourhoods is not None:
        nb = neighbourhood_index(gp, neighbourhoods, median)
        nb.to_file(out_dir / "neighbourhood_index.geojson", driver="GeoJSON")
        nb.drop(columns="geometry").to_csv(out_dir / "neighbourhood_index.csv", index=False)
        nb_out = nb

    summary = {
        "model": bundle.label, "version": bundle.version, "data_mode": bundle.data_mode,
        "reference_parcel": {**C.REFERENCE_PARCEL, **(parcel or {})},
        "n_cells": int(len(gp)), "resolution_m": res, "median_tl_m2": median,
        "p05_tl_m2": float(np.percentile(pred, 5)), "p95_tl_m2": float(np.percentile(pred, 95)),
        "index_class_share_pct": (index_class(idx).value_counts(normalize=True).sort_index() * 100).round(2).to_dict(),
    }
    (out_dir / "value_map_summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    return {"grid_predictions": gp, "median": median, "summary": summary, "neighbourhoods": nb_out}


def _plot(arr, extent, path, title, label, cbar_kw=None, **kw):
    fig, ax = plt.subplots(figsize=(7, 7))
    im = ax.imshow(arr, extent=extent, origin="upper", **kw)
    ax.set_title(title, fontsize=10)
    ax.set_xlabel(f"Easting (m, {C.CRS_PROJECTED})"); ax.set_ylabel("Northing (m)")
    ax.ticklabel_format(style="plain"); ax.tick_params(labelsize=7)
    plt.colorbar(im, ax=ax, label=label, shrink=0.7, **(cbar_kw or {}))
    plt.tight_layout(); plt.savefig(path, dpi=150); plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", default=None)
    args = ap.parse_args()
    bundle = registry.load(args.version)
    if bundle is None:
        raise SystemExit("No trained model found. Run `python -m src.train_models` first.")
    paths = dataset_paths()
    grid = load_features_grid(paths["grid"])
    nb = load_boundary(paths["neighbourhoods"])
    res = build_value_map(bundle, grid, neighbourhoods=nb)
    print(json.dumps(res["summary"], indent=2, default=str))


if __name__ == "__main__":
    main()
