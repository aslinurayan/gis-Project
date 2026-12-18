"""
Step 1c - study area figure: Sentinel-2 true-colour composite of Gölbaşı with
the district boundary and the image dates written on the map.

Reads data/layers/gee/golbasi_s2_rgb_10m.tif and gee_export_metadata.json
(both produced by gee_export.py), and the boundary from study_area.py.

Usage:
    python -m src.pipeline.study_area_figure
Output:
    outputs/figures/study_area_sentinel2_rgb.png
"""
from __future__ import annotations

import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .. import config as C
from . import settings as S
from .study_area import load_boundary


def date_label(meta: dict) -> str:
    s2 = meta["sentinel2"]
    return (f"Sentinel-2 L2A median composite, {s2['first_date']} to {s2['last_date']} "
            f"({s2['n_scenes']} scenes, cloud-masked)")


def main() -> None:
    import rasterio
    tif = S.GEE_DIR / f"{S.RGB_NAME}.tif"
    if not tif.exists():
        raise SystemExit(f"{tif.relative_to(C.ROOT)} not found; run gee_export.py and download it from Drive.")
    meta = json.loads(S.GEE_METADATA.read_text(encoding="utf-8")) if S.GEE_METADATA.exists() else None

    with rasterio.open(tif) as src:
        step = max(1, int(max(src.width, src.height) / 3000))   # keep the figure light
        rgb = src.read([1, 2, 3], out_shape=(3, src.height // step, src.width // step))
        b = src.bounds
        crs = src.crs
    rgb = np.moveaxis(rgb, 0, -1)
    alpha = (rgb.sum(axis=-1) > 0).astype(np.uint8) * 255      # transparent outside the clip
    img = np.dstack([rgb, alpha])

    boundary = load_boundary(crs.to_string())
    fig, ax = plt.subplots(figsize=(9, 9))
    ax.imshow(img, extent=(b.left, b.right, b.bottom, b.top))
    boundary.boundary.plot(ax=ax, color="yellow", linewidth=1.2)
    ax.set_title(f"Study area: {C.STUDY_AREA_NAME}", fontsize=13)
    label = date_label(meta) if meta else "Sentinel-2 L2A composite (see gee_export_metadata.json)"
    ax.text(0.01, 0.01, label + f"\nCRS: {crs.to_string()}, 10 m", transform=ax.transAxes, fontsize=9,
            va="bottom", ha="left", bbox=dict(facecolor="white", alpha=0.85, edgecolor="none"))
    ax.set_xlabel("Easting (m)")
    ax.set_ylabel("Northing (m)")
    ax.ticklabel_format(style="plain")
    out = S.FIGURES_DIR / "study_area_sentinel2_rgb.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out, dpi=200)
    print(f"Saved {out.relative_to(C.ROOT)}")


if __name__ == "__main__":
    main()
