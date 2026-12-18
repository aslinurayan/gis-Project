# data/processed

Put the dataset files from the data and feature pipeline here
(see [docs/data_contract.md](../../docs/data_contract.md)):

* `regression_dataset.csv` (no listing ids or URLs)
* `value_points.gpkg`
* `data_dictionary.md`
* `features_grid.parquet`
* optional: `study_area.geojson`, `mahalleler.geojson`

Until `regression_dataset.csv` and `features_grid.*` exist, the code uses the
synthetic test sample and the app shows DEMO MODE.
