"""
Local feature store: compute the features of any location from the stored
feature grid, without calling any external service (no Google Earth Engine,
no Google Maps, no Overpass) while the application runs.

* ``features_at`` – features of a clicked point / uploaded listing, taken from
  the nearest grid cell (the grid is ~30 m, so the error is at most ~21 m).
* ``with_new_facility`` – scenario tool: add a new station, park, school ...
  at a location and recompute the matching distance feature of every cell as
  min(old distance, distance to the new facility).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from pyproj import Transformer
from scipy.spatial import cKDTree

from . import config as C

_TO_XY = Transformer.from_crs(C.CRS_GEOGRAPHIC, C.CRS_PROJECTED, always_xy=True)

# Keywords used to find a distance column when the names differ from config.
_SCENARIO_KEYWORDS = {
    "Metro / rail station": ["transit", "metro", "station", "rail", "bus"],
    "Park / green area": ["park", "green"],
    "School": ["school", "okul"],
    "Hospital": ["hospital", "health", "hastane"],
    "Main road": ["main_road", "road", "highway"],
}


def lonlat_to_xy(lon, lat):
    return _TO_XY.transform(np.asarray(lon, float), np.asarray(lat, float))


class LocalFeatureStore:
    def __init__(self, grid: pd.DataFrame, spatial_features: list[str], resolution: float = C.GRID_RESOLUTION_M):
        self.grid = grid.reset_index(drop=True)
        self.features = [f for f in spatial_features if f in grid.columns]
        self.resolution = resolution
        self.xy = np.c_[self.grid[C.COL_X].to_numpy(), self.grid[C.COL_Y].to_numpy()]
        self.tree = cKDTree(self.xy)

    def nearest(self, lon, lat):
        x, y = lonlat_to_xy(np.atleast_1d(lon), np.atleast_1d(lat))
        d, i = self.tree.query(np.c_[x, y], k=1)
        return d, i

    def features_at(self, lon, lat) -> pd.DataFrame:
        """Feature rows for the given coordinates (vectorised).

        Adds ``grid_distance_m`` (distance to the nearest grid cell centre) and
        ``inside_grid`` (False if the point is more than 2 cells away from the
        grid, i.e. outside the study area).
        """
        d, i = self.nearest(lon, lat)
        out = self.grid.loc[i, self.features].reset_index(drop=True)
        out["grid_distance_m"] = d
        out["inside_grid"] = d <= 2 * self.resolution
        return out

    def fill_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add or complete the spatial feature columns of a listing table."""
        df = df.reset_index(drop=True).copy()
        local = self.features_at(df[C.COL_LON], df[C.COL_LAT])
        for f in self.features:
            if f not in df.columns:
                df[f] = local[f]
            else:
                df[f] = pd.to_numeric(df[f], errors="coerce").fillna(local[f])
        df["inside_grid"] = local["inside_grid"].to_numpy()
        return df


def scenario_columns(grid_columns) -> dict[str, str]:
    """Map scenario facility types to the distance columns that exist."""
    found = {}
    for label, col in C.SCENARIO_DISTANCE_FEATURES.items():
        if col in grid_columns:
            found[label] = col
            continue
        for c in grid_columns:
            lc = c.lower()
            if lc.startswith("dist") and any(k in lc for k in _SCENARIO_KEYWORDS.get(label, [])):
                found[label] = c
                break
    return found


def with_new_facility(grid: pd.DataFrame, column: str, lon: float, lat: float) -> pd.DataFrame:
    """Copy of the grid with ``column`` updated for a new facility at lon/lat."""
    x, y = lonlat_to_xy(lon, lat)
    d = np.hypot(grid[C.COL_X].to_numpy() - x, grid[C.COL_Y].to_numpy() - y)
    g = grid.copy()
    g[column] = np.minimum(g[column].to_numpy(dtype=float), d).astype(np.float32)
    return g


def apply_facility_table(grid: pd.DataFrame, facilities: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Update distance features for a table of new facilities (columns lon,
    lat, type). ``type`` is matched against the scenario labels/keywords."""
    cols = scenario_columns(grid.columns)
    messages = []
    g = grid.copy()
    for _, row in facilities.iterrows():
        t = str(row.get("type", "")).strip().lower()
        target = None
        for label, col in cols.items():
            if t == label.lower() or any(k in t for k in _SCENARIO_KEYWORDS.get(label, [])) or t == col.lower():
                target = col
                break
        if target is None:
            messages.append(f"Unknown facility type '{row.get('type')}' (allowed: {', '.join(cols)}); row skipped.")
            continue
        g = with_new_facility(g, target, float(row[C.COL_LON]), float(row[C.COL_LAT]))
    return g, messages
