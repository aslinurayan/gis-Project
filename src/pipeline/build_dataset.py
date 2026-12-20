"""
Step 5 - spatial regression dataset.

Joins the location features (Earth Engine buffer means and OSM distances,
read from the stored layers) to the merged listings, so that every row is
one listing (parcel), and writes the public dataset files:

    data/processed/regression_dataset.csv     no geometry, with lon/lat and x/y (EPSG:32636)
    data/processed/value_points.csv           the same table as CSV (lat/lon and x/y)
    data/processed/value_points.gpkg          the same table as points (layer value_points, EPSG:4326)
    data/processed/value_points_shp/value_points.shp   shapefile copy (10-character field names)
    data/processed/data_dictionary.md         meaning, unit, source, date and resolution of every column

Private files (git-ignored, for the report appendix only):
    data/raw/regression_dataset_full.csv      the same rows with listing_id, url and collector
    data/raw/point_id_lookup.csv              point_id -> listing_id, url

The public files contain no listing numbers, URLs or seller information;
`point_id` (1..n) is the public row id.

Usage:
    python -m src.pipeline.build_dataset
"""
from __future__ import annotations

import argparse
import sys

import geopandas as gpd
import numpy as np
import pandas as pd

from .. import config as C
from ..features_local import lonlat_to_xy
from . import settings as S
from .data_dictionary import write_dictionary
from .location_features import LocationFeatures
from .merge_listings import MERGED

PUBLIC_LISTING_COLUMNS = ["point_id", C.COL_LON, C.COL_LAT, C.COL_X, C.COL_Y, C.COL_TARGET, C.COL_PRICE,
                          C.COL_AREA, "zoning", "kaks", "gabari", "title_deed", "from_whom", C.COL_DATE]
PARCEL_FEATURES = [C.COL_AREA, "zoning", "kaks", "gabari", "title_deed", "from_whom"]
GPKG = C.VALUE_POINTS_GPKG
SHP = C.PROCESSED_DIR / "value_points_shp" / "value_points.shp"
DICTIONARY = C.PROCESSED_DIR / "data_dictionary.md"
FULL_PRIVATE = C.RAW_DIR / "regression_dataset_full.csv"
LOOKUP_PRIVATE = C.RAW_DIR / "point_id_lookup.csv"


def build(listings: pd.DataFrame, lf: LocationFeatures) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (public table, private table with ids)."""
    df = listings.reset_index(drop=True).copy()
    df.insert(0, "point_id", np.arange(1, len(df) + 1))
    x, y = lonlat_to_xy(df[C.COL_LON], df[C.COL_LAT])
    df[C.COL_X], df[C.COL_Y] = np.round(x, 2), np.round(y, 2)
    feats = lf.at_xy(x, y)
    private = pd.concat([df, feats], axis=1)
    public = private[PUBLIC_LISTING_COLUMNS + lf.columns].copy()
    leaked = [c for c in C.PRIVATE_COLUMNS if c in public.columns]
    assert not leaked, f"private columns in public table: {leaked}"
    return public, private


def shapefile_names(columns) -> dict[str, str]:
    names = {c: c[:10] for c in columns}
    if len(set(names.values())) != len(names):
        raise ValueError(f"Shapefile field names collide: {names}")
    return names


def write_outputs(public: pd.DataFrame, private: pd.DataFrame, n_grid_cells: int | None = None) -> None:
    C.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    C.RAW_DIR.mkdir(parents=True, exist_ok=True)
    public.to_csv(C.REGRESSION_DATASET, index=False)
    public.to_csv(C.VALUE_POINTS_CSV, index=False)  # the points as a plain table (lat/lon and x/y)
    gdf = gpd.GeoDataFrame(public, geometry=gpd.points_from_xy(public[C.COL_LON], public[C.COL_LAT]),
                           crs=C.CRS_GEOGRAPHIC)
    if GPKG.exists():
        GPKG.unlink()
    gdf.to_file(GPKG, layer="value_points", driver="GPKG")
    SHP.parent.mkdir(parents=True, exist_ok=True)
    gdf.rename(columns=shapefile_names(public.columns)).to_file(SHP, driver="ESRI Shapefile", encoding="UTF-8")

    dates = pd.to_datetime(public[C.COL_DATE], errors="coerce").dropna()
    period = f"{dates.min():%Y-%m-%d} to {dates.max():%Y-%m-%d}" if len(dates) else "unknown dates"
    write_dictionary(public, DICTIONARY, period, n_grid_cells)

    private.to_csv(FULL_PRIVATE, index=False)
    private[["point_id", C.COL_ID, C.COL_URL] + (["collector"] if "collector" in private else [])] \
        .to_csv(LOOKUP_PRIVATE, index=False)


def main(argv=None) -> int:
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args(argv)
    if not MERGED.exists():
        raise SystemExit(f"{MERGED.relative_to(C.ROOT)} not found. Run `python -m src.pipeline.merge_listings`.")
    listings = pd.read_csv(MERGED, dtype={C.COL_ID: str})
    lf = LocationFeatures()
    public, private = build(listings, lf)

    grid_path = C.PROCESSED_DIR / "features_grid.parquet"
    n_cells = len(pd.read_parquet(grid_path, columns=[C.COL_GRID_ID])) if grid_path.exists() else None
    write_outputs(public, private, n_cells)

    n_features = len(PARCEL_FEATURES) + len(lf.columns)
    missing = public[lf.columns].isna().sum()
    print(f"{len(public)} listings, {n_features} features "
          f"({len(PARCEL_FEATURES)} parcel + {len(lf.stack.bands)} remote sensing + {len(lf.indexes)} distance)")
    if missing.any():
        print("Listings without a value (outside the exported area or no cloud-free pixel):\n"
              + missing[missing > 0].to_string())
    for p in (C.REGRESSION_DATASET, GPKG, SHP, DICTIONARY):
        print(f"Saved {p.relative_to(C.ROOT)}")
    print(f"Saved private {FULL_PRIVATE.relative_to(C.ROOT)} and {LOOKUP_PRIVATE.relative_to(C.ROOT)} (git-ignored)")
    if n_features < 15:
        print("ERROR: fewer than 15 features.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
