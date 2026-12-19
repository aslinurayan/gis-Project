# Running the Google Earth Engine script

The remote-sensing features (Sentinel-2 indices, terrain, night lights,
built-up share, distance to water), the study-area boundary and the
Sentinel-2 RGB image for the report come from
[`scripts/gee/golbasi_features.js`](../scripts/gee/golbasi_features.js).
Earth Engine is used **only to prepare the data**: the web application never
calls it.

## Steps

1. Open <https://code.earthengine.google.com> and sign in with the Google
   account that has Earth Engine access (a registered Cloud project is
   needed; non-commercial/academic use is free).
2. Create a new script, paste the whole content of
   `scripts/gee/golbasi_features.js` and press **Run**.
3. Check the **Console**:
   * `Gölbaşı features found (must be 1): 1`. If it shows 0, look at the
     printed list of Ankara district names and change the filter text.
   * `Sentinel-2 scenes used:` should be well above 50.
4. Open the **Tasks** tab and press **RUN** on the three tasks
   (`golbasi_study_area`, `golbasi_sentinel2_rgb_10m`,
   `golbasi_gee_features_30m`). Keep the default Drive folder `gis_project`.
   They take about 5 to 20 minutes.
5. Download from Google Drive → `gis_project`:
   * `golbasi_study_area.geojson` → `data/external/golbasi_study_area.geojson`
   * `golbasi_gee_features_30m.tif` → `data/external/golbasi_gee_features_30m.tif`
   * `golbasi_sentinel2_rgb_10m.tif` → for the report (study area figure)
6. Download the OpenStreetMap layers (needs internet, about 2 to 5 minutes):

   ```bash
   python -m src.fetch_osm
   ```

7. Rebuild the dataset and re-run the analysis:

   ```bash
   python -m src.run_all
   ```

`data/external/` is not committed (the files can always be exported again);
the results in `data/processed/`, `models/` and `outputs/` are committed.

## Bands of `golbasi_gee_features_30m.tif`

| Band | Name | Source | Native resolution |
|---|---|---|---|
| 1 | `ndvi` | Sentinel-2 L2A median 2025-01-01 to 2026-11-30, (B8 − B4)/(B8 + B4) | 10 m |
| 2 | `ndbi` | Sentinel-2, (B11 − B8)/(B11 + B8) | 20 m |
| 3 | `mndwi` | Sentinel-2, (B3 − B11)/(B3 + B11) | 20 m |
| 4 | `elevation_m` | SRTM 1 arc-second (USGS/SRTMGL1_003) | 30 m |
| 5 | `slope_deg` | `ee.Terrain.slope` of SRTM | 30 m |
| 6 | `viirs_radiance` | VIIRS DNB monthly, median 2024-2026 | ~460 m |
| 7 | `builtup_share` | ESA WorldCover 2021 class 50, share in each 30 m cell | 10 m |
| 8 | `dist_water_m` | JRC Global Surface Water 1.4, occurrence ≥ 50 %, distance transform | 30 m |

All bands are exported at 30 m in EPSG:32636. `src/build_features.py` takes
the mean of each 3 × 3 cell window (90 m) for the listings and for the grid
in the same way, so the model and the value map use identical features.
