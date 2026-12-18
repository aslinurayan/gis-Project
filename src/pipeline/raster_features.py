"""
Step 4a - remote-sensing features from the stored Earth Engine stack.

Reads data/layers/gee/golbasi_features_30m.tif (exported once by
gee_export.py) and computes, for every 30 m pixel, the mean of each band in
a circular buffer of settings.RS_BUFFER_M metres (100 m) around the pixel
centre. Pixels without data (nodata) are left out of the mean.

Because the stack uses the same 30 m squares as the feature grid, the value
of a grid cell is the buffer mean around its centre, and the value of a
listing is the buffer mean of the pixel that contains it (at most ~21 m from
the listing point). Listings and the map therefore use the same definition.

The buffered stack is cached as
    data/layers/gee/golbasi_features_30m_buffer100m.tif
Nothing here connects to Earth Engine.

Usage:
    python -m src.pipeline.raster_features            # build the buffered stack
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy import ndimage

from .. import config as C
from . import settings as S

STACK_PATH = S.GEE_DIR / f"{S.FEATURE_STACK_NAME}.tif"
BUFFERED_PATH = S.GEE_DIR / f"{S.FEATURE_STACK_NAME}_buffer{S.RS_BUFFER_M}m.tif"


@dataclass
class RasterStack:
    data: np.ndarray            # (bands, rows, cols) float32, NaN = no data
    bands: list[str]
    transform: object           # affine.Affine
    crs: str

    @property
    def res(self) -> float:
        return float(self.transform.a)

    def sample(self, x, y) -> dict[str, np.ndarray]:
        """Values of the pixels that contain the projected points (NaN outside)."""
        from rasterio.transform import rowcol
        rows, cols = rowcol(self.transform, np.asarray(x, float), np.asarray(y, float))
        rows, cols = np.asarray(rows), np.asarray(cols)
        ok = (rows >= 0) & (rows < self.data.shape[1]) & (cols >= 0) & (cols < self.data.shape[2])
        out = {}
        for i, b in enumerate(self.bands):
            v = np.full(len(rows), np.nan, dtype=np.float32)
            v[ok] = self.data[i, rows[ok], cols[ok]]
            out[b] = v
        return out


def read_stack(path: Path = STACK_PATH) -> RasterStack:
    import rasterio
    if not path.exists():
        raise SystemExit(f"{path.relative_to(C.ROOT)} not found. Run gee_export.py and download the GeoTIFF "
                         f"from Google Drive into {S.GEE_DIR.relative_to(C.ROOT)}/.")
    with rasterio.open(path) as src:
        data = src.read().astype(np.float32)
        nodata = src.nodata
        bands = [d if d else S.RASTER_FEATURES[i] for i, d in enumerate(src.descriptions)]
        if len(bands) != len(S.RASTER_FEATURES):
            raise SystemExit(f"{path.name} has {len(bands)} bands, expected {S.RASTER_FEATURES}.")
        crs = src.crs.to_string() if src.crs else None
        transform = src.transform
    if crs != C.CRS_PROJECTED:
        raise SystemExit(f"{path.name} is in {crs}; expected {C.CRS_PROJECTED}. Re-export with gee_export.py.")
    if abs(transform.a - C.GRID_RESOLUTION_M) > 1e-6:
        raise SystemExit(f"{path.name} has {transform.a} m pixels; expected {C.GRID_RESOLUTION_M} m.")
    for v in {S.NODATA, nodata} - {None}:
        data[data == v] = np.nan
    # Earth Engine names the bands; fall back to the configured order otherwise.
    bands = [b if b in S.RASTER_FEATURES else S.RASTER_FEATURES[i] for i, b in enumerate(bands)]
    return RasterStack(data, bands, transform, crs)


def circular_kernel(radius_m: float, res: float) -> np.ndarray:
    r = int(np.floor(radius_m / res))
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    return ((xx * res) ** 2 + (yy * res) ** 2 <= radius_m ** 2).astype(np.float32)


def buffer_mean(stack: RasterStack, radius_m: float = S.RS_BUFFER_M, min_valid: float = 0.5) -> RasterStack:
    """Mean of every band within radius_m of each pixel centre, ignoring NaN.

    A pixel gets NaN if less than ``min_valid`` of its buffer has data.
    """
    k = circular_kernel(radius_m, stack.res)
    out = np.empty_like(stack.data)
    for i in range(stack.data.shape[0]):
        band = stack.data[i]
        valid = np.isfinite(band).astype(np.float32)
        total = ndimage.convolve(np.nan_to_num(band, nan=0.0), k, mode="constant", cval=0.0)
        count = ndimage.convolve(valid, k, mode="constant", cval=0.0)
        with np.errstate(invalid="ignore", divide="ignore"):
            mean = total / count
        mean[count < min_valid * k.sum()] = np.nan
        out[i] = mean
    return RasterStack(out.astype(np.float32), stack.bands, stack.transform, stack.crs)


def write_stack(stack: RasterStack, path: Path) -> None:
    import rasterio
    path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(path, "w", driver="GTiff", height=stack.data.shape[1], width=stack.data.shape[2],
                       count=stack.data.shape[0], dtype="float32", crs=stack.crs, transform=stack.transform,
                       nodata=np.nan, compress="deflate", predictor=3, tiled=True) as dst:
        dst.write(stack.data)
        for i, b in enumerate(stack.bands, start=1):
            dst.set_band_description(i, b)


def buffered_stack(rebuild: bool = False) -> RasterStack:
    """Buffered stack, built from the exported stack and cached on disk."""
    if BUFFERED_PATH.exists() and not rebuild and (
            not STACK_PATH.exists() or BUFFERED_PATH.stat().st_mtime >= STACK_PATH.stat().st_mtime):
        return read_stack(BUFFERED_PATH)
    stack = buffer_mean(read_stack(STACK_PATH))
    write_stack(stack, BUFFERED_PATH)
    print(f"Saved {BUFFERED_PATH.relative_to(C.ROOT)}")
    return stack


def main() -> None:
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    st = buffered_stack(rebuild=True)
    for i, b in enumerate(st.bands):
        v = st.data[i][np.isfinite(st.data[i])]
        print(f"{b:>12}: min {v.min():.3f}  median {np.median(v):.3f}  max {v.max():.3f}  "
              f"({100 * v.size / st.data[i].size:.1f} % with data)")


if __name__ == "__main__":
    main()
