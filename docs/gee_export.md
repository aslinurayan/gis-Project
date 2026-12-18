# Study area and Google Earth Engine export

Earth Engine is used **once**, to export two GeoTIFFs. Everything after that
(feature extraction, the feature grid, the web application) reads the stored
files in `data/layers/gee/` and never connects to Earth Engine.

## 1. Study area boundary

```bash
python -m src.pipeline.study_area
```

* Source: OpenStreetMap administrative boundary of Gölbaşı, Ankara, found
  with Nominatim through OSMnx (data © OpenStreetMap contributors, ODbL).
* Sanity checks: the area must be 1,200-1,800 km² (published figures: 1,364-1,650 km²;
  Gölbaşı in Adıyaman is about 800 km²) and the centroid must be inside
  the Ankara bounding box in `src/config.py`, so that another Gölbaşı (for
  example in Adıyaman) is not used by mistake. If the check fails, find the
  relation id on openstreetmap.org and run
  `python -m src.pipeline.study_area --osm-id R<id>`.
* Outputs:
  * `data/processed/study_area.geojson` (EPSG:4326, used by the web app)
  * `data/processed/study_area_utm36n.geojson` (EPSG:32636, metric copy)
  * `data/processed/mahalleler.geojson` (neighbourhood polygons with a
    `name` column, only if OSM has admin_level 8 polygons for the district)

## 2. Earth Engine export

```bash
pip install earthengine-api
earthengine authenticate
python -m src.pipeline.gee_export --project YOUR_GCP_PROJECT --dry-run   # check scenes
python -m src.pipeline.gee_export --project YOUR_GCP_PROJECT --wait
```

Download both files from the Google Drive folder `cme434_golbasi_gee` into
`data/layers/gee/`. The script writes all settings and the scene dates to
`data/layers/gee/gee_export_metadata.json`.

### Export settings

| Setting | Value |
|---|---|
| Collection | `COPERNICUS/S2_SR_HARMONIZED` (Sentinel-2 Level-2A surface reflectance) |
| Period | 2026-06-01 to 2026-09-30 (dry season: little cloud, no snow) |
| Scene filter | `CLOUDY_PIXEL_PERCENTAGE` < 40 % |
| Cloud mask | Cloud Score+ (`GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED`), pixels kept where `cs_cdf` ≥ 0.60 |
| Composite | Per-pixel median of the masked reflectance (DN / 10000) |
| RGB file | `golbasi_s2_rgb_10m.tif`: B4, B3, B2 stretched 0-0.30 reflectance, gamma 1.3, 8-bit, 10 m, EPSG:32636, clipped to the district |
| Feature file | `golbasi_features_30m.tif`: float32 bands `ndvi`, `ndbi`, `ndwi`, `elevation_m`, `slope_deg` |
| Feature grid | EPSG:32636, 30 m pixels whose edges are multiples of 30 m (the same squares as `features_grid.parquet`), district + 1 km margin |
| Indices | NDVI = (B8 − B4)/(B8 + B4); NDBI = (B11 − B8)/(B11 + B8); NDWI = (B3 − B8)/(B3 + B8) (McFeeters, 1996) |
| Resampling to 30 m | Sentinel-2 indices: `reduceResolution(mean)` from 10/20 m; SRTM: bilinear |
| DEM | `USGS/SRTMGL1_003` (1 arc-second, ~30 m); slope with `ee.Terrain.slope` (degrees) |

The dates are a setting (`S2_START`, `S2_END` in `src/pipeline/settings.py`).
If the dry run finds too few scenes, widen the period there.

## 3. Study area figure

```bash
python -m src.pipeline.study_area_figure
```

Writes `outputs/figures/study_area_sentinel2_rgb.png`: the true-colour
composite with the district boundary, the CRS and the image dates
(first and last scene date and the number of scenes) printed on the map.
A median composite has no single acquisition date, so the figure states
the date range and the scene count; the full list of scene dates is in the
metadata file.

## References

* Pasquarella, V. J. et al. (2023). Cloud Score+: Pixel-level cloud and cloud
  shadow detection for Sentinel-2. *CVPR Workshops (EarthVision).*
* McFeeters, S. K. (1996). The use of the Normalized Difference Water Index
  (NDWI) in the delineation of open water features. *International Journal of
  Remote Sensing*, 17(7), 1425-1432.
* Zha, Y., Gao, J., & Ni, S. (2003). Use of normalized difference built-up
  index in automatically mapping urban areas from TM imagery. *International
  Journal of Remote Sensing*, 24(3), 583-594.
