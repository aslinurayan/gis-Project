"""
Step 1a - study area boundary from OpenStreetMap.

Downloads the administrative boundary of Gölbaşı (Ankara) with OSMnx
(Nominatim), checks that it is the right district, and saves it as:

    data/processed/study_area.geojson         EPSG:4326 (used by the app)
    data/processed/study_area_utm36n.geojson  EPSG:32636 (metric copy)
    data/processed/mahalleler.geojson         neighbourhood polygons, if OSM has them

Run once (needs internet):
    python -m src.pipeline.study_area
    python -m src.pipeline.study_area --osm-id R1234567   # use an exact relation id
    python -m src.pipeline.study_area --skip-neighbourhoods
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone

import geopandas as gpd

from .. import config as C
from . import settings as S


def fetch_boundary(query: str = S.STUDY_AREA_QUERY, osm_id: str | None = None) -> gpd.GeoDataFrame:
    import osmnx as ox
    gdf = ox.geocode_to_gdf(osm_id, by_osmid=True) if osm_id else ox.geocode_to_gdf(query)
    gdf = gdf[gdf.geometry.geom_type.isin(["Polygon", "MultiPolygon"])]
    if gdf.empty:
        raise SystemExit(f"No polygon boundary found for '{osm_id or query}'.")
    return gdf.iloc[[0]].to_crs(C.CRS_GEOGRAPHIC)


def check_boundary(gdf: gpd.GeoDataFrame) -> float:
    """Return the area in km² and stop if the polygon is clearly not Gölbaşı."""
    area_km2 = float(gdf.to_crs(C.CRS_PROJECTED).area.sum() / 1e6)
    lo, hi = S.STUDY_AREA_EXPECTED_KM2
    if not lo <= area_km2 <= hi:
        raise SystemExit(f"Boundary area is {area_km2:.0f} km², expected {lo:.0f}-{hi:.0f} km². "
                         "The geocoder probably returned another place; pass --osm-id.")
    cx, cy = gdf.union_all().centroid.coords[0]
    x0, y0, x1, y1 = C.STUDY_AREA_BBOX
    if not (x0 <= cx <= x1 and y0 <= cy <= y1):
        raise SystemExit(f"Boundary centroid ({cx:.4f}, {cy:.4f}) is outside the expected bounding box "
                         f"{C.STUDY_AREA_BBOX}; pass --osm-id.")
    return area_km2


def clean_boundary(gdf: gpd.GeoDataFrame, area_km2: float) -> gpd.GeoDataFrame:
    keep = {
        "name": gdf.get("name", gpd.GeoSeries(["Gölbaşı"])).iloc[0],
        "osm_type": gdf["osm_type"].iloc[0] if "osm_type" in gdf else None,
        "osm_id": int(gdf["osm_id"].iloc[0]) if "osm_id" in gdf else None,
        "area_km2": round(area_km2, 2),
        "source": "OpenStreetMap administrative boundary via Nominatim/OSMnx (ODbL)",
        "retrieved_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    }
    return gpd.GeoDataFrame([keep], geometry=[gdf.union_all()], crs=C.CRS_GEOGRAPHIC)


def fetch_neighbourhoods(boundary: gpd.GeoDataFrame) -> gpd.GeoDataFrame | None:
    """Mahalle polygons (admin_level 8) whose centre lies in the district."""
    import osmnx as ox
    try:
        nb = ox.features_from_polygon(boundary.union_all(),
                                      tags={"boundary": "administrative", "admin_level": "8"})
    except Exception as e:  # noqa: BLE001 - OSM coverage varies, the layer is optional
        print(f"Neighbourhoods skipped: {e}")
        return None
    nb = nb[nb.geometry.geom_type.isin(["Polygon", "MultiPolygon"])]
    if nb.empty or "name" not in nb:
        print("Neighbourhoods skipped: OSM has no mahalle polygons here.")
        return None
    nb = nb[["name", "geometry"]].dropna(subset=["name"]).reset_index(drop=True)
    inside = nb.representative_point().within(boundary.union_all())
    nb = nb[inside.to_numpy()].reset_index(drop=True)
    return gpd.GeoDataFrame(nb, geometry="geometry", crs=C.CRS_GEOGRAPHIC)


def save(boundary: gpd.GeoDataFrame, neighbourhoods: gpd.GeoDataFrame | None) -> None:
    C.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    boundary.to_file(S.STUDY_AREA_4326, driver="GeoJSON")
    boundary.to_crs(C.CRS_PROJECTED).to_file(S.STUDY_AREA_UTM, driver="GeoJSON")
    print(f"Saved {S.STUDY_AREA_4326.relative_to(C.ROOT)} and {S.STUDY_AREA_UTM.relative_to(C.ROOT)}")
    if neighbourhoods is not None and len(neighbourhoods):
        neighbourhoods.to_file(S.NEIGHBOURHOODS, driver="GeoJSON")
        print(f"Saved {len(neighbourhoods)} neighbourhoods to {S.NEIGHBOURHOODS.relative_to(C.ROOT)}")


def load_boundary(crs: str = C.CRS_GEOGRAPHIC) -> gpd.GeoDataFrame:
    if not S.STUDY_AREA_4326.exists():
        raise SystemExit(f"{S.STUDY_AREA_4326.relative_to(C.ROOT)} not found. "
                         "Run `python -m src.pipeline.study_area` first.")
    return gpd.read_file(S.STUDY_AREA_4326).to_crs(crs)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--query", default=S.STUDY_AREA_QUERY)
    ap.add_argument("--osm-id", help="OSM id with type prefix, e.g. R1234567 (overrides --query)")
    ap.add_argument("--skip-neighbourhoods", action="store_true")
    args = ap.parse_args()

    raw = fetch_boundary(args.query, args.osm_id)
    area = check_boundary(raw)
    boundary = clean_boundary(raw, area)
    print(json.dumps({k: v for k, v in boundary.drop(columns="geometry").iloc[0].items()},
                     ensure_ascii=False, default=str))
    nb = None if args.skip_neighbourhoods else fetch_neighbourhoods(boundary)
    save(boundary, nb)


if __name__ == "__main__":
    main()
