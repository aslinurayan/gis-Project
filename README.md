# A GIS and ML-Based Land Parcel Valuation System for Decision Support

**Course:** CME434 Geographic Information Systems, Karabük University
**Supervisor:** Dr. Öğr. Üyesi Sohaib K. M. Abujayyab
**Study area:** Gölbaşı District, Ankara, Türkiye

| Group member | Student number | Main responsibility |
|---|---|---|
| Aslı Nur Ayan | 2110213045 | Machine learning models, spatial cross-validation, SHAP, 30 m value map and price index, web GIS application |
| Ahmet [Surname] | [Student number] | Study area and Google Earth Engine, listing template and merge, feature engineering (≥15 features), dataset files, Moran's I and LISA |

Both members collect 150 "Satılık Arsa" listings each by hand.

**Live application:** `[add the Streamlit Community Cloud link here]`
**Archived release (Zenodo DOI):** `[add the DOI badge here after the first release]`

> **Disclaimer.** The values produced by this system are model estimates for
> guidance only. They are not an official appraisal and do not replace a
> valuation report prepared by a licensed (SPK-licensed) real-estate valuation
> expert.

---

## What the system does

1. Trains at least three machine learning regressors (Random Forest, Extra
   Trees, XGBoost, LightGBM) to predict the unit land price (TL/m²) of a
   parcel from its listing details and its location features.
2. Tunes each model with a random search scored by **spatial block
   cross-validation**, so that the reported R² and RMSE measure how well the
   model predicts in places it has not seen (Roberts et al., 2017).
3. Explains the selected model with **SHAP** (global importance, dependence
   plots and a single-parcel waterfall).
4. Predicts the value of a standard reference parcel on a **30 m grid** that
   covers Gölbaşı, and turns it into a **price index** where the median cell
   is 100.
5. Serves everything in a **Streamlit + Folium web GIS application** that runs
   entirely on its own backend (no Google Earth Engine or Google Maps calls
   at runtime).

### Web application pages

| Page | What it does |
|---|---|
| Map & valuation | Value map or price-index layer; click anywhere to predict the TL/m² and total value of a parcel with the details you enter |
| Fair-price check | Compares an asking price with the prediction and labels it Underpriced / Fair / Overpriced (±15 % by default, adjustable) |
| Search listings | Filters listings by budget, area, zoning and value class; best value first, numbered on the map |
| Scenarios | (a) add a new facility (metro station, park, school, hospital, main road) by clicking, recompute only the affected cells and map the change; (b) change a parcel's KAKS (emsal) or zoning; (c) change KAKS for the whole area |
| Price index map | Grid or neighbourhood (mahalle) choropleth of the index (median = 100) with a legend |
| Upload data & update model | Download CSV/GeoJSON templates, upload new listings or facilities, see validation errors by row, retrain, see a before/after table and maps, switch between model versions (rollback) |
| Model performance | Model comparison table, spatial-CV metrics, figures, SHAP plots, tuning trials |
| Downloads | Public listing data (CSV/GeoJSON), grid predictions (CSV), value map and price index (GeoTIFF), model comparison |
| About & data sources | Method, data sources, limitations, disclaimer |

Every page shows the project title, the study area, the group members with
their student numbers, the supervisor, the disclaimer and the model version.

---

## Repository structure

```
app/
  streamlit_app.py     web GIS application (entry point)
  common.py            cached data/model loading shared by the pages
  maps.py              Folium map helpers (grid overlays, legends, listings)
src/
  config.py            names, paths, column names, model settings (edit here)
  data_io.py           loading, Turkish/English column mapping, validation
  spatial_cv.py        spatial block folds and test-block split
  models.py            estimators, search spaces, log target, metrics
  train_models.py      tuning, spatial CV, model selection, figures
  explain.py           SHAP explanations
  value_map.py         30 m value map, price index, GeoTIFFs
  features_local.py    offline feature lookup and scenario tools
  update_model.py      retraining with new listings (before/after)
  registry.py          versioned model storage and rollback
  check_public_data.py guard against publishing private listing columns
  make_synthetic_sample.py  synthetic test data (NOT real)
  pipeline/            data and feature pipeline (study area, GEE, listings, OSM, grid, Moran's I)
data/
  processed/           Ahmet's dataset files go here (see docs/data_contract.md)
  layers/              feature layers kept in the backend (GEE GeoTIFFs, OSM GeoPackage)
  templates/           listing template for manual data collection
  sample_synthetic/    generated synthetic test data (git-ignored)
  raw/                 private raw listings with URLs (git-ignored, never published)
models/                saved model versions and registry.json
outputs/               metrics, figures, SHAP, value map, price index
docs/                  data contract, methodology, deployment, output dictionary
tests/                 automated tests (pytest)
```

---

## How to run

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

# 1. Train, tune and compare the models (spatial block CV)
python -m src.train_models            # full search, 20 trials per model
python -m src.train_models --quick    # 5 trials per model, for a fast check

# 2. Explain the selected model
python -m src.explain

# 3. Build the 30 m value map and the price index
python -m src.value_map

# 4. Start the web application
streamlit run app/streamlit_app.py

# Tests and the publishing guard
pytest
python -m src.check_public_data
```

### Real data and demo mode

The code reads the real files in `data/processed/` (see
[docs/data_contract.md](docs/data_contract.md)). While those files do not
exist yet, every script falls back to a **synthetic** sample generated by
`python -m src.make_synthetic_sample`, and the web application shows a red
**DEMO MODE** banner on every page. The synthetic data only tests that the
pipeline runs; it must never be used in the report or presented as results.
Set `DATA_MODE = "real"` in `src/config.py` to turn the fallback off.

### Steps to produce the final results

1. Ahmet puts `regression_dataset.csv`, `value_points.gpkg`,
   `data_dictionary.md`, `features_grid.parquet` and (optionally)
   `study_area.geojson` and `mahalleler.geojson` in `data/processed/`.
2. Run `python -m src.check_public_data` and fix anything it reports.
3. Run steps 1 to 3 above (full training, not `--quick`).
4. Commit `models/` and `outputs/` so the hosted app starts with the real model.
5. Fill in Ahmet's surname and student number in `src/config.py`.

---

## Data and feature pipeline (Ahmet's part)

All steps are scripts in `src/pipeline/`, run from the repository root with
`pip install -r requirements-dev.txt` installed. Only
steps 1, 2 and 5 need the internet (OSM, Earth Engine); everything after
that reads the stored layers, so the application never calls an external
service.

```bash
# 1. Study area: Gölbaşı boundary from OSM (EPSG:4326 + EPSG:32636 copy, mahalle polygons)
python -m src.pipeline.study_area

# 2. One-time Earth Engine export (Sentinel-2 RGB composite + 30 m feature stack),
#    then download both GeoTIFFs from Google Drive into data/layers/gee/
python -m src.pipeline.gee_export --project YOUR_GCP_PROJECT --wait
python -m src.pipeline.study_area_figure          # outputs/figures/study_area_sentinel2_rgb.png

# 3. Listings, collected by hand into data/raw/ (git-ignored) with data/templates/listing_template.csv
python -m src.pipeline.listings data/raw/listings_ahmet.csv --collector Ahmet
python -m src.pipeline.listings data/raw/listings_asli.csv  --collector Asli

# 4. Merge both files, remove duplicates and outliers (≥ 300 rows must remain)
python -m src.pipeline.merge_listings

# 5. One-time OSM download for the distance features
python -m src.pipeline.osm_layers

# 6. Features: 100 m buffer means of the GEE stack, the 30 m feature grid and the dataset
python -m src.pipeline.raster_features
python -m src.pipeline.feature_grid               # data/processed/features_grid.parquet
python -m src.pipeline.build_dataset              # regression_dataset.csv, value_points.gpkg/.shp, data_dictionary.md

# 7. Spatial autocorrelation: Global Moran's I and LISA (results + figures)
python -m src.pipeline.spatial_stats

# Before every push
pytest tests/test_data_pipeline.py
python -m src.check_public_data
```

| Step | Output | Details |
|---|---|---|
| Study area | `data/processed/study_area.geojson`, `study_area_utm36n.geojson`, `mahalleler.geojson` | [docs/gee_export.md](docs/gee_export.md) |
| Earth Engine | `data/layers/gee/golbasi_s2_rgb_10m.tif`, `golbasi_features_30m.tif`, `gee_export_metadata.json` | Sentinel-2 L2A dry-season median (Cloud Score+ mask), SRTM; settings in [docs/gee_export.md](docs/gee_export.md) |
| Listings | `data/raw/*_validated.csv` (private) | Manual collection rules and checks: [docs/listing_collection_guide.md](docs/listing_collection_guide.md) |
| Merge | `data/raw/listings_merged.csv` (private), `outputs/data_cleaning_summary.json` | Rules below |
| OSM | `data/layers/osm_layers.gpkg`, `osm_metadata.json` | Roads, motorways, schools, hospitals, parks, transit stops, Mogan Lake (district + 5 km) |
| Features | `data/processed/features_grid.parquet`, `regression_dataset.csv`, `value_points.gpkg`, `value_points_shp/`, `data_dictionary.md` | 20 features: 6 parcel, 5 remote sensing, 9 distance |
| Spatial statistics | `outputs/spatial_statistics/`, `outputs/figures/moran_scatterplot.png`, `lisa_cluster_map.png` | KNN (k = 8) row-standardised weights, 999 permutations |

**Features.** Parcel: `area_m2`, `zoning`, `kaks`, `gabari`, `title_deed`,
`from_whom`. Remote sensing (mean in a 100 m buffer, from the exported
30 m stack): `ndvi`, `ndbi`, `ndwi`, `elevation_m`, `slope_deg`. Distance
(metres, straight line in EPSG:32636, from the stored OSM layers):
`dist_center_m` (Kızılay, Ankara), `dist_district_center_m`,
`dist_main_road_m`, `dist_motorway_m`, `dist_mogan_lake_m`, `dist_school_m`,
`dist_hospital_m`, `dist_park_m`, `dist_transit_m`. The grid cells are the
pixels of the Earth Engine stack, so a listing and a grid cell get their
features in exactly the same way.

**Merging rules** (`src/pipeline/merge_listings.py`): (1) same İlan No → keep
the earliest; (2) same URL (ignoring protocol, `www.`, query and trailing
slash) → keep the earliest; (3) same parcel advertised twice (price and area
within 1 %, points within 50 m) → keep the earliest; (4) outliers:
log(unit_tl_m2) outside [Q1 − 3·IQR, Q3 + 3·IQR] are removed.

**Privacy.** The public files use a sequential `point_id` instead of İlan No.
İlan No, URLs and the `point_id` lookup stay in `data/raw/`
(`regression_dataset_full.csv`, `point_id_lookup.csv`) for the private report
appendix.

---

## Data privacy

Following the project brief, the public repository and the Zenodo archive
contain only the variables the model needs (coordinates, price, area, zoning
and related ad details, date). Listing numbers (İlan No), URLs and any seller
information stay in `data/raw/`, which is git-ignored, and in the private
appendix of the report. The listings were collected manually; this project
contains no scraping or automated collection code.

## Main design choices

| Choice | Default | Why |
|---|---|---|
| Target | log(TL/m²), back-transformed with Duan's smearing | Land prices are right-skewed; errors are reported in TL/m² |
| Spatial blocks | 2 km × 2 km, 5 folds (shrinks automatically if there are too few blocks) | Larger than the typical range of residual spatial autocorrelation in district-scale listings |
| Final test set | 20 % of the spatial blocks, never used in tuning | An honest estimate of performance in unseen areas |
| Model selection | Lowest spatial-CV RMSE (TL/m²) | Matches the brief's R²/RMSE requirement |
| Reference parcel for the map | 500 m², KAKS 0.30, gabari 6.5 m, residential, separate title, owner | The map then shows the value of location alone |
| Fair-price band | ±15 % | From the brief |
| Projected CRS | WGS 84 / UTM 36N (EPSG:32636) | Metric distances and a 30 m grid for Ankara |

See [docs/methodology.md](docs/methodology.md) for the full method and
references, and [docs/deployment.md](docs/deployment.md) for hosting and the
Zenodo DOI.

## Licence

Code: MIT. Public data files: CC BY 4.0.
