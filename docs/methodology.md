# Methodology (modelling, value map and web application)

This section can be adapted for the report. Numbers in brackets must be
filled in from `outputs/` after training on the real listings.

## 1. Target variable

The target is the unit asking price `unit_tl_m2 = price_tl / area_m2`.
Land prices are strongly right-skewed, so the models are trained on
`log(unit_tl_m2)`. Predictions are transformed back with Duan's smearing
estimator, `ŷ = exp(f(x)) · mean(exp(residuals))`, which corrects the
downward bias of a plain `exp()` back-transform (Duan, 1983). All reported
errors (RMSE, MAE, MAPE) are in TL/m².

## 2. Features

* **Parcel (ad-detail) features:** area, KAKS (emsal), gabari, zoning, title
  deed type and seller type. Categories are one-hot encoded. Missing KAKS or
  gabari values are set to −1, which tree models treat as a separate
  "not stated" group.
* **Location features:** the ≥ 15 remote-sensing and accessibility features
  prepared in the data pipeline (Sentinel-2 indices, night lights, elevation
  and slope, built-up share, distances to the centre, roads, transit, schools,
  hospitals, parks and water). They are read from the same 30 m grid that the
  value map is predicted on, so training and mapping use identical
  definitions.

### 2.1 Feature pipeline (`src/build_features.py`)

* **Reference distances** are straight-line distances in UTM 36N to Kızılay
  (Ankara centre), Gölbaşı town centre, Lake Mogan and Lake Eymir. With the
  OpenStreetMap lake polygons the lake distances are measured to the
  shoreline.
* **OpenStreetMap distances** (main roads, secondary roads, schools, health
  facilities, parks, public-transport stops, shops, residential and
  industrial/commercial land use) are computed offline from the layers saved
  by `src/fetch_osm.py`: lines and polygon outlines are densified every 10 m
  and the nearest vertex is found with a k-d tree; points inside a polygon
  get 0.
* **Remote-sensing features** come from one 30 m GeoTIFF exported by the
  Earth Engine script (`scripts/gee/golbasi_features.js`). Each listing and
  each grid cell takes the mean of the surrounding 3 × 3 cells (a 90 m
  window), which smooths the location error of listing pins (usually tens of
  metres) and pixel noise.
* The grid is built from the cells of that GeoTIFF inside the Gölbaşı
  boundary (FAO GAUL level 2), so the value map, the app and the training
  data share the same 30 m cells.

### 2.2 Spatial autocorrelation (`src/spatial_autocorrelation.py`)

Global Moran's I is computed on log unit price with row-standardised
k-nearest-neighbour weights (k = 8; k = 5 and 12 as a sensitivity check) and
999 permutations. Local Moran's I (LISA; Anselin, 1995) with the same weights
classifies each listing as High-High, Low-Low, High-Low, Low-High or not
significant (pseudo p < 0.05). A strong positive Moran's I is the reason the
models are validated with spatial blocks (section 4) and the reason the
residual Moran's I of the final model is checked (step 7).

## 3. Models

Four tree-based ensemble regressors are compared:

| Model | Library | Why |
|---|---|---|
| Random Forest | scikit-learn | Robust baseline for hedonic price models (Breiman, 2001) |
| Extra Trees | scikit-learn | Lower variance with small samples (Geurts et al., 2006) |
| XGBoost | xgboost | Regularised gradient boosting (Chen & Guestrin, 2016) |
| LightGBM | lightgbm | Fast histogram-based boosting (Ke et al., 2017) |

## 4. Validation design

Listings that are close together share location effects, so a random K-fold
split lets the model "see" neighbours of every test point and overstates
accuracy (Roberts et al., 2017; Ploton et al., 2020).

1. Listings are projected to UTM 36N and grouped into **2 km × 2 km spatial
   blocks**.
2. **20 % of the blocks** are held out as a final test set that is never used
   for tuning or model selection.
3. On the remaining blocks, **5-fold spatial block cross-validation**
   (blocks shuffled, then `GroupKFold`) is used for tuning and model
   comparison. If there are too few blocks for 5 folds, the block size is
   reduced automatically.
4. **Hyperparameter tuning:** a random search (`RandomizedSearchCV`,
   20 trials per model) scored by RMSE in TL/m² on the spatial folds. The
   default parameters are evaluated on the same folds, and if the search does
   not beat them, the defaults are kept and this is noted in the table.
5. **Model selection:** the model with the lowest spatial-CV RMSE.
6. For comparison, the selected model is also evaluated with random 5-fold CV,
   to show how much a non-spatial split overstates accuracy.
7. **Residual Moran's I** (k = 8 nearest neighbours) on the out-of-fold
   residuals checks whether spatial structure is left unexplained.
8. The selected model is refitted on all listings and saved as a versioned
   model file with its metrics.

Outputs: `outputs/model_comparison.csv` (CV R², RMSE, MAE, MAPE and test-block
R², RMSE for every model, default and tuned parameters),
`outputs/tuning_trials.csv`, `outputs/training_summary.json` and the figures in
`outputs/figures/`.

## 5. Explainability (SHAP)

`shap.TreeExplainer` (Lundberg & Lee, 2017; Lundberg et al., 2020) computes
the contribution of every feature to every prediction of the selected model.
The report can use the beeswarm summary (global importance and direction),
the bar chart of mean |SHAP|, dependence plots for the top four features and
a waterfall plot for one parcel. Because the target is logged, a SHAP value
of 0.10 means roughly a 10 % higher unit price (`approx_effect_pct` in
`shap_importance.csv`).

## 6. Value map and price index

The selected model predicts, in every 30 m grid cell, the value of the same
**reference parcel** (500 m², KAKS 0.30, gabari 6.5 m, residential zoning,
separate title, sold by the owner). Holding the parcel fixed means the map
shows how location alone changes value. The **price index** is
`100 × cell value / median cell value`, so the median cell is 100, a cell of
130 is 30 % above the district median, and so on. Classes: < 70, 70–90,
90–110, 110–130, 130–160, > 160. Neighbourhood (mahalle) indices are the
median of their cells. Outputs are GeoTIFFs (UTM 36N, 30 m), PNG maps, a
grid table and neighbourhood tables.

## 7. Web application

* **Click-to-predict:** the clicked point's features are read from the
  nearest grid cell (a KD-tree lookup), combined with the parcel details the
  user enters, and passed to the saved model.
* **Fair-price check:** for an existing listing, its out-of-fold prediction
  from spatial CV is used, so a listing is never judged by a model that was
  trained on it. Asking price within ±15 % of the prediction is "Fair".
* **Scenarios:** a new facility changes the relevant distance feature to
  `min(old distance, distance to the new point)` only in the affected cells,
  which are then predicted again; KAKS and zoning scenarios change the parcel
  inputs.
* **Upload and update:** uploaded listings are validated, their location
  features are taken from the grid, the model is retrained with the same
  model type and tuned parameters, and spatial-CV metrics before and after
  are shown. Every retrained model is saved as a new version and any earlier
  version can be made current again.
* The app reads only local files; it makes no Google Earth Engine or Google
  Maps calls at runtime. The basemap tiles are optional and can be switched
  off.

## 8. Limitations

* Asking prices are not transaction prices and usually exceed them.
* About 300 listings is a small sample for 15+ features; spatial CV and the
  held-out test blocks show how far the model can be trusted away from the
  listings.
* Listing coordinates are approximate when the ad shows only the
  neighbourhood.
* The map assumes a single reference parcel; real parcels differ in zoning
  and building rights.

## References

* Breiman, L. (2001). Random forests. *Machine Learning*, 45(1), 5–32.
* Chen, T., & Guestrin, C. (2016). XGBoost: A scalable tree boosting system. *Proc. KDD*, 785–794.
* Duan, N. (1983). Smearing estimate: A nonparametric retransformation method. *JASA*, 78(383), 605–610.
* Geurts, P., Ernst, D., & Wehenkel, L. (2006). Extremely randomized trees. *Machine Learning*, 63(1), 3–42.
* Ke, G., et al. (2017). LightGBM: A highly efficient gradient boosting decision tree. *NeurIPS 30*.
* Lundberg, S. M., & Lee, S.-I. (2017). A unified approach to interpreting model predictions. *NeurIPS 30*.
* Lundberg, S. M., et al. (2020). From local explanations to global understanding with explainable AI for trees. *Nature Machine Intelligence*, 2, 56–67.
* Ploton, P., et al. (2020). Spatial validation reveals poor predictive performance of large-scale ecological mapping models. *Nature Communications*, 11, 4540.
* Roberts, D. R., et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography*, 40(8), 913–929.
* Valavi, R., Elith, J., Lahoz-Monfort, J. J., & Guillera-Arroita, G. (2019). blockCV: An R package for generating spatially or environmentally separated folds. *Methods in Ecology and Evolution*, 10(2), 225–232.
* Anselin, L. (1995). Local indicators of spatial association — LISA. *Geographical Analysis*, 27(2), 93–115.
