"""
Step 3b - nearest-distance features from the stored OSM layers.

For every location (listing point or grid cell centre, EPSG:32636 metres)
the distance in metres to the nearest feature of each layer is computed:

* points (schools mapped as nodes, bus stops, reference points): straight
  distance to the point;
* lines (roads): the lines are densified to a vertex every
  settings.DENSIFY_M metres and the nearest vertex is found with a k-d tree,
  so the error is at most DENSIFY_M / 2 (5 m);
* polygons (parks, hospital and school grounds, Mogan Lake): distance to the
  outline, and 0 for locations inside the polygon.

Distances are straight-line (Euclidean) distances in the projected CRS, not
travel distances. Everything runs locally on data/layers/osm_layers.gpkg.

Usage (also called by build_dataset.py):
    python -m src.pipeline.distances --lon 32.80 --lat 39.78
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd
import shapely
from scipy.spatial import cKDTree

from .. import config as C
from . import settings as S


class NearestDistance:
    """Distance from query points to the nearest geometry of one layer."""

    def __init__(self, geometries, densify_m: float = S.DENSIFY_M):
        geoms = np.asarray([g for g in geometries if g is not None and not g.is_empty], dtype=object)
        if len(geoms) == 0:
            raise ValueError("layer has no geometries")
        kinds = shapely.get_type_id(geoms)
        self.polygons = geoms[np.isin(kinds, [3, 6])]          # Polygon, MultiPolygon
        outlines = np.concatenate([geoms[~np.isin(kinds, [3, 6])],
                                   shapely.boundary(self.polygons)]) if len(self.polygons) else geoms
        dense = shapely.segmentize(outlines, densify_m)
        coords = shapely.get_coordinates(dense)
        self.tree = cKDTree(coords)
        self.poly_tree = shapely.STRtree(self.polygons) if len(self.polygons) else None

    def __call__(self, x, y) -> np.ndarray:
        x, y = np.asarray(x, float), np.asarray(y, float)
        d, _ = self.tree.query(np.c_[x, y], k=1, workers=-1)
        if self.poly_tree is not None:
            pts = shapely.points(x, y)
            inside_idx, _ = self.poly_tree.query(pts, predicate="within")
            d[np.unique(inside_idx)] = 0.0
        return d.astype(np.float32)


def build_indexes(layers: dict) -> dict[str, NearestDistance]:
    """One NearestDistance per distance feature in settings.DISTANCE_FEATURES."""
    idx = {}
    for feature, layer in S.DISTANCE_FEATURES.items():
        gdf = layers.get(layer)
        if gdf is None or len(gdf) == 0:
            print(f"WARNING: layer '{layer}' is missing or empty; '{feature}' is skipped.")
            continue
        idx[feature] = NearestDistance(gdf.to_crs(C.CRS_PROJECTED).geometry.to_numpy())
    return idx


def distance_features(x, y, indexes: dict[str, NearestDistance], chunk: int = 250_000) -> pd.DataFrame:
    """Table of distance features (metres, float32) for projected x, y."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    out = {}
    for feature, nd in indexes.items():
        vals = np.empty(len(x), dtype=np.float32)
        for s in range(0, len(x), chunk):
            vals[s:s + chunk] = nd(x[s:s + chunk], y[s:s + chunk])
        out[feature] = vals
    return pd.DataFrame(out)


def main() -> None:
    from ..features_local import lonlat_to_xy
    from .osm_layers import load_layers
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lon", type=float, required=True)
    ap.add_argument("--lat", type=float, required=True)
    args = ap.parse_args()
    x, y = lonlat_to_xy([args.lon], [args.lat])
    print(distance_features(x, y, build_indexes(load_layers())).round(1).T.to_string(header=False))


if __name__ == "__main__":
    main()
