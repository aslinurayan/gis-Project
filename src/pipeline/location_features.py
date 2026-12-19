"""
Location (spatial) features of any set of points, from the stored layers only.

    raster features   ndvi, ndbi, ndwi, elevation_m, slope_deg
                      (100 m buffer means of the Earth Engine stack)
    distance features dist_center_m, dist_district_center_m, dist_main_road_m,
                      dist_motorway_m, dist_mogan_lake_m, dist_school_m,
                      dist_hospital_m, dist_park_m, dist_transit_m (metres)

Used for both the listings (build_dataset.py) and the grid cells
(feature_grid.py), so the two tables always have the same columns, names
and units.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .distances import build_indexes, distance_features
from .osm_layers import load_layers
from .raster_features import RasterStack, buffered_stack


class LocationFeatures:
    def __init__(self, stack: RasterStack | None = None, indexes: dict | None = None):
        self.stack = stack if stack is not None else buffered_stack()
        self.indexes = indexes if indexes is not None else build_indexes(load_layers())

    @property
    def columns(self) -> list[str]:
        return list(self.stack.bands) + list(self.indexes)

    def at_xy(self, x, y) -> pd.DataFrame:
        """Feature table for projected (EPSG:32636) coordinates."""
        x, y = np.asarray(x, float), np.asarray(y, float)
        raster = pd.DataFrame(self.stack.sample(x, y))
        dist = distance_features(x, y, self.indexes)
        return round_features(pd.concat([raster, dist], axis=1)[self.columns])


def round_features(df: pd.DataFrame) -> pd.DataFrame:
    """Round features to the decimals in settings and store them as float32."""
    from . import settings as S
    out = df.copy()
    for c in out.columns:
        if c in S.FEATURE_DECIMALS:
            out[c] = out[c].round(S.FEATURE_DECIMALS[c])
        elif c.startswith("dist_"):
            out[c] = out[c].round(S.DISTANCE_DECIMALS)
    return out.astype(np.float32)
