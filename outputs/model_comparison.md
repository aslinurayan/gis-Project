| model | parameters | CV_R2 | CV_RMSE_TL_m2 | CV_MAE_TL_m2 | CV_MAPE_pct | CV_R2_log | Test_R2 | Test_R2_log | Test_RMSE_TL_m2 | note |
|---|---|---|---|---|---|---|---|---|---|---|
| Random Forest | default | 0.467 | 10,412 | 3,849 | 62 | 0.769 |  |  |  | baseline (default parameters) |
| Random Forest | tuned | 0.511 | 9,974 | 3,883 | 60 | 0.775 | -0.655 | 0.508 | 6,557 | best of random search |
| Extra Trees | default | 0.405 | 10,999 | 4,193 | 80 | 0.704 |  |  |  | baseline (default parameters) |
| Extra Trees | tuned | 0.427 | 10,796 | 4,147 | 78 | 0.696 | -0.818 | 0.466 | 6,872 | best of random search |
| XGBoost | default | 0.463 | 10,449 | 4,127 | 64 | 0.746 |  |  |  | baseline (default parameters) |
| XGBoost | tuned | 0.509 | 9,997 | 3,828 | 62 | 0.763 | -0.985 | 0.498 | 7,180 | best of random search |
| LightGBM | default | 0.521 | 9,870 | 3,959 | 66 | 0.740 |  |  |  | baseline (default parameters) |
| LightGBM | tuned | 0.524 | 9,838 | 3,925 | 67 | 0.745 | -0.944 | 0.474 | 7,106 | best of random search |
