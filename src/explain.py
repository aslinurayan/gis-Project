"""
Explain the best model with SHAP (SHapley Additive exPlanations).

SHAP splits each prediction into a contribution per feature (Lundberg & Lee,
2017; TreeSHAP: Lundberg et al., 2020, Nature Machine Intelligence 2: 56-67).
Because the models are trained on log(TL/m²), a SHAP value of +0.10 means the
feature raises the predicted unit price by about exp(0.10) - 1 = 10.5 %.

Outputs (outputs/shap/):
    shap_summary_beeswarm.png   direction and size of each feature's effect
    shap_importance_bar.png     mean |SHAP| per feature (global importance)
    shap_dependence_<f>.png     effect of the top features along their values
    shap_waterfall_example.png  breakdown of one listing's prediction
    shap_importance.csv         mean |SHAP| table (also in percent effect)

Usage:
    python -m src.explain [--version v1]
"""
from __future__ import annotations

import argparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from . import config as C
from . import registry
from .data_io import dataset_paths, load_regression_dataset


def _pretty(col: str) -> str:
    return col.replace("__", " = ").replace("_", " ")


def explain(bundle, df: pd.DataFrame, out_dir=None, top_n: int = 4, max_rows: int = 2000) -> pd.DataFrame:
    import shap
    out_dir = out_dir or (C.OUTPUTS_DIR / "shap")
    out_dir.mkdir(parents=True, exist_ok=True)
    X = bundle.matrix(df)
    if len(X) > max_rows:
        X = X.sample(max_rows, random_state=C.RANDOM_STATE)
    X_named = X.rename(columns=_pretty)

    explainer = shap.TreeExplainer(bundle.estimator)
    sv = explainer(X)
    sv.feature_names = list(X_named.columns)

    plt.figure()
    shap.plots.beeswarm(sv, max_display=20, show=False)
    plt.title(f"SHAP summary ({bundle.label}, effect on log TL/m²)", fontsize=10)
    plt.tight_layout(); plt.savefig(out_dir / "shap_summary_beeswarm.png", dpi=150, bbox_inches="tight"); plt.close("all")

    plt.figure()
    shap.plots.bar(sv, max_display=20, show=False)
    plt.title(f"Mean |SHAP| ({bundle.label})", fontsize=10)
    plt.tight_layout(); plt.savefig(out_dir / "shap_importance_bar.png", dpi=150, bbox_inches="tight"); plt.close("all")

    mean_abs = np.abs(sv.values).mean(axis=0)
    imp = pd.DataFrame({"feature": X.columns, "mean_abs_shap": mean_abs})
    imp["approx_effect_pct"] = (np.exp(imp["mean_abs_shap"]) - 1) * 100 if bundle.log_target else np.nan
    imp = imp.sort_values("mean_abs_shap", ascending=False).reset_index(drop=True)
    imp.to_csv(out_dir / "shap_importance.csv", index=False)

    for f in imp["feature"].head(top_n):
        j = list(X.columns).index(f)
        plt.figure()
        shap.plots.scatter(sv[:, j], color=sv, show=False)
        plt.title(f"SHAP dependence: {_pretty(f)}", fontsize=10)
        plt.tight_layout()
        plt.savefig(out_dir / f"shap_dependence_{f}.png", dpi=150, bbox_inches="tight")
        plt.close("all")

    # Waterfall for the listing closest to the median prediction.
    pred = sv.values.sum(axis=1) + sv.base_values
    i = int(np.argmin(np.abs(pred - np.median(pred))))
    plt.figure()
    shap.plots.waterfall(sv[i], max_display=12, show=False)
    plt.title("Example: contribution of each feature to one prediction", fontsize=10)
    plt.tight_layout(); plt.savefig(out_dir / "shap_waterfall_example.png", dpi=150, bbox_inches="tight"); plt.close("all")
    return imp


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", default=None, help="model version (default: current)")
    args = ap.parse_args()
    bundle = registry.load(args.version)
    if bundle is None:
        raise SystemExit("No trained model found. Run `python -m src.train_models` first.")
    df = load_regression_dataset(dataset_paths()["regression"])
    imp = explain(bundle, df)
    print(f"SHAP for {bundle.label} {bundle.version}. Top features:")
    print(imp.head(10).to_string(index=False))


if __name__ == "__main__":
    main()
