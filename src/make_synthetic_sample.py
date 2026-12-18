"""
Generate a SYNTHETIC sample dataset for testing the code end to end.

!!! THE DATA PRODUCED HERE IS ARTIFICIAL. !!!
It is NOT real listing data, it is NOT based on any real listing site, and it
must never be reported as a result of the project. It only exists so that the
modelling pipeline and the web application can be run and tested before the
real (manually collected) listings and the real feature grid are ready.

The generated files mimic the schema of the real pipeline outputs:
    data/sample_synthetic/SYNTHETIC_regression_dataset.csv
    data/sample_synthetic/SYNTHETIC_features_grid.parquet
    data/sample_synthetic/SYNTHETIC_study_area.geojson
    data/sample_synthetic/SYNTHETIC_neighbourhoods.geojson

Usage:
    python -m src.make_synthetic_sample [--n-listings 320] [--resolution 30]
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd
from pyproj import Transformer
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

from . import config as C

# Synthetic extent roughly around the Gölbaşı town centre (lon/lat).
EXTENT = (32.70, 39.68, 32.95, 39.88)
CENTRE = (32.806, 39.788)


def _smooth_field(shape, sigma, rng):
    f = gaussian_filter(rng.normal(size=shape), sigma=sigma)
    return (f - f.min()) / (f.max() - f.min() + 1e-12)


def _line_points(p0, p1, step=50):
    n = max(2, int(np.hypot(p1[0] - p0[0], p1[1] - p0[1]) / step))
    t = np.linspace(0, 1, n)
    return np.c_[p0[0] + t * (p1[0] - p0[0]), p0[1] + t * (p1[1] - p0[1])]


def build(n_listings: int = 320, resolution: float = C.GRID_RESOLUTION_M, seed: int = C.RANDOM_STATE):
    rng = np.random.default_rng(seed)
    to_xy = Transformer.from_crs(C.CRS_GEOGRAPHIC, C.CRS_PROJECTED, always_xy=True)
    to_ll = Transformer.from_crs(C.CRS_PROJECTED, C.CRS_GEOGRAPHIC, always_xy=True)
    x0, y0 = to_xy.transform(EXTENT[0], EXTENT[1])
    x1, y1 = to_xy.transform(EXTENT[2], EXTENT[3])
    xs = np.arange(x0, x1, resolution) + resolution / 2
    ys = np.arange(y0, y1, resolution) + resolution / 2
    X, Y = np.meshgrid(xs, ys)
    cx, cy = to_xy.transform(*CENTRE)

    # --- synthetic geography -------------------------------------------------
    # two lakes (ellipses), a road network, stations, schools, hospitals, parks
    lakes = [((cx - 800, cy - 4200), 2600, 1100), ((cx + 2500, cy + 3500), 1300, 500)]
    water = np.zeros_like(X, dtype=bool)
    for (lx, ly), a, b in lakes:
        water |= ((X - lx) / a) ** 2 + ((Y - ly) / b) ** 2 <= 1
    roads = [
        _line_points((cx - 300, y0), (cx + 600, y1)),            # north-south highway
        _line_points((x0, cy + 1500), (x1, cy - 500)),            # east-west road
        _line_points((cx, cy), (x0 + 2000, y0 + 1500)),           # south-west road
        _line_points((cx, cy), (x1 - 1000, y1 - 2500)),           # north-east road
    ]
    road_pts = np.vstack(roads)
    stations = np.array([[cx + 200, cy + 300], [cx + 400, cy + 5200], [cx - 200, cy - 6000]])
    schools = np.c_[cx + rng.normal(0, 3500, 14), cy + rng.normal(0, 3500, 14)]
    hospitals = np.array([[cx + 500, cy - 300], [cx - 3500, cy + 4500]])
    parks = np.c_[cx + rng.normal(0, 3000, 10), cy + rng.normal(0, 3000, 10)]
    water_pts = np.c_[X[water][::7], Y[water][::7]]

    cells = np.c_[X.ravel(), Y.ravel()]

    def dist_to(points):
        return cKDTree(points).query(cells, k=1)[0].reshape(X.shape).astype(np.float32)

    dist_center = np.hypot(X - cx, Y - cy).astype(np.float32)
    urban = np.exp(-dist_center / 3500.0)

    elev = 950 + 250 * _smooth_field(X.shape, 60, rng) + 0.004 * (Y - y0)
    gy, gx = np.gradient(elev, resolution)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    builtup = np.clip(urban * 0.9 + 0.15 * _smooth_field(X.shape, 25, rng) - 0.05, 0, 1)
    ndvi = np.clip(0.55 - 0.45 * builtup + 0.15 * _smooth_field(X.shape, 15, rng) - 0.1, -0.2, 0.9)
    ndbi = np.clip(-0.25 + 0.45 * builtup + 0.05 * _smooth_field(X.shape, 10, rng), -0.6, 0.6)
    mndwi = np.where(water, 0.5, -0.35 + 0.1 * _smooth_field(X.shape, 20, rng))
    viirs = 2 + 55 * builtup ** 1.5 + rng.gamma(1.0, 0.5, X.shape)
    builtup_change = np.clip(0.25 * np.exp(-((dist_center - 5000) / 2500) ** 2)
                             + 0.05 * _smooth_field(X.shape, 20, rng), 0, 1)

    grid = pd.DataFrame({
        "grid_id": np.arange(X.size),
        "x": X.ravel(), "y": Y.ravel(),
        "ndvi": ndvi.ravel(), "ndbi": ndbi.ravel(), "mndwi": mndwi.ravel(),
        "viirs_radiance": viirs.ravel(), "elevation_m": elev.ravel(), "slope_deg": slope.ravel(),
        "builtup_share": builtup.ravel(), "builtup_change": builtup_change.ravel(),
        "dist_center_m": dist_center.ravel(), "dist_main_road_m": dist_to(road_pts).ravel(),
        "dist_transit_m": dist_to(stations).ravel(), "dist_school_m": dist_to(schools).ravel(),
        "dist_hospital_m": dist_to(hospitals).ravel(), "dist_park_m": dist_to(parks).ravel(),
        "dist_water_m": dist_to(water_pts).ravel(),
    })
    # synthetic "district" boundary: an irregular ellipse, lakes removed
    rx, ry = (x1 - x0) * 0.47, (y1 - y0) * 0.47
    inside = ((X - (x0 + x1) / 2) / rx) ** 2 + ((Y - (y0 + y1) / 2) / ry) ** 2 <= 1
    keep = (inside & ~water).ravel()
    grid = grid[keep].reset_index(drop=True)
    lon, lat = to_ll.transform(grid["x"].to_numpy(), grid["y"].to_numpy())
    grid.insert(1, "lon", lon)
    grid.insert(2, "lat", lat)
    float_cols = grid.columns.difference(["grid_id", "lon", "lat", "x", "y"])
    grid[float_cols] = grid[float_cols].astype(np.float32)

    # --- synthetic listings ----------------------------------------------------
    w = np.exp(-grid["dist_center_m"].to_numpy() / 6000.0) + 0.15
    idx = rng.choice(len(grid), size=n_listings, replace=False, p=w / w.sum())
    lst = grid.iloc[idx].reset_index(drop=True).copy()
    lst["x"] += rng.uniform(-resolution / 2, resolution / 2, n_listings)
    lst["y"] += rng.uniform(-resolution / 2, resolution / 2, n_listings)
    lst["lon"], lst["lat"] = to_ll.transform(lst["x"].to_numpy(), lst["y"].to_numpy())

    zoning = rng.choice(
        ["Residential", "Villa", "Commercial", "Residential + Commercial", "Field", "Vineyard / Garden", "Industrial"],
        size=n_listings, p=[0.38, 0.14, 0.07, 0.08, 0.2, 0.09, 0.04])
    is_agri = np.isin(zoning, ["Field", "Vineyard / Garden"])
    area = np.where(is_agri, rng.lognormal(8.3, 0.7, n_listings), rng.lognormal(6.4, 0.6, n_listings)).round()
    kaks = np.where(is_agri, np.nan, rng.choice([0.15, 0.20, 0.30, 0.40, 0.60, 1.00, 1.50], n_listings))
    gabari = np.where(is_agri, np.nan, rng.choice([6.5, 6.5, 9.5, 12.5, 15.5], n_listings))
    title = rng.choice(["Separate Parcel", "Shared Title"], size=n_listings, p=[0.7, 0.3])
    who = rng.choice(["Owner", "Real Estate Office", "Construction Company"], size=n_listings, p=[0.35, 0.6, 0.05])

    zone_mult = pd.Series(zoning).map({
        "Residential": 1.0, "Villa": 1.15, "Commercial": 1.45, "Residential + Commercial": 1.3,
        "Field": 0.22, "Vineyard / Garden": 0.3, "Industrial": 0.7}).to_numpy()
    log_price = (
        np.log(7000)
        - 0.00010 * lst["dist_center_m"] - 0.00006 * lst["dist_main_road_m"]
        - 0.00004 * lst["dist_transit_m"] - 0.00003 * lst["dist_school_m"]
        - 0.00002 * lst["dist_water_m"] + 0.35 * lst["builtup_share"]
        + 0.004 * lst["viirs_radiance"] - 0.02 * lst["slope_deg"] + 0.2 * lst["builtup_change"]
        + np.log(zone_mult) + 0.45 * np.nan_to_num(kaks, nan=0.0)
        - 0.12 * np.log(area / 500) - 0.18 * (title == "Shared Title")
        + rng.normal(0, 0.18, n_listings)
    )
    unit = np.exp(log_price).round(0)
    price = (unit * area / 1000).round() * 1000
    dates = pd.Timestamp("2026-11-01") + pd.to_timedelta(rng.integers(0, 45, n_listings), unit="D")

    listings = pd.DataFrame({
        "listing_id": [f"SYN-{i:04d}" for i in range(1, n_listings + 1)],
        "url": "",
        "price_tl": price, "area_m2": area, "zoning": zoning, "kaks": kaks, "gabari": gabari,
        "title_deed": title, "from_whom": who,
        "lat": lst["lat"].round(6), "lon": lst["lon"].round(6),
        "date_collected": dates.strftime("%Y-%m-%d"),
    })
    listings["unit_tl_m2"] = (listings["price_tl"] / listings["area_m2"]).round(2)
    listings["x"] = lst["x"].round(2)
    listings["y"] = lst["y"].round(2)
    feature_cols = [c for c in grid.columns if c not in ("grid_id", "lon", "lat", "x", "y")]
    for c in feature_cols:
        listings[c] = lst[c].to_numpy()
    listings["synthetic"] = True

    # neighbourhood polygons: a 3 x 3 grid of synthetic zones
    import geopandas as gpd
    from shapely.geometry import box
    zx = np.linspace(x0, x1, 4)
    zy = np.linspace(y0, y1, 4)
    zones = [box(zx[i], zy[j], zx[i + 1], zy[j + 1]) for j in range(3) for i in range(3)]
    nb = gpd.GeoDataFrame({"name": [f"Synthetic zone {k + 1}" for k in range(9)]},
                          geometry=zones, crs=C.CRS_PROJECTED).to_crs(C.CRS_GEOGRAPHIC)
    from shapely.geometry import Point
    ell = Point((x0 + x1) / 2, (y0 + y1) / 2).buffer(1, resolution=64)
    from shapely import affinity
    ell = affinity.scale(ell, rx, ry)
    boundary = gpd.GeoDataFrame({"name": ["SYNTHETIC study area"]}, geometry=[ell],
                                crs=C.CRS_PROJECTED).to_crs(C.CRS_GEOGRAPHIC)
    return listings, grid, boundary, nb


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n-listings", type=int, default=320)
    ap.add_argument("--resolution", type=float, default=C.GRID_RESOLUTION_M)
    args = ap.parse_args()
    out = C.SAMPLE_DIR
    out.mkdir(parents=True, exist_ok=True)
    listings, grid, boundary, nb = build(args.n_listings, args.resolution)
    listings.to_csv(out / "SYNTHETIC_regression_dataset.csv", index=False)
    grid.to_parquet(out / "SYNTHETIC_features_grid.parquet", index=False)
    boundary.to_file(out / "SYNTHETIC_study_area.geojson", driver="GeoJSON")
    nb.to_file(out / "SYNTHETIC_neighbourhoods.geojson", driver="GeoJSON")
    (out / "README.md").write_text(
        "# SYNTHETIC test data - NOT REAL\n\n"
        "Every file in this folder was generated by `python -m src.make_synthetic_sample`.\n"
        "The listings, prices, features and boundaries are artificial. They are used only to\n"
        "test that the modelling pipeline and the web application run. Do not use them in the\n"
        "report or present them as results.\n", encoding="utf-8")
    print(f"Synthetic listings: {len(listings)}  grid cells: {len(grid):,}  -> {out}")


if __name__ == "__main__":
    main()
