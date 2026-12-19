"""
Download the OpenStreetMap layers used for the distance features.

Run this once on a computer with internet access. It asks the public Overpass
API (through OSMnx) for the features inside the study area and saves one
GeoPackage per layer in ``data/external/osm/``. ``src.build_features`` then
measures the distance from every listing and every 30 m grid cell to the
nearest feature of each layer, entirely offline.

OpenStreetMap data © OpenStreetMap contributors, available under the Open
Database License (ODbL 1.0), https://www.openstreetmap.org/copyright

Usage:
    python -m src.fetch_osm            # study area from data/external or data/processed
    python -m src.fetch_osm --buffer-km 3
"""
from __future__ import annotations

import argparse
import json
import time
from datetime import date

import geopandas as gpd
import pandas as pd

from . import config as C

# layer name -> (OSM tags, description). The layer names match the distance
# feature names created in src.build_features (dist_<layer>_m).
OSM_LAYERS = {
    "main_road": ({"highway": ["motorway", "motorway_link", "trunk", "trunk_link",
                               "primary", "primary_link"]},
                  "Motorways, trunk and primary roads (incl. link roads)"),
    "secondary_road": ({"highway": ["secondary", "secondary_link", "tertiary", "tertiary_link"]},
                       "Secondary and tertiary roads"),
    "school": ({"amenity": ["school", "kindergarten", "college", "university"]},
               "Schools, kindergartens, colleges and universities"),
    "hospital": ({"amenity": ["hospital", "clinic", "doctors"]},
                 "Hospitals, clinics and doctors' practices"),
    "park": ({"leisure": ["park", "garden", "playground", "nature_reserve"]},
             "Parks, public gardens, playgrounds and nature reserves"),
    "transit": ({"highway": "bus_stop", "public_transport": ["platform", "station", "stop_position"],
                 "railway": ["station", "halt", "tram_stop"]},
                "Bus stops, public-transport stops and railway stations"),
    "shop": ({"shop": True, "amenity": ["marketplace", "pharmacy", "bank"]},
             "Shops, markets, pharmacies and banks"),
    "residential": ({"landuse": ["residential"]}, "Residential land use areas"),
    "industrial": ({"landuse": ["industrial", "commercial", "retail"]},
                   "Industrial, commercial and retail land use areas"),
    "lakes": ({"natural": ["water"], "water": ["lake"]}, "Water bodies (used for Mogan and Eymir shorelines)"),
}


def study_area(buffer_km: float) -> gpd.GeoDataFrame:
    for path in (C.GEE_STUDY_AREA, C.STUDY_AREA_BOUNDARY):
        if path.exists():
            area = gpd.read_file(path).to_crs(C.CRS_PROJECTED)
            break
    else:
        raw = pd.read_csv(C.RAW_LISTINGS) if C.RAW_LISTINGS.exists() else pd.read_csv(C.REGRESSION_DATASET)
        pts = gpd.GeoSeries(gpd.points_from_xy(raw["lon"], raw["lat"]), crs=C.CRS_GEOGRAPHIC)
        area = gpd.GeoDataFrame(geometry=[pts.to_crs(C.CRS_PROJECTED).union_all().convex_hull],
                                crs=C.CRS_PROJECTED)
    # A buffer around the area, so that the nearest feature can lie outside it.
    poly = area.union_all().buffer(buffer_km * 1000)
    return gpd.GeoDataFrame(geometry=[poly], crs=C.CRS_PROJECTED).to_crs(C.CRS_GEOGRAPHIC)


def fetch(buffer_km: float = 3.0, layers=None):
    import osmnx as ox
    ox.settings.use_cache = True
    ox.settings.requests_timeout = 300
    C.OSM_DIR.mkdir(parents=True, exist_ok=True)
    polygon = study_area(buffer_km).geometry.iloc[0]
    log = {"downloaded": date.today().isoformat(), "buffer_km": buffer_km,
           "source": "OpenStreetMap via Overpass API (OSMnx)", "licence": "ODbL 1.0", "layers": {}}
    for name, (tags, desc) in OSM_LAYERS.items():
        if layers and name not in layers:
            continue
        t0 = time.time()
        try:
            gdf = ox.features_from_polygon(polygon, tags)
        except Exception as exc:  # empty result or network error: report and continue
            print(f"  {name:15s} FAILED: {exc}")
            log["layers"][name] = {"error": str(exc)}
            continue
        gdf = gdf.reset_index()
        keep = [c for c in ("element", "id", "name", "highway", "amenity", "leisure", "landuse",
                            "natural", "water", "shop", "railway", "public_transport") if c in gdf.columns]
        gdf = gdf[keep + ["geometry"]].copy()
        for c in keep:
            gdf[c] = gdf[c].astype(str)
        gdf.to_file(C.OSM_DIR / f"{name}.gpkg", driver="GPKG")
        log["layers"][name] = {"description": desc, "tags": tags, "n_features": int(len(gdf))}
        print(f"  {name:15s} {len(gdf):6d} features ({time.time() - t0:.0f} s)")
    (C.OSM_DIR / "osm_download_log.json").write_text(json.dumps(log, indent=2, ensure_ascii=False),
                                                     encoding="utf-8")
    print(f"Saved to {C.OSM_DIR}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--buffer-km", type=float, default=3.0)
    ap.add_argument("--layers", nargs="*", choices=list(OSM_LAYERS))
    args = ap.parse_args()
    fetch(args.buffer_km, args.layers)


if __name__ == "__main__":
    main()
