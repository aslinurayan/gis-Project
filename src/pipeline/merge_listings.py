"""
Step 2b - merge the two collectors' listings, remove duplicates and outliers.

Input: the validated files written by listings.py
    data/raw/listings_ahmet_validated.csv
    data/raw/listings_asli_validated.csv
(or any files given with --inputs).

Cleaning rules, applied in this order (every removed row is logged):

1. Same listing_id in both files -> keep the earliest collected row.
2. Same listing URL (ignoring http/https, "www.", query string, fragment and
   trailing slash) -> keep the earliest row.
3. Same parcel advertised twice (for example by two agents): price and area
   both within 1 % and the points within 50 m -> keep the earliest row.
4. Outliers of the label: with q1, q3 the quartiles of log(unit_tl_m2) and
   IQR = q3 - q1, rows outside [q1 - 3 IQR, q3 + 3 IQR] are removed (Tukey's
   "far out" fences on the log scale, because unit land prices are
   right-skewed). Implausible values were already rejected by listings.py.

At least settings.MIN_MERGED_ROWS (300) rows must remain; otherwise the
script writes the file and exits with code 1 so more listings are collected.

Outputs:
    data/raw/listings_merged.csv          private (listing ids and URLs), git-ignored
    data/raw/merge_removed_rows.csv       private log of removed rows and reasons
    outputs/data_cleaning_summary.json    public counts only (no ids, no URLs)

Usage:
    python -m src.pipeline.merge_listings
    python -m src.pipeline.merge_listings --inputs data/raw/a_validated.csv data/raw/b_validated.csv
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from .. import config as C
from ..features_local import lonlat_to_xy
from . import settings as S

MERGED = C.RAW_DIR / "listings_merged.csv"
REMOVED = C.RAW_DIR / "merge_removed_rows.csv"
SUMMARY = C.OUTPUTS_DIR / "data_cleaning_summary.json"


def normalise_url(u: str) -> str:
    u = str(u).strip().lower()
    u = re.sub(r"^https?://", "", u)
    u = re.sub(r"^www\.", "", u)
    u = re.split(r"[?#]", u)[0]
    return u.rstrip("/")


def load_inputs(paths: list[Path]) -> pd.DataFrame:
    frames = []
    for p in paths:
        df = pd.read_csv(p, dtype={C.COL_ID: str})
        if "collector" not in df.columns:
            df["collector"] = p.stem.replace("_validated", "").replace("listings_", "")
        df["source_file"] = p.name
        frames.append(df)
    df = pd.concat(frames, ignore_index=True)
    df[C.COL_DATE] = pd.to_datetime(df[C.COL_DATE], errors="coerce")
    return df.sort_values([C.COL_DATE, "collector", C.COL_ID], kind="stable").reset_index(drop=True)


def near_duplicates(df: pd.DataFrame) -> pd.Series:
    """True for rows that repeat an earlier row's parcel (same price/area, < 50 m)."""
    x, y = lonlat_to_xy(df[C.COL_LON], df[C.COL_LAT])
    pairs = cKDTree(np.c_[x, y]).query_pairs(S.NEAR_DUPLICATE_DISTANCE_M, output_type="ndarray")
    dup = np.zeros(len(df), dtype=bool)
    price, area = df[C.COL_PRICE].to_numpy(), df[C.COL_AREA].to_numpy()
    tol = S.NEAR_DUPLICATE_REL_TOL
    for i, j in sorted(map(tuple, np.sort(pairs, axis=1))):
        if dup[i] or dup[j]:
            continue
        if abs(price[i] - price[j]) <= tol * max(price[i], price[j]) and \
                abs(area[i] - area[j]) <= tol * max(area[i], area[j]):
            dup[j] = True                                   # j comes later (sorted by date)
    return pd.Series(dup, index=df.index)


def outlier_mask(unit: pd.Series, k: float = S.OUTLIER_IQR_FACTOR) -> tuple[pd.Series, tuple[float, float]]:
    log_u = np.log(unit)
    q1, q3 = log_u.quantile([0.25, 0.75])
    lo, hi = q1 - k * (q3 - q1), q3 + k * (q3 - q1)
    return ~log_u.between(lo, hi), (float(np.exp(lo)), float(np.exp(hi)))


def merge(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    removed = []
    steps = {"input_rows": int(len(df)),
             "input_rows_by_collector": {str(k): int(v) for k, v in df["collector"].value_counts().items()}}

    def drop(mask: pd.Series, reason: str, key: str) -> None:
        nonlocal df
        r = df[mask].copy()
        r["removed_reason"] = reason
        removed.append(r)
        steps[key] = int(mask.sum())
        df = df[~mask].reset_index(drop=True)

    drop(df[C.COL_ID].duplicated(keep="first"), "duplicate listing_id", "removed_duplicate_listing_id")
    drop(df[C.COL_URL].map(normalise_url).duplicated(keep="first"), "duplicate url", "removed_duplicate_url")
    drop(near_duplicates(df), f"same price and area (±{S.NEAR_DUPLICATE_REL_TOL:.0%}) within "
                              f"{S.NEAR_DUPLICATE_DISTANCE_M:g} m of an earlier listing",
         "removed_near_duplicate")
    mask, (lo, hi) = outlier_mask(df[C.COL_TARGET])
    drop(mask, f"unit_tl_m2 outside {lo:,.0f}-{hi:,.0f} TL/m² (log-scale {S.OUTLIER_IQR_FACTOR:g}×IQR fences)",
         "removed_outliers")
    steps["outlier_fences_tl_m2"] = [round(lo, 2), round(hi, 2)]
    steps["final_rows"] = int(len(df))
    steps["final_rows_by_collector"] = {str(k): int(v) for k, v in df["collector"].value_counts().items()}
    dates = df[C.COL_DATE].dropna()
    steps["collection_period"] = [dates.min().strftime("%Y-%m-%d"), dates.max().strftime("%Y-%m-%d")] \
        if len(dates) else None
    steps["unit_tl_m2"] = {k: round(float(v), 2) for k, v in df[C.COL_TARGET].describe().items()}
    df[C.COL_DATE] = df[C.COL_DATE].dt.strftime("%Y-%m-%d")
    rem = pd.concat(removed, ignore_index=True) if removed else pd.DataFrame()
    return df, rem, steps


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--inputs", nargs="+", type=Path,
                    default=sorted(C.RAW_DIR.glob("*_validated.csv")))
    ap.add_argument("--min-rows", type=int, default=S.MIN_MERGED_ROWS)
    args = ap.parse_args(argv)
    if not args.inputs:
        raise SystemExit("No *_validated.csv files in data/raw/. Run `python -m src.pipeline.listings` first.")

    merged, removed, summary = merge(load_inputs(args.inputs))
    merged.drop(columns=["source_file"]).to_csv(MERGED, index=False)
    if len(removed):
        removed[C.COL_DATE] = pd.to_datetime(removed[C.COL_DATE]).dt.strftime("%Y-%m-%d")
        removed.to_csv(REMOVED, index=False)
    summary["inputs"] = [p.name for p in args.inputs]
    SUMMARY.parent.mkdir(parents=True, exist_ok=True)
    SUMMARY.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print(f"\nSaved {MERGED.relative_to(C.ROOT)} (private) and {SUMMARY.relative_to(C.ROOT)} (public counts)")
    if len(merged) < args.min_rows:
        print(f"ERROR: only {len(merged)} listings remain; at least {args.min_rows} are required. "
              "Collect more listings and run again.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
