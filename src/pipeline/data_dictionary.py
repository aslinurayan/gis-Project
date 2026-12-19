"""
Column metadata for data/processed/data_dictionary.md.

Dates of the remote-sensing and OSM features are read from the metadata
files written by gee_export.py and osm_layers.py, so the dictionary always
describes the data that were actually used.
"""
from __future__ import annotations

import json

import pandas as pd

from .. import config as C
from . import settings as S


def _load(path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def column_metadata(collection_period: str) -> dict[str, dict]:
    gee = _load(S.GEE_METADATA)
    osm = _load(S.OSM_METADATA)
    s2 = gee.get("sentinel2", {})
    s2_date = (f"{s2.get('first_date', S.S2_START)} to {s2.get('last_date', S.S2_END)} "
               f"({s2.get('n_scenes', '?')} scenes)")
    osm_date = f"retrieved {osm.get('retrieved_utc', '(run osm_layers.py)')}"
    buf = f"30 m pixels, {S.RS_BUFFER_M} m buffer mean"
    s2_src = "Sentinel-2 L2A (COPERNICUS/S2_SR_HARMONIZED) median composite, Cloud Score+ mask, Google Earth Engine"
    listing = ("Listing page, recorded manually", collection_period, "parcel")
    osm_src = "OpenStreetMap (ODbL) via Overpass/OSMnx; Euclidean distance in EPSG:32636"

    def L(desc, unit, typ="float"):
        return dict(description=desc, unit=unit, type=typ, source=listing[0], date=listing[1],
                    resolution=listing[2])

    def O(desc, layer):
        return dict(description=desc, unit="m", type="float32", source=f"{osm_src}; layer `{layer}`",
                    date=osm_date, resolution=f"point location; lines densified every {S.DENSIFY_M:g} m")

    meta = {
        "point_id": dict(description="Sequential public id of the listing (replaces İlan No, which stays private)",
                         unit="-", type="int", source="Assigned by build_dataset.py", date="-", resolution="-"),
        C.COL_LON: dict(description="Longitude of the parcel centre", unit="degrees (WGS 84, EPSG:4326)",
                        type="float", source=listing[0] + " (location on the listing map)", date=listing[1],
                        resolution="parcel"),
        C.COL_LAT: dict(description="Latitude of the parcel centre", unit="degrees (WGS 84, EPSG:4326)",
                        type="float", source=listing[0] + " (location on the listing map)", date=listing[1],
                        resolution="parcel"),
        C.COL_X: dict(description="Easting of the parcel centre", unit="m (WGS 84 / UTM 36N, EPSG:32636)",
                      type="float", source="Projected from lon/lat", date="-", resolution="parcel"),
        C.COL_Y: dict(description="Northing of the parcel centre", unit="m (WGS 84 / UTM 36N, EPSG:32636)",
                      type="float", source="Projected from lon/lat", date="-", resolution="parcel"),
        C.COL_TARGET: dict(description="LABEL: unit asking price = price_tl / area_m2", unit="TL/m²",
                           type="float", source="Calculated", date=listing[1], resolution="parcel"),
        C.COL_PRICE: L("Asking price (Fiyat)", "TL"),
        C.COL_AREA: L("Parcel area (m²)", "m²"),
        "zoning": L("Zoning status (İmar Durumu), mapped to English categories: "
                    + ", ".join(C.CATEGORICAL_FEATURES["zoning"]), "category", "text"),
        "kaks": L("Floor area ratio (KAKS / Emsal); empty = not specified", "ratio"),
        "gabari": L("Maximum building height (Gabari); empty = not specified", "m"),
        "title_deed": L("Title deed type (Tapu Durumu): " + ", ".join(C.CATEGORICAL_FEATURES["title_deed"]),
                        "category", "text"),
        "from_whom": L("Advertiser category (Kimden), no names: " + ", ".join(C.CATEGORICAL_FEATURES["from_whom"]),
                       "category", "text"),
        C.COL_DATE: L("Date the listing was recorded (not a model feature)", "date (YYYY-MM-DD)", "text"),
        "ndvi": dict(description="Normalized Difference Vegetation Index (B8 − B4)/(B8 + B4)", unit="index (−1..1)",
                     type="float32", source=s2_src, date=s2_date, resolution=buf),
        "ndbi": dict(description="Normalized Difference Built-up Index (B11 − B8)/(B11 + B8)",
                     unit="index (−1..1)", type="float32", source=s2_src, date=s2_date, resolution=buf),
        "ndwi": dict(description="Normalized Difference Water Index (B3 − B8)/(B3 + B8), McFeeters 1996",
                     unit="index (−1..1)", type="float32", source=s2_src, date=s2_date, resolution=buf),
        "elevation_m": dict(description="Terrain elevation", unit="m above sea level", type="float32",
                            source="SRTM 1 arc-second (USGS/SRTMGL1_003), Google Earth Engine",
                            date="February 2000 (SRTM mission)", resolution=f"~30 m, {S.RS_BUFFER_M} m buffer mean"),
        "slope_deg": dict(description="Terrain slope from SRTM (ee.Terrain.slope)", unit="degrees", type="float32",
                          source="SRTM 1 arc-second (USGS/SRTMGL1_003), Google Earth Engine",
                          date="February 2000 (SRTM mission)", resolution=f"~30 m, {S.RS_BUFFER_M} m buffer mean"),
        "dist_center_m": dict(description=f"Distance to {S.CITY_CENTRE[0]} ({S.CITY_CENTRE[2]}, {S.CITY_CENTRE[1]})",
                              unit="m", type="float32", source="Fixed reference point; Euclidean, EPSG:32636",
                              date="-", resolution="point location"),
        "dist_district_center_m": dict(description=f"Distance to {S.DISTRICT_CENTRE[0]} "
                                                   f"({S.DISTRICT_CENTRE[2]}, {S.DISTRICT_CENTRE[1]})",
                                       unit="m", type="float32", source="Fixed reference point; Euclidean, EPSG:32636",
                                       date="-", resolution="point location"),
        "dist_main_road_m": O("Distance to the nearest trunk, primary or secondary road", "main_road"),
        "dist_motorway_m": O("Distance to the nearest motorway (otoyol) or motorway link", "motorway"),
        "dist_mogan_lake_m": O("Distance to the shore of Mogan Lake (0 inside the lake)", "mogan_lake"),
        "dist_school_m": O("Distance to the nearest school (amenity=school)", "school"),
        "dist_hospital_m": O("Distance to the nearest hospital", "hospital"),
        "dist_park_m": O("Distance to the nearest park (leisure=park; 0 inside a park)", "park"),
        "dist_transit_m": O("Distance to the nearest public transport stop or station", "transit"),
    }
    return meta


def write_dictionary(df: pd.DataFrame, path, collection_period: str, n_grid_cells: int | None = None) -> None:
    meta = column_metadata(collection_period)
    lines = [
        "# Data dictionary",
        "",
        f"Project: {C.PROJECT_TITLE}  ",
        f"Course: {C.COURSE}  ",
        f"Supervisor: {C.SUPERVISOR}  ",
        f"Study area: {C.STUDY_AREA_NAME}",
        "",
        "Files described here: `regression_dataset.csv` (one row per listing, no geometry), "
        "`value_points.gpkg` and `value_points_shp/value_points.shp` (the same table as points, EPSG:4326) "
        "and, for the spatial features only, `features_grid.parquet` (one row per 30 m cell, plus "
        "`grid_id`).",
        "",
        f"Listings: {len(df)} (collected manually, {collection_period}). "
        + (f"Grid cells: {n_grid_cells:,}." if n_grid_cells else ""),
        "",
        "İlan No and URLs are not published; they are kept in the private report appendix and linked to "
        "`point_id` there.",
        "",
        "| Column | Description | Unit | Type | Source | Date | Resolution | Non-missing | Min | Max |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for col in df.columns:
        m = meta.get(col, dict(description="", unit="", type=str(df[col].dtype), source="", date="",
                               resolution=""))
        s = df[col]
        if pd.api.types.is_numeric_dtype(s):
            lo, hi = (f"{s.min():.4g}", f"{s.max():.4g}") if s.notna().any() else ("", "")
        else:
            lo = hi = ""
        lines.append(f"| `{col}` | {m['description']} | {m['unit']} | {m['type']} | {m['source']} | "
                     f"{m['date']} | {m['resolution']} | {int(s.notna().sum())} | {lo} | {hi} |")
    lines += [
        "",
        "## Model features",
        "",
        "Parcel (listing) features: `area_m2`, `zoning`, `kaks`, `gabari`, `title_deed`, `from_whom`.  ",
        "Remote-sensing features: " + ", ".join(f"`{c}`" for c in S.RASTER_FEATURES) + ".  ",
        "Distance features: " + ", ".join(f"`{c}`" for c in S.DISTANCE_FEATURES) + ".",
        "",
        "`lon`, `lat`, `x`, `y`, `point_id`, `price_tl` and `date_collected` are not used as features; "
        "`unit_tl_m2` is the label.",
        "",
        "## Shapefile field names",
        "",
        "Shapefile field names are limited to 10 characters; `value_points.shp` uses the first 10 "
        "characters of each column name above (for example `dist_hospi` = `dist_hospital_m`).",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
