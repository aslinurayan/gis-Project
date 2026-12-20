"""
Feature pipeline: from the merged listings to the dataset files of the brief.

Inputs (none of them is committed to git):
    data/raw/listings_merged.csv                 merged, cleaned listings (both collectors)
    data/external/golbasi_study_area.geojson     district boundary exported from GEE   (optional)
    data/external/golbasi_gee_features_30m.tif   Sentinel-2 / SRTM / VIIRS / WorldCover / JRC
                                                 bands exported from GEE at 30 m       (optional)
    data/external/osm/*.gpkg                     OpenStreetMap layers from src.fetch_osm (optional)

Every optional input that is missing is skipped with a message, so the
pipeline always runs; the features it could not compute are listed in the
data dictionary as "not available yet". Re-run it after adding the GEE and
OSM files and then re-train the models.

Outputs (data/processed/):
    regression_dataset.csv        one row per listing: label, ad details, lat/lon, x/y, spatial features
    value_points.csv              the same table (the points as CSV)
    value_points.gpkg / .geojson  the same as points (EPSG:4326), layer "value_points"
    value_points_shp/             the same as an ESRI Shapefile (short field names)
    features_grid.tif             multi-band GeoTIFF, one 30 m cell per pixel, same spatial features
    study_area.geojson            study-area polygon used for the grid
    feature_sources.json          source, date, resolution and unit of each feature
    data_dictionary.md            human-readable version of the above

Every feature is computed with exactly the same code for the listings and
for the grid cells, so the value map uses the features the model learned.

Usage:
    python -m src.build_features
"""
from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from pyproj import Transformer

from . import config as C
from .data_io import clean_listings, drop_private_columns

RES = C.GRID_RESOLUTION_M
TODAY = date.today().isoformat()

# Band order of the GEE export (scripts/gee/golbasi_features.js). Used when
# the GeoTIFF has no band descriptions.
GEE_BANDS = ["ndvi", "ndbi", "mndwi", "elevation_m", "slope_deg", "viirs_radiance",
             "builtup_share", "dist_water_m"]

# Metadata of every feature that the pipeline can create.
FEATURE_META: dict[str, dict] = {
    # ---- ad details (from the listing pages) ---------------------------------
    "area_m2": dict(group="Ad detail", unit="m²", source="Listing page (sahibinden.com / hepsiemlak.com), collected manually",
                    date="Listings published 2026-09 to 2026-12, collected 2026-12-18/19", resolution="Parcel",
                    description="Parcel (or share) area written in the listing"),
    "kaks": dict(group="Ad detail", unit="ratio", source="Listing page, collected manually", date="as above",
                 resolution="Parcel", description="KAKS / emsal (floor area ratio); missing for most agricultural land (-1 in the model)"),
    "gabari": dict(group="Ad detail", unit="m", source="Listing page, collected manually", date="as above",
                   resolution="Parcel", description="Maximum building height; missing values are -1 in the model"),
    "zoning": dict(group="Ad detail", unit="category", source="Listing page (İmar Durumu), collected manually",
                   date="as above", resolution="Parcel",
                   description="Zoning class, Turkish values mapped to 9 English classes (one-hot encoded)"),
    "title_deed": dict(group="Ad detail", unit="category", source="Listing page (Tapu Durumu), collected manually",
                       date="as above", resolution="Parcel",
                       description="Title-deed type: separate parcel, shared title (incl. cooperative), allocation, possession, other"),
    "from_whom": dict(group="Ad detail", unit="category", source="Listing page (Kimden), collected manually",
                      date="as above", resolution="Parcel", description="Seller type: owner or real-estate office etc."),
    # ---- fixed reference locations ------------------------------------------
    "dist_kizilay_m": dict(group="Accessibility", unit="m", source="Computed: straight-line distance to Kızılay Square (Wikipedia coordinates)",
                           date=TODAY, resolution="Exact (computed in EPSG:32636)", description="Distance to Ankara city centre"),
    "dist_golbasi_center_m": dict(group="Accessibility", unit="m", source="Computed: distance to Gölbaşı town centre (Wikipedia coordinates)",
                                  date=TODAY, resolution="Exact (computed in EPSG:32636)", description="Distance to the district centre"),
    "dist_mogan_m": dict(group="Accessibility", unit="m", source="OpenStreetMap lake polygon (shoreline) if downloaded, otherwise the Wikipedia lake coordinate",
                         date=TODAY, resolution="Vector, distance in EPSG:32636", description="Distance to Lake Mogan"),
    "dist_eymir_m": dict(group="Accessibility", unit="m", source="OpenStreetMap lake polygon (shoreline) if downloaded, otherwise the Wikipedia lake coordinate",
                         date=TODAY, resolution="Vector, distance in EPSG:32636", description="Distance to Lake Eymir"),
    # ---- OpenStreetMap -------------------------------------------------------
    "dist_main_road_m": dict(group="OSM distance", unit="m", source="OpenStreetMap (highway=motorway/trunk/primary), Overpass API",
                             date="download date in data/external/osm/osm_download_log.json", resolution="Vector, lines densified every 10 m",
                             description="Distance to the nearest main road"),
    "dist_secondary_road_m": dict(group="OSM distance", unit="m", source="OpenStreetMap (highway=secondary/tertiary)",
                                  date="see OSM download log", resolution="Vector, 10 m", description="Distance to the nearest secondary or tertiary road"),
    "dist_school_m": dict(group="OSM distance", unit="m", source="OpenStreetMap (amenity=school/kindergarten/college/university)",
                          date="see OSM download log", resolution="Vector", description="Distance to the nearest school"),
    "dist_hospital_m": dict(group="OSM distance", unit="m", source="OpenStreetMap (amenity=hospital/clinic/doctors)",
                            date="see OSM download log", resolution="Vector", description="Distance to the nearest health facility"),
    "dist_park_m": dict(group="OSM distance", unit="m", source="OpenStreetMap (leisure=park/garden/playground/nature_reserve)",
                        date="see OSM download log", resolution="Vector", description="Distance to the nearest park or green area (0 inside)"),
    "dist_transit_m": dict(group="OSM distance", unit="m", source="OpenStreetMap (bus stops, public-transport stops, railway stations)",
                           date="see OSM download log", resolution="Vector", description="Distance to the nearest public-transport stop"),
    "dist_shop_m": dict(group="OSM distance", unit="m", source="OpenStreetMap (shop=*, marketplace, pharmacy, bank)",
                        date="see OSM download log", resolution="Vector", description="Distance to the nearest shop or daily service"),
    "dist_residential_m": dict(group="OSM distance", unit="m", source="OpenStreetMap (landuse=residential)",
                               date="see OSM download log", resolution="Vector", description="Distance to the nearest residential area (0 inside)"),
    "dist_industrial_m": dict(group="OSM distance", unit="m", source="OpenStreetMap (landuse=industrial/commercial/retail)",
                              date="see OSM download log", resolution="Vector", description="Distance to the nearest industrial or commercial area (0 inside)"),
    # ---- Google Earth Engine -------------------------------------------------
    "ndvi": dict(group="Remote sensing (GEE)", unit="index (-1..1)", source="Sentinel-2 L2A (COPERNICUS/S2_SR_HARMONIZED), median 2025-01-01 to 2026-11-30, SCL cloud mask",
                 date="2025-2026", resolution="10 m native, exported at 30 m, mean of 3×3 cells (90 m window)", description="Normalised difference vegetation index (B8, B4)"),
    "ndbi": dict(group="Remote sensing (GEE)", unit="index (-1..1)", source="Sentinel-2 L2A, same composite",
                 date="2025-2026", resolution="20 m native (B11), 30 m export, 90 m window", description="Normalised difference built-up index (B11, B8)"),
    "mndwi": dict(group="Remote sensing (GEE)", unit="index (-1..1)", source="Sentinel-2 L2A, same composite",
                  date="2025-2026", resolution="20 m native, 30 m export, 90 m window", description="Modified normalised difference water index (B3, B11)"),
    "elevation_m": dict(group="Remote sensing (GEE)", unit="m", source="NASA SRTM 1 arc-second (USGS/SRTMGL1_003)",
                        date="2000", resolution="30 m, 90 m window", description="Terrain elevation"),
    "slope_deg": dict(group="Remote sensing (GEE)", unit="degrees", source="Derived from SRTM with ee.Terrain.slope",
                      date="2000", resolution="30 m, 90 m window", description="Terrain slope"),
    "viirs_radiance": dict(group="Remote sensing (GEE)", unit="nW/cm²/sr", source="VIIRS DNB monthly (NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG), median 2024-01 to 2026-11",
                           date="2024-2026", resolution="~460 m native, resampled to 30 m", description="Night-time light radiance (urban activity)"),
    "builtup_share": dict(group="Remote sensing (GEE)", unit="share (0..1)", source="ESA WorldCover 10 m v200 (class 50, built-up)",
                          date="2021", resolution="10 m native, share within 30 m cell, 90 m window", description="Share of built-up land around the location"),
    "dist_water_m": dict(group="Remote sensing (GEE)", unit="m", source="JRC Global Surface Water v1.4 (occurrence ≥ 50 %), distance transform in GEE",
                         date="1984-2021", resolution="30 m", description="Distance to permanent surface water"),
}
REFERENCE_LAKES = {"dist_mogan_m": "mogan", "dist_eymir_m": "eymir"}


# ---------------------------------------------------------------------------
# Inputs
# ---------------------------------------------------------------------------
_TO_UTM = Transformer.from_crs(C.CRS_GEOGRAPHIC, C.CRS_PROJECTED, always_xy=True)
_TO_GEO = Transformer.from_crs(C.CRS_PROJECTED, C.CRS_GEOGRAPHIC, always_xy=True)


def load_listings(path: Path = C.RAW_LISTINGS) -> pd.DataFrame:
    if not Path(path).exists():
        raise SystemExit(f"{path} not found. Copy the merged listing table there "
                         "(see docs/data_contract.md).")
    raw = pd.read_csv(path, encoding="utf-8-sig")
    df = clean_listings(raw)
    df = drop_private_columns(df)
    df["zoning_tr"] = raw["zoning"].astype(str) if "zoning" in raw.columns else ""
    if "neighbourhood" in df.columns:  # "İncek Mh." and "İncek Mah." are the same mahalle
        df["neighbourhood"] = (df["neighbourhood"].astype(str).str.strip()
                               .str.replace(r"\s+(Mh|Mah)\.?$", " Mah.", regex=True))
    df = df.dropna(subset=[C.COL_LAT, C.COL_LON, C.COL_TARGET]).reset_index(drop=True)
    df[C.COL_X], df[C.COL_Y] = _TO_UTM.transform(df[C.COL_LON].to_numpy(), df[C.COL_LAT].to_numpy())
    return df


def load_study_area(listings: pd.DataFrame) -> tuple[gpd.GeoDataFrame, str]:
    """District boundary from GEE if available; otherwise a provisional area
    (convex hull of the listings with a 2 km buffer)."""
    if C.GEE_STUDY_AREA.exists():
        area = gpd.read_file(C.GEE_STUDY_AREA).to_crs(C.CRS_PROJECTED)
        poly = area.union_all()
        note = "Gölbaşı district boundary (FAO GAUL 2015 level 2, exported from Google Earth Engine)"
    else:
        pts = shapely.points(listings[C.COL_X].to_numpy(), listings[C.COL_Y].to_numpy())
        poly = shapely.convex_hull(shapely.multipoints(pts)).buffer(2000)
        note = ("PROVISIONAL study area: convex hull of the listings + 2 km. Replace it by running "
                "the GEE script and re-running src.build_features.")
    gdf = gpd.GeoDataFrame({"name": [C.STUDY_AREA_NAME], "note": [note]}, geometry=[poly], crs=C.CRS_PROJECTED)
    return gdf, note


def load_osm_layers() -> dict[str, gpd.GeoDataFrame]:
    layers = {}
    if C.OSM_DIR.exists():
        for f in sorted(C.OSM_DIR.glob("*.gpkg")):
            g = gpd.read_file(f)
            if len(g):
                layers[f.stem] = g.to_crs(C.CRS_PROJECTED)
    return layers


# ---------------------------------------------------------------------------
# Grid
# ---------------------------------------------------------------------------
def regular_grid(poly) -> pd.DataFrame:
    minx, miny, maxx, maxy = poly.bounds
    x0 = np.floor(minx / RES) * RES + RES / 2
    y0 = np.floor(miny / RES) * RES + RES / 2
    xs = np.arange(x0, maxx, RES)
    ys = np.arange(y0, maxy, RES)
    rows = []
    shapely.prepare(poly)
    for y in ys:  # row by row keeps the memory small
        inside = shapely.contains_xy(poly, xs, np.full_like(xs, y))
        if inside.any():
            rows.append(np.c_[xs[inside], np.full(inside.sum(), y)])
    xy = np.vstack(rows)
    return pd.DataFrame({C.COL_X: xy[:, 0], C.COL_Y: xy[:, 1]})


def raster_grid(raster_path: Path, poly) -> pd.DataFrame:
    """Cell centres of the GEE raster inside the study area (so the grid and
    the raster share the same 30 m cells)."""
    import rasterio
    with rasterio.open(raster_path) as src:
        if src.crs.to_epsg() != int(C.CRS_PROJECTED.split(":")[1]):
            raise SystemExit(f"The GEE raster must be in {C.CRS_PROJECTED}; found {src.crs}.")
        t = src.transform
        cols = np.arange(src.width)
        xs = t.c + (cols + 0.5) * t.a
        parts = []
        for r in range(src.height):
            y = t.f + (r + 0.5) * t.e
            inside = shapely.contains_xy(poly, xs, np.full_like(xs, y))
            if inside.any():
                parts.append(np.c_[xs[inside], np.full(inside.sum(), y)])
    xy = np.vstack(parts)
    return pd.DataFrame({C.COL_X: xy[:, 0], C.COL_Y: xy[:, 1]})


# ---------------------------------------------------------------------------
# Feature functions (same code for listings and grid cells)
# ---------------------------------------------------------------------------
def _vertices(geoms, step: float = 10.0) -> np.ndarray:
    """All vertices of the geometries after densifying to ``step`` metres.
    Polygons contribute their boundary."""
    geoms = np.asarray(geoms)
    lines = np.where(shapely.get_type_id(geoms) >= 3, shapely.boundary(geoms), geoms)
    lines = shapely.segmentize(lines, step)
    return shapely.get_coordinates(lines)


def distance_to(geoms, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Distance (m) from points to the nearest geometry; 0 inside polygons."""
    from scipy.spatial import cKDTree
    geoms = np.asarray([g for g in geoms if g is not None and not g.is_empty])
    tree = cKDTree(_vertices(geoms))
    d, _ = tree.query(np.c_[x, y], k=1, workers=-1)
    polys = geoms[np.isin(shapely.get_type_id(geoms), [3, 6])]
    if len(polys):
        pts = shapely.points(x, y)
        idx = shapely.STRtree(polys).query(pts, predicate="within")
        d[np.unique(idx[0])] = 0.0
    return d


def reference_distances(x, y, osm: dict) -> tuple[dict, dict]:
    out, notes = {}, {}
    lakes = osm.get("lakes")
    for col, (label, lon, lat) in C.REFERENCE_POINTS.items():
        key = REFERENCE_LAKES.get(col)
        if key is not None and lakes is not None and "name" in lakes.columns:
            sel = lakes[lakes["name"].str.lower().str.contains(key, na=False)]
            if len(sel):
                out[col] = distance_to(sel.geometry.to_numpy(), x, y)
                notes[col] = f"OpenStreetMap shoreline of {label}"
                continue
        px, py = _TO_UTM.transform(lon, lat)
        out[col] = np.hypot(x - px, y - py)
        notes[col] = f"Point coordinate of {label} ({lat:.4f} N, {lon:.4f} E)"
    return out, notes


def osm_distances(x, y, osm: dict) -> dict:
    out = {}
    for layer in ("main_road", "secondary_road", "school", "hospital", "park", "transit", "shop",
                  "residential", "industrial"):
        g = osm.get(layer)
        if g is not None and len(g):
            out[f"dist_{layer}_m"] = distance_to(g.geometry.to_numpy(), x, y)
    return out


class GeeRaster:
    """Bands of the GEE export, smoothed with a 3×3 mean (90 m window), read
    at any projected coordinate."""

    def __init__(self, path: Path):
        import rasterio
        from scipy.ndimage import uniform_filter
        with rasterio.open(path) as src:
            data = src.read(masked=True).astype("float32").filled(np.nan)
            names = [d for d in src.descriptions]
            self.transform = src.transform
        if not all(names) or len(set(names)) != len(names):
            names = GEE_BANDS[: data.shape[0]]
        self.bands = {}
        for name, arr in zip(names, data):
            if name == "dist_water_m":
                self.bands[name] = arr  # a distance must not be smoothed
                continue
            valid = np.isfinite(arr)
            s = uniform_filter(np.where(valid, arr, 0), size=3, mode="nearest")
            n = uniform_filter(valid.astype("float32"), size=3, mode="nearest")
            self.bands[name] = np.where(n > 0, s / np.maximum(n, 1e-6), np.nan).astype("float32")
        self.shape = data.shape[1:]

    def sample(self, x, y) -> dict:
        t = self.transform
        cols = np.floor((np.asarray(x) - t.c) / t.a).astype(int)
        rows = np.floor((np.asarray(y) - t.f) / t.e).astype(int)
        ok = (rows >= 0) & (rows < self.shape[0]) & (cols >= 0) & (cols < self.shape[1])
        out = {}
        for name, arr in self.bands.items():
            v = np.full(len(cols), np.nan, dtype="float32")
            v[ok] = arr[rows[ok], cols[ok]]
            out[name] = v
        return out


def compute_features(x, y, osm, gee: GeeRaster | None) -> tuple[pd.DataFrame, dict]:
    feats, notes = reference_distances(x, y, osm)
    feats.update(osm_distances(x, y, osm))
    if gee is not None:
        feats.update(gee.sample(x, y))
    return pd.DataFrame(feats), notes


# ---------------------------------------------------------------------------
# Outputs
# ---------------------------------------------------------------------------
SHP_NAMES = {
    "point_id": "point_id", "neighbourhood": "mahalle", "listing_date": "list_date",
    "date_collected": "coll_date", "price_tl": "price_tl", "area_m2": "area_m2",
    "unit_tl_m2": "unit_tl_m2", "zoning": "zoning", "zoning_tr": "zoning_tr", "kaks": "kaks",
    "gabari": "gabari", "title_deed": "title_deed", "from_whom": "from_whom", "source": "source",
}


def _shp_name(col: str) -> str:
    if col in SHP_NAMES:
        return SHP_NAMES[col]
    short = col.replace("dist_", "d_").replace("_road", "rd").replace("_center", "ctr").replace("_m", "")
    return short[:10]


def write_points(df: pd.DataFrame, feature_cols: list[str]):
    cols = [c for c in ["point_id", "source", "neighbourhood", "listing_date", "date_collected",
                        C.COL_LAT, C.COL_LON, C.COL_X, C.COL_Y, C.COL_PRICE, C.COL_AREA, C.COL_TARGET, "zoning", "zoning_tr",
                        "kaks", "gabari", "title_deed", "from_whom"] if c in df.columns]
    table = df[cols + feature_cols].copy()
    for c in (C.COL_X, C.COL_Y):
        if c in table.columns:
            table[c] = table[c].astype(float).round(2)  # metres, EPSG:32636 (UTM zone 36N)
    for c in feature_cols:
        table[c] = table[c].astype(float).round(4 if table[c].abs().max() < 10 else 1)
    table.to_csv(C.REGRESSION_DATASET, index=False, encoding="utf-8")
    table.to_csv(C.VALUE_POINTS_CSV, index=False, encoding="utf-8")  # the points as a plain table
    gdf = gpd.GeoDataFrame(table, geometry=gpd.points_from_xy(table[C.COL_LON], table[C.COL_LAT]),
                           crs=C.CRS_GEOGRAPHIC)
    gdf.to_file(C.VALUE_POINTS_GPKG, layer="value_points", driver="GPKG")
    gdf.to_file(C.VALUE_POINTS_GEOJSON, driver="GeoJSON")
    C.VALUE_POINTS_SHP_DIR.mkdir(parents=True, exist_ok=True)
    shp = gdf.rename(columns={c: _shp_name(c) for c in table.columns})
    shp.to_file(C.VALUE_POINTS_SHP_DIR / "value_points.shp", driver="ESRI Shapefile", encoding="UTF-8")
    (C.VALUE_POINTS_SHP_DIR / "field_names.csv").write_text(
        "column,shapefile_field\n" + "\n".join(f"{c},{_shp_name(c)}" for c in table.columns) + "\n",
        encoding="utf-8")
    return table


def write_grid(grid_xy: pd.DataFrame, grid_feats: pd.DataFrame, osm: dict) -> int:
    """Write the feature grid as one compressed multi-band GeoTIFF
    (EPSG:32636, 30 m, band description = feature name). A GeoTIFF is far
    smaller than a table because neighbouring cells are stored implicitly."""
    import rasterio
    from rasterio.transform import from_origin
    x = grid_xy[C.COL_X].to_numpy()
    y = grid_xy[C.COL_Y].to_numpy()
    keep = np.ones(len(x), bool)
    # Cells inside Mogan / Eymir cannot hold a parcel.
    lakes = osm.get("lakes")
    if lakes is not None and "name" in lakes.columns:
        sel = lakes[lakes["name"].str.lower().str.contains("mogan|eymir", na=False)]
        if len(sel):
            idx = shapely.STRtree(sel.geometry.to_numpy()).query(shapely.points(x, y), predicate="within")
            keep[np.unique(idx[0])] = False
    xmin, ymax = x.min() - RES / 2, y.max() + RES / 2
    cols = np.rint((x - xmin - RES / 2) / RES).astype(int)
    rows = np.rint((ymax - RES / 2 - y) / RES).astype(int)
    h, w = rows.max() + 1, cols.max() + 1
    path = C.FEATURES_GRID_CANDIDATES[0]
    with rasterio.open(path, "w", driver="GTiff", height=h, width=w, count=grid_feats.shape[1],
                       dtype="float32", crs=C.CRS_PROJECTED, transform=from_origin(xmin, ymax, RES, RES),
                       nodata=np.nan, compress="deflate", predictor=3, zlevel=9, tiled=True,
                       blockxsize=256, blockysize=256, BIGTIFF="IF_SAFER") as dst:
        for b, c in enumerate(grid_feats.columns, 1):
            arr = np.full((h, w), np.nan, dtype="float32")
            v = grid_feats[c].to_numpy(dtype="float32")
            if c.startswith("dist_"):
                v = np.round(v)
            arr[rows[keep], cols[keep]] = v[keep]
            dst.write(arr, b)
            dst.set_band_description(b, c)
    # The parquet version of earlier runs is replaced by the GeoTIFF.
    for old in C.FEATURES_GRID_CANDIDATES[1:]:
        old.unlink(missing_ok=True)
    return int(keep.sum())


def write_dictionary(feature_cols, notes, study_note, n_points, n_cells, missing):
    meta = {}
    for c in ["area_m2", "kaks", "gabari", "zoning", "title_deed", "from_whom"] + feature_cols:
        m = dict(FEATURE_META.get(c, {"group": "Other", "unit": "", "source": "", "date": "", "resolution": "",
                                       "description": c}))
        if c in notes:
            m["source"] = notes[c]
        meta[c] = m
    C.FEATURE_SOURCES.write_text(json.dumps({"generated": TODAY, "study_area": study_note,
                                             "features": meta, "not_available_yet": missing},
                                            indent=2, ensure_ascii=False), encoding="utf-8")
    lines = [
        "# Data dictionary",
        "",
        f"Generated by `python -m src.build_features` on {TODAY}.",
        "",
        f"* Listings: **{n_points}** land listings (Satılık Arsa) in Gölbaşı, Ankara, collected manually from "
        "sahibinden.com and hepsiemlak.com by the group members. Listing numbers, URLs and seller "
        "details are not published.",
        f"* Feature grid: **{n_cells:,}** cells of {RES} m × {RES} m (EPSG:32636, WGS 84 / UTM 36N).",
        f"* Study area: {study_note}",
        "* Coordinates: WGS 84 (EPSG:4326) in the files; all distances are computed in EPSG:32636.",
        "",
        "## Label",
        "",
        "| Column | Unit | Description |",
        "|---|---|---|",
        "| `unit_tl_m2` | TL/m² | Asking price divided by parcel area (`price_tl / area_m2`). The models learn log(unit_tl_m2). |",
        "| `price_tl` | TL | Asking price in the listing (not a model feature) |",
        "",
        "## Identifier and metadata columns (not model features)",
        "",
        "| Column | Description |",
        "|---|---|",
        "| `point_id` | Anonymous listing id (A001...); collector A = Aslı's file, later ids = Ahmet's file |",
        "| `source` | Listing website (sahibinden or hepsiemlak) |",
        "| `neighbourhood` | Mahalle written in the listing |",
        "| `listing_date`, `date_collected` | Publication date of the listing and date it was recorded |",
        "| `lat`, `lon` | Parcel location (WGS 84, EPSG:4326, decimal degrees) as shown on the listing map |",
        "| `x`, `y` | The same location projected to WGS 84 / UTM zone 36N (EPSG:32636), in metres "
        "(easting, northing) |",
        "| `zoning_tr` | Original Turkish zoning value before mapping to `zoning` |",
        "",
        "## Features",
        "",
        "| # | Feature | Group | Unit | Source | Date | Resolution | Description |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for i, (c, m) in enumerate(meta.items(), 1):
        lines.append(f"| {i} | `{c}` | {m['group']} | {m['unit']} | {m['source']} | {m['date']} | "
                     f"{m['resolution']} | {m['description']} |")
    if missing:
        lines += ["", "## Not available yet", "",
                  "These features are defined in the pipeline but their input files were not present "
                  "when the dataset was built:", ""]
        lines += [f"* `{c}`: {FEATURE_META[c]['source']}" for c in missing]
    lines += ["", "## Licences", "",
              "* OpenStreetMap data © OpenStreetMap contributors, ODbL 1.0.",
              "* Copernicus Sentinel-2 data (2025-2026), processed in Google Earth Engine.",
              "* SRTM (NASA/USGS), VIIRS (NOAA EOG), ESA WorldCover 2021 (CC BY 4.0), JRC Global Surface Water.",
              ""]
    C.DATA_DICTIONARY.write_text("\n".join(lines), encoding="utf-8")


def build():
    C.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    listings = load_listings()
    area, study_note = load_study_area(listings)
    poly = area.geometry.iloc[0]
    area.to_crs(C.CRS_GEOGRAPHIC).to_file(C.STUDY_AREA_BOUNDARY, driver="GeoJSON")
    inside = shapely.contains_xy(poly, listings[C.COL_X].to_numpy(), listings[C.COL_Y].to_numpy())
    print(f"{len(listings)} listings, {int((~inside).sum())} outside the study area (kept).")

    osm = load_osm_layers()
    print(f"OSM layers: {', '.join(osm) or 'none (run python -m src.fetch_osm)'}")
    gee = GeeRaster(C.GEE_FEATURE_RASTER) if C.GEE_FEATURE_RASTER.exists() else None
    print(f"GEE raster: {'found' if gee else 'not found (run the GEE script, see docs/gee_instructions.md)'}")

    pf, notes = compute_features(listings[C.COL_X].to_numpy(), listings[C.COL_Y].to_numpy(), osm, gee)
    feature_cols = list(pf.columns)
    missing = [c for c, m in FEATURE_META.items()
               if m["group"] not in ("Ad detail",) and c not in feature_cols]
    listings = pd.concat([listings, pf], axis=1)
    table = write_points(listings, feature_cols)

    grid_xy = raster_grid(C.GEE_FEATURE_RASTER, poly) if gee else regular_grid(poly)
    print(f"Grid: {len(grid_xy):,} cells of {RES} m")
    chunks = []
    for s in range(0, len(grid_xy), 250_000):
        part = grid_xy.iloc[s:s + 250_000]
        f, _ = compute_features(part[C.COL_X].to_numpy(), part[C.COL_Y].to_numpy(), osm, gee)
        chunks.append(f)
    n_cells = write_grid(grid_xy, pd.concat(chunks, ignore_index=True), osm)

    n_features = 6 + len(feature_cols)
    write_dictionary(feature_cols, notes, study_note, len(table), n_cells, missing)
    print(f"Features: {n_features} ({6} ad details + {len(feature_cols)} spatial). "
          f"Not available yet: {', '.join(missing) or 'none'}")
    print(f"Wrote {C.REGRESSION_DATASET.name}, value_points (.csv, .gpkg, .geojson, .shp), "
          f"{C.FEATURES_GRID_CANDIDATES[0].name} ({C.FEATURES_GRID_CANDIDATES[0].stat().st_size / 1e6:.1f} MB), "
          f"{C.DATA_DICTIONARY.name}")


def main():
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    build()


if __name__ == "__main__":
    main()
