"""
Settings of the data and feature pipeline.

Shared names (paths, CRS, column names, grid resolution) come from
``src/config.py`` so that this pipeline and the modelling code always agree.
Only the settings that are specific to data preparation live here.
"""
from __future__ import annotations

from .. import config as C

# ---------------------------------------------------------------------------
# Folders
# ---------------------------------------------------------------------------
LAYERS_DIR = C.DATA_DIR / "layers"            # feature layers kept in the backend
GEE_DIR = LAYERS_DIR / "gee"                  # GeoTIFFs exported once from Earth Engine
OSM_LAYERS = LAYERS_DIR / "osm_layers.gpkg"   # OpenStreetMap layers (one layer per feature)
OSM_METADATA = LAYERS_DIR / "osm_metadata.json"
GEE_METADATA = GEE_DIR / "gee_export_metadata.json"
SPATIAL_STATS_DIR = C.OUTPUTS_DIR / "spatial_statistics"
FIGURES_DIR = C.OUTPUTS_DIR / "figures"

# ---------------------------------------------------------------------------
# Study area
# ---------------------------------------------------------------------------
# Nominatim query used to find the OpenStreetMap administrative boundary.
STUDY_AREA_QUERY = "Gölbaşı, Ankara, Türkiye"
# Expected area of the district (km²); used only as a sanity check so that a
# wrong geocoding result (for example Gölbaşı in Adıyaman, ~800 km²) is caught.
# Published figures for Gölbaşı (Ankara) range from 1,364 km² (General
# Directorate of Mapping) to 1,650 km²; the OSM polygon is about 1,515 km².
STUDY_AREA_EXPECTED_KM2 = (1200.0, 1800.0)

STUDY_AREA_4326 = C.STUDY_AREA_BOUNDARY                       # used by the app
STUDY_AREA_UTM = C.PROCESSED_DIR / "study_area_utm36n.geojson"  # EPSG:32636 copy
NEIGHBOURHOODS = C.NEIGHBOURHOODS                               # optional mahalle polygons

# Facilities just outside the district still matter for parcels near the
# border, so OSM layers are downloaded for the boundary buffered by this
# distance (metres), and the GEE stack covers the boundary buffered by
# GEE_EXPORT_BUFFER_M so that buffer means near the border are complete.
OSM_SEARCH_BUFFER_M = 5000
GEE_EXPORT_BUFFER_M = 1000

# ---------------------------------------------------------------------------
# Earth Engine export
# ---------------------------------------------------------------------------
S2_COLLECTION = "COPERNICUS/S2_SR_HARMONIZED"
CLOUD_SCORE_COLLECTION = "GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED"
DEM_COLLECTION = "USGS/SRTMGL1_003"
# Recent dry season in Ankara (little cloud, no snow, crops harvested).
S2_START = "2026-06-01"
S2_END = "2026-10-01"          # exclusive
S2_MAX_SCENE_CLOUD = 40        # % (CLOUDY_PIXEL_PERCENTAGE pre-filter)
CLOUD_SCORE_THRESHOLD = 0.60   # Cloud Score+ cs_cdf; pixels below are masked
RGB_SCALE_M = 10               # Sentinel-2 visible bands are 10 m
GEE_DRIVE_FOLDER = "cme434_golbasi_gee"

# Raster feature stack exported at the grid resolution, in the projected CRS
# and on the same pixel grid as the feature grid (see grid_transform()).
RASTER_FEATURES = ["ndvi", "ndbi", "ndwi", "elevation_m", "slope_deg"]
FEATURE_STACK_NAME = "golbasi_features_30m"
NODATA = -9999.0                # value of masked pixels in the exported stack
RGB_NAME = "golbasi_s2_rgb_10m"

# Remote-sensing values are averaged in a circular buffer around every point
# (and around every grid cell centre, so that the map uses the same feature).
RS_BUFFER_M = 100

# ---------------------------------------------------------------------------
# OpenStreetMap features (Overpass tags) and reference points
# ---------------------------------------------------------------------------
OSM_LAYER_TAGS: dict[str, dict] = {
    # Trunk, primary and secondary roads with their link roads.
    "main_road": {"highway": ["trunk", "trunk_link", "primary", "primary_link",
                              "secondary", "secondary_link"]},
    "motorway": {"highway": ["motorway", "motorway_link"]},
    "school": {"amenity": ["school"]},
    "hospital": {"amenity": ["hospital"], "healthcare": ["hospital"]},
    "park": {"leisure": ["park"]},
    "transit": {"highway": ["bus_stop"], "public_transport": ["platform", "stop_position", "station"],
                "railway": ["station", "halt", "tram_stop", "subway_entrance"]},
    "mogan_lake": {"natural": ["water"]},  # filtered by name below
}
MOGAN_LAKE_NAMES = ["Mogan Gölü", "Mogan Golu", "Mogan Lake"]

# Fixed reference points (lon, lat), WGS 84. Check them on a map once.
CITY_CENTRE = ("Ankara city centre (Kızılay Square)", 32.8541, 39.9208)
DISTRICT_CENTRE = ("Gölbaşı district centre", 32.8065, 39.7881)

# Distance feature name -> OSM layer (None = fixed reference point).
DISTANCE_FEATURES = {
    "dist_center_m": "city_centre",
    "dist_district_center_m": "district_centre",
    "dist_main_road_m": "main_road",
    "dist_motorway_m": "motorway",
    "dist_mogan_lake_m": "mogan_lake",
    "dist_school_m": "school",
    "dist_hospital_m": "hospital",
    "dist_park_m": "park",
    "dist_transit_m": "transit",
}

# Decimals kept for each feature. The grid has ~1.7 million cells, and
# rounding below the accuracy of the data keeps features_grid.parquet well
# under GitHub's 100 MB file limit. Distances are kept to the metre.
FEATURE_DECIMALS = {"ndvi": 4, "ndbi": 4, "ndwi": 4, "elevation_m": 1, "slope_deg": 2}
DISTANCE_DECIMALS = 0

# Lines and polygon outlines are turned into points every DENSIFY_M metres
# for the nearest-distance search (distance error ≤ DENSIFY_M / 2).
DENSIFY_M = 10.0

# ---------------------------------------------------------------------------
# Listings
# ---------------------------------------------------------------------------
TEMPLATE_COLUMNS = [C.COL_ID, C.COL_URL, C.COL_PRICE, C.COL_AREA, "zoning", "kaks", "gabari",
                    "title_deed", "from_whom", C.COL_LAT, C.COL_LON, C.COL_DATE]
REQUIRED_LISTING_COLUMNS = [C.COL_ID, C.COL_URL, C.COL_PRICE, C.COL_AREA, "zoning",
                            C.COL_LAT, C.COL_LON, C.COL_DATE]
MIN_MERGED_ROWS = 300

# Duplicate and outlier rules (documented in docs/listing_collection_guide.md).
NEAR_DUPLICATE_DISTANCE_M = 50.0     # same price and area within 50 m = same parcel
NEAR_DUPLICATE_REL_TOL = 0.01        # price and area equal within 1 %
OUTLIER_IQR_FACTOR = 3.0             # Tukey "far out" fences on log(unit_tl_m2)

# ---------------------------------------------------------------------------
# Spatial statistics
# ---------------------------------------------------------------------------
MORAN_K_NEIGHBOURS = 8
MORAN_PERMUTATIONS = 999
LISA_ALPHA = 0.05


def grid_origin(bounds_utm, res: float = C.GRID_RESOLUTION_M) -> tuple[float, float, float, float]:
    """Snap projected bounds outward to multiples of the grid resolution.

    The Earth Engine stack and the feature grid both use this origin, so a
    raster pixel and a grid cell are the same square.
    """
    import math
    x0, y0, x1, y1 = bounds_utm
    return (math.floor(x0 / res) * res, math.floor(y0 / res) * res,
            math.ceil(x1 / res) * res, math.ceil(y1 / res) * res)
