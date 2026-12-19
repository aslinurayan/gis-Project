"""
Step 2a - validate a manually collected listing file and compute the label.

The listings are collected BY HAND from publicly visible "Satılık Arsa" ads
(no scraping, no bots, no automated collection, no seller names or phone
numbers). This script only checks the CSV that a group member typed in; it
never opens, downloads or reads a listing page.

Input: a CSV that follows data/templates/listing_template.csv
    listing_id,url,price_tl,area_m2,zoning,kaks,gabari,title_deed,from_whom,lat,lon,date_collected
(comma or semicolon separated; Turkish number formats such as 2.500.000 or
0,30 are accepted).

Output (both in data/raw/, which is git-ignored):
    <name>_validated.csv           valid rows, normalised, with unit_tl_m2
    <name>_validation_report.txt   every problem with its spreadsheet row number

Usage:
    python -m src.pipeline.listings data/raw/listings_ahmet.csv
    python -m src.pipeline.listings data/raw/listings_asli.csv --collector Asli
Exit code 1 if any row has an error (the valid rows are still written).
"""
from __future__ import annotations

import argparse
import io
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from .. import config as C
from ..data_io import normalise_category, parse_number
from . import settings as S

MISSING_WORDS = {"", "-", "belirtilmemis", "belirtilmemiş", "yok", "none", "nan", "na", "n/a"}
MAX_COLLECTION_DAYS = 62   # the brief asks for a short collection period (about 2 months)


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def text(self) -> str:
        lines = [f"ERRORS ({len(self.errors)})"] + [f"  - {e}" for e in self.errors]
        lines += [f"WARNINGS ({len(self.warnings)})"] + [f"  - {w}" for w in self.warnings]
        return "\n".join(lines)


def read_listing_csv(path: Path) -> pd.DataFrame:
    text = Path(path).read_bytes().decode("utf-8-sig", errors="replace")
    first = text.splitlines()[0] if text else ""
    sep = ";" if first.count(";") > first.count(",") else ","
    df = pd.read_csv(io.StringIO(text), sep=sep, dtype=str, keep_default_na=False)
    df.columns = [c.strip().lower() for c in df.columns]
    return df


def _rows(mask: pd.Series, df: pd.DataFrame) -> str:
    rows = df.loc[mask, "_row"].tolist()
    return ", ".join(map(str, rows[:20])) + (" ..." if len(rows) > 20 else "")


def _optional_number(v) -> float:
    if v is None or str(v).strip().lower() in MISSING_WORDS:
        return np.nan
    return parse_number(v)


def _coordinate(v) -> float:
    try:
        return float(str(v).strip().replace(",", "."))
    except ValueError:
        return np.nan


def _date(v) -> pd.Timestamp:
    s = str(v).strip()
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return pd.to_datetime(s, format=fmt)
        except ValueError:
            continue
    return pd.NaT


def inside_study_area(lon: pd.Series, lat: pd.Series) -> pd.Series:
    """Point-in-polygon test against the district boundary (bounding box if missing)."""
    if S.STUDY_AREA_4326.exists():
        import geopandas as gpd
        poly = gpd.read_file(S.STUDY_AREA_4326).to_crs(C.CRS_GEOGRAPHIC).union_all()
        pts = gpd.GeoSeries(gpd.points_from_xy(lon.fillna(0), lat.fillna(0)), crs=C.CRS_GEOGRAPHIC)
        return pd.Series(pts.within(poly).to_numpy(), index=lon.index)
    x0, y0, x1, y1 = C.STUDY_AREA_BBOX
    return lon.between(x0, x1) & lat.between(y0, y1)


def validate(df: pd.DataFrame) -> tuple[pd.DataFrame, Report]:
    rep = Report()
    missing = [c for c in S.TEMPLATE_COLUMNS if c not in df.columns]
    if missing:
        rep.errors.append(f"Missing column(s): {', '.join(missing)}. "
                          f"Expected header: {','.join(S.TEMPLATE_COLUMNS)}")
        return df.iloc[0:0], rep
    extra = [c for c in df.columns if c not in S.TEMPLATE_COLUMNS]
    if extra:
        rep.warnings.append(f"Extra column(s) ignored: {', '.join(extra)}")
    for c in ("seller", "seller_name", "phone", "telefon", "satici", "satıcı"):
        if c in df.columns:
            rep.errors.append(f"Column '{c}' looks like seller information; remove it (not allowed by the brief).")

    df = df[S.TEMPLATE_COLUMNS].copy()
    df = df[~df.apply(lambda r: all(str(v).strip() == "" for v in r), axis=1)]   # skip blank lines
    df["_row"] = df.index + 2                                                   # header is row 1
    bad = pd.Series(False, index=df.index)

    def flag(mask: pd.Series, msg: str) -> None:
        nonlocal bad
        mask = mask.fillna(True)
        if mask.any():
            rep.errors.append(f"{msg} (rows {_rows(mask, df)})")
            bad |= mask

    # Required text fields
    for c in S.REQUIRED_LISTING_COLUMNS:
        flag(df[c].astype(str).str.strip() == "", f"'{c}' is empty")
    df[C.COL_ID] = df[C.COL_ID].astype(str).str.strip()
    df[C.COL_URL] = df[C.COL_URL].astype(str).str.strip()
    flag(~df[C.COL_URL].str.match(r"^https?://", na=False) & (df[C.COL_URL] != ""),
         "'url' must start with http:// or https://")
    flag(df[C.COL_ID].duplicated(keep=False) & (df[C.COL_ID] != ""), "Same listing_id appears more than once")

    # Numbers
    df[C.COL_PRICE] = df[C.COL_PRICE].map(_optional_number)
    df[C.COL_AREA] = df[C.COL_AREA].map(_optional_number)
    df["kaks"] = df["kaks"].map(_optional_number)
    df["gabari"] = df["gabari"].map(_optional_number)
    df[C.COL_LAT] = df[C.COL_LAT].map(_coordinate)
    df[C.COL_LON] = df[C.COL_LON].map(_coordinate)
    flag(df[C.COL_PRICE].isna() | (df[C.COL_PRICE] <= 0), "'price_tl' is not a positive number")
    lo, hi = C.AREA_RANGE_M2
    flag(~df[C.COL_AREA].between(lo, hi), f"'area_m2' is not a number between {lo:g} and {hi:g}")
    flag(df["kaks"].notna() & ~df["kaks"].between(0, 10), "'kaks' should be between 0 and 10 (e.g. 0.30)")
    flag(df["gabari"].notna() & ~df["gabari"].between(0, 200), "'gabari' should be metres between 0 and 200")

    # Coordinates
    flag(df[C.COL_LAT].isna() | df[C.COL_LON].isna(), "'lat'/'lon' is not a decimal number")
    swapped = df[C.COL_LAT].between(26, 45) & df[C.COL_LON].between(36, 42.5)
    if swapped.any():
        rep.warnings.append(f"lat and lon look swapped (rows {_rows(swapped, df)}); "
                            "lat is about 39.x and lon about 32.x in Gölbaşı")
    flag(~inside_study_area(df[C.COL_LON], df[C.COL_LAT]) & df[C.COL_LAT].notna(),
         "Point is outside the Gölbaşı boundary")

    # Dates
    dates = df[C.COL_DATE].map(_date)
    flag(dates.isna() & (df[C.COL_DATE].astype(str).str.strip() != ""),
         "'date_collected' must be YYYY-MM-DD (or DD.MM.YYYY)")
    flag(dates > pd.Timestamp.today().normalize() + pd.Timedelta(days=1), "'date_collected' is in the future")
    df[C.COL_DATE] = dates.dt.strftime("%Y-%m-%d")
    if dates.notna().any():
        span = (dates.max() - dates.min()).days
        if span > MAX_COLLECTION_DAYS:
            rep.warnings.append(f"Collection period is {span} days; the brief asks for a short period (~2 months).")

    # Categories (Turkish values are mapped to the English categories of config.py)
    for col in C.CATEGORICAL_FEATURES:
        raw = df[col].astype(str).str.strip()
        norm = raw.map(lambda v, c=col: normalise_category(c, v if v else None))
        unknown = (norm == "Other") & (raw != "") & raw.str.lower().ne("other")
        if unknown.any():
            vals = sorted(set(raw[unknown]))[:10]
            rep.warnings.append(f"'{col}': unknown value(s) {vals} mapped to 'Other' (rows {_rows(unknown, df)}). "
                                f"Allowed: {', '.join(C.CATEGORICAL_FEATURES[col])}")
        df[col] = norm

    # Label
    df[C.COL_TARGET] = (df[C.COL_PRICE] / df[C.COL_AREA]).round(2)
    lo, hi = C.UNIT_PRICE_RANGE
    flag(df[C.COL_TARGET].notna() & ~df[C.COL_TARGET].between(lo, hi),
         f"unit_tl_m2 (price_tl / area_m2) outside the plausible range {lo:g}-{hi:g} TL/m²; check price and m²")

    good = df[~bad].drop(columns="_row").reset_index(drop=True)
    if bad.any():
        rep.warnings.append(f"{int(bad.sum())} row(s) with errors were left out; {len(good)} valid row(s).")
    return good, rep


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv", type=Path, help="manually filled listing CSV (keep it in data/raw/)")
    ap.add_argument("--collector", help="name added as a 'collector' column (e.g. Ahmet or Asli)")
    args = ap.parse_args(argv)

    good, rep = validate(read_listing_csv(args.csv))
    if args.collector:
        good["collector"] = args.collector
    C.RAW_DIR.mkdir(parents=True, exist_ok=True)
    stem = args.csv.stem
    out = C.RAW_DIR / f"{stem}_validated.csv"
    good.to_csv(out, index=False)
    (C.RAW_DIR / f"{stem}_validation_report.txt").write_text(rep.text(), encoding="utf-8")
    print(rep.text())
    print(f"\n{len(good)} valid listing(s) written to {out.relative_to(C.ROOT)} (private, git-ignored)")
    if len(good):
        print(good[C.COL_TARGET].describe().round(1).to_string())
    return 1 if rep.errors else 0


if __name__ == "__main__":
    sys.exit(main())
