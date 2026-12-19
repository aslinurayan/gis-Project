"""
Step 4b - feature grid over Gölbaşı for the value map.

One row per 30 m cell whose centre lies inside the district boundary. The
cells are the pixels of the Earth Engine stack (same origin and size), so
every grid cell has exactly the same feature definitions as the listings:

    grid_id, lon, lat, ndvi, ndbi, ndwi, elevation_m, slope_deg,
    dist_center_m, dist_district_center_m, dist_main_road_m, dist_motorway_m,
    dist_mogan_lake_m, dist_school_m, dist_hospital_m, dist_park_m, dist_transit_m

lon/lat are the cell centres in WGS 84 (EPSG:4326). Features are float32.

Output:
    data/processed/features_grid.parquet   (read by the value map and the app)
    outputs/figures/feature_grid_overview.png

Usage:
    python -m src.pipeline.feature_grid
    python -m src.pipeline.feature_grid --csv     # also write features_grid.csv
"""
from __future__ import annotations

import argparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from pyproj import Transformer

from .. import config as C
from . import settings as S
from .location_features import LocationFeatures, round_features
from .study_area import load_boundary

GRID_PARQUET = C.PROCESSED_DIR / "features_grid.parquet"
GRID_CSV = C.PROCESSED_DIR / "features_grid.csv"


def grid_cells(lf: LocationFeatures, boundary_utm) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Rows, cols and projected centres of the stack pixels inside the boundary."""
    from rasterio.features import geometry_mask
    st = lf.stack
    inside = geometry_mask(list(boundary_utm.geometry), out_shape=st.data.shape[1:],
                           transform=st.transform, invert=True)   # pixel centre inside
    rows, cols = np.nonzero(inside)
    x = st.transform.c + (cols + 0.5) * st.transform.a
    y = st.transform.f + (rows + 0.5) * st.transform.e
    return rows, cols, x, y


def build_grid(lf: LocationFeatures | None = None, boundary_utm=None) -> pd.DataFrame:
    lf = lf or LocationFeatures()
    boundary_utm = boundary_utm if boundary_utm is not None else load_boundary(C.CRS_PROJECTED)
    rows, cols, x, y = grid_cells(lf, boundary_utm)
    if len(x) == 0:
        raise SystemExit("No grid cells inside the boundary: the GeoTIFF does not cover the study area.")
    lon, lat = Transformer.from_crs(C.CRS_PROJECTED, C.CRS_GEOGRAPHIC, always_xy=True).transform(x, y)
    # float32 lon/lat are accurate to ~0.3 m, far below the 30 m cell size.
    grid = pd.DataFrame({C.COL_GRID_ID: np.arange(len(x), dtype=np.int32),
                         C.COL_LON: np.asarray(lon, np.float32), C.COL_LAT: np.asarray(lat, np.float32)})
    # Raster features: read the pixels directly (the cell IS the pixel).
    raster = pd.DataFrame({b: lf.stack.data[i, rows, cols] for i, b in enumerate(lf.stack.bands)})
    from .distances import distance_features
    feats = round_features(pd.concat([raster, distance_features(x, y, lf.indexes)], axis=1))
    return pd.concat([grid, feats[lf.columns]], axis=1)


def overview_figure(grid: pd.DataFrame, features: list[str], path) -> None:
    n = len(features)
    ncol = 4
    nrow = int(np.ceil(n / ncol))
    fig, axes = plt.subplots(nrow, ncol, figsize=(4 * ncol, 3.6 * nrow))
    step = max(1, len(grid) // 150_000)
    g = grid.iloc[::step]
    for ax, f in zip(axes.ravel(), features):
        sc = ax.scatter(g[C.COL_LON], g[C.COL_LAT], c=g[f], s=0.3, cmap="viridis", rasterized=True)
        ax.set_title(f, fontsize=10)
        ax.set_xticks([])
        ax.set_yticks([])
        fig.colorbar(sc, ax=ax, shrink=0.8)
    for ax in axes.ravel()[n:]:
        ax.axis("off")
    fig.suptitle(f"Feature grid ({C.GRID_RESOLUTION_M} m, {len(grid):,} cells) - {C.STUDY_AREA_NAME}")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--csv", action="store_true", help="also write features_grid.csv")
    args = ap.parse_args()

    lf = LocationFeatures()
    grid = build_grid(lf)
    C.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    grid.to_parquet(GRID_PARQUET, index=False, compression="zstd", compression_level=19)
    size_mb = GRID_PARQUET.stat().st_size / 1e6
    print(f"Saved {GRID_PARQUET.relative_to(C.ROOT)}: {len(grid):,} cells, {size_mb:.1f} MB")
    if size_mb > 95:
        print("WARNING: the file is close to GitHub's 100 MB limit; use Git LFS or lower FEATURE_DECIMALS.")
    if args.csv:
        grid.to_csv(GRID_CSV, index=False, float_format="%.6g")
        print(f"Saved {GRID_CSV.relative_to(C.ROOT)}")
    missing = grid[lf.columns].isna().mean()
    if (missing > 0).any():
        print("Share of cells without data:\n" + missing[missing > 0].round(4).to_string())
    overview_figure(grid, lf.columns, S.FIGURES_DIR / "feature_grid_overview.png")
    print(f"Saved {(S.FIGURES_DIR / 'feature_grid_overview.png').relative_to(C.ROOT)}")


if __name__ == "__main__":
    main()
