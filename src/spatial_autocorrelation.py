"""
Spatial autocorrelation of land prices: Global Moran's I and LISA.

Global Moran's I tests whether similar unit prices (TL/m²) are found near
each other more than by chance. LISA (Local Indicators of Spatial
Association, Anselin 1995) shows where: High-High hot spots, Low-Low cold
spots and the High-Low / Low-High spatial outliers.

* Variable: log(unit_tl_m2). Unit prices are strongly right-skewed (a few
  serviced plots are worth 50 times more than farmland), and Moran's I is
  sensitive to such extremes, so the log is used; the raw value is reported too.
* Spatial weights: k-nearest neighbours (k = 8, row-standardised). Listings
  are irregularly spaced (dense in İncek/Bahçelievler, sparse in the south),
  so k-NN gives every listing the same number of neighbours. k = 5 and
  k = 12 are reported as a sensitivity check.
* Inference: 999 conditional random permutations; LISA clusters at
  pseudo p < 0.05.

Outputs (outputs/spatial_autocorrelation/):
    moran_global.json, moran_global.md   Global Moran's I table
    lisa_results.csv                     local I, z, p and cluster of every listing
    lisa_clusters.gpkg / .geojson        the same as points
    moran_scatterplot.png, lisa_cluster_map.png, lisa_significance_map.png

Usage:
    python -m src.spatial_autocorrelation
"""
from __future__ import annotations

import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from . import config as C
from .data_io import dataset_paths, load_boundary, load_regression_dataset

OUT = C.OUTPUTS_DIR / "spatial_autocorrelation"
LISA_LABELS = {0: "Not significant", 1: "High-High", 2: "Low-High", 3: "Low-Low", 4: "High-Low"}
LISA_COLORS = {"Not significant": "#d9d9d9", "High-High": "#d7191c", "Low-High": "#abd9e9",
               "Low-Low": "#2c7bb6", "High-Low": "#fdae61"}


def knn_weights(x, y, k):
    from libpysal.weights import KNN
    w = KNN.from_array(np.c_[x, y], k=k)
    w.transform = "r"
    return w


def global_moran(values, w, permutations=999):
    from esda.moran import Moran
    m = Moran(values, w, permutations=permutations)
    return {"I": float(m.I), "expected_I": float(m.EI), "z_norm": float(m.z_norm),
            "p_norm": float(m.p_norm), "z_sim": float(m.z_sim), "p_sim": float(m.p_sim)}


def run(df: pd.DataFrame, out_dir=OUT, boundary=None, seed: int = C.RANDOM_STATE) -> dict:
    from esda.moran import Moran_Local
    out_dir.mkdir(parents=True, exist_ok=True)
    np.random.seed(seed)
    x, y = df[C.COL_X].to_numpy(), df[C.COL_Y].to_numpy()
    logp = np.log(df[C.COL_TARGET].to_numpy(float))
    raw = df[C.COL_TARGET].to_numpy(float)

    rows = []
    for k in (5, 8, 12):
        w = knn_weights(x, y, k)
        for name, v in (("log(unit_tl_m2)", logp), ("unit_tl_m2", raw)):
            r = global_moran(v, w)
            rows.append({"variable": name, "weights": f"kNN k={k}, row-standardised", **r})
    table = pd.DataFrame(rows)
    main = table[(table["variable"] == "log(unit_tl_m2)") & table["weights"].str.startswith("kNN k=8")].iloc[0]

    w8 = knn_weights(x, y, 8)
    lisa = Moran_Local(logp, w8, permutations=999, seed=seed)
    sig = lisa.p_sim < 0.05
    cluster = np.where(sig, lisa.q, 0)
    res = pd.DataFrame({
        "point_id": df["point_id"].to_numpy() if "point_id" in df.columns else np.arange(len(df)),
        C.COL_LAT: df[C.COL_LAT].to_numpy(), C.COL_LON: df[C.COL_LON].to_numpy(),
        "neighbourhood": df.get("neighbourhood", pd.Series([""] * len(df))).to_numpy(),
        C.COL_TARGET: raw, "log_unit_tl_m2": logp,
        "local_I": lisa.Is, "z_sim": lisa.z_sim, "p_sim": lisa.p_sim,
        "quadrant": lisa.q, "cluster": [LISA_LABELS[int(c)] for c in cluster],
    })
    res.to_csv(out_dir / "lisa_results.csv", index=False)
    import geopandas as gpd
    gdf = gpd.GeoDataFrame(res, geometry=gpd.points_from_xy(res[C.COL_LON], res[C.COL_LAT]), crs=C.CRS_GEOGRAPHIC)
    gdf.to_file(out_dir / "lisa_clusters.gpkg", layer="lisa_clusters", driver="GPKG")
    gdf.to_file(out_dir / "lisa_clusters.geojson", driver="GeoJSON")

    counts = res["cluster"].value_counts().reindex(list(LISA_COLORS), fill_value=0)
    top_hh = (res[res["cluster"] == "High-High"]["neighbourhood"].value_counts().head(5).to_dict())
    top_ll = (res[res["cluster"] == "Low-Low"]["neighbourhood"].value_counts().head(5).to_dict())
    summary = {
        "n": int(len(df)),
        "main_result": {"variable": "log(unit_tl_m2)", "weights": "kNN k=8, row-standardised",
                        "I": main["I"], "expected_I": main["expected_I"], "z_sim": main["z_sim"],
                        "p_sim": main["p_sim"]},
        "interpretation": _interpret(main),
        "lisa_cluster_counts": {k: int(v) for k, v in counts.items()},
        "lisa_high_high_neighbourhoods": top_hh,
        "lisa_low_low_neighbourhoods": top_ll,
        "sensitivity": table.to_dict(orient="records"),
    }
    (out_dir / "moran_global.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    md = table.copy()
    for c in ("I", "expected_I", "z_norm", "z_sim"):
        md[c] = md[c].map(lambda v: f"{v:.3f}")
    for c in ("p_norm", "p_sim"):
        md[c] = md[c].map(lambda v: f"{v:.4f}")
    head = "| " + " | ".join(md.columns) + " |\n|" + "---|" * len(md.columns) + "\n"
    body = "\n".join("| " + " | ".join(map(str, r)) + " |" for r in md.to_numpy())
    (out_dir / "moran_global.md").write_text(
        f"# Global Moran's I (n = {len(df)})\n\n{head}{body}\n\n{summary['interpretation']}\n\n"
        "LISA clusters (k = 8, p < 0.05): "
        + ", ".join(f"{k} {v}" for k, v in summary["lisa_cluster_counts"].items()) + "\n",
        encoding="utf-8")

    _figures(out_dir, res, w8, logp, main, boundary)
    return summary


def _interpret(main) -> str:
    if main["p_sim"] >= 0.05:
        return (f"Moran's I = {main['I']:.3f} (pseudo p = {main['p_sim']:.3f}): no significant spatial "
                "autocorrelation of log unit prices.")
    kind = "positive (clustered)" if main["I"] > 0 else "negative (dispersed)"
    return (f"Moran's I = {main['I']:.3f} against an expected {main['expected_I']:.3f} under spatial randomness "
            f"(z = {main['z_sim']:.2f}, pseudo p = {main['p_sim']:.3f}, 999 permutations): significant {kind} "
            "spatial autocorrelation. Listings with high (low) unit prices tend to be near other listings with "
            "high (low) unit prices, so location features are needed and random K-fold validation would be "
            "optimistic; this is why the models are validated with spatial block cross-validation.")


def _figures(out_dir, res, w, logp, main, boundary):
    from libpysal.weights import lag_spatial
    z = (logp - logp.mean()) / logp.std()
    lag = lag_spatial(w, z)
    fig, ax = plt.subplots(figsize=(5.5, 5.5))
    colors = res["cluster"].map(LISA_COLORS)
    ax.scatter(z, lag, c=colors, s=16, edgecolor="k", linewidth=0.2)
    b = np.polyfit(z, lag, 1)
    xs = np.linspace(z.min(), z.max(), 50)
    ax.plot(xs, b[0] * xs + b[1], "k-", lw=1)
    ax.axhline(0, color="grey", lw=0.6); ax.axvline(0, color="grey", lw=0.6)
    ax.set_xlabel("log unit price (standardised)"); ax.set_ylabel("Spatial lag (mean of 8 nearest listings)")
    ax.set_title(f"Moran scatterplot: I = {main['I']:.3f}, pseudo p = {main['p_sim']:.3f}")
    plt.tight_layout(); plt.savefig(out_dir / "moran_scatterplot.png", dpi=150); plt.close(fig)

    for fname, col, title in (("lisa_cluster_map.png", "cluster", "LISA clusters of log unit price (k = 8, p < 0.05)"),
                              ("lisa_significance_map.png", "p_sim", "LISA pseudo p-values")):
        fig, ax = plt.subplots(figsize=(7, 7))
        if boundary is not None:
            boundary.to_crs(C.CRS_GEOGRAPHIC).boundary.plot(ax=ax, color="#555", lw=0.8)
        if col == "cluster":
            for lab, color in LISA_COLORS.items():
                s = res[res["cluster"] == lab]
                ax.scatter(s[C.COL_LON], s[C.COL_LAT], c=color, s=22 if lab != "Not significant" else 10,
                           edgecolor="k", linewidth=0.2, label=f"{lab} ({len(s)})")
            ax.legend(loc="lower left", fontsize=8)
        else:
            sc = ax.scatter(res[C.COL_LON], res[C.COL_LAT], c=res["p_sim"].clip(0, 0.2), cmap="viridis_r", s=14)
            plt.colorbar(sc, ax=ax, shrink=0.7, label="pseudo p (clipped at 0.2)")
        ax.set_title(title, fontsize=10); ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude")
        ax.set_aspect(1 / np.cos(np.radians(res[C.COL_LAT].mean())))
        plt.tight_layout(); plt.savefig(out_dir / fname, dpi=150); plt.close(fig)


def main():
    paths = dataset_paths()
    if paths["mode"] != "real":
        print("WARNING: real data not found; running on the SYNTHETIC sample.")
    df = load_regression_dataset(paths["regression"])
    summary = run(df, boundary=load_boundary(paths["boundary"]))
    print(json.dumps({k: summary[k] for k in ("n", "main_result", "interpretation", "lisa_cluster_counts")},
                     indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
