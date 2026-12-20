# data/processed

Put the dataset files from the data and feature pipeline here
(see [docs/data_contract.md](../../docs/data_contract.md)):

* `regression_dataset.csv` (no listing ids or URLs; lat/lon in EPSG:4326 and x/y in EPSG:32636, metres)
* `value_points.csv`, `value_points.gpkg`, `value_points.geojson`, `value_points_shp/` (the same points)
* `data_dictionary.md`
* `features_grid.parquet`
* optional: `study_area.geojson`, `mahalleler.geojson`

Until `regression_dataset.csv` and `features_grid.*` exist, the code uses the
synthetic test sample and the app shows DEMO MODE.
