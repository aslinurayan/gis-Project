"""
Check that no private listing information is about to be published.

The brief does not allow publishing the raw listing data: the public
repository and the Zenodo archive may contain only the variables the model
needs (coordinates, price, m², zoning, date). Listing numbers (İlan No), URLs
and any seller information must stay in the private report appendix.

This script scans every CSV / GeoJSON / GPKG file and every notebook tracked by git (or every
file under data/ and outputs/ when git is not available) and fails if it finds
a private column or a value that looks like a listing URL.

Usage:
    python -m src.check_public_data
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pandas as pd

from . import config as C
from .data_io import column_key

PRIVATE_KEYS = {column_key(c) for c in C.PRIVATE_COLUMNS} | {"ilan_no", "listing_id", "url", "seller_name",
                                                             "phone", "telefon", "satici"}
URL_RE = re.compile(r"https?://", re.I)
# A link to a single listing, or a listing number, inside a notebook's code or outputs.
LISTING_LINK_RE = re.compile(r"(sahibinden|hepsiemlak|emlakjet|zingat)\.com/\S+|ilan[ _-]?no", re.I)


def tracked_files() -> list[Path]:
    try:
        out = subprocess.run(["git", "ls-files"], cwd=C.ROOT, capture_output=True, text=True, check=True).stdout
        files = [C.ROOT / f for f in out.splitlines()]
    except Exception:  # noqa: BLE001
        files = [p for d in ("data", "outputs") for p in (C.ROOT / d).rglob("*")]
    return [f for f in files if f.suffix.lower() in (".csv", ".geojson", ".gpkg", ".parquet", ".ipynb")
            and f.exists()]


def check(path: Path) -> list[str]:
    problems = []
    if path.suffix.lower() == ".ipynb":
        hits = sorted({m.group(0)[:40] for m in LISTING_LINK_RE.finditer(path.read_text(encoding="utf-8"))})
        return [f"listing link or number in the notebook: {', '.join(hits)}"] if hits else []
    try:
        if path.suffix.lower() == ".csv":
            df = pd.read_csv(path, nrows=2000, dtype=str)
        elif path.suffix.lower() == ".parquet":
            df = pd.read_parquet(path).head(2000)
        else:
            import geopandas as gpd
            df = pd.DataFrame(gpd.read_file(path, rows=2000).drop(columns="geometry"))
    except Exception as e:  # noqa: BLE001
        return [f"could not read ({e})"]
    for c in df.columns:
        if column_key(c) in PRIVATE_KEYS:
            problems.append(f"private column '{c}'")
        elif df[c].dtype == object or str(df[c].dtype) == "str":
            if df[c].astype(str).str.contains(URL_RE).any():
                problems.append(f"column '{c}' contains URLs")
    return problems


def main() -> int:
    bad = 0
    for f in tracked_files():
        # The synthetic sample is not real data, and the collection template
        # holds only empty column headers (listing_id and url are filled in
        # privately in data/raw/).
        if "sample_synthetic" in f.parts or "templates" in f.parts:
            continue
        probs = check(f)
        if probs:
            bad += 1
            print(f"NOT PUBLIC-SAFE  {f.relative_to(C.ROOT)}: {'; '.join(probs)}")
    print("OK: no private listing columns found." if bad == 0 else f"{bad} file(s) must be fixed before publishing.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
