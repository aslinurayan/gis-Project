| model | parameters | CV_R2 | CV_RMSE_TL_m2 | CV_MAE_TL_m2 | CV_MAPE_pct | CV_R2_log | Test_R2 | Test_R2_log | Test_RMSE_TL_m2 | note |
|---|---|---|---|---|---|---|---|---|---|---|
| Random Forest | default | 0.429 | 10,781 | 3,788 | 61 | 0.765 |  |  |  | baseline (default parameters) |
| Random Forest | tuned | 0.443 | 10,646 | 3,737 | 59 | 0.768 | 0.381 | 0.591 | 4,011 | best of random search |
| Extra Trees | default | 0.431 | 10,762 | 3,815 | 66 | 0.738 |  |  |  | baseline (default parameters) |
| Extra Trees | tuned | 0.431 | 10,757 | 3,778 | 69 | 0.742 | 0.214 | 0.618 | 4,519 | best of random search |
| XGBoost | default | 0.445 | 10,624 | 3,963 | 67 | 0.751 |  |  |  | baseline (default parameters) |
| XGBoost | tuned | 0.530 | 9,778 | 3,521 | 64 | 0.749 | -0.671 | 0.644 | 6,589 | best of random search |
| LightGBM | default | 0.499 | 10,098 | 3,597 | 63 | 0.764 |  |  |  | baseline (default parameters) |
| LightGBM | tuned | 0.515 | 9,935 | 3,573 | 66 | 0.744 | 0.294 | 0.683 | 4,282 | best of random search |
