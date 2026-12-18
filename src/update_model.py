"""
Update (retrain) the model with new listings uploaded through the web app.

The current model's type and tuned hyper-parameters are kept, the model is
refitted on the old + new listings, evaluated with the same spatial block CV,
and saved as a new version. The before/after report contains:

* the spatial-CV metrics of the current model (as stored when it was trained);
* the error of the current model on the new listings (data it has not seen);
* the spatial-CV metrics of the updated model on the combined data.
"""
from __future__ import annotations

import pandas as pd

from . import config as C
from . import registry
from .data_io import add_projected_xy, build_schema, make_matrix
from .models import (ModelBundle, from_target, make_estimator, metrics_tl, out_of_fold, smearing_factor,
                     to_target)
from .spatial_cv import spatial_folds


def combine(base: pd.DataFrame, new: pd.DataFrame) -> pd.DataFrame:
    new = new.copy()
    if C.COL_X not in new.columns:
        new = add_projected_xy(new)
    new["source"] = "upload"
    base = base.copy()
    if "source" not in base.columns:
        base["source"] = "original"
    return pd.concat([base, new], ignore_index=True, sort=False)


def retrain(current: ModelBundle, base_df: pd.DataFrame, new_df: pd.DataFrame, grid_head=None,
            save: bool = True) -> tuple[ModelBundle, dict]:
    combined = combine(base_df, new_df)
    combined = combined.dropna(subset=[C.COL_TARGET, C.COL_X, C.COL_Y]).reset_index(drop=True)

    report = {"n_before": int(len(base_df)), "n_new": int(len(new_df)), "n_after": int(len(combined))}
    report["before_spatial_cv"] = current.metrics.get("spatial_cv", {})
    new_rows = new_df.dropna(subset=[C.COL_TARGET])
    if len(new_rows) >= 2:
        report["current_model_on_new_listings"] = metrics_tl(new_rows[C.COL_TARGET], current.predict_tl(new_rows))

    schema = build_schema(combined, grid_head)
    # keep the original feature set so the grid and the app keep working
    old = current.feature_schema
    schema.spatial = [c for c in old.spatial if c in combined.columns]
    X = make_matrix(combined, schema)
    y_t = to_target(combined[C.COL_TARGET].to_numpy(float))
    folds, block = spatial_folds(combined[C.COL_X].to_numpy(), combined[C.COL_Y].to_numpy())
    est = make_estimator(current.model_name, **current.params)
    oof = out_of_fold(est, X, y_t, folds)
    after = metrics_tl(from_target(y_t), from_target(oof))
    report["after_spatial_cv"] = after

    final = make_estimator(current.model_name, **current.params).fit(X, y_t)
    bundle = ModelBundle(
        model_name=current.model_name, estimator=final, params=current.params, schema=schema.to_dict(),
        smearing=smearing_factor(y_t, oof), n_train=len(combined), data_mode=current.data_mode,
        metrics={"spatial_cv": after, "cv_block_size_m": block, "n_folds": len(folds),
                 "previous_version": current.version},
        notes=f"Retrained from {current.version} with {len(new_df)} uploaded listing(s).",
    )
    bundle.version = registry.next_version()
    if save:
        registry.save(bundle)
    report["new_version"] = bundle.version
    report["previous_version"] = current.version
    return bundle, report


def before_after_table(report: dict) -> pd.DataFrame:
    rows = []
    for label, key in (("Current model, spatial CV (old data)", "before_spatial_cv"),
                       ("Current model on the new listings", "current_model_on_new_listings"),
                       ("Updated model, spatial CV (old + new data)", "after_spatial_cv")):
        m = report.get(key)
        if m:
            rows.append({"evaluation": label, "R²": round(m["R2"], 3), "RMSE (TL/m²)": round(m["RMSE_TL_m2"]),
                         "MAE (TL/m²)": round(m["MAE_TL_m2"]), "MAPE (%)": round(m["MAPE_pct"], 1)})
    return pd.DataFrame(rows)
