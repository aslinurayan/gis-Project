"""
Model definitions, hyper-parameter search spaces, evaluation and the
``ModelBundle`` that stores a trained model together with everything needed
to use it (feature schema, target transform, metrics, version).
"""
from __future__ import annotations

import warnings
from dataclasses import dataclass, field
from datetime import datetime, timezone

import numpy as np
import pandas as pd
from scipy.stats import loguniform, randint, uniform
from sklearn.base import clone
from sklearn.ensemble import ExtraTreesRegressor, RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import RandomizedSearchCV

from . import config as C
from .data_io import FeatureSchema, make_matrix

warnings.filterwarnings("ignore", message=".*does not have valid feature names.*")

MODEL_LABELS = {
    "random_forest": "Random Forest",
    "extra_trees": "Extra Trees",
    "xgboost": "XGBoost",
    "lightgbm": "LightGBM",
}


def make_estimator(name: str, **params):
    """Create an estimator with sensible defaults (the untuned baseline)."""
    rs = C.RANDOM_STATE
    if name == "random_forest":
        base = dict(n_estimators=500, max_features=0.5, min_samples_leaf=2, n_jobs=1, random_state=rs)
        return RandomForestRegressor(**{**base, **params})
    if name == "extra_trees":
        base = dict(n_estimators=500, max_features=0.7, min_samples_leaf=2, n_jobs=1, random_state=rs)
        return ExtraTreesRegressor(**{**base, **params})
    if name == "xgboost":
        from xgboost import XGBRegressor
        base = dict(n_estimators=500, learning_rate=0.05, max_depth=5, subsample=0.8,
                    colsample_bytree=0.8, n_jobs=1, random_state=rs, tree_method="hist")
        return XGBRegressor(**{**base, **params})
    if name == "lightgbm":
        from lightgbm import LGBMRegressor
        base = dict(n_estimators=500, learning_rate=0.05, num_leaves=15, min_child_samples=10,
                    subsample=0.8, subsample_freq=1, colsample_bytree=0.8, n_jobs=1,
                    random_state=rs, verbose=-1)
        return LGBMRegressor(**{**base, **params})
    raise ValueError(f"Unknown model: {name}")


# Random-search spaces. They are kept moderate because a few hundred listings
# cannot support very deep trees; regularisation matters more than size.
SEARCH_SPACES = {
    "random_forest": {
        "n_estimators": randint(200, 900),
        "max_depth": [None, 6, 10, 14, 20],
        "min_samples_leaf": randint(1, 10),
        "max_features": [0.3, 0.5, 0.7, 1.0, "sqrt"],
    },
    "extra_trees": {
        "n_estimators": randint(200, 900),
        "max_depth": [None, 6, 10, 14, 20],
        "min_samples_leaf": randint(1, 10),
        "max_features": [0.3, 0.5, 0.7, 1.0],
    },
    "xgboost": {
        "n_estimators": randint(150, 1000),
        "learning_rate": loguniform(0.01, 0.2),
        "max_depth": randint(2, 8),
        "min_child_weight": randint(1, 10),
        "subsample": uniform(0.6, 0.4),
        "colsample_bytree": uniform(0.5, 0.5),
        "reg_lambda": loguniform(0.1, 20),
        "reg_alpha": [0.0, 0.01, 0.1, 1.0],
    },
    "lightgbm": {
        "n_estimators": randint(150, 1000),
        "learning_rate": loguniform(0.01, 0.2),
        "num_leaves": randint(4, 48),
        "max_depth": [-1, 3, 5, 7],
        "min_child_samples": randint(5, 40),
        "subsample": uniform(0.6, 0.4),
        "colsample_bytree": uniform(0.5, 0.5),
        "reg_lambda": loguniform(0.1, 20),
    },
}


# ---------------------------------------------------------------------------
# Target transform and metrics
# ---------------------------------------------------------------------------
def to_target(y_tl):
    return np.log(np.asarray(y_tl, dtype=float)) if C.LOG_TARGET else np.asarray(y_tl, dtype=float)


def from_target(y_t, smearing: float = 1.0):
    return np.exp(np.asarray(y_t, dtype=float)) * smearing if C.LOG_TARGET else np.asarray(y_t, dtype=float)


def metrics_tl(y_true_tl, y_pred_tl) -> dict:
    y_true_tl = np.asarray(y_true_tl, float)
    y_pred_tl = np.asarray(y_pred_tl, float)
    return {
        "R2": r2_score(y_true_tl, y_pred_tl),
        "RMSE_TL_m2": float(np.sqrt(mean_squared_error(y_true_tl, y_pred_tl))),
        "MAE_TL_m2": mean_absolute_error(y_true_tl, y_pred_tl),
        "MAPE_pct": float(np.mean(np.abs(y_pred_tl - y_true_tl) / y_true_tl) * 100),
        "R2_log": r2_score(np.log(y_true_tl), np.log(np.clip(y_pred_tl, 1e-6, None))),
    }


def neg_rmse_tl_scorer(estimator, X, y_t):
    """Scorer for the hyper-parameter search: -RMSE in TL/m²."""
    pred = from_target(estimator.predict(X))
    return -float(np.sqrt(mean_squared_error(from_target(y_t), pred)))


def out_of_fold(estimator, X: pd.DataFrame, y_t: np.ndarray, folds) -> np.ndarray:
    """Out-of-fold predictions (in the transformed target scale)."""
    oof = np.full(len(y_t), np.nan)
    for tr, te in folds:
        m = clone(estimator)
        m.fit(X.iloc[tr], y_t[tr])
        oof[te] = m.predict(X.iloc[te])
    return oof


def tune(name: str, X: pd.DataFrame, y_t: np.ndarray, folds, n_iter: int = C.TUNING_ITERATIONS,
         n_jobs: int = -1):
    """Random search over SEARCH_SPACES[name] scored with spatial block CV."""
    search = RandomizedSearchCV(
        make_estimator(name), SEARCH_SPACES[name], n_iter=n_iter, scoring=neg_rmse_tl_scorer,
        cv=folds, random_state=C.RANDOM_STATE, n_jobs=n_jobs, refit=False, error_score="raise",
    )
    search.fit(X, y_t)
    trials = pd.DataFrame(search.cv_results_)
    keep = ["params", "mean_test_score", "std_test_score", "rank_test_score", "mean_fit_time"]
    trials = trials[keep].copy()
    trials["RMSE_TL_m2"] = -trials["mean_test_score"]
    trials["model"] = name
    return search.best_params_, trials.drop(columns="mean_test_score").sort_values("rank_test_score")


# ---------------------------------------------------------------------------
# Model bundle
# ---------------------------------------------------------------------------
@dataclass
class ModelBundle:
    model_name: str
    estimator: object
    params: dict
    schema: dict
    smearing: float = 1.0
    log_target: bool = C.LOG_TARGET
    version: str = "v0"
    trained_at: str = field(default_factory=lambda: datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"))
    n_train: int = 0
    data_mode: str = "unknown"
    metrics: dict = field(default_factory=dict)
    notes: str = ""

    @property
    def feature_schema(self) -> FeatureSchema:
        return FeatureSchema.from_dict(self.schema)

    def matrix(self, df: pd.DataFrame) -> pd.DataFrame:
        return make_matrix(df, self.feature_schema)

    def predict_tl(self, df: pd.DataFrame) -> np.ndarray:
        """Predicted unit value in TL/m² for every row of ``df``."""
        X = self.matrix(df)
        y_t = self.estimator.predict(X)
        return from_target(y_t, self.smearing) if self.log_target else np.asarray(y_t, float)

    @property
    def label(self) -> str:
        return MODEL_LABELS.get(self.model_name, self.model_name)


def smearing_factor(y_t_true, y_t_pred) -> float:
    """Duan (1983) smearing estimate to remove the bias of exp(log-prediction)."""
    if not C.LOG_TARGET:
        return 1.0
    resid = np.asarray(y_t_true) - np.asarray(y_t_pred)
    return float(np.mean(np.exp(resid)))
