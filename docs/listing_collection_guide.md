# Manual listing collection guide

Each group member collects **150 "Satılık Arsa" listings in Gölbaşı (Ankara)
by hand** from publicly visible listing pages. Together we need at least 300
listings after cleaning.

## Rules (from the project brief)

* Collect manually. No scraping tools, bots, browser automation or any code
  that downloads or reads listing pages. This repository contains none.
* Follow the terms of use of every website used.
* **Never record seller names or phone numbers.** `from_whom` records only
  the category (owner, real estate office, ...).
* Keep the URL of every listing as its reference.
* Collect all listings within a short period (about two months at most) and
  write the date in `date_collected`.
* To avoid collecting the same listing twice, split the district between the
  two collectors (for example by neighbourhood) before starting.

## Where the file goes

Copy `data/templates/listing_template.csv` to `data/raw/` and fill it in
(Excel or LibreOffice: save as CSV, comma or semicolon separated, UTF-8):

* `data/raw/listings_ahmet.csv`
* `data/raw/listings_asli.csv`

`data/raw/` is git-ignored. These files contain URLs and listing numbers and
must **never** be committed; they go only into the private report appendix.

## Columns

| Column | What to write | Example |
|---|---|---|
| `listing_id` | İlan No shown on the listing | `152349871` |
| `url` | Full address of the listing page | `https://www.emlakjet.com/ilan/...` |
| `price_tl` | Asking price (Fiyat), TL | `2.500.000` or `2500000` |
| `area_m2` | Parcel area (m²) | `500` |
| `zoning` | İmar Durumu, as written on the ad | `Konut`, `Tarla`, `Villa`, `Ticari + Konut`, `Bağ & Bahçe`, `Sanayi` |
| `kaks` | KAKS (Emsal); leave empty if "Belirtilmemiş" | `0,30` |
| `gabari` | Gabari in metres; leave empty if not given | `6,50` |
| `title_deed` | Tapu Durumu | `Müstakil Parsel`, `Hisseli Tapu`, `Tahsis`, `Zilliyet` |
| `from_whom` | Kimden (category only) | `Sahibinden`, `Emlak Ofisinden`, `İnşaat Firmasından`, `Bankadan` |
| `lat` | Latitude of the parcel centre, decimal degrees | `39.7881` |
| `lon` | Longitude of the parcel centre, decimal degrees | `32.8065` |
| `date_collected` | Day you recorded the listing | `2026-12-18` |

Turkish values are converted to the English categories in `src/config.py`
automatically. Unknown values become `Other` and are listed as warnings.

### Coordinates

Take the location from the map on the listing page (or the parcel the ad
points to) and write the centre of the parcel in decimal degrees
(WGS 84). In Gölbaşı the latitude is about 39.5-39.9 and the longitude about
32.6-33.1. Use a dot or a comma as the decimal sign, but do not swap the two
numbers.

## Validate each file

```bash
python -m src.pipeline.listings data/raw/listings_ahmet.csv --collector Ahmet
python -m src.pipeline.listings data/raw/listings_asli.csv  --collector Asli
```

The script never opens the URLs. It checks every row and writes
`data/raw/<name>_validated.csv` (valid rows only, with
`unit_tl_m2 = price_tl / area_m2`) and a report with spreadsheet row numbers.
A row is rejected when:

* a required value (`listing_id`, `url`, `price_tl`, `area_m2`, `zoning`,
  `lat`, `lon`, `date_collected`) is empty or not a number;
* the URL does not start with `http://` or `https://`;
* the same `listing_id` appears twice in the file;
* the point is outside the Gölbaşı boundary (or the bounding box in
  `src/config.py` before the boundary is downloaded);
* `area_m2` or `unit_tl_m2` is outside the plausible ranges in `src/config.py`
  (20 m² to 2,000,000 m², 50 to 250,000 TL/m²), or KAKS/gabari are impossible;
* the date is not a valid date or is in the future.

Fix the rows in your CSV and run the script again until it reports no errors.

## Merge and clean (both files)

```bash
python -m src.pipeline.merge_listings
```

See the cleaning rules in the "Merging" section of the README.
