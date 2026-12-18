# Dictionary of model and map outputs

| File | Content |
|---|---|
| `outputs/model_comparison.csv` / `.md` | One row per model: default and tuned parameters, spatial-CV R², RMSE, MAE, MAPE (TL/m²), held-out test-block R² and RMSE, note |
| `outputs/tuning_trials.csv` | Every random-search trial: model, parameters, mean CV RMSE |
| `outputs/cv_predictions_best_model.csv` | Out-of-fold prediction of the selected model for every listing (no ids or URLs) |
| `outputs/training_summary.json` | Data mode, sample sizes, best model and parameters, spatial-CV, test and random-CV metrics, residual Moran's I, block size, feature list |
| `outputs/figures/model_comparison_rmse.png` | Spatial-CV RMSE by model, default vs tuned |
| `outputs/figures/observed_vs_predicted.png` | Observed vs out-of-fold predicted TL/m² (log axes) |
| `outputs/figures/spatial_cv_folds.png` | Listings coloured by spatial fold, with test blocks |
| `outputs/figures/residual_map.png` | Out-of-fold residuals on the map |
| `outputs/shap/shap_summary_beeswarm.png` | SHAP beeswarm (global importance and direction) |
| `outputs/shap/shap_importance_bar.png` / `shap_importance.csv` | Mean absolute SHAP per feature and the approximate effect in % |
| `outputs/shap/shap_dependence_<feature>.png` | Dependence plots of the four most important features |
| `outputs/shap/shap_waterfall_example.png` | Explanation of one listing's prediction |
| `outputs/value_map/value_map_tl_m2.tif` | Predicted TL/m² of the reference parcel, 30 m, EPSG:32636, Float32 |
| `outputs/value_map/price_index.tif` | Price index (median cell = 100), 30 m, EPSG:32636 |
| `outputs/value_map/grid_predictions.parquet` | grid_id, lon, lat, predicted_tl_m2, price_index |
| `outputs/value_map/value_map.png`, `price_index.png` | Map figures for the report |
| `outputs/value_map/neighbourhood_index.geojson` / `.csv` | Median TL/m², number of cells and index per neighbourhood (if `mahalleler.geojson` exists) |
| `outputs/value_map/value_map_summary.json` | Model and version, reference parcel, number of cells, median and 5th/95th percentile TL/m², class shares |
| `models/model_v<N>.joblib` | Saved model bundle: estimator, feature schema, smearing factor, metrics, notes |
| `models/registry.json`, `models/current.txt` | Version list and the version the app uses |
