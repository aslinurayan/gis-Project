"""
Step 1b - one-time Google Earth Engine export (Sentinel-2 and SRTM).

This is the only script that talks to Earth Engine. It is run once; the
exported GeoTIFFs are stored in data/layers/gee/ and every later step (and
the web application) reads those files, never Earth Engine.

Two images are exported to Google Drive (folder settings.GEE_DRIVE_FOLDER):

1. golbasi_s2_rgb_10m.tif - true-colour (B4, B3, B2) cloud-masked median
   composite of Sentinel-2 Level-2A surface reflectance for the dry season,
   clipped to the district, 8-bit RGB, 10 m, EPSG:32636. Used for the study
   area figure.
2. golbasi_features_30m.tif - float32 feature stack on the 30 m grid of the
   project (EPSG:32636, pixel edges on multiples of 30 m, the same squares as
   the feature grid), covering the district plus a 1 km margin:
       ndvi         (B8 - B4) / (B8 + B4)
       ndbi         (B11 - B8) / (B11 + B8)
       ndwi         (B3 - B8) / (B3 + B8)     McFeeters (1996)
       elevation_m  SRTM 1 arc-second
       slope_deg    ee.Terrain.slope(SRTM)
   Sentinel-2 indices are computed at native resolution and averaged to 30 m
   (reduceResolution, mean). SRTM is resampled bilinearly.

Cloud masking uses Cloud Score+ (cs_cdf >= settings.CLOUD_SCORE_THRESHOLD)
after a scene-level CLOUDY_PIXEL_PERCENTAGE filter. All settings and the list
of scene dates are written to data/layers/gee/gee_export_metadata.json, which
the study-area figure and the data dictionary read.

Usage (needs an Earth Engine account and a Google Cloud project):
    earthengine authenticate          # once
    python -m src.pipeline.gee_export --project YOUR_GCP_PROJECT
    python -m src.pipeline.gee_export --project YOUR_GCP_PROJECT --wait
    python -m src.pipeline.gee_export --project YOUR_GCP_PROJECT --dry-run

Then download both files from Google Drive into data/layers/gee/.
"""
from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone

from .. import config as C
from . import settings as S
from .study_area import load_boundary


# ---------------------------------------------------------------------------
# Geometry helpers (local, no Earth Engine needed)
# ---------------------------------------------------------------------------
def export_regions():
    """Return (clip region for RGB, buffered region for the stack, crsTransform)."""
    utm = load_boundary(C.CRS_PROJECTED)
    simple = utm.geometry.simplify(20).union_all()          # fewer vertices for EE
    stack_geom = simple.buffer(S.GEE_EXPORT_BUFFER_M)
    x0, y0, x1, y1 = S.grid_origin(stack_geom.bounds)
    res = C.GRID_RESOLUTION_M
    transform = [res, 0, x0, 0, -res, y1]
    import geopandas as gpd
    to_ll = lambda g: gpd.GeoSeries([g], crs=C.CRS_PROJECTED).to_crs(C.CRS_GEOGRAPHIC).iloc[0]
    return to_ll(simple), to_ll(stack_geom), transform, (x0, y0, x1, y1)


def _ee_geometry(ee, geom):
    return ee.Geometry(geom.__geo_interface__, proj="EPSG:4326", geodesic=False)


# ---------------------------------------------------------------------------
# Earth Engine images
# ---------------------------------------------------------------------------
def sentinel2(ee, region):
    cs = ee.ImageCollection(S.CLOUD_SCORE_COLLECTION)
    col = (ee.ImageCollection(S.S2_COLLECTION)
           .filterBounds(region)
           .filterDate(S.S2_START, S.S2_END)
           .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", S.S2_MAX_SCENE_CLOUD))
           .linkCollection(cs, ["cs_cdf"]))

    def mask(img):
        clear = img.select("cs_cdf").gte(S.CLOUD_SCORE_THRESHOLD)
        refl = img.select(["B2", "B3", "B4", "B8", "B11"]).divide(10000)
        return refl.updateMask(clear).copyProperties(img, ["system:time_start"])

    return col, col.map(mask)


def feature_stack(ee, s2_masked, native_proj, crs_transform):
    comp = s2_masked.median().setDefaultProjection(native_proj)
    ndvi = comp.normalizedDifference(["B8", "B4"]).rename("ndvi")
    ndbi = comp.normalizedDifference(["B11", "B8"]).rename("ndbi")
    ndwi = comp.normalizedDifference(["B3", "B8"]).rename("ndwi")
    indices = (ee.Image.cat([ndvi, ndbi, ndwi])
               .reduceResolution(reducer=ee.Reducer.mean(), maxPixels=64)
               .reproject(crs=C.CRS_PROJECTED, crsTransform=crs_transform))
    dem = ee.Image(S.DEM_COLLECTION).select("elevation")
    slope = ee.Terrain.slope(dem)
    terrain = (ee.Image.cat([dem.rename("elevation_m"), slope.rename("slope_deg")])
               .resample("bilinear")
               .reproject(crs=C.CRS_PROJECTED, crsTransform=crs_transform))
    # Masked pixels (no cloud-free observation) are written as NODATA so that
    # the local reader can tell them apart from real zeros.
    return ee.Image.cat([indices, terrain]).select(S.RASTER_FEATURES).toFloat().unmask(S.NODATA)


def rgb_image(s2_masked, native_proj, clip_region):
    comp = s2_masked.median().setDefaultProjection(native_proj)
    return (comp.select(["B4", "B3", "B2"])
            .visualize(min=0.0, max=0.30, gamma=1.3)
            .clip(clip_region))


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", required=True, help="Google Cloud project registered for Earth Engine")
    ap.add_argument("--dry-run", action="store_true", help="print the scene list and settings, export nothing")
    ap.add_argument("--wait", action="store_true", help="poll the export tasks until they finish")
    args = ap.parse_args()

    import ee
    try:
        ee.Initialize(project=args.project)
    except Exception:  # noqa: BLE001 - first run: ask for credentials
        ee.Authenticate()
        ee.Initialize(project=args.project)

    clip_ll, stack_ll, crs_transform, bounds_utm = export_regions()
    clip_region = _ee_geometry(ee, clip_ll)
    stack_region = _ee_geometry(ee, stack_ll)

    raw, masked = sentinel2(ee, stack_region)
    n_scenes = raw.size().getInfo()
    if n_scenes == 0:
        raise SystemExit(f"No Sentinel-2 scenes between {S.S2_START} and {S.S2_END}; widen the dates in settings.")
    dates = sorted(set(raw.aggregate_array("system:time_start")
                       .map(lambda t: ee.Date(t).format("YYYY-MM-dd")).getInfo()))
    native_proj = raw.first().select("B4").projection()
    print(f"{n_scenes} Sentinel-2 scenes on {len(dates)} dates: {dates[0]} .. {dates[-1]}")

    stack = feature_stack(ee, masked, native_proj, crs_transform)
    rgb = rgb_image(masked, native_proj, clip_region)

    meta = {
        "exported_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"),
        "gee_project": args.project,
        "sentinel2": {
            "collection": S.S2_COLLECTION, "start": S.S2_START, "end_exclusive": S.S2_END,
            "scene_cloud_filter_pct": S.S2_MAX_SCENE_CLOUD,
            "cloud_mask": f"{S.CLOUD_SCORE_COLLECTION} cs_cdf >= {S.CLOUD_SCORE_THRESHOLD}",
            "composite": "per-pixel median of cloud-masked surface reflectance",
            "n_scenes": n_scenes, "first_date": dates[0], "last_date": dates[-1], "scene_dates": dates,
        },
        "dem": {"collection": S.DEM_COLLECTION, "native_resolution_m": 30, "slope": "ee.Terrain.slope (degrees)"},
        "rgb_export": {"file": f"{S.RGB_NAME}.tif", "bands": "B4, B3, B2 visualised 0-0.30 reflectance, gamma 1.3, uint8",
                       "scale_m": S.RGB_SCALE_M, "crs": C.CRS_PROJECTED, "region": "district boundary"},
        "feature_export": {"file": f"{S.FEATURE_STACK_NAME}.tif", "bands": S.RASTER_FEATURES,
                           "crs": C.CRS_PROJECTED, "crs_transform": crs_transform,
                           "bounds_utm": bounds_utm,
                           "region": f"district boundary + {S.GEE_EXPORT_BUFFER_M} m", "nodata": S.NODATA,
                           "s2_to_30m": "reduceResolution(mean)", "dem_to_30m": "bilinear"},
        "drive_folder": S.GEE_DRIVE_FOLDER,
    }

    if args.dry_run:
        print(json.dumps(meta, indent=2))
        return

    common = dict(folder=S.GEE_DRIVE_FOLDER, maxPixels=1e10, fileFormat="GeoTIFF",
                  formatOptions={"cloudOptimized": True})
    t_stack = ee.batch.Export.image.toDrive(image=stack, description=S.FEATURE_STACK_NAME,
                                            fileNamePrefix=S.FEATURE_STACK_NAME, region=stack_region,
                                            crs=C.CRS_PROJECTED, crsTransform=crs_transform, **common)
    t_rgb = ee.batch.Export.image.toDrive(image=rgb, description=S.RGB_NAME, fileNamePrefix=S.RGB_NAME,
                                          region=clip_region, crs=C.CRS_PROJECTED, scale=S.RGB_SCALE_M,
                                          **common)
    for t in (t_stack, t_rgb):
        t.start()
    meta["task_ids"] = {S.FEATURE_STACK_NAME: t_stack.id, S.RGB_NAME: t_rgb.id}

    S.GEE_DIR.mkdir(parents=True, exist_ok=True)
    S.GEE_METADATA.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Started export tasks {meta['task_ids']}. Metadata: {S.GEE_METADATA.relative_to(C.ROOT)}")
    print(f"When they finish, download both GeoTIFFs from Google Drive/{S.GEE_DRIVE_FOLDER} into "
          f"{S.GEE_DIR.relative_to(C.ROOT)}/")

    while args.wait:
        states = {name: t.status()["state"] for name, t in
                  ((S.FEATURE_STACK_NAME, t_stack), (S.RGB_NAME, t_rgb))}
        print(time.strftime("%H:%M:%S"), states)
        if all(s in ("COMPLETED", "FAILED", "CANCELLED") for s in states.values()):
            break
        time.sleep(30)


if __name__ == "__main__":
    main()
