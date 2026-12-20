# A GIS and ML-Based Land Parcel Valuation System for Decision Support

**Course:** CME434 Geographic Information Systems, Karabük University
**Supervisor:** Dr. Öğr. Üyesi Sohaib K. M. Abujayyab
**Study area:** Gölbaşı District, Ankara, Türkiye

| Group member | Student number |
|---|---|
| Ahmet DAŞLI | 2210213030 |
| Aslı Nur AYAN | 2110213045 |
| Furkan ERSİN | 2110213074 |

The land listings ("Satılık Arsa") were collected by hand by the group.

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25422948.svg)](https://doi.org/10.5281/zenodo.25422948)

**Live application:** <https://ankara-golbasi-land-valuation.streamlit.app>  
**Archived release (Zenodo DOI):** [10.5281/zenodo.25422948](https://doi.org/10.5281/zenodo.25422948) (GitHub release v1.0.0)

> **Disclaimer.** The values produced by this system are model estimates for
> guidance only. They are not an official appraisal and do not replace a
> valuation report prepared by a licensed (SPK-licensed) real-estate valuation
> expert.

---

## Data and results

* **Study area:** Gölbaşı district (FAO GAUL 2015 boundary, 905.65 km²),
  analysed in WGS 84 / UTM 36N (EPSG:32636).
* **Listings:** 343 "Satılık Arsa" listings collected by hand from
  hepsiemlak.com (214) and sahibinden.com (129), published 2026-09-11 to
  2026-12-19, after removing duplicates, rentals, listings without a location
  and clear entry errors. Median unit price 2,990 TL/m² (range 55 to
  107,500). Listing numbers, URLs and seller details are kept private.
* **Features (27):** 6 ad details, 4 reference distances (Kızılay, Gölbaşı
  centre, Lake Mogan and Lake Eymir shorelines), 9 OpenStreetMap distances
  (roads, schools, health, parks, transit, shops, residential and industrial
  land use) and 8 Google Earth Engine variables (Sentinel-2 NDVI, NDBI and
  MNDWI from 203 scenes in 2025-2026, SRTM elevation and slope, VIIRS night
  lights, WorldCover built-up share, distance to surface water). Source, date
  and resolution of each: [data/processed/data_dictionary.md](data/processed/data_dictionary.md).
* **Spatial autocorrelation:** Global Moran's I of log unit price = 0.675
  (k = 8, z = 26.66, pseudo p = 0.001). LISA: 87 High-High listings in the
  north (İncek, Hacılar, Kızılcaşar, Karşıyaka), 65 Low-Low in the rural south
  (Mahmatlı, Bezirhane, Karagedik Aydın, Çimşit), 5 spatial outliers.
  See [outputs/spatial_autocorrelation/](outputs/spatial_autocorrelation/).
* **Models** (5-fold spatial block CV on 2 km blocks, 20 tuning trials each;
  hold-out = 75 listings in whole blocks):

  | Model | CV R² | CV RMSE (TL/m²) | CV R² (log) | Test R² | Test R² (log) |
  |---|---|---|---|---|---|
  | **XGBoost (selected)** | 0.530 | 9,778 | 0.749 | −0.671 | 0.644 |
  | LightGBM | 0.515 | 9,935 | 0.744 | 0.294 | 0.683 |
  | Random Forest | 0.443 | 10,646 | 0.768 | 0.381 | 0.591 |
  | Extra Trees | 0.431 | 10,757 | 0.742 | 0.214 | 0.618 |

  XGBoost was chosen by cross-validated RMSE before the hold-out blocks were
  scored. The hold-out blocks are cheaper and less varied than the rest
  (standard deviation 5,096 TL/m²), so a few over-predicted parcels make its
  raw-scale test R² negative; on the log scale it is 0.644. Residual Moran's I
  of the selected model is −0.026 (pseudo p = 0.217). Full table:
  [outputs/model_comparison.md](outputs/model_comparison.md).
* **SHAP:** the strongest drivers are parcel area, KAKS, distance to Kızılay,
  field zoning, distance to shops, hospitals and industrial land, night
  lights and distance to Gölbaşı centre ([outputs/shap/](outputs/shap/)).
* **Value map:** 999,791 cells of 30 m for a 500 m² residential reference
  parcel (KAKS 0.30); median 5,836 TL/m², 5th to 95th percentile 1,832 to
  25,050 TL/m². Price index (median = 100): 30.95 % of the district below 70
  and 27.79 % above 160 ([outputs/value_map/](outputs/value_map/)).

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

The whole interface is available in **English and Turkish**: the English /
Türkçe switch at the top of the sidebar changes all page texts, labels, help
texts, messages, tables, map legends and pop-ups (English is the default).

<<<<<<< HEAD
### How to use the app

Open the hosted app (link above) or run it locally (see *How to run*), then
pick a page in the sidebar. The English / Türkçe switch is at the top.

1. **Map & valuation:** click a place on the map to see its estimated value in TL/m².
2. **Fair-price check:** pick a listing (or enter a new parcel) to see if its asking price is fair.
3. **Search listings:** set your budget, area and zoning; the best-value listings come first.
4. **Scenarios:** add a new facility or change KAKS / zoning and see how values change.
5. **Price index map:** see which areas are cheaper or more expensive than a typical place (100).
6. **Upload data & update model:** upload new listings as CSV or GeoJSON and retrain the model.
7. **Model performance:** compare the models and see which features matter most.
8. **Downloads:** download the results as CSV, GeoJSON or GeoTIFF.
9. **About & data sources:** read about the data, the method and the terms used.

The values are estimates for guidance only, not an official appraisal.

=======
>>>>>>> feature/language-switch
---

## Repository structure

```
notebooks/             Jupyter notebooks that walk through the project with the real data (saved with outputs)
  01_data_features_and_spatial_analysis.ipynb          listings, study area, features, Moran's I, LISA
  02_models_spatial_cv_and_shap.ipynb                  spatial CV, model comparison, accuracy, SHAP
  03_value_map_price_index_and_decision_support.ipynb  30 m value map, price index, fair-price check, scenario
app/
  streamlit_app.py     web GIS application (entry point)
  common.py            cached data/model loading shared by the pages
  maps.py              Folium map helpers (grid overlays, legends, listings)
  i18n.py, i18n_tr.py  English / Turkish switch and the Turkish texts
scripts/gee/
  golbasi_features.js  Google Earth Engine script (study area, Sentinel-2 RGB, 8 feature bands)
src/
  config.py            names, paths, column names, model settings (edit here)
  fetch_osm.py         downloads the OpenStreetMap layers (run once, needs internet)
  build_features.py    listings + GEE + OSM -> dataset files and the 30 m feature grid
  spatial_autocorrelation.py  Global Moran's I and LISA
  run_all.py           runs the whole analysis in order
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
  processed/           dataset files: regression_dataset.csv, value_points (.csv/.gpkg/.geojson/.shp),
                       features_grid.tif, study_area.geojson, data_dictionary.md
  external/            GEE and OSM downloads (git-ignored, re-exportable)
  layers/              feature layers used by src/pipeline (GEE GeoTIFFs, OSM GeoPackage)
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

# 0. Data preparation (once): run scripts/gee/golbasi_features.js in the Earth
#    Engine Code Editor (docs/gee_instructions.md), copy its files to data/external/,
#    put the merged listings in data/raw/listings_merged.csv, then:
python -m src.fetch_osm               # OpenStreetMap layers -> data/external/osm/
python -m src.build_features          # dataset files + 30 m feature grid
python -m src.spatial_autocorrelation # Global Moran's I and LISA

# Steps 0 (after the downloads) to 3 in one command:
python -m src.run_all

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

# 5. Open the walkthrough notebooks (results are already saved in them)
jupyter notebook notebooks/
# or run them again from the command line:
jupyter nbconvert --to notebook --execute --inplace notebooks/*.ipynb
```

The notebooks use the project's own functions in `src/` and the files in the
repository, so their numbers match the report and the web application. They
load the trained model instead of training again; training is done by
`python -m src.train_models`.

### Real data and demo mode

The code reads the real files in `data/processed/` (see
[docs/data_contract.md](docs/data_contract.md)). While those files do not
exist yet, every script falls back to a **synthetic** sample generated by
`python -m src.make_synthetic_sample`, and the web application shows a red
**DEMO MODE** banner on every page. The synthetic data only tests that the
pipeline runs; it must never be used in the report or presented as results.
Set `DATA_MODE = "real"` in `src/config.py` to turn the fallback off.

### Steps to produce the final results

1. Run the GEE script and `python -m src.fetch_osm` (step 0 above).
2. Run `python -m src.run_all` (full training, not `--quick`).
3. Run `python -m src.check_public_data` and fix anything it reports.
4. Commit `data/processed/`, `models/` and `outputs/` so the hosted app starts
   with the real model.

---

## Data and feature pipeline (Ahmet's part)

The final dataset and results in `data/processed/` and `outputs/` were built with `src/build_features.py` and `src/spatial_autocorrelation.py`; the scripts below are Ahmet's version of the same steps.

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
