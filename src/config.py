"""
Central configuration for the CME434 land parcel valuation project.

Everything that a group member may need to change (names, study area, file
paths, column names, model settings) lives in this one file, so that the
pipeline scripts and the web application never hard-code these values.
"""
from __future__ import annotations

from pathlib import Path

# ---------------------------------------------------------------------------
# Project identity (shown on every page of the web app, in the README and in
# every report figure).
# ---------------------------------------------------------------------------
PROJECT_TITLE = "A GIS and ML-Based Land Parcel Valuation System for Decision Support"
COURSE = "CME434 Geographic Information Systems, Karabük University"
SUPERVISOR = "Dr. Öğr. Üyesi Sohaib K. M. Abujayyab"

# (full name, student number)
GROUP_MEMBERS: list[tuple[str, str]] = [
    ("Ahmet DAŞLI", "2210213030"),
    ("Aslı Nur AYAN", "2110213045"),
    ("Furkan ERSİN", "2110213074"),
]

STUDY_AREA_NAME = "Gölbaşı District, Ankara, Türkiye"

DISCLAIMER = (
    "The values shown are model estimates for guidance only. They are not an "
    "official appraisal and do not replace a valuation report prepared by a "
    "licensed (SPK-licensed) real-estate valuation expert."
)

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"                 # private, git-ignored
PROCESSED_DIR = DATA_DIR / "processed"     # produced by the data/feature pipeline
SAMPLE_DIR = DATA_DIR / "sample_synthetic" # synthetic test data (never real)
UPLOAD_DIR = DATA_DIR / "uploads"          # data uploaded through the web app
TEMPLATE_DIR = DATA_DIR / "templates"
MODELS_DIR = ROOT / "models"
OUTPUTS_DIR = ROOT / "outputs"

# Files produced by the data/feature pipeline (Ahmet's part).
REGRESSION_DATASET = PROCESSED_DIR / "regression_dataset.csv"
VALUE_POINTS_GPKG = PROCESSED_DIR / "value_points.gpkg"
# Feature grid: one row per ~30 m cell with grid_id, lon, lat and the same
# spatial feature columns as the regression dataset. Parquet is preferred.
FEATURES_GRID_CANDIDATES = [
    PROCESSED_DIR / "features_grid.tif",   # multi-band GeoTIFF (one band per feature)
    PROCESSED_DIR / "features_grid.parquet",
    PROCESSED_DIR / "features_grid.csv",
]
VALUE_POINTS_GEOJSON = PROCESSED_DIR / "value_points.geojson"
VALUE_POINTS_CSV = PROCESSED_DIR / "value_points.csv"
VALUE_POINTS_SHP_DIR = PROCESSED_DIR / "value_points_shp"
DATA_DICTIONARY = PROCESSED_DIR / "data_dictionary.md"
FEATURE_SOURCES = PROCESSED_DIR / "feature_sources.json"

# Inputs of the feature pipeline (src.build_features).
# Merged, cleaned listings (private: still contains the collection metadata
# used for the report appendix; never committed, see .gitignore).
RAW_LISTINGS = RAW_DIR / "listings_merged.csv"
# Files downloaded from Google Earth Engine / OpenStreetMap. They are inputs,
# not results, so they stay out of git (they can always be re-exported).
EXTERNAL_DIR = DATA_DIR / "external"
GEE_FEATURE_RASTER = EXTERNAL_DIR / "golbasi_gee_features_30m.tif"
GEE_STUDY_AREA = EXTERNAL_DIR / "golbasi_study_area.geojson"
OSM_DIR = EXTERNAL_DIR / "osm"
STUDY_AREA_BOUNDARY = PROCESSED_DIR / "study_area.geojson"   # optional
NEIGHBOURHOODS = PROCESSED_DIR / "mahalleler.geojson"        # optional (column: name)

# When the real files above do not exist yet, the code falls back to the
# synthetic sample so that everything can still be tested end to end.
# Set to "real" to forbid the fallback, or "synthetic" to force it.
DATA_MODE = "auto"

# ---------------------------------------------------------------------------
# Coordinate reference systems and grid
# ---------------------------------------------------------------------------
CRS_GEOGRAPHIC = "EPSG:4326"
CRS_PROJECTED = "EPSG:32636"   # WGS 84 / UTM zone 36N (covers Ankara)
GRID_RESOLUTION_M = 30

# Fixed reference locations (WGS 84 lon, lat) used for distance features.
# Coordinates from the English Wikipedia articles (accessed 2026-12-19).
# When the OpenStreetMap lake polygons are available (src.fetch_osm), the
# distances to Mogan and Eymir are measured to the shoreline instead.
REFERENCE_POINTS = {
    "dist_kizilay_m": ("Kızılay Square, Ankara city centre", 32.8544, 39.9208),
    "dist_golbasi_center_m": ("Gölbaşı town centre", 32.80278, 39.79528),
    "dist_mogan_m": ("Lake Mogan", 32.8000, 39.7667),
    "dist_eymir_m": ("Lake Eymir", 32.82886, 39.82423),
}

# Rough bounding box of the study area (lon_min, lat_min, lon_max, lat_max).
# Used for coordinate validation of uploads when no boundary file exists.
STUDY_AREA_BBOX = (32.45, 39.40, 33.15, 39.95)

# ---------------------------------------------------------------------------
# Column names (aligned with the listing template used for data collection)
# ---------------------------------------------------------------------------
COL_ID = "listing_id"
COL_URL = "url"
COL_LAT = "lat"
COL_LON = "lon"
COL_X = "x"
COL_Y = "y"
COL_PRICE = "price_tl"
COL_AREA = "area_m2"
COL_TARGET = "unit_tl_m2"
COL_DATE = "date_collected"
COL_GRID_ID = "grid_id"

# Columns that must never appear in public outputs (GitHub, Zenodo, the app).
PRIVATE_COLUMNS = [COL_ID, COL_URL, "ilan_no", "listing_url", "seller", "phone"]

# Columns that are never used as model features.
NON_FEATURE_COLUMNS = [
    COL_ID, COL_URL, COL_LAT, COL_LON, COL_X, COL_Y, COL_PRICE, COL_TARGET,
    COL_DATE, COL_GRID_ID, "geometry", "ilan_no", "listing_url", "date",
    "ilan_tarihi", "synthetic", "source", "collector", "fold", "block_id",
    "point_id", "listing_date", "neighbourhood", "inside_grid",
]

# Alternative column names (Turkish or brief wording) mapped to the names above.
COLUMN_ALIASES = {
    "ilan_no": COL_ID, "ilan_id": COL_ID, "id": COL_ID,
    "latitude": COL_LAT, "enlem": COL_LAT,
    "longitude": COL_LON, "lng": COL_LON, "boylam": COL_LON,
    "fiyat_tl": COL_PRICE, "fiyat": COL_PRICE, "price": COL_PRICE,
    "m2": COL_AREA, "area": COL_AREA, "parcel_area_m2": COL_AREA,
    "imar_durumu": "zoning", "imar": "zoning",
    "kaks_emsal": "kaks", "emsal": "kaks",
    "tapu_durumu": "title_deed", "tapu": "title_deed",
    "kimden": "from_whom",
    "metrekare": COL_AREA, "alan_m2": COL_AREA, "gabari_m": "gabari",
    "ilan_tarihi": "listing_date",
    "unit_price": COL_TARGET, "unit_price_tl_m2": COL_TARGET,
}

# Listing (ad detail) features. These describe the parcel itself, so they are
# not stored on the feature grid; for map predictions they come from
# REFERENCE_PARCEL below (a standard parcel placed in every grid cell).
PARCEL_NUMERIC_FEATURES = [COL_AREA, "kaks", "gabari"]
CATEGORICAL_FEATURES = {
    "zoning": [
        "Residential", "Commercial", "Residential + Commercial", "Villa",
        "Industrial", "Field", "Vineyard / Garden", "Tourism", "Other",
    ],
    "title_deed": [
        "Separate Parcel", "Shared Title", "Allocation", "Possession", "Other",
    ],
    "from_whom": ["Owner", "Real Estate Office", "Construction Company", "Bank", "Other"],
}
# Turkish listing values (as written on listing sites) mapped to the English
# categories above. Matching is case-insensitive.
CATEGORY_ALIASES = {
    "zoning": {
        "konut": "Residential", "ticari": "Commercial",
        "ticari + konut": "Residential + Commercial", "konut + ticari": "Residential + Commercial",
        "ticari+konut": "Residential + Commercial", "konut+ticari": "Residential + Commercial",
        "villa": "Villa", "sanayi": "Industrial", "tarla": "Field",
        "bağ & bahçe": "Vineyard / Garden", "bağ-bahçe": "Vineyard / Garden",
        "bag bahce": "Vineyard / Garden", "turizm": "Tourism",
        # Values seen in the Gölbaşı listings (sahibinden.com / hepsiemlak.com)
        "imarlı - konut": "Residential", "imarlı villa": "Villa",
        "imarlı - ticari": "Commercial", "konut+ticaret": "Residential + Commercial",
        "imarlı - sanayi": "Industrial", "depo, antrepo izinli": "Industrial",
        "bahçe": "Vineyard / Garden", "bağ": "Vineyard / Garden",
        "tarla + bağ": "Vineyard / Garden", "zeytinlik": "Vineyard / Garden",
        "arazi": "Field", "çiftlik": "Field",
    },
    "title_deed": {
        "müstakil parsel": "Separate Parcel", "müstakil tapulu": "Separate Parcel",
        "hisseli tapu": "Shared Title", "hisseli": "Shared Title",
        "kooperatiften hisseli tapu": "Shared Title", "kooperatif hisseli tapu": "Shared Title",
        "tahsis": "Allocation", "zilliyet": "Possession",
    },
    "from_whom": {
        "sahibinden": "Owner", "emlak ofisinden": "Real Estate Office",
        "emlak ofisi": "Real Estate Office", "inşaat firmasından": "Construction Company",
        "bankadan": "Bank",
    },
}

# A standard parcel used for the value map and the price index, so that the
# map shows the value of location alone (same parcel everywhere).
REFERENCE_PARCEL = {
    COL_AREA: 500.0,
    "kaks": 0.30,
    "gabari": 6.5,
    "zoning": "Residential",
    "title_deed": "Separate Parcel",
    "from_whom": "Owner",
}

# Explicit list of spatial feature columns. Leave as None to detect them
# automatically (every numeric column of the feature grid that is also in the
# regression dataset and is not a parcel or non-feature column).
SPATIAL_FEATURES: list[str] | None = None

# Distance features that the scenario tool can change by adding a new
# facility at a clicked location. Keys are shown in the app; values are the
# column names in the feature grid (in metres). Missing columns are skipped.
SCENARIO_DISTANCE_FEATURES = {
    "Metro / rail station": "dist_transit_m",
    "Park / green area": "dist_park_m",
    "School": "dist_school_m",
    "Hospital": "dist_hospital_m",
    "Main road": "dist_main_road_m",
}

# ---------------------------------------------------------------------------
# Modelling
# ---------------------------------------------------------------------------
RANDOM_STATE = 42
LOG_TARGET = True          # train on log(TL/m²); metrics are reported in TL/m²
SPATIAL_BLOCK_SIZE_M = 2000
N_SPATIAL_FOLDS = 5
TEST_BLOCK_FRACTION = 0.2  # share of spatial blocks held out as a final test set
TUNING_ITERATIONS = 20     # random-search trials per model
MODEL_NAMES = ["random_forest", "extra_trees", "xgboost", "lightgbm"]

# Fair-price check: asking price within ±15 % of the prediction is "fair".
FAIR_PRICE_TOLERANCE = 0.15

# Plausible range for unit prices (TL/m²); uploads outside it are rejected.
UNIT_PRICE_RANGE = (50.0, 250_000.0)
AREA_RANGE_M2 = (20.0, 2_000_000.0)

# Upload limits
MAX_UPLOAD_ROWS = 5000
