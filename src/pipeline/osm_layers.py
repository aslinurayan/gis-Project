"""
Step 3a - download the OpenStreetMap layers used for distance features.

Downloads (once, through the Overpass API with OSMnx) the features listed in
settings.OSM_LAYER_TAGS for the district boundary buffered by
settings.OSM_SEARCH_BUFFER_M, so that facilities just outside the border are
also counted. Every layer is stored in EPSG:32636 in one GeoPackage:

    data/layers/osm_layers.gpkg   layers: main_road, motorway, school, hospital,
                                  park, transit, mogan_lake, city_centre,
                                  district_centre
    data/layers/osm_metadata.json download date, tags and feature counts

After this step nothing connects to OSM again: distances for listings, grid
cells and app scenarios are computed from the stored file.

Usage (needs internet):
    python -m src.pipeline.osm_layers
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone

import geopandas as gpd
import pandas as pd
from shapely.geometry import Point

from .. import config as C
from . import settings as S
from .study_area import load_boundary


def search_polygon():
    utm = load_boundary(C.CRS_PROJECTED)
    area = utm.union_all().buffer(S.OSM_SEARCH_BUFFER_M)
    return gpd.GeoSeries([area], crs=C.CRS_PROJECTED).to_crs(C.CRS_GEOGRAPHIC).iloc[0]


def _keep_matching(gdf: gpd.GeoDataFrame, tags: dict) -> gpd.GeoDataFrame:
    """OSMnx returns the union of all tags; keep rows that match one of them."""
    mask = pd.Series(False, index=gdf.index)
    for key, values in tags.items():
        if key in gdf.columns:
            mask |= gdf[key].isin(values if isinstance(values, list) else [values])
    return gdf[mask]


def fetch_layer(name: str, polygon) -> gpd.GeoDataFrame:
    import osmnx as ox
    tags = S.OSM_LAYER_TAGS[name]
    try:
        gdf = ox.features_from_polygon(polygon, tags=tags)
    except Exception as e:  # noqa: BLE001 - osmnx raises when nothing is found
        print(f"  {name}: no features ({e.__class__.__name__})")
        return gpd.GeoDataFrame({"name": [], "osm_tag": []}, geometry=[], crs=C.CRS_GEOGRAPHIC)
    gdf = _keep_matching(gdf, tags)
    if name == "mogan_lake":
        names = gdf.get("name", pd.Series("", index=gdf.index)).fillna("").str.lower()
        gdf = gdf[names.str.contains("mogan") & gdf.geometry.geom_type.isin(["Polygon", "MultiPolygon"])]
        if gdf.empty:
            raise SystemExit("Mogan Gölü polygon not found in OSM (natural=water with 'Mogan' in the name).")
    tag_cols = [k for k in tags if k in gdf.columns]
    osm_tag = gdf[tag_cols].apply(lambda r: ";".join(f"{k}={r[k]}" for k in tag_cols if pd.notna(r[k])), axis=1)
    out = gpd.GeoDataFrame({"name": gdf.get("name", pd.Series(None, index=gdf.index)).astype("string"),
                            "osm_tag": osm_tag.astype("string")},
                           geometry=gdf.geometry, crs=gdf.crs).reset_index(drop=True)
    return out[~out.geometry.is_empty & out.geometry.notna()]


def reference_points() -> dict[str, gpd.GeoDataFrame]:
    out = {}
    for layer, (label, lon, lat) in (("city_centre", S.CITY_CENTRE), ("district_centre", S.DISTRICT_CENTRE)):
        out[layer] = gpd.GeoDataFrame({"name": [label], "osm_tag": ["fixed reference point"]},
                                      geometry=[Point(lon, lat)], crs=C.CRS_GEOGRAPHIC)
    return out


def save_layers(layers: dict[str, gpd.GeoDataFrame], path=S.OSM_LAYERS) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    for name, gdf in layers.items():
        if len(gdf):   # an empty layer has no geometry type and cannot be written
            gdf.to_crs(C.CRS_PROJECTED).to_file(path, layer=name, driver="GPKG")


def load_layers(path=S.OSM_LAYERS) -> dict[str, gpd.GeoDataFrame]:
    if not path.exists():
        raise SystemExit(f"{path.relative_to(C.ROOT)} not found. Run `python -m src.pipeline.osm_layers` first.")
    import pyogrio
    names = [n for n, _ in pyogrio.list_layers(path)]
    return {n: gpd.read_file(path, layer=n).to_crs(C.CRS_PROJECTED) for n in names}


def main() -> None:
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    poly = search_polygon()
    layers: dict[str, gpd.GeoDataFrame] = {}
    for name in S.OSM_LAYER_TAGS:
        print(f"Downloading {name} ...")
        layers[name] = fetch_layer(name, poly)
        print(f"  {name}: {len(layers[name])} features")
    layers.update(reference_points())
    save_layers(layers)
    meta = {
        "source": "OpenStreetMap contributors (ODbL), Overpass API via OSMnx",
        "retrieved_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"),
        "search_area": f"study area boundary + {S.OSM_SEARCH_BUFFER_M} m",
        "tags": S.OSM_LAYER_TAGS,
        "counts": {k: int(len(v)) for k, v in layers.items()},
        "reference_points": {"city_centre": S.CITY_CENTRE, "district_centre": S.DISTRICT_CENTRE},
    }
    S.OSM_METADATA.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {S.OSM_LAYERS.relative_to(C.ROOT)} and {S.OSM_METADATA.relative_to(C.ROOT)}")
    empty = [k for k, v in layers.items() if len(v) == 0]
    if empty:
        print(f"WARNING: empty layer(s) {empty}; the matching distance features cannot be computed.")


if __name__ == "__main__":
    main()
