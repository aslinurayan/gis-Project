# Data contract between the data pipeline and the modelling / web app

This file describes exactly what the modelling code and the web application
read, so that the data and feature pipeline (`src/build_features.py`) and the
modelling and app code fit together without manual fixes. All files go in
`data/processed/`.
Column names are case-insensitive; common Turkish names (for example
`Fiyat (TL)`, `m²`, `İmar Durumu`, `Enlem`, `Boylam`) are mapped automatically
(see `COLUMN_ALIASES` in `src/config.py`).

## 1. `regression_dataset.csv` (required, public)

One row per listing. This file is public, so it must **not** contain
`listing_id`, İlan No, URLs, seller names or phone numbers.

| Column | Type | Required | Notes |
|---|---|---|---|
| `lat`, `lon` | float, WGS 84 (EPSG:4326) | yes | Decimal degrees with a dot (39.7881, 32.8065) |
| `price_tl` | float | yes | Asking price in TL |
| `area_m2` | float | yes | Parcel area in m² |
| `unit_tl_m2` | float | yes | `price_tl / area_m2` (recomputed if missing) |
| `zoning` | text | yes | One of: Residential, Commercial, Residential + Commercial, Villa, Industrial, Field, Vineyard / Garden, Tourism, Other (Turkish values such as Konut, Tarla, Bağ & Bahçe are mapped) |
| `kaks` | float | recommended | KAKS / emsal; empty or "Belirtilmemiş" is allowed |
| `gabari` | float | recommended | Height limit in metres; empty allowed |
| `title_deed` | text | recommended | Separate Parcel, Shared Title, Allocation, Possession, Other |
| `from_whom` | text | recommended | Owner, Real Estate Office, Construction Company, Bank, Other |
| `date_collected` | ISO date | recommended | Not used as a feature |
| spatial features | float | yes, ≥ 15 features in total | For example `ndvi`, `ndbi`, `mndwi`, `viirs_radiance`, `elevation_m`, `slope_deg`, `builtup_share`, `dist_center_m`, `dist_main_road_m`, `dist_transit_m`, `dist_school_m`, `dist_hospital_m`, `dist_park_m`, `dist_water_m` |

Rules for spatial feature columns:

* They must be numeric, and distances must be in **metres**.
* Every spatial feature used by the model must also exist, with the **same
  name and the same units**, in `features_grid` (section 2). A column that is
  in the dataset but not in the grid is ignored automatically, because the map
  could not be predicted with it.
* The ad-detail features (`area_m2`, `kaks`, `gabari`, `zoning`,
  `title_deed`, `from_whom`) are parcel features and are **not** needed on
  the grid.
* To pin the exact list, set `SPATIAL_FEATURES` in `src/config.py`;
  otherwise every shared numeric column is used.

## 2. `features_grid.tif` (or `.parquet` / `.csv`) (required for the map and the app)

One ~30 m cell covering Gölbaşı per pixel. `src/build_features.py` writes a
multi-band GeoTIFF (EPSG:32636, 30 m, float32, deflate-compressed, band
description = feature name); `src/data_io.read_grid_geotiff` turns it into a
table with the columns below. A table (`.parquet` or `.csv`) with the same
columns is still accepted.

| Column | Type | Notes |
|---|---|---|
| `grid_id` | int | Unique cell id (created if missing) |
| `lat`, `lon` | float, WGS 84 | Cell centre |
| spatial features | float | Same names and units as in the regression dataset |

Tips:

* Gölbaşı at 30 m is about 1.5 to 1.9 million cells. As a GeoTIFF the grid
  stays well under GitHub's 100 MB file limit; as CSV it would not.
* Cells outside the district boundary or inside Mogan / Eymir lakes can be
  dropped.

## 3. Optional files

| File | Used for |
|---|---|
| `value_points.gpkg` | Required by the brief; the app reads the CSV, so the GeoPackage is for GIS software and the report |
| `data_dictionary.md` | Required by the brief: source, date, resolution and unit of every feature |
| `study_area.geojson` | District boundary drawn on every map and used to check uploaded coordinates |
| `mahalleler.geojson` | Neighbourhood polygons with a `name` column; enables the neighbourhood price index |

## 4. Private raw listings (`data/raw/`, never committed)

The manual collection template is `data/templates/listing_template.csv`:

```
listing_id,url,price_tl,area_m2,zoning,kaks,gabari,title_deed,from_whom,lat,lon,date_collected
```

`listing_id` and `url` stay in `data/raw/` and in the private report
appendix. When building `regression_dataset.csv`, drop them. Run
`python -m src.check_public_data` before every push; it fails if a tracked
CSV, GeoJSON, GeoPackage or Parquet file contains a private column or a URL.

## 5. Uploads through the web app

The upload page accepts the same columns (CSV with `,` or `;`, or a GeoJSON of
points). Spatial features are looked up from the feature grid for the uploaded
coordinates, so an upload needs only the listing columns. Rows outside the
study area, with a non-positive price, with an implausible area or unit price
(see `AREA_RANGE_M2` and `UNIT_PRICE_RANGE`), or with missing required values
are rejected with the row number and the reason. Duplicate rows are removed,
and private columns are dropped with a warning.
