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

**Live application:** `[add the Streamlit Community Cloud link here]`
**Archived release (Zenodo DOI):** `[add the DOI badge here after the first release]`

> **Disclaimer.** The values produced by this system are model estimates for
> guidance only. They are not an official appraisal and do not replace a
> valuation report prepared by a licensed (SPK-licensed) real-estate valuation
> expert.

---

## Data and current results

* **Listings:** 343 "Satılık Arsa" listings in Gölbaşı collected by hand from
  sahibinden.com and hepsiemlak.com (December 2026), after removing
  duplicates, rentals, listings without a location and clear entry errors.
  Listing numbers, URLs and seller details are kept private.
* **Features:** 6 ad-detail features and 4 reference distances (Kızılay,
  Gölbaşı centre, Lake Mogan, Lake Eymir) are always computed; after the
  Earth Engine and OpenStreetMap steps the pipeline adds 9 OpenStreetMap
  distances and 8 Earth Engine features (Sentinel-2 NDVI/NDBI/MNDWI, SRTM
  elevation and slope, VIIRS night lights, WorldCover built-up share,
  distance to water), 27 in total. See
  [data/processed/data_dictionary.md](data/processed/data_dictionary.md)
  for the features in the current build and the source, date and resolution
  of each one.
* **Spatial autocorrelation:** Global Moran's I of log unit price = 0.675
  (k = 8, pseudo p = 0.001): prices are strongly clustered. LISA finds
  High-High clusters in the north (Hacılar, İncek, Karşıyaka, Kızılcaşar) and
  Low-Low clusters in the rural south (Mahmatlı, Bezirhane, Karagedik,
  Velihimmetli). See
  [outputs/spatial_autocorrelation/](outputs/spatial_autocorrelation/).
* **Models:** see [outputs/model_comparison.md](outputs/model_comparison.md)
  and [outputs/training_summary.json](outputs/training_summary.json).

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
data/
  processed/           dataset files: regression_dataset.csv, value_points (.gpkg/.geojson/.shp),
                       features_grid.tif, study_area.geojson, data_dictionary.md
  external/            GEE and OSM downloads (git-ignored, re-exportable)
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

1. Run the GEE script and `python -m src.fetch_osm` (step 0 above).
2. Run `python -m src.run_all` (full training, not `--quick`).
3. Run `python -m src.check_public_data` and fix anything it reports.
4. Commit `data/processed/`, `models/` and `outputs/` so the hosted app starts
   with the real model.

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
