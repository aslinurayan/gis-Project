"""
Loading, cleaning, validation and feature encoding.

The data/feature pipeline (study area, GEE features, OSM distances, merging
of the listings) produces two tables:

* ``regression_dataset.csv`` – one row per listing with lon, lat, the label
  ``unit_tl_m2`` and all feature columns;
* ``features_grid.tif`` (or ``.parquet`` / ``.csv``) – one ~30 m grid cell per pixel/row with
  ``grid_id``, lon, lat and the same spatial feature columns.

This module reads both, harmonises the column names (see
``config.COLUMN_ALIASES``), and turns them into a numeric model matrix.
"""
from __future__ import annotations

import io
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from . import config as C


# ---------------------------------------------------------------------------
# File resolution
# ---------------------------------------------------------------------------
def _first_existing(paths):
    for p in paths:
        if Path(p).exists():
            return Path(p)
    return None


def data_mode() -> str:
    """Return "real" if the processed real data exist, else "synthetic"."""
    if C.DATA_MODE in ("real", "synthetic"):
        return C.DATA_MODE
    real_ok = C.REGRESSION_DATASET.exists() and _first_existing(C.FEATURES_GRID_CANDIDATES)
    return "real" if real_ok else "synthetic"


def dataset_paths(mode: str | None = None) -> dict:
    mode = mode or data_mode()
    if mode == "real":
        return {
            "mode": "real",
            "regression": C.REGRESSION_DATASET,
            "grid": _first_existing(C.FEATURES_GRID_CANDIDATES),
            "boundary": C.STUDY_AREA_BOUNDARY if C.STUDY_AREA_BOUNDARY.exists() else None,
            "neighbourhoods": C.NEIGHBOURHOODS if C.NEIGHBOURHOODS.exists() else None,
        }
    s = C.SAMPLE_DIR
    return {
        "mode": "synthetic",
        "regression": s / "SYNTHETIC_regression_dataset.csv",
        "grid": _first_existing([s / "SYNTHETIC_features_grid.parquet",
                                 s / "SYNTHETIC_features_grid.csv"]),
        "boundary": s / "SYNTHETIC_study_area.geojson",
        "neighbourhoods": s / "SYNTHETIC_neighbourhoods.geojson",
    }


# ---------------------------------------------------------------------------
# Column harmonisation
# ---------------------------------------------------------------------------
_TR = str.maketrans("çğışöüÇĞİŞÖÜ", "cgisoucgisou")


def column_key(name: str) -> str:
    """'Fiyat (TL)' -> 'fiyat_tl', 'İmar Durumu' -> 'imar_durumu', 'm²' -> 'm2'."""
    k = str(name).strip().replace("²", "2").translate(_TR).lower().replace("i̇", "i").replace("\u0307", "")
    k = re.sub(r"[^a-z0-9]+", "_", k).strip("_")
    return k


def harmonise_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Lower-case column names and map aliases to the canonical names."""
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    rename = {}
    for c in df.columns:
        key = column_key(c)
        if key in C.COLUMN_ALIASES:
            rename[c] = C.COLUMN_ALIASES[key]
        elif key != c:
            rename[c] = key
    df = df.rename(columns=rename)
    # Drop duplicated columns created by aliasing (keep the first).
    df = df.loc[:, ~df.columns.duplicated()]
    return df


def normalise_category(column: str, value) -> str:
    """Map a raw (often Turkish) category value to its English category."""
    allowed = C.CATEGORICAL_FEATURES[column]
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return "Other"
    v = str(value).strip()
    for a in allowed:
        if v.lower() == a.lower():
            return a
    alias = C.CATEGORY_ALIASES.get(column, {}).get(v.lower().replace("i̇", "i"))
    if alias:
        return alias
    return "Other"


_THOUSANDS = re.compile(r"^-?\d{1,3}([.]\d{3})+$")


def parse_number(v) -> float:
    """Parse numbers written in Turkish or English style.

    "2.500.000" -> 2500000, "2.500.000,50" -> 2500000.5, "0,30" -> 0.3,
    "1,250.5" -> 1250.5, "750 m²" -> 750, "Belirtilmemiş" -> NaN.
    """
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return np.nan
    if isinstance(v, (int, float, np.integer, np.floating)):
        return float(v)
    t = re.sub(r"[^0-9,.\-]", "", str(v))
    if not t or t in "-.,":
        return np.nan
    if "," in t and "." in t:
        t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
    elif "," in t:
        t = t.replace(",", "") if re.fullmatch(r"-?\d{1,3}(,\d{3})+", t) else t.replace(",", ".")
    elif _THOUSANDS.match(t):
        t = t.replace(".", "")
    try:
        return float(t)
    except ValueError:
        return np.nan


def clean_listings(df: pd.DataFrame) -> pd.DataFrame:
    """Harmonise columns, normalise categories and compute the label."""
    df = harmonise_columns(df)
    for col in (C.COL_LAT, C.COL_LON, C.COL_PRICE, C.COL_AREA, "kaks", "gabari", C.COL_TARGET):
        if col in df.columns and not pd.api.types.is_numeric_dtype(df[col]):
            if col in (C.COL_LAT, C.COL_LON):  # decimal degrees: only a decimal comma is possible
                df[col] = pd.to_numeric(df[col].astype(str).str.strip().str.replace(",", "."), errors="coerce")
            else:
                df[col] = df[col].map(parse_number)
    if C.COL_TARGET not in df.columns or df[C.COL_TARGET].isna().all():
        if C.COL_PRICE in df.columns and C.COL_AREA in df.columns:
            df[C.COL_TARGET] = df[C.COL_PRICE] / df[C.COL_AREA]
    for col in C.CATEGORICAL_FEATURES:
        if col in df.columns:
            df[col] = df[col].map(lambda v, c=col: normalise_category(c, v))
    return df


def drop_private_columns(df: pd.DataFrame) -> pd.DataFrame:
    return df.drop(columns=[c for c in C.PRIVATE_COLUMNS if c in df.columns])


def add_projected_xy(df: pd.DataFrame) -> pd.DataFrame:
    """Add x, y (metres, config.CRS_PROJECTED) from lon/lat."""
    from pyproj import Transformer
    tr = Transformer.from_crs(C.CRS_GEOGRAPHIC, C.CRS_PROJECTED, always_xy=True)
    x, y = tr.transform(df[C.COL_LON].to_numpy(), df[C.COL_LAT].to_numpy())
    df = df.copy()
    df[C.COL_X] = x
    df[C.COL_Y] = y
    return df


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------
def load_regression_dataset(path: Path | None = None) -> pd.DataFrame:
    path = Path(path or dataset_paths()["regression"])
    df = pd.read_csv(path)
    df = clean_listings(df)
    df = df.dropna(subset=[C.COL_LAT, C.COL_LON, C.COL_TARGET])
    df = df[df[C.COL_TARGET] > 0].reset_index(drop=True)
    if C.COL_X not in df.columns or df[C.COL_X].isna().any():
        df = add_projected_xy(df)
    return df


def read_grid_geotiff(path: Path) -> pd.DataFrame:
    """Feature grid stored as a multi-band GeoTIFF (band description = feature
    name, EPSG:32636, 30 m). Returns one row per cell with at least one value."""
    import rasterio
    from pyproj import Transformer
    with rasterio.open(path) as src:
        data = src.read(masked=True)
        names = list(src.descriptions)
        t = src.transform
    valid = ~np.all(np.ma.getmaskarray(data), axis=0)
    rows, cols = np.nonzero(valid)
    x = t.c + (cols + 0.5) * t.a
    y = t.f + (rows + 0.5) * t.e
    lon, lat = Transformer.from_crs(C.CRS_PROJECTED, C.CRS_GEOGRAPHIC, always_xy=True).transform(x, y)
    grid = pd.DataFrame({C.COL_GRID_ID: (rows * data.shape[2] + cols).astype(np.int64),
                         C.COL_LON: lon, C.COL_LAT: lat, C.COL_X: x, C.COL_Y: y})
    for name, band in zip(names, data):
        grid[name] = band.filled(np.nan)[rows, cols].astype(np.float32)
    return grid


def load_features_grid(path: Path | None = None) -> pd.DataFrame:
    path = Path(path or dataset_paths()["grid"])
    if path.suffix.lower() in (".tif", ".tiff"):
        grid = read_grid_geotiff(path)
    else:
        grid = pd.read_parquet(path) if path.suffix == ".parquet" else pd.read_csv(path)
    grid = harmonise_columns(grid)
    if C.COL_GRID_ID not in grid.columns:
        grid[C.COL_GRID_ID] = np.arange(len(grid))
    grid = grid.dropna(subset=[C.COL_LAT, C.COL_LON]).reset_index(drop=True)
    if C.COL_X not in grid.columns:
        grid = add_projected_xy(grid)
    return grid


# ---------------------------------------------------------------------------
# Feature schema
# ---------------------------------------------------------------------------
def detect_spatial_features(dataset: pd.DataFrame, grid: pd.DataFrame | None = None) -> list[str]:
    """Spatial (location) feature columns shared by the dataset and the grid."""
    if C.SPATIAL_FEATURES:
        return [c for c in C.SPATIAL_FEATURES if c in dataset.columns]
    excluded = set(C.NON_FEATURE_COLUMNS) | set(C.PARCEL_NUMERIC_FEATURES) | set(C.CATEGORICAL_FEATURES)
    cols = []
    for c in dataset.columns:
        if c in excluded or not pd.api.types.is_numeric_dtype(dataset[c]):
            continue
        if grid is not None and c not in grid.columns:
            continue
        cols.append(c)
    return cols


@dataclass
class FeatureSchema:
    """Everything needed to turn a table into the model matrix, identically
    at training time, at prediction time and inside the web app."""
    spatial: list[str]
    parcel_numeric: list[str]
    categorical: dict[str, list[str]]
    fill_values: dict[str, float] = field(default_factory=dict)

    @property
    def columns(self) -> list[str]:
        cols = list(self.spatial) + list(self.parcel_numeric)
        for col, cats in self.categorical.items():
            cols += [f"{col}__{_slug(c)}" for c in cats]
        return cols

    def to_dict(self) -> dict:
        return {"spatial": self.spatial, "parcel_numeric": self.parcel_numeric,
                "categorical": self.categorical, "fill_values": self.fill_values}

    @classmethod
    def from_dict(cls, d: dict) -> "FeatureSchema":
        return cls(d["spatial"], d["parcel_numeric"], d["categorical"], d.get("fill_values", {}))


def _slug(s: str) -> str:
    return "".join(ch.lower() if ch.isalnum() else "_" for ch in s).strip("_")


def build_schema(dataset: pd.DataFrame, grid: pd.DataFrame | None = None) -> FeatureSchema:
    spatial = detect_spatial_features(dataset, grid)
    parcel_numeric = [c for c in C.PARCEL_NUMERIC_FEATURES if c in dataset.columns]
    categorical = {c: cats for c, cats in C.CATEGORICAL_FEATURES.items() if c in dataset.columns}
    fill = {}
    for c in spatial + parcel_numeric:
        med = pd.to_numeric(dataset[c], errors="coerce").median()
        fill[c] = float(med) if pd.notna(med) else 0.0
    # kaks / gabari are often "not specified" (e.g. agricultural land):
    # keep the information with a sentinel instead of the median.
    for c in ("kaks", "gabari"):
        if c in fill:
            fill[c] = -1.0
    return FeatureSchema(spatial, parcel_numeric, categorical, fill)


def make_matrix(df: pd.DataFrame, schema: FeatureSchema) -> pd.DataFrame:
    """Return the numeric model matrix with a fixed column order."""
    out = pd.DataFrame(index=df.index)
    for c in schema.spatial + schema.parcel_numeric:
        if c in df.columns:
            out[c] = pd.to_numeric(df[c], errors="coerce").fillna(schema.fill_values.get(c, 0.0))
        else:
            out[c] = schema.fill_values.get(c, 0.0)
    for col, cats in schema.categorical.items():
        values = df[col] if col in df.columns else pd.Series(["Other"] * len(df), index=df.index)
        values = values.map(lambda v, c=col: normalise_category(c, v))
        for cat in cats:
            out[f"{col}__{_slug(cat)}"] = (values == cat).astype(np.float32)
    return out[schema.columns].astype(np.float32)


# ---------------------------------------------------------------------------
# Upload validation (used by the web app)
# ---------------------------------------------------------------------------
@dataclass
class ValidationResult:
    ok: bool
    data: pd.DataFrame | None
    errors: list[str]
    warnings: list[str]


REQUIRED_UPLOAD_COLUMNS = [C.COL_LAT, C.COL_LON, C.COL_PRICE, C.COL_AREA, "zoning"]


def read_uploaded_table(name: str, raw: bytes) -> pd.DataFrame:
    """Read an uploaded CSV or GeoJSON file into a DataFrame with lon/lat."""
    lower = name.lower()
    if lower.endswith((".geojson", ".json")):
        import geopandas as gpd
        gdf = gpd.read_file(io.BytesIO(raw))
        if gdf.crs is None:
            gdf = gdf.set_crs(C.CRS_GEOGRAPHIC)
        if not (gdf.geometry.geom_type == "Point").all():
            raise ValueError("All GeoJSON features must be Point geometries (parcel centroids).")
        gdf = gdf.to_crs(C.CRS_GEOGRAPHIC)
        df = pd.DataFrame(gdf.drop(columns="geometry"))
        df[C.COL_LON] = gdf.geometry.x
        df[C.COL_LAT] = gdf.geometry.y
        return df
    if lower.endswith(".csv"):
        text = raw.decode("utf-8-sig", errors="replace")
        sep = ";" if text.splitlines()[0].count(";") > text.splitlines()[0].count(",") else ","
        return pd.read_csv(io.StringIO(text), sep=sep)
    raise ValueError("Unsupported file type. Please upload a .csv or .geojson file.")


def validate_listings(df: pd.DataFrame, boundary=None) -> ValidationResult:
    """Check columns, types, coordinates and value ranges of new listings."""
    errors, warnings = [], []
    df = harmonise_columns(df)
    missing = [c for c in REQUIRED_UPLOAD_COLUMNS if c not in df.columns]
    if missing:
        return ValidationResult(False, None, [
            f"Missing required column(s): {', '.join(missing)}. "
            f"Required: {', '.join(REQUIRED_UPLOAD_COLUMNS)}. Download the template to see the format."],
            [])
    if len(df) == 0:
        return ValidationResult(False, None, ["The file has no rows."], [])
    if len(df) > C.MAX_UPLOAD_ROWS:
        return ValidationResult(False, None, [f"Too many rows ({len(df)}); the limit is {C.MAX_UPLOAD_ROWS}."], [])

    raw_zoning = df["zoning"].copy()
    df = clean_listings(df)
    df["_row"] = np.arange(2, len(df) + 2)  # spreadsheet row numbers (header = 1)

    bad = pd.Series(False, index=df.index)

    def flag(mask, message):
        nonlocal bad
        mask = mask.fillna(True) if hasattr(mask, "fillna") else mask
        if mask.any():
            rows = df.loc[mask, "_row"].tolist()
            shown = ", ".join(map(str, rows[:15])) + (" ..." if len(rows) > 15 else "")
            errors.append(f"{message} (rows {shown})")
            bad |= mask

    for col in (C.COL_LAT, C.COL_LON, C.COL_PRICE, C.COL_AREA):
        flag(df[col].isna(), f"'{col}' is empty or not a number")
    flag((df[C.COL_LAT].abs() > 90) | (df[C.COL_LON].abs() > 180),
         "Coordinates out of range; use decimal degrees (WGS84, EPSG:4326)")
    swapped = df[C.COL_LAT].between(25, 45) & df[C.COL_LON].between(35, 43)
    if swapped.any() and not df[C.COL_LAT].between(35, 43).all():
        warnings.append("Some rows look like latitude and longitude are swapped.")

    inside = _inside_study_area(df, boundary)
    flag(~inside & df[C.COL_LAT].notna(), "Point is outside the study area")
    flag(df[C.COL_PRICE] <= 0, "'price_tl' must be greater than 0")
    lo, hi = C.AREA_RANGE_M2
    flag(~df[C.COL_AREA].between(lo, hi), f"'area_m2' must be between {lo:g} and {hi:g}")
    lo, hi = C.UNIT_PRICE_RANGE
    flag(~df[C.COL_TARGET].between(lo, hi),
         f"Unit price (price_tl / area_m2) outside the plausible range {lo:g}-{hi:g} TL/m²")

    unknown = (df["zoning"] == "Other") & raw_zoning.astype(str).str.strip().str.lower().ne("other")
    if unknown.any():
        vals = sorted(set(raw_zoning[unknown].astype(str)))[:8]
        warnings.append(f"Unknown zoning value(s) {vals} were mapped to 'Other'. "
                        f"Allowed: {', '.join(C.CATEGORICAL_FEATURES['zoning'])}.")
    dup = df.duplicated(subset=[C.COL_LAT, C.COL_LON, C.COL_PRICE, C.COL_AREA])
    if dup.any():
        warnings.append(f"{int(dup.sum())} duplicate row(s) were removed.")
        df = df[~dup]
        bad = bad[~dup]

    private = [c for c in C.PRIVATE_COLUMNS if c in df.columns]
    if private:
        warnings.append(f"Private column(s) {private} were removed and are not stored.")
        df = drop_private_columns(df)

    good = df[~bad].drop(columns="_row")
    if errors:
        warnings.append(f"{int(bad.sum())} row(s) with errors were skipped; "
                        f"{len(good)} valid row(s) remain.")
    return ValidationResult(len(good) > 0, good if len(good) else None, errors, warnings)


def _inside_study_area(df: pd.DataFrame, boundary) -> pd.Series:
    lon, lat = df[C.COL_LON], df[C.COL_LAT]
    if boundary is not None:
        import geopandas as gpd
        pts = gpd.GeoSeries(gpd.points_from_xy(lon.fillna(0), lat.fillna(0)), crs=C.CRS_GEOGRAPHIC)
        poly = boundary.to_crs(C.CRS_GEOGRAPHIC).union_all()
        return pd.Series(pts.within(poly).to_numpy(), index=df.index)
    x0, y0, x1, y1 = C.STUDY_AREA_BBOX
    return lon.between(x0, x1) & lat.between(y0, y1)


def load_boundary(path) :
    if not path or not Path(path).is_file():
        return None
    import geopandas as gpd
    return gpd.read_file(path)


def save_json(obj, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
