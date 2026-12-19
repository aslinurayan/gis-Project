"""
Train, tune and compare the land-value models with spatial block CV.

Steps
1. Load ``regression_dataset.csv`` (one row per listing, label ``unit_tl_m2``).
2. Hold out about 20 % of the spatial blocks as a final test set.
3. For every model (Random Forest, Extra Trees, XGBoost, LightGBM):
   a. evaluate the default parameters with spatial block CV (baseline);
   b. tune the hyper-parameters with a random search scored by spatial CV;
   c. evaluate the tuned model with spatial CV and on the held-out blocks.
4. Pick the best model by tuned spatial-CV RMSE (TL/m²), compare it with an
   ordinary random K-fold (to show how optimistic random CV is), check the
   spatial autocorrelation of its residuals (Moran's I), refit it on all data
   and save it as a new version in ``models/``.

Usage:
    python -m src.train_models                 # full run
    python -m src.train_models --quick         # fewer tuning trials (testing)
"""
from __future__ import annotations

import argparse
import json
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.base import clone

from . import config as C
from . import registry
from .data_io import build_schema, dataset_paths, load_features_grid, load_regression_dataset, make_matrix
from .models import (MODEL_LABELS, ModelBundle, from_target, make_estimator, metrics_tl, out_of_fold,
                     smearing_factor, to_target, tune)
from .spatial_cv import fold_table, random_folds, spatial_folds, spatial_train_test_split


def residual_morans_i(x, y, residuals, k: int = 8):
    """Global Moran's I of model residuals (k-nearest-neighbour weights).

    A value close to 0 means the model has captured the spatial pattern; a
    clearly positive value means there is spatial structure left.
    """
    try:
        from esda.moran import Moran
        from libpysal.weights import KNN
    except ImportError:
        return None
    w = KNN.from_array(np.c_[x, y], k=k)
    w.transform = "r"
    mi = Moran(np.asarray(residuals), w, permutations=999)
    return {"I": float(mi.I), "expected_I": float(mi.EI), "p_value": float(mi.p_sim), "k": k}


def run_training(df: pd.DataFrame, grid: pd.DataFrame | None = None, models=None,
                 n_iter: int = C.TUNING_ITERATIONS, out_dir=None, mode: str = "unknown",
                 log=print) -> dict:
    models = models or C.MODEL_NAMES
    out_dir = out_dir or C.OUTPUTS_DIR
    (out_dir / "figures").mkdir(parents=True, exist_ok=True)

    schema = build_schema(df, grid)
    X = make_matrix(df, schema)
    y_tl = df[C.COL_TARGET].to_numpy(float)
    y_t = to_target(y_tl)
    x, yy = df[C.COL_X].to_numpy(), df[C.COL_Y].to_numpy()
    log(f"{len(df)} listings, {X.shape[1]} model columns "
        f"({len(schema.spatial)} spatial, {len(schema.parcel_numeric)} parcel numeric, "
        f"{len(schema.categorical)} categorical).")

    tr, te, test_block = spatial_train_test_split(x, yy)
    Xtr, ytr, Xte = X.iloc[tr].reset_index(drop=True), y_t[tr], X.iloc[te].reset_index(drop=True)
    folds, block = spatial_folds(x[tr], yy[tr])
    log(f"Hold-out test: {len(te)} listings in whole blocks ({test_block:.0f} m). "
        f"Spatial CV: {len(folds)} folds, block size {block:.0f} m.")

    rows, trials_all, tuned = [], [], {}
    for name in models:
        t0 = time.time()
        base = make_estimator(name)
        oof_base = out_of_fold(base, Xtr, ytr, folds)
        m_base = metrics_tl(from_target(ytr), from_target(oof_base))
        best_params, trials = tune(name, Xtr, ytr, folds, n_iter=n_iter)
        trials_all.append(trials)
        est = make_estimator(name, **best_params)
        oof = out_of_fold(est, Xtr, ytr, folds)
        m_cv = metrics_tl(from_target(ytr), from_target(oof))
        note = "best of random search"
        if m_cv["RMSE_TL_m2"] > m_base["RMSE_TL_m2"]:
            # The search did not beat the defaults: keep the defaults.
            best_params, oof, m_cv, est = {}, oof_base, m_base, base
            note = "search did not beat defaults; defaults kept"
        fitted = clone(est).fit(Xtr, ytr)
        smear = smearing_factor(ytr, oof)
        m_test = metrics_tl(y_tl[te], from_target(fitted.predict(Xte), smear))
        tuned[name] = {"params": best_params, "oof": oof, "cv": m_cv, "test": m_test, "smearing": smear}
        for stage, m in (("default", m_base), ("tuned", m_cv)):
            rows.append({"model": MODEL_LABELS[name], "key": name, "parameters": stage,
                         "CV_R2": m["R2"], "CV_RMSE_TL_m2": m["RMSE_TL_m2"], "CV_MAE_TL_m2": m["MAE_TL_m2"],
                         "CV_MAPE_pct": m["MAPE_pct"], "CV_R2_log": m["R2_log"],
                         "Test_R2": m_test["R2"] if stage == "tuned" else np.nan,
                         "Test_R2_log": m_test["R2_log"] if stage == "tuned" else np.nan,
                         "Test_RMSE_TL_m2": m_test["RMSE_TL_m2"] if stage == "tuned" else np.nan,
                         "note": note if stage == "tuned" else "baseline (default parameters)"})
        log(f"  {MODEL_LABELS[name]:13s} default RMSE {m_base['RMSE_TL_m2']:8.0f} | tuned RMSE "
            f"{m_cv['RMSE_TL_m2']:8.0f} R² {m_cv['R2']:.3f} (log {m_cv['R2_log']:.3f}) | test R² {m_test['R2']:.3f} "
            f"(log {m_test['R2_log']:.3f}) "
            f"({time.time() - t0:.0f} s)")

    comparison = pd.DataFrame(rows)
    best_name = min(tuned, key=lambda n: tuned[n]["cv"]["RMSE_TL_m2"])
    best = tuned[best_name]
    log(f"Best model: {MODEL_LABELS[best_name]}")

    # Random K-fold for the same model and parameters: usually optimistic.
    rnd = random_folds(len(ytr))
    oof_rnd = out_of_fold(make_estimator(best_name, **best["params"]), Xtr, ytr, rnd)
    m_rnd = metrics_tl(from_target(ytr), from_target(oof_rnd))
    moran = residual_morans_i(x[tr], yy[tr], ytr - best["oof"])

    # Final model on all listings.
    final = make_estimator(best_name, **best["params"]).fit(X, y_t)
    bundle = ModelBundle(
        model_name=best_name, estimator=final, params=best["params"], schema=schema.to_dict(),
        smearing=best["smearing"], n_train=len(df), data_mode=mode,
        metrics={"spatial_cv": best["cv"], "holdout_test": best["test"], "random_cv": m_rnd,
                 "residual_morans_i": moran, "cv_block_size_m": block, "n_folds": len(folds)},
        notes="Initial training (src.train_models).",
    )

    # ---- save tables --------------------------------------------------------
    comparison.to_csv(out_dir / "model_comparison.csv", index=False)
    md = comparison.drop(columns="key").copy()
    for c in md.columns:
        if md[c].dtype.kind == "f":
            md[c] = md[c].map(lambda v: "" if pd.isna(v) else (f"{v:.3f}" if abs(v) < 10 else f"{v:,.0f}"))
    (out_dir / "model_comparison.md").write_text(_markdown_table(md), encoding="utf-8")
    pd.concat(trials_all).to_csv(out_dir / "tuning_trials.csv", index=False)
    cvt = pd.DataFrame({"lat": df[C.COL_LAT].iloc[tr].to_numpy(), "lon": df[C.COL_LON].iloc[tr].to_numpy(),
                        "observed_tl_m2": from_target(ytr), "predicted_tl_m2": from_target(best["oof"], best["smearing"]),
                        "fold": fold_table(x[tr], yy[tr], folds)["fold"].to_numpy()})
    cvt["residual_pct"] = (cvt["predicted_tl_m2"] / cvt["observed_tl_m2"] - 1) * 100
    cvt.to_csv(out_dir / "cv_predictions_best_model.csv", index=False)
    summary = {
        "data_mode": mode, "n_listings": len(df), "n_train": len(tr), "n_test": len(te),
        "best_model": MODEL_LABELS[best_name], "best_params": best["params"],
        "spatial_cv": best["cv"], "holdout_test": best["test"], "random_cv_same_model": m_rnd,
        "residual_morans_i": moran, "cv_block_size_m": block, "n_folds": len(folds),
        "feature_columns": schema.columns,
    }
    (out_dir / "training_summary.json").write_text(json.dumps(summary, indent=2, default=float), encoding="utf-8")

    _figures(out_dir / "figures", comparison, cvt, df.iloc[tr], df.iloc[te], best_name, m_rnd, best["cv"])
    return {"bundle": bundle, "comparison": comparison, "summary": summary, "X": X, "schema": schema}


def _markdown_table(df: pd.DataFrame) -> str:
    head = "| " + " | ".join(df.columns) + " |\n|" + "---|" * len(df.columns) + "\n"
    return head + "\n".join("| " + " | ".join(map(str, r)) + " |" for r in df.to_numpy()) + "\n"


def _figures(fig_dir, comparison, cvt, train_df, test_df, best_name, m_rnd, m_cv):
    # 1. model comparison
    t = comparison.pivot(index="model", columns="parameters", values="CV_RMSE_TL_m2")
    ax = t.plot.bar(figsize=(7, 4), rot=0, color=["#9aa5b1", "#2f6f9f"])
    ax.set_ylabel("Spatial-CV RMSE (TL/m²)")
    ax.set_title("Model comparison: default vs tuned parameters")
    plt.tight_layout(); plt.savefig(fig_dir / "model_comparison_rmse.png", dpi=150); plt.close()

    # 2. observed vs predicted (out-of-fold)
    fig, ax = plt.subplots(figsize=(5.5, 5.5))
    ax.scatter(cvt["observed_tl_m2"], cvt["predicted_tl_m2"], s=12, alpha=0.6, c="#2f6f9f")
    lim = [cvt[["observed_tl_m2", "predicted_tl_m2"]].min().min(), cvt[["observed_tl_m2", "predicted_tl_m2"]].max().max()]
    ax.plot(lim, lim, "k--", lw=1)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("Observed unit price (TL/m²)"); ax.set_ylabel("Predicted, out-of-fold (TL/m²)")
    ax.set_title(f"{MODEL_LABELS[best_name]}: spatial CV R² = {m_cv['R2']:.2f}\n"
                 f"(random K-fold would report R² = {m_rnd['R2']:.2f})", fontsize=10)
    plt.tight_layout(); plt.savefig(fig_dir / "observed_vs_predicted.png", dpi=150); plt.close()

    # 3. spatial folds and test blocks
    fig, ax = plt.subplots(figsize=(6, 6))
    sc = ax.scatter(cvt["lon"], cvt["lat"], c=cvt["fold"], cmap="tab10", s=12)
    ax.scatter(test_df[C.COL_LON], test_df[C.COL_LAT], marker="x", c="k", s=18, label="Hold-out test blocks")
    ax.legend(loc="lower right", fontsize=8); ax.set_title("Spatial block CV folds")
    plt.colorbar(sc, ax=ax, label="CV fold", shrink=0.7)
    ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude")
    plt.tight_layout(); plt.savefig(fig_dir / "spatial_cv_folds.png", dpi=150); plt.close()

    # 4. residual map
    fig, ax = plt.subplots(figsize=(6, 6))
    r = cvt["residual_pct"].clip(-60, 60)
    sc = ax.scatter(cvt["lon"], cvt["lat"], c=r, cmap="RdBu_r", vmin=-60, vmax=60, s=14)
    plt.colorbar(sc, ax=ax, label="Prediction error (%)", shrink=0.7)
    ax.set_title("Out-of-fold residuals (positive = over-predicted)")
    ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude")
    plt.tight_layout(); plt.savefig(fig_dir / "residual_map.png", dpi=150); plt.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quick", action="store_true", help="5 tuning trials per model (for testing)")
    ap.add_argument("--n-iter", type=int, default=C.TUNING_ITERATIONS)
    ap.add_argument("--models", nargs="+", default=C.MODEL_NAMES, choices=C.MODEL_NAMES)
    args = ap.parse_args()

    paths = dataset_paths()
    if paths["mode"] == "synthetic":
        print("WARNING: real data not found in data/processed/. Using the SYNTHETIC sample "
              "(test only, not real results).")
        if not paths["regression"].exists() or paths["grid"] is None:
            from .make_synthetic_sample import main as make_sample
            import sys
            sys.argv = [sys.argv[0]]
            make_sample()
            paths = dataset_paths()
    df = load_regression_dataset(paths["regression"])
    grid_cols = load_features_grid(paths["grid"]).head(5) if paths["grid"] else None
    result = run_training(df, grid_cols, models=args.models, n_iter=5 if args.quick else args.n_iter,
                          mode=paths["mode"])
    path = registry.save(result["bundle"])
    print(f"Saved {result['bundle'].label} as {result['bundle'].version} -> {path}")
    print((C.OUTPUTS_DIR / "model_comparison.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
