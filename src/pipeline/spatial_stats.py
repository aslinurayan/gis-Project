"""
Step 6 - spatial autocorrelation of land value: Global Moran's I and LISA.

Variable: unit_tl_m2 (TL/m²) of the listings in regression_dataset.csv.
log(unit_tl_m2) is reported as a robustness check, because unit prices are
right-skewed and a few very expensive parcels can dominate Moran's I.

Spatial weights: k nearest neighbours (k = 8) on the projected coordinates
(EPSG:32636), row-standardised. Listings are spread very unevenly (dense
near the town centre and the lake, sparse in rural areas), so a fixed
distance band would give dense points dozens of neighbours and leave rural
points with none; k nearest neighbours gives every listing the same number of
neighbours. Row standardisation makes the spatial lag the mean value of the
neighbours. The result is checked with k = 4 and k = 12 and with a binary
distance band equal to the smallest distance that gives every point at least
one neighbour.

Inference: 999 random permutations (pseudo p-value) and the normal
approximation (z, p). LISA (Anselin, 1995) clusters at p < 0.05
(permutation): HH (high value among high values), LL, HL (high outlier
among low values), LH; the rest are "Not significant".

Outputs (outputs/spatial_statistics/ and outputs/figures/):
    moran_summary.json, moran_sensitivity.csv
    lisa_clusters.csv, lisa_clusters.gpkg      (point_id, no listing numbers or URLs)
    moran_scatterplot.png, lisa_cluster_map.png, unit_price_map.png

Usage:
    python -m src.pipeline.spatial_stats
"""
from __future__ import annotations

import argparse
import json

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .. import config as C
from . import settings as S

CLUSTER_LABELS = {1: "HH", 2: "LH", 3: "LL", 4: "HL"}
CLUSTER_COLORS = {"HH": "#d7191c", "LL": "#2c7bb6", "HL": "#fdae61", "LH": "#abd9e9",
                  "Not significant": "#d9d9d9"}


def knn_weights(xy: np.ndarray, k: int):
    from libpysal.weights import KNN
    w = KNN.from_array(xy, k=k)
    w.transform = "r"
    return w


def distance_band_weights(xy: np.ndarray):
    from libpysal.weights import DistanceBand, min_threshold_distance
    d = float(min_threshold_distance(xy))
    w = DistanceBand(xy, threshold=d * 1.0001, binary=True, silence_warnings=True)
    w.transform = "r"
    return w, d


def global_moran(y: np.ndarray, w, permutations: int = S.MORAN_PERMUTATIONS, seed: int = C.RANDOM_STATE) -> dict:
    from esda.moran import Moran
    np.random.seed(seed)
    m = Moran(y, w, permutations=permutations)
    return {"I": float(m.I), "expected_I": float(m.EI), "z_norm": float(m.z_norm), "p_norm": float(m.p_norm),
            "z_sim": float(m.z_sim), "p_sim": float(m.p_sim), "permutations": permutations}


def local_moran(y: np.ndarray, w, alpha: float = S.LISA_ALPHA, seed: int = C.RANDOM_STATE):
    from esda.moran import Moran_Local
    lisa = Moran_Local(y, w, permutations=S.MORAN_PERMUTATIONS, seed=seed)
    cluster = np.where(lisa.p_sim < alpha, pd.Series(lisa.q).map(CLUSTER_LABELS).to_numpy(), "Not significant")
    return lisa, cluster


def analyse(df: pd.DataFrame) -> tuple[dict, pd.DataFrame, pd.DataFrame, object]:
    xy = df[[C.COL_X, C.COL_Y]].to_numpy(float)
    y = df[C.COL_TARGET].to_numpy(float)
    w = knn_weights(xy, S.MORAN_K_NEIGHBOURS)
    main = global_moran(y, w)

    rows = []
    for label, values in (("unit_tl_m2", y), ("log(unit_tl_m2)", np.log(y))):
        for k in (4, S.MORAN_K_NEIGHBOURS, 12):
            rows.append({"variable": label, "weights": f"KNN k={k}, row-standardised",
                         **global_moran(values, knn_weights(xy, k))})
        wd, d = distance_band_weights(xy)
        rows.append({"variable": label, "weights": f"distance band {d:,.0f} m, row-standardised",
                     **global_moran(values, wd)})
    sens = pd.DataFrame(rows)

    lisa, cluster = local_moran(y, w)
    out = df[["point_id", C.COL_LON, C.COL_LAT, C.COL_X, C.COL_Y, C.COL_TARGET]].copy() \
        if "point_id" in df else df[[C.COL_LON, C.COL_LAT, C.COL_X, C.COL_Y, C.COL_TARGET]].copy()
    out["local_I"] = lisa.Is
    out["p_sim"] = lisa.p_sim
    out["quadrant"] = pd.Series(lisa.q).map(CLUSTER_LABELS).to_numpy()
    out["cluster"] = cluster
    summary = {
        "variable": "unit_tl_m2 (TL/m²)", "n": int(len(df)),
        "weights": f"KNN k={S.MORAN_K_NEIGHBOURS} on EPSG:32636 coordinates, row-standardised",
        "global_moran": main,
        "interpretation": interpret(main),
        "lisa_alpha": S.LISA_ALPHA,
        "lisa_counts": {k: int(v) for k, v in pd.Series(cluster).value_counts().items()},
    }
    return summary, sens, out, w


def interpret(m: dict) -> str:
    if m["p_sim"] >= 0.05:
        return "No significant spatial autocorrelation (p ≥ 0.05): values look spatially random."
    kind = "positive (similar values cluster together)" if m["I"] > m["expected_I"] else \
        "negative (neighbours tend to differ)"
    return f"Significant {kind} spatial autocorrelation, I = {m['I']:.3f}, pseudo p = {m['p_sim']:.3f}."


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------
def _context(ax, crs=C.CRS_PROJECTED):
    if S.STUDY_AREA_4326.exists():
        gpd.read_file(S.STUDY_AREA_4326).to_crs(crs).boundary.plot(ax=ax, color="black", linewidth=0.8)
    if S.OSM_LAYERS.exists():
        try:
            gpd.read_file(S.OSM_LAYERS, layer="mogan_lake").to_crs(crs).plot(ax=ax, color="#9ecae1",
                                                                             edgecolor="none")
        except Exception:  # noqa: BLE001 - the lake is only decoration
            pass
    ax.set_xlabel("Easting (m)")
    ax.set_ylabel("Northing (m)")
    ax.ticklabel_format(style="plain")
    ax.set_aspect("equal")


def moran_scatter(df: pd.DataFrame, w, summary: dict, path) -> None:
    y = df[C.COL_TARGET].to_numpy(float)
    z = (y - y.mean()) / y.std()
    from libpysal.weights import lag_spatial
    lag = lag_spatial(w, z)
    b = np.polyfit(z, lag, 1)
    fig, ax = plt.subplots(figsize=(6.5, 6))
    ax.scatter(z, lag, s=14, alpha=0.7, color="#3182bd", edgecolor="none")
    xs = np.linspace(z.min(), z.max(), 50)
    ax.plot(xs, b[0] * xs + b[1], color="#d7191c", label=f"slope = Moran's I = {summary['global_moran']['I']:.3f}")
    ax.axhline(0, color="grey", lw=0.8)
    ax.axvline(0, color="grey", lw=0.8)
    for txt, (qx, qy) in {"HH": (0.97, 0.97), "LH": (0.03, 0.97), "LL": (0.03, 0.03), "HL": (0.97, 0.03)}.items():
        ax.text(qx, qy, txt, transform=ax.transAxes, ha="right" if qx > 0.5 else "left",
                va="top" if qy > 0.5 else "bottom", fontsize=11, color="grey")
    g = summary["global_moran"]
    ax.set_title(f"Moran scatterplot of unit_tl_m2 (n = {summary['n']})\n"
                 f"I = {g['I']:.3f}, E[I] = {g['expected_I']:.3f}, pseudo p = {g['p_sim']:.3f} "
                 f"({g['permutations']} permutations)", fontsize=10)
    ax.set_xlabel("Standardised unit price (z)")
    ax.set_ylabel(f"Spatial lag of z (mean of {S.MORAN_K_NEIGHBOURS} nearest neighbours)")
    ax.legend(loc="upper left", bbox_to_anchor=(0.0, 0.92), fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def lisa_map(out: pd.DataFrame, summary: dict, path) -> None:
    fig, ax = plt.subplots(figsize=(8, 8))
    _context(ax)
    for label, color in CLUSTER_COLORS.items():
        sub = out[out["cluster"] == label]
        if len(sub):
            ax.scatter(sub[C.COL_X], sub[C.COL_Y], s=22 if label != "Not significant" else 12, color=color,
                       edgecolor="black" if label != "Not significant" else "none", linewidth=0.3,
                       label=f"{label} ({len(sub)})", zorder=3)
    ax.legend(title=f"LISA cluster (p < {S.LISA_ALPHA})", loc="lower right", fontsize=9)
    ax.set_title(f"LISA clusters of unit land price (TL/m²), {C.STUDY_AREA_NAME}\n"
                 f"KNN k = {S.MORAN_K_NEIGHBOURS}, {S.MORAN_PERMUTATIONS} permutations", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def price_map(df: pd.DataFrame, path) -> None:
    fig, ax = plt.subplots(figsize=(8, 8))
    _context(ax)
    sc = ax.scatter(df[C.COL_X], df[C.COL_Y], c=df[C.COL_TARGET], s=18, cmap="magma_r",
                    norm=matplotlib.colors.LogNorm(), edgecolor="black", linewidth=0.2, zorder=3)
    fig.colorbar(sc, ax=ax, shrink=0.7, label="Asking price (TL/m², log scale)")
    ax.set_title(f"Listing unit prices (n = {len(df)}), {C.STUDY_AREA_NAME}", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def main() -> None:
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    if not C.REGRESSION_DATASET.exists():
        raise SystemExit("data/processed/regression_dataset.csv not found. Run `python -m src.pipeline.build_dataset`.")
    df = pd.read_csv(C.REGRESSION_DATASET)
    summary, sens, out, w = analyse(df)

    S.SPATIAL_STATS_DIR.mkdir(parents=True, exist_ok=True)
    S.FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    (S.SPATIAL_STATS_DIR / "moran_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False),
                                                           encoding="utf-8")
    sens.round(4).to_csv(S.SPATIAL_STATS_DIR / "moran_sensitivity.csv", index=False)
    out.to_csv(S.SPATIAL_STATS_DIR / "lisa_clusters.csv", index=False)
    gpkg = S.SPATIAL_STATS_DIR / "lisa_clusters.gpkg"
    if gpkg.exists():
        gpkg.unlink()
    gpd.GeoDataFrame(out, geometry=gpd.points_from_xy(out[C.COL_LON], out[C.COL_LAT]), crs=C.CRS_GEOGRAPHIC) \
        .to_file(gpkg, layer="lisa_clusters", driver="GPKG")
    moran_scatter(df, w, summary, S.FIGURES_DIR / "moran_scatterplot.png")
    lisa_map(out, summary, S.FIGURES_DIR / "lisa_cluster_map.png")
    price_map(df, S.FIGURES_DIR / "unit_price_map.png")

    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print("\nSensitivity:\n" + sens[["variable", "weights", "I", "p_sim"]].round(4).to_string(index=False))
    print(f"\nSaved results to {S.SPATIAL_STATS_DIR.relative_to(C.ROOT)}/ and figures to "
          f"{S.FIGURES_DIR.relative_to(C.ROOT)}/")


if __name__ == "__main__":
    main()
