"""
Land Parcel Valuation – web GIS decision-support application (Streamlit).

Run locally:
    streamlit run app/streamlit_app.py

Every page shows the project title, the group members and the supervisor,
and a note that the results are guidance only.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

import common as S
import maps as M
import ui as U
from src import config as C
from src import registry
from src.data_io import dataset_paths, read_uploaded_table, validate_listings
from src.features_local import apply_facility_table, scenario_columns, with_new_facility
from src.update_model import before_after_table, retrain
from src.value_map import INDEX_LABELS, index_class, predict_grid

st.set_page_config(page_title="Land Parcel Valuation | CME434", page_icon="🗺️", layout="wide")

from i18n import language_switch, num, pct, t, tl, tr_message  # noqa: E402

# Page names are the values of the page menu; they stay in English in the code
# and are shown in the chosen language with t().
PAGES = [
    "Map & valuation",
    "Fair-price check",
    "Search listings",
    "Scenarios",
    "Price index map",
    "Upload data & update model",
    "Model performance",
    "Downloads",
    "About & data sources",
]

# Plain-language explanations of the terms used in the app. Shown as help
# tooltips next to inputs and as a glossary on the About page.
GLOSSARY = {
    "TL/m²": "Price per square metre: the total price divided by the parcel area.",
    "KAKS (emsal)": "Floor area ratio: how much floor area may be built, as a multiple of the parcel area. "
                    "KAKS 0.30 on a 500 m² parcel allows 150 m² of floor area in total. More building rights "
                    "usually make a parcel more valuable. Farmland often has no KAKS.",
    "Gabari": "The maximum building height in metres allowed by the zoning plan.",
    "Zoning (imar durumu)": "What the parcel may be used for under the zoning plan: housing, commerce, villas, "
                            "farming and so on.",
    "Title deed (tapu durumu)": "Separate parcel: the whole parcel has its own title. Shared title (hisseli): "
                                "several owners share one title, which usually lowers the price per m².",
    "Standard parcel": "A 500 m² residential parcel with KAKS 0.30 and a 6.5 m height limit, sold by its owner. "
                       "The maps value this same parcel everywhere, so only the location changes the value.",
    "Price index": "The value of a location compared with a typical location in Gölbaşı. 100 = the district "
                   "median, 150 = 50 % above it, 70 = 30 % below it.",
    "Underpriced / Fair / Overpriced": "The asking price compared with the model's estimate for the same parcel. "
                                       "Within ±15 % = Fair; more than 15 % below = Underpriced (a possible "
                                       "bargain); more than 15 % above = Overpriced.",
    "Spatial cross-validation": "The model is tested on areas (2 km blocks) that it never saw during training, "
                                "so the accuracy is not inflated by similar listings next door.",
    "R²": "The share of the differences in price that the model explains: 1 = perfect, 0 = no better than "
          "always guessing the average.",
}


def gloss(term: str) -> str:
    """The glossary text of a term, in the chosen language."""
    return t(GLOSSARY[term])


def page_intro(title: str, what: str, steps: list[str] | None = None):
    """Numbered page title plus the line that says what the page does and the steps to use it."""
    page = st.session_state.get("_current_page", PAGES[0])
    U.page_head(PAGES.index(page) + 1 if page in PAGES else 1, title, what, steps)


explain = U.explain

# Columns whose values are words (shown translated in tables and pop-ups).
WORD_COLUMNS = ("zoning", "value_class", "title_deed", "from_whom")


def shown(df: pd.DataFrame) -> pd.DataFrame:
    """A copy of a table for display: word values and column names in the chosen language."""
    out = df.copy()
    for c in WORD_COLUMNS:
        if c in out.columns:
            out[c] = out[c].map(lambda v: t(v) if isinstance(v, str) else v)
    return out.rename(columns=display_names())


def class_legend() -> str:
    """Inline legend of the listing dot colours."""
    parts = [f"<span style='color:{S.CLASS_COLORS[k]};font-size:1.1rem'>●</span> {t(k)}"
             for k in ("Underpriced", "Fair", "Overpriced")]
    return " &nbsp; ".join(parts)


# ---------------------------------------------------------------------------
# Header and footer (shown on every page)
# ---------------------------------------------------------------------------
def header():
    members = " · ".join(f"{n} ({no})" for n, no in C.GROUP_MEMBERS)
    U.hero(t("Web GIS decision support · land value"),
           t(C.PROJECT_TITLE),
           [t("Study area: {area}", area=t(C.STUDY_AREA_NAME)), t(C.COURSE), t("Unit: TL/m²")],
           f"<b>{t('Group members')}:</b> {members}<br><b>{t('Supervisor')}:</b> {C.SUPERVISOR}")
    if dataset_paths()["mode"] == "synthetic":
        st.error(t("DEMO MODE: the app is running on SYNTHETIC test data generated by "
                   "`src/make_synthetic_sample.py`. These are not real listings or real land values."))


def footer():
    b = S.bundle()
    members = ", ".join(n for n, _ in C.GROUP_MEMBERS)
    st.markdown(
        f"<div class='lv-footer'><div class='lv-warn'><b>{t('Disclaimer')}:</b> {t(C.DISCLAIMER)}</div>"
        + t("Model: {model}, trained {date} on {n} listings. All processing runs on this application's own "
            "backend; no external data service is called.", model=f"{b.label} {b.version}", date=b.trained_at,
            n=b.n_train)
        + f"<br>{t(C.PROJECT_TITLE)} · {members} · {t('Supervisor')}: {C.SUPERVISOR}</div>",
        unsafe_allow_html=True)


PAGE_ICONS = {
    "Map & valuation": "map", "Fair-price check": "price_check", "Search listings": "search",
    "Scenarios": "tune", "Price index map": "bar_chart", "Upload data & update model": "upload_file",
    "Model performance": "insights", "Downloads": "download", "About & data sources": "info",
}


def sidebar() -> tuple[str, str]:
    sb = st.sidebar
    language_switch(sb)
    team = "<br>".join(f"{n} <span style='color:#5b6b68'>· {no}</span>" for n, no in C.GROUP_MEMBERS)
    sb.markdown(
        f"<div class='lv-side-brand'>{t('Gölbaşı Land Value')}</div>"
        f"<div class='lv-side-title'>{t(C.PROJECT_TITLE)}</div>"
        f"<div class='lv-side-team'><div class='lv-role'>{t('Group members')}</div>{team}"
        f"<div class='lv-role'>{t('Supervisor')}</div>{C.SUPERVISOR}</div>"
        f"<div class='lv-side-label'>{t('Pages')}</div>", unsafe_allow_html=True)
    page = sb.radio("Page", PAGES, format_func=lambda p: f":material/{PAGE_ICONS[p]}: {t(p)}",
                    label_visibility="collapsed")
    st.session_state["_current_page"] = page
    sb.divider()
    sb.markdown(f"<div class='lv-side-label'>{t('Map and model')}</div>", unsafe_allow_html=True)
    basemap = sb.selectbox(t("Background map (optional)"), list(M.BASEMAPS), index=M.DEFAULT_BASEMAP,
                           format_func=t,
                           help=t("The background map is only decoration. Choose 'None' to run "
                                  "without any online service."))
    b = S.bundle()
    r2 = b.metrics.get('spatial_cv', {}).get('R2', float('nan'))
    sb.markdown(f"<div class='lv-side-model'><b>{t('Model')}:</b> {b.label} {b.version}<br>"
                f"<b>{t('Trained')}:</b> {b.trained_at}<br>"
                f"<b>{t('Spatial-CV R²')}:</b> {num(r2, 3)}</div>",
                unsafe_allow_html=True)
    return page, basemap


def map_center():
    g = S.grid()
    return [float(g[C.COL_LAT].median()), float(g[C.COL_LON].median())]


# Readable names for table columns and map pop-ups (English; shown with t()).
DISPLAY = {
    "zoning": "Zoning", C.COL_AREA: "Area (m²)", C.COL_PRICE: "Asking price (TL)",
    C.COL_TARGET: "Asking price (TL/m²)", "predicted_tl_m2": "Model estimate (TL/m²)",
    "value_class": "Value class", "kaks": "KAKS (emsal)", "gabari": "Gabari (m)",
    "title_deed": "Title deed", "from_whom": "Listed by", C.COL_DATE: "Date recorded",
    "dist_m": "Distance (m)", "asking/predicted %": "Asking / estimate (%)",
    C.COL_LAT: "Latitude", C.COL_LON: "Longitude",
}


def display_names() -> dict:
    return {k: t(v) for k, v in DISPLAY.items()}


PARCEL_POPUP = ["zoning", C.COL_AREA, C.COL_PRICE, C.COL_TARGET, "predicted_tl_m2", "value_class",
                "kaks", "gabari", "title_deed", "from_whom", C.COL_DATE]


def parcel_inputs(prefix: str, defaults: dict | None = None) -> dict:
    d = {**C.REFERENCE_PARCEL, **(defaults or {})}
    st.caption(t("Parcel details. The starting values describe the standard example parcel (500 m², residential, "
                 "KAKS 0.30); replace them with the details of the parcel you want to value. Hover over the ? "
                 "icons for explanations."))
    c1, c2 = st.columns(2)
    zoning_opts = C.CATEGORICAL_FEATURES["zoning"]
    title_opts = C.CATEGORICAL_FEATURES["title_deed"]
    who_opts = C.CATEGORICAL_FEATURES["from_whom"]
    zoning = c1.selectbox(t("Zoning"), zoning_opts, format_func=t,
                          index=zoning_opts.index(d["zoning"]) if d["zoning"] in zoning_opts else 0, key=f"{prefix}_z",
                          help=gloss("Zoning (imar durumu)"))
    area = c2.number_input(t("Area (m²)"), 20.0, 2_000_000.0, float(d[C.COL_AREA]), step=50.0, key=f"{prefix}_a",
                           format="%.0f",
                           help=t("The size of the parcel (or of the share for sale) in square metres."))
    title = c1.selectbox(t("Title deed"), title_opts, format_func=t,
                         index=title_opts.index(d["title_deed"]) if d["title_deed"] in title_opts else 0,
                         key=f"{prefix}_t", help=gloss("Title deed (tapu durumu)"))
    who = c2.selectbox(t("Listed by"), who_opts, format_func=t,
                       index=who_opts.index(d["from_whom"]) if d["from_whom"] in who_opts else 0, key=f"{prefix}_w",
                       help=t("Who published the listing: the owner, a real-estate office, a construction "
                              "company or a bank."))
    kaks_known = st.checkbox(t("The listing gives a KAKS (emsal)"), value=(d.get("kaks") or -1) >= 0,
                             key=f"{prefix}_kk",
                             help=t("Untick this when the listing gives no KAKS / emsal, which is common for "
                                    "farmland. The model then treats KAKS as 'not stated'."))
    c3, c4 = st.columns(2)
    kaks = c3.number_input(t("KAKS (emsal)"), 0.0, 5.0, max(float(d.get("kaks") or 0.3), 0.0), step=0.05,
                           key=f"{prefix}_k", disabled=not kaks_known, help=gloss("KAKS (emsal)"))
    gabari = c4.number_input(t("Gabari (m)"), 0.0, 60.0,
                             max(float(d.get("gabari") or 0.0), 0.0), step=0.5, key=f"{prefix}_g",
                             help=gloss("Gabari") + " " + t("Enter 0 when the listing does not state it."))
    return {"zoning": zoning, C.COL_AREA: area, "kaks": kaks if kaks_known else -1.0,
            "gabari": gabari if gabari > 0 else -1.0, "title_deed": title, "from_whom": who}


def clicked_point(out) -> tuple[float, float] | None:
    if not out:
        return None
    obj = out.get("last_object_clicked")
    clk = out.get("last_clicked")
    p = clk or obj
    if p and p.get("lat") is not None:
        return float(p["lng"]), float(p["lat"])
    return None


def nearest_listing(lp: pd.DataFrame, lon, lat):
    d = np.hypot((lp[C.COL_LON] - lon) * np.cos(np.radians(lat)), lp[C.COL_LAT] - lat) * 111_320
    i = int(np.argmin(d))
    return lp.iloc[i], float(d.iloc[i])


def popup_labels() -> dict:
    return display_names()


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
def page_map(basemap):
    page_intro(
        t("Map & valuation"),
        t("Shows the estimated land value across Gölbaşı and gives a value for any location you click."),
        [t("Choose a colour layer: the value in TL/m², or the price index (100 = a typical location)."),
         t("Click anywhere on the map. The estimate appears on the right."),
         t("On the right, replace the example parcel details with your own parcel; the estimate updates."),
         t("To check whether a listing's asking price is fair, use the Fair-price check page.")])
    g = S.grid(); pred, idx, med = S.grid_prediction(); lp = S.listing_predictions()
    left, right = st.columns([3, 2])
    with left:
        layer = st.radio(t("Colour layer"), ["Predicted TL/m²", "Price index", "None"], horizontal=True,
                         format_func=t,
                         help=t("Both layers show the standard parcel:") + " " + gloss("Standard parcel"))
        m = M.base_map(map_center(), 12, basemap, S.boundary())
        if layer == "Predicted TL/m²":
            vmin, vmax = np.percentile(pred, 2), np.percentile(pred, 98)
            rgba, b = M.grid_image(g[C.COL_LON], g[C.COL_LAT], pred, vmin=vmin, vmax=vmax)
            M.add_overlay(m, rgba, b, t("Predicted TL/m²"))
            M.add_colorbar(m, t("Predicted value, standard parcel"), vmin, vmax)
        elif layer == "Price index":
            M.index_overlay(m, g[C.COL_LON], g[C.COL_LAT], idx)
            M.add_legend(m, t("Price index"), M.index_legend())
        M.add_listings(m, lp, "value_class", S.CLASS_COLORS, name=t("Listings"), popup_cols=PARCEL_POPUP,
                       labels=popup_labels())
        out = st_folium(M.finish(m), height=U.MAP_HEIGHT, use_container_width=True, key="map_main",
                        returned_objects=["last_clicked", "last_object_clicked"])
        st.markdown(t("**Dots = listings**, coloured by their asking price compared with the model's estimate:")
                    + " " + class_legend() + " " + t("(±15 % = Fair). Click a dot to see its details."),
                    unsafe_allow_html=True)
    with right:
        pt = clicked_point(out)
        if pt is None:
            U.empty_state(t("Click on the map to value a location"),
                          t("The estimate for the clicked point and your parcel details will appear here."))
            U.cards([(t("Study-area median"), f"{num(med)} TL/m²", t("standard parcel, price index 100"), "accent")])
            return
        lon, lat = pt
        st.session_state["last_point"] = pt
        U.section(t("Selected location: {lat} N, {lon} E", lat=num(lat, 5), lon=num(lon, 5)))
        parcel = parcel_inputs("map")
        r = S.predict_point(lon, lat, parcel)
        if not r["inside"]:
            st.warning(t("This point is outside the study area grid; the prediction uses the nearest cell "
                         "and is not reliable."))
        diff = r["index"] - 100
        total = r["unit_tl_m2"] * parcel[C.COL_AREA]
        U.section(t("Estimate"))
        U.cards([(t("Predicted unit value"), f"{num(r['unit_tl_m2'])} TL/m²", t("per square metre"), "brand"),
                 (t("Price index"), num(r["index"]),
                  t("{diff} vs the district median (100)", diff=pct(diff, sign=True)), "accent"),
                 (t("Whole parcel"), tl(total),
                  t("{area} m² × unit value", area=num(parcel[C.COL_AREA])), "brand")])
        values = dict(area=num(parcel[C.COL_AREA]), zoning=t(parcel["zoning"]).lower(),
                      unit=num(r["unit_tl_m2"]), total=tl(total), index=num(r["index"]), diff=pct(abs(diff)))
        if diff > 0.5:
            explain(t("A {area} m² {zoning} parcel at this point is estimated at <b>{unit} TL/m²</b>, about "
                      "<b>{total}</b> in total. With a price index of {index}, this location is {diff} more "
                      "expensive than a typical location in Gölbaşı (index 100).", **values))
        elif diff < -0.5:
            explain(t("A {area} m² {zoning} parcel at this point is estimated at <b>{unit} TL/m²</b>, about "
                      "<b>{total}</b> in total. With a price index of {index}, this location is {diff} cheaper "
                      "than a typical location in Gölbaşı (index 100).", **values))
        else:
            explain(t("A {area} m² {zoning} parcel at this point is estimated at <b>{unit} TL/m²</b>, about "
                      "<b>{total}</b> in total. With a price index of {index}, this location is about the same "
                      "as a typical location in Gölbaşı (index 100).", **values))
        lst, dist = nearest_listing(lp, lon, lat)
        with st.expander(t("Nearest listing ({dist} m away)", dist=num(dist)), expanded=dist < 60):
            if pd.notna(lst.get("ratio_ask_to_pred")):
                p_ = (lst["ratio_ask_to_pred"] - 1) * 100
                if p_ >= 0:
                    st.markdown(t("Its asking price is **{pct} above** the model's estimate, so it is classed as "
                                  "**{cls}**.", pct=pct(abs(p_)), cls=t(lst["value_class"])))
                else:
                    st.markdown(t("Its asking price is **{pct} below** the model's estimate, so it is classed as "
                                  "**{cls}**.", pct=pct(abs(p_)), cls=t(lst["value_class"])))
            row = shown(lst[[c for c in PARCEL_POPUP if c in lst.index]].to_frame().T)
            st.dataframe(row.T.astype(str).rename(columns=lambda c: t("value")), width="stretch")
        with st.expander(t("Location features used by the model (from the local feature store)")):
            feats = {k: v for k, v in r["features"].items() if k not in ("inside_grid",)}
            st.dataframe(pd.Series(feats, name=t("value")).to_frame(), width="stretch")


def page_fair_price(basemap):
    page_intro(
        t("Fair-price check for buyers"),
        t("Tells you whether an asking price is reasonable by comparing it with the model's estimate for the "
          "same parcel."),
        [t("Choose a listing from the dataset, or choose 'Enter a new parcel'."),
         t("For a new parcel: click its location on the map, then replace the example details and the example "
           "asking price with the real ones."),
         t("Read the verdict under the numbers: Underpriced, Fair or Overpriced.")])
    tol = st.slider(t("Fair band (± % around the predicted value)"), 5, 30, int(C.FAIR_PRICE_TOLERANCE * 100),
                    help=t("How far the asking price may be from the model's estimate and still count as fair. "
                           "15 % is the default of this project.")) / 100
    lp = S.listing_predictions()
    mode = st.radio(t("Parcel"), ["Select an existing listing", "Enter a new parcel"], horizontal=True,
                    format_func=t)
    if mode == "Select an existing listing":
        labels = [t("Listing {n} · {zoning} · {area} m² · asking {price} TL", n=i + 1, zoning=t(r.zoning),
                    area=num(r[C.COL_AREA]), price=num(r[C.COL_PRICE]))
                  for i, r in lp.iterrows()]
        i = st.selectbox(t("Listing"), range(len(lp)), format_func=lambda k: labels[k])
        r = lp.iloc[i]
        lon, lat = float(r[C.COL_LON]), float(r[C.COL_LAT])
        parcel = {k: r[k] for k in ("zoning", C.COL_AREA, "kaks", "gabari", "title_deed", "from_whom") if k in r.index}
        asking = float(r[C.COL_PRICE])
        pred_unit = float(r["predicted_tl_m2"])
        st.caption(t("For listings in the dataset the prediction is spatial out-of-fold: the model that "
                     "values this listing was trained without the listings in its 2 km block."))
    else:
        last = st.session_state.get("last_point")
        st.write(t("Click the parcel location on the map, or type the coordinates."))
        m = M.base_map(map_center(), 12, basemap, S.boundary())
        if last:
            import folium
            folium.Marker([last[1], last[0]]).add_to(m)
        out = st_folium(M.finish(m), height=U.MAP_HEIGHT_SMALL, use_container_width=True, key="map_fair",
                        returned_objects=["last_clicked"])
        pt = clicked_point(out) or last or (map_center()[1], map_center()[0])
        st.session_state["last_point"] = pt
        c1, c2 = st.columns(2)
        lat = c1.number_input(t("Latitude"), value=float(pt[1]), format="%.6f",
                              help=t("Filled in from your click on the map; you can also type it."))
        lon = c2.number_input(t("Longitude"), value=float(pt[0]), format="%.6f",
                              help=t("Filled in from your click on the map; you can also type it."))
        parcel = parcel_inputs("fair")
        asking = st.number_input(t("Asking price of the whole parcel (TL), example value: replace it"), 1_000.0, 1e11,
                                 2_500_000.0, step=50_000.0,
                                 help=t("The total price the seller asks for the parcel, not the price per m²."))
        res = S.predict_point(lon, lat, parcel)
        pred_unit = res["unit_tl_m2"]
        if not res["inside"]:
            st.warning(t("The location is outside the study area; the result is not reliable."))

    area = float(parcel[C.COL_AREA])
    pred_total = pred_unit * area
    ratio = asking / pred_total
    label = S.value_class(ratio, tol)
    color = S.CLASS_COLORS[label]
    diff = (ratio - 1) * 100
    U.section(t("Result"))
    U.verdict(t(label), color, t("Fair band: {low} – {high} TL ({band} around the estimate)",
                                 low=num(pred_total * (1 - tol)), high=num(pred_total * (1 + tol)),
                                 band="±" + pct(tol * 100)))
    U.cards([(t("Asking price"), tl(asking), f"{num(asking / area)} TL/m²", "muted"),
             (t("Predicted value"), tl(pred_total), f"{num(pred_unit)} TL/m²", "brand"),
             (t("Asking / predicted"), pct(ratio * 100),
              t("{diff} compared with the estimate", diff=pct(diff, sign=True)), color)])
    v = dict(asking=tl(asking), pct=pct(abs(diff)), estimate=tl(pred_total), band=pct(tol * 100),
             limit=tl(pred_total * (1 + tol)))
    if label == "Fair" and diff >= 0:
        explain(t("The asking price ({asking}) is <b>{pct} above</b> the model's estimate for this parcel "
                  "({estimate}). It is within ±{band} of the estimate, so it is <b>fair</b>.", **v))
    elif label == "Fair":
        explain(t("The asking price ({asking}) is <b>{pct} below</b> the model's estimate for this parcel "
                  "({estimate}). It is within ±{band} of the estimate, so it is <b>fair</b>.", **v))
    elif label == "Overpriced":
        explain(t("The asking price ({asking}) is <b>{pct} above</b> the model's estimate for this parcel "
                  "({estimate}). It is more than {band} above the estimate, so it is <b>overpriced</b>; a fair "
                  "price would be at most {limit}.", **v))
    else:
        explain(t("The asking price ({asking}) is <b>{pct} below</b> the model's estimate for this parcel "
                  "({estimate}). It is more than {band} below the estimate, so it is <b>underpriced</b>, a "
                  "possible bargain (check the listing for a reason, such as a shared title).", **v))
    near = lp.assign(dist_m=np.hypot((lp[C.COL_LON] - lon) * np.cos(np.radians(lat)), lp[C.COL_LAT] - lat) * 111_320)
    near = near[near["dist_m"] > 1].nsmallest(5, "dist_m")
    U.section(t("Comparable listings nearby"))
    st.caption(t("The five closest listings, to compare prices."))
    st.dataframe(shown(near[["dist_m", "zoning", C.COL_AREA, C.COL_PRICE, C.COL_TARGET, "predicted_tl_m2",
                             "value_class"]].round(0)), width="stretch", hide_index=True)


def page_search(basemap):
    page_intro(
        t("Search listings by budget, area and zoning"),
        t("Finds listings that match your budget and needs, best value first."),
        [t("Set your maximum budget, the parcel size and the zoning types you want."),
         t("Choose which value classes to show (Underpriced and Fair are selected by default)."),
         t("The numbered points on the map match the rows of the table: 1 is the best value for money.")])
    lp = S.listing_predictions()
    c1, c2, c3 = st.columns(3)
    budget = c1.number_input(t("Maximum budget (TL)"), 0.0, 1e11, float(np.percentile(lp[C.COL_PRICE], 75)),
                             step=100_000.0)
    amin, amax = c2.slider(t("Area (m²)"), 0, int(lp[C.COL_AREA].quantile(0.99)) + 1,
                           (0, int(lp[C.COL_AREA].quantile(0.99)) + 1))
    zonings = c3.multiselect(t("Zoning"), sorted(lp["zoning"].unique()), default=sorted(lp["zoning"].unique()),
                             format_func=t)
    classes = st.multiselect(t("Value class"), ["Underpriced", "Fair", "Overpriced"], default=["Underpriced", "Fair"],
                             format_func=t, help=gloss("Underpriced / Fair / Overpriced"))
    top = st.slider(t("Show the best N options"), 5, 100, 20)
    f = lp[(lp[C.COL_PRICE] <= budget) & lp[C.COL_AREA].between(amin, amax) & lp["zoning"].isin(zonings)
           & lp["value_class"].isin(classes)].sort_values("ratio_ask_to_pred")
    st.write(t("**{n}** listings match. Best value first: listings whose asking price is lowest compared "
               "with the model's estimate come first.", n=len(f)))
    best = f.head(top).reset_index(drop=True)
    m = M.base_map(map_center(), 12, basemap, S.boundary())
    M.add_listings(m, lp, "value_class", {k: "#cccccc" for k in S.CLASS_COLORS}, name=t("All listings"), radius=3)
    M.add_listings(m, best, "value_class", S.CLASS_COLORS, name=t("Best options"), radius=7,
                   popup_cols=PARCEL_POPUP, labels=popup_labels())
    import folium
    for i, r in best.iterrows():
        folium.Marker([r[C.COL_LAT], r[C.COL_LON]], icon=folium.DivIcon(
            html=f"<div style='font-size:11px;font-weight:800;color:#0c4a45;margin:-18px 0 0 6px;"
                 f"text-shadow:0 0 3px #fff,0 0 3px #fff'>{i + 1}</div>")).add_to(m)
    M.add_legend(m, t("Value class"), [(t(k), S.CLASS_COLORS[k]) for k in ("Underpriced", "Fair", "Overpriced")])
    st_folium(M.finish(m), height=U.MAP_HEIGHT, use_container_width=True, key="map_search", returned_objects=[])
    show = best.copy()
    show.index = show.index + 1
    show["asking/predicted %"] = (show["ratio_ask_to_pred"] * 100).round(0)
    st.dataframe(shown(show[["zoning", C.COL_AREA, C.COL_PRICE, C.COL_TARGET, "predicted_tl_m2", "asking/predicted %",
                             "value_class", "kaks", "title_deed", C.COL_LAT, C.COL_LON]].round(1)),
                 width="stretch")


def page_scenarios(basemap):
    page_intro(
        t("Scenarios: what if?"),
<<<<<<< HEAD
<<<<<<< HEAD
        t("See how land values would change if something new were built nearby, or if the building rights "
          "(KAKS / emsal) or the zoning changed."),
        [t("Pick one of the three tabs below."),
         t("Make the change."),
         t("Compare the value today with the value after the change.")])
    tab1, tab2, tab3 = st.tabs([t("New facility nearby"), t("One parcel: KAKS or zoning"),
                                t("Whole district: KAKS")])
=======
        t("Shows how land values would change if something new were built nearby, or if the building rights "
          "(KAKS / emsal) or the zoning of a parcel changed. The model re-calculates the value with the change."),
        [t("Pick one of the three tabs below."),
         t("Make the change (place a new facility, or set a new KAKS or zoning)."),
         t("Compare 'Current' (today) with 'Scenario' (after the change).")])
    tab1, tab2, tab3 = st.tabs([t("New facility (metro, park, ...)"), t("Change emsal / zoning of a parcel"),
                                t("Change emsal for the whole area")])
>>>>>>> feature/language-switch
=======
        t("See how land values would change if something new were built nearby, or if the building rights "
          "(KAKS / emsal) or the zoning changed."),
        [t("Pick one of the three tabs below."),
         t("Make the change."),
         t("Compare the value today with the value after the change.")])
    tab1, tab2, tab3 = st.tabs([t("New facility nearby"), t("One parcel: KAKS or zoning"),
                                t("Whole district: KAKS")])
>>>>>>> ui/clearer-scenario-texts
    g = S.grid(); b = S.bundle(); pred, idx, med = S.grid_prediction()
    note = t("The model learned from listing prices. A change here shows a pattern in those prices, "
             "not a proven cause.")

    with tab1:
        cols = scenario_columns(g.columns)
        if not cols:
            st.warning(t("The feature grid has no distance columns that the scenario tool can change."))
        else:
<<<<<<< HEAD
<<<<<<< HEAD
            st.markdown(t("Choose a facility, **click the map** where it would be built, then press **Run scenario**. "
                          "Green = land becomes more valuable, red = less valuable."))
            kind = st.selectbox(t("Facility type"), list(cols), format_func=t,
                                help=t("Places that would now be closer to this kind of facility are valued again. "
                                       "Places that already have one closer do not change."))
=======
            st.markdown(t("Imagine a new metro station, park, school, hospital or main road. Pick its type, **click "
                          "on the map where it would be built**, then press **Run scenario**. The map then shows how "
                          "the value of nearby land would change: green = value goes up, red = value goes down."))
            kind = st.selectbox(t("Facility type"), list(cols), format_func=t,
                                help=t("The model recalculates the distance from every nearby cell to the nearest "
                                       "facility of this type and predicts the value again."))
>>>>>>> feature/language-switch
=======
            st.markdown(t("Choose a facility, **click the map** where it would be built, then press **Run scenario**. "
                          "Green = land becomes more valuable, red = less valuable."))
            kind = st.selectbox(t("Facility type"), list(cols), format_func=t,
                                help=t("Places that would now be closer to this kind of facility are valued again. "
                                       "Places that already have one closer do not change."))
>>>>>>> ui/clearer-scenario-texts
            m = M.base_map(map_center(), 12, basemap, S.boundary())
            pt = st.session_state.get("scenario_point")
            if pt:
                import folium
                folium.Marker([pt[1], pt[0]], tooltip=t("New facility"), icon=folium.Icon(color="red")).add_to(m)
            ch = st.session_state.get("scenario_change")
            if ch is not None and ch["kind"] == kind and ch["point"] == pt:
                rgba, bnd = M.grid_image(ch["lon"], ch["lat"], ch["pct"], cmap="RdYlGn", vmin=-ch["vmax"], vmax=ch["vmax"])
                M.add_overlay(m, rgba, bnd, t("Change (%)"))
                M.add_colorbar(m, t("Change in value"), -ch["vmax"], ch["vmax"], "RdYlGn", unit="%")
            out = st_folium(M.finish(m), height=U.MAP_HEIGHT, use_container_width=True, key="map_scen",
                            returned_objects=["last_clicked"])
            new_pt = clicked_point(out)
            if new_pt and new_pt != pt:
                st.session_state["scenario_point"] = new_pt
                st.rerun()
            if pt and st.button(t("Run scenario"), type="primary"):
                col = cols[kind]
                g2 = with_new_facility(g, col, pt[0], pt[1])
                changed = np.flatnonzero(g2[col].to_numpy() < g[col].to_numpy() - 1e-6)
                if len(changed) == 0:
<<<<<<< HEAD
<<<<<<< HEAD
                    st.info(t("There is already a {kind} closer to every place, so this new one changes nothing. "
                              "Try a place far from the existing ones.", kind=t(kind).lower()))
=======
                    st.info(t("The new facility is not closer than the existing ones to any cell."))
>>>>>>> feature/language-switch
=======
                    st.info(t("There is already a {kind} closer to every place, so this new one changes nothing. "
                              "Try a place far from the existing ones.", kind=t(kind).lower()))
>>>>>>> ui/clearer-scenario-texts
                else:
                    new = predict_grid(b, g2.iloc[changed])
                    chg = 100 * (new / pred[changed] - 1)
                    st.session_state["scenario_change"] = {
                        "kind": kind, "point": pt, "lon": g[C.COL_LON].to_numpy()[changed],
                        "lat": g[C.COL_LAT].to_numpy()[changed], "pct": chg,
                        "vmax": float(max(np.percentile(np.abs(chg), 99), 1.0))}
                    st.rerun()
            if ch is not None and ch["kind"] == kind and ch["point"] == pt:
                from src.features_local import lonlat_to_xy
                x0, y0 = lonlat_to_xy(pt[0], pt[1])
                xs, ys = lonlat_to_xy(ch["lon"], ch["lat"])
                dist = np.hypot(xs - x0, ys - y0)
                ring1 = dist <= 1000
                ring2 = (dist > 1000) & (dist <= 3000)
<<<<<<< HEAD
<<<<<<< HEAD
                area_km2 = len(ch["pct"]) * C.GRID_RESOLUTION_M ** 2 / 1e6
                biggest = float(ch["pct"][np.argmax(np.abs(ch["pct"]))])
                c1, c2, c3, c4 = st.columns(4)
                c1.metric(t("Area that changes"), f"{num(area_km2, 1)} km²",
                          help=t("Places for which the new facility would be the closest one of its kind."))
                c2.metric(t("Within 1 km"), pct(ch["pct"][ring1].mean(), 1, sign=True) if ring1.any() else "-",
                          help=t("Average change in value of the land up to 1 km from the new facility."))
                c3.metric(t("1 to 3 km away"), pct(ch["pct"][ring2].mean(), 1, sign=True) if ring2.any() else "-",
                          help=t("Average change in value of the land 1 to 3 km from the new facility."))
                c4.metric(t("Most affected spot"), pct(biggest, 1, sign=True),
                          help=t("The biggest change at a single place on the map."))
                near = ch["pct"][ring1]
                if len(near):
                    v = near.mean()
                    if v > 0.5:
                        explain(t("Land within 1 km of the new {kind} would be worth about <b>{chg} more</b> "
                                  "on average.", kind=t(kind).lower(), chg=pct(abs(v), 0)))
                    elif v < -0.5:
                        explain(t("Land within 1 km of the new {kind} would be worth about <b>{chg} less</b> "
                                  "on average.", kind=t(kind).lower(), chg=pct(abs(v), 0)))
                    else:
                        explain(t("Land within 1 km of the new {kind} would keep about the same value.",
                                  kind=t(kind).lower()))
                st.caption(note)

    with tab2:
        st.markdown(t("Change the **building rights (KAKS / emsal)** or the **zoning** of one parcel and see its new "
                      "value. KAKS 0.30 on a 500 m² parcel allows 150 m² of floor area."))
        pt = st.session_state.get("last_point") or (map_center()[1], map_center()[0])
        st.write(t("Parcel location: {lat} N, {lon} E. To use another place, click it on the 'Map & valuation' "
                   "page.", lat=num(pt[1], 5), lon=num(pt[0], 5)))
=======
=======
                area_km2 = len(ch["pct"]) * C.GRID_RESOLUTION_M ** 2 / 1e6
                biggest = float(ch["pct"][np.argmax(np.abs(ch["pct"]))])
>>>>>>> ui/clearer-scenario-texts
                c1, c2, c3, c4 = st.columns(4)
                c1.metric(t("Area that changes"), f"{num(area_km2, 1)} km²",
                          help=t("Places for which the new facility would be the closest one of its kind."))
                c2.metric(t("Within 1 km"), pct(ch["pct"][ring1].mean(), 1, sign=True) if ring1.any() else "-",
                          help=t("Average change in value of the land up to 1 km from the new facility."))
                c3.metric(t("1 to 3 km away"), pct(ch["pct"][ring2].mean(), 1, sign=True) if ring2.any() else "-",
                          help=t("Average change in value of the land 1 to 3 km from the new facility."))
                c4.metric(t("Most affected spot"), pct(biggest, 1, sign=True),
                          help=t("The biggest change at a single place on the map."))
                near = ch["pct"][ring1]
                if len(near):
                    v = near.mean()
                    if v > 0.5:
                        explain(t("Land within 1 km of the new {kind} would be worth about <b>{chg} more</b> "
                                  "on average.", kind=t(kind).lower(), chg=pct(abs(v), 0)))
                    elif v < -0.5:
                        explain(t("Land within 1 km of the new {kind} would be worth about <b>{chg} less</b> "
                                  "on average.", kind=t(kind).lower(), chg=pct(abs(v), 0)))
                    else:
                        explain(t("Land within 1 km of the new {kind} would keep about the same value.",
                                  kind=t(kind).lower()))
                st.caption(note)

    with tab2:
        st.markdown(t("Change the **building rights (KAKS / emsal)** or the **zoning** of one parcel and see its new "
                      "value. KAKS 0.30 on a 500 m² parcel allows 150 m² of floor area."))
        pt = st.session_state.get("last_point") or (map_center()[1], map_center()[0])
<<<<<<< HEAD
        st.write(t("Parcel location: {lat} N, {lon} E (click a location on the 'Map & valuation' page to "
                   "change it).", lat=num(pt[1], 5), lon=num(pt[0], 5)))
>>>>>>> feature/language-switch
=======
        st.write(t("Parcel location: {lat} N, {lon} E. To use another place, click it on the 'Map & valuation' "
                   "page.", lat=num(pt[1], 5), lon=num(pt[0], 5)))
>>>>>>> ui/clearer-scenario-texts
        parcel = parcel_inputs("scen")
        base = S.predict_point(pt[0], pt[1], parcel)["unit_tl_m2"]
        U.section(t("The change to test"))
        new_kaks = st.slider(t("New KAKS (emsal)"), 0.05, 3.0,
                             0.6 if parcel["kaks"] < 0 else min(parcel["kaks"] + 0.3, 3.0), 0.05,
                             help=gloss("KAKS (emsal)"))
        new_zoning = st.selectbox(t("New zoning"), C.CATEGORICAL_FEATURES["zoning"], format_func=t,
                                  index=C.CATEGORICAL_FEATURES["zoning"].index(parcel["zoning"]),
                                  help=gloss("Zoning (imar durumu)"))
        after = S.predict_point(pt[0], pt[1], {**parcel, "kaks": new_kaks, "zoning": new_zoning})["unit_tl_m2"]
        chg = (after / base - 1) * 100
        gain = (after - base) * parcel[C.COL_AREA]
<<<<<<< HEAD
<<<<<<< HEAD
        U.cards([(t("Value today"), f"{num(base)} TL/m²", t("with the details above"), "muted"),
                 (t("Value after the change"), f"{num(after)} TL/m²", pct(chg, 1, sign=True),
                  "good" if chg >= 0 else "bad"),
                 (t("Difference for the whole parcel"), tl(gain), t("{area} m²", area=num(parcel[C.COL_AREA])),
                  "accent")])
        values = dict(kaks=num(new_kaks, 2), zoning=t(new_zoning).lower(), after=num(after), base=num(base),
                      gain=tl(abs(gain)))
        if gain >= 0.5:
            explain(t("With KAKS <b>{kaks}</b> and <b>{zoning}</b> zoning the value goes from {base} to "
                      "<b>{after} TL/m²</b>. The whole parcel would be worth <b>{gain} more</b>.", **values))
        elif gain <= -0.5:
            explain(t("With KAKS <b>{kaks}</b> and <b>{zoning}</b> zoning the value goes from {base} to "
                      "<b>{after} TL/m²</b>. The whole parcel would be worth <b>{gain} less</b>.", **values))
        else:
            explain(t("With KAKS <b>{kaks}</b> and <b>{zoning}</b> zoning the value stays at about "
                      "<b>{after} TL/m²</b>.", **values))
        U.section(t("Value at every KAKS level"))
        st.caption(t("Same place and zoning, only the KAKS changes."))
=======
        U.cards([(t("Current"), f"{num(base)} TL/m²", t("with today's parcel details"), "muted"),
                 (t("Scenario"), f"{num(after)} TL/m²", t("{chg} after the change", chg=pct(chg, 1, sign=True)),
=======
        U.cards([(t("Value today"), f"{num(base)} TL/m²", t("with the details above"), "muted"),
                 (t("Value after the change"), f"{num(after)} TL/m²", pct(chg, 1, sign=True),
>>>>>>> ui/clearer-scenario-texts
                  "good" if chg >= 0 else "bad"),
                 (t("Difference for the whole parcel"), tl(gain), t("{area} m²", area=num(parcel[C.COL_AREA])),
                  "accent")])
        values = dict(kaks=num(new_kaks, 2), zoning=t(new_zoning).lower(), after=num(after), base=num(base),
                      gain=tl(abs(gain)))
        if gain >= 0.5:
            explain(t("With KAKS <b>{kaks}</b> and <b>{zoning}</b> zoning the value goes from {base} to "
                      "<b>{after} TL/m²</b>. The whole parcel would be worth <b>{gain} more</b>.", **values))
        elif gain <= -0.5:
            explain(t("With KAKS <b>{kaks}</b> and <b>{zoning}</b> zoning the value goes from {base} to "
                      "<b>{after} TL/m²</b>. The whole parcel would be worth <b>{gain} less</b>.", **values))
        else:
            explain(t("With KAKS <b>{kaks}</b> and <b>{zoning}</b> zoning the value stays at about "
                      "<b>{after} TL/m²</b>.", **values))
        U.section(t("Value at every KAKS level"))
<<<<<<< HEAD
        st.caption(t("Same location and zoning."))
>>>>>>> feature/language-switch
=======
        st.caption(t("Same place and zoning, only the KAKS changes."))
>>>>>>> ui/clearer-scenario-texts
        ks = np.round(np.arange(0.05, 2.05, 0.05), 2)
        rows = [{"KAKS": k, "TL/m²": S.predict_point(pt[0], pt[1], {**parcel, "kaks": float(k),
                                                                    "zoning": new_zoning})["unit_tl_m2"]}
                for k in ks]
        st.line_chart(pd.DataFrame(rows).set_index("KAKS"))
<<<<<<< HEAD
<<<<<<< HEAD
        st.caption(t("Where the line is flat, the listings had no such KAKS, so the model cannot tell the "
                     "difference there.") + " " + note)

    with tab3:
        st.markdown(t("What if the plan allowed the same KAKS everywhere? Pick a KAKS and see how the whole value "
                      "map would change."))
        k = st.slider(t("KAKS everywhere"), 0.05, 2.0, float(C.REFERENCE_PARCEL["kaks"]), 0.05,
                      help=gloss("KAKS (emsal)"))
        if st.button(t("Show the change for the whole district")):
=======
        st.caption(t("Tree models are flat outside the range of the training data; values for KAKS levels "
                     "that do not occur in the listings are not reliable."))
=======
        st.caption(t("Where the line is flat, the listings had no such KAKS, so the model cannot tell the "
                     "difference there.") + " " + note)
>>>>>>> ui/clearer-scenario-texts

    with tab3:
        st.markdown(t("What if the plan allowed the same KAKS everywhere? Pick a KAKS and see how the whole value "
                      "map would change."))
        k = st.slider(t("KAKS everywhere"), 0.05, 2.0, float(C.REFERENCE_PARCEL["kaks"]), 0.05,
                      help=gloss("KAKS (emsal)"))
<<<<<<< HEAD
        if st.button(t("Predict the whole area with this KAKS")):
>>>>>>> feature/language-switch
=======
        if st.button(t("Show the change for the whole district")):
>>>>>>> ui/clearer-scenario-texts
            new = predict_grid(b, g, {"kaks": k})
            st.session_state["area_kaks"] = (k, new)
        if "area_kaks" in st.session_state:
            k_, new = st.session_state["area_kaks"]
<<<<<<< HEAD
<<<<<<< HEAD
            v = (np.median(new) / med - 1) * 100
            st.metric(t("Typical value at KAKS {k}", k=num(k_, 2)), f"{num(np.median(new))} TL/m²",
                      t("{chg} compared with today (KAKS {k})", chg=pct(v, 1, sign=True),
                        k=num(C.REFERENCE_PARCEL["kaks"], 2)))
            vals = dict(k=num(k_, 2), chg=pct(abs(v), 0))
            if v > 0.5:
                explain(t("With KAKS {k} everywhere, a typical parcel would be worth about <b>{chg} more</b>.", **vals))
            elif v < -0.5:
                explain(t("With KAKS {k} everywhere, a typical parcel would be worth about <b>{chg} less</b>.", **vals))
            else:
                explain(t("With KAKS {k} everywhere, a typical parcel would keep about the same value.", **vals))
            m = M.base_map(map_center(), 11, basemap, S.boundary())
            chg_all = 100 * (new / pred - 1)
            mx = float(max(np.percentile(np.abs(chg_all), 98), 1))
            rgba, bnd = M.grid_image(g[C.COL_LON], g[C.COL_LAT], chg_all, cmap="RdYlGn", vmin=-mx, vmax=mx)
            M.add_overlay(m, rgba, bnd, t("Change (%)"))
            M.add_colorbar(m, t("Change in value"), -mx, mx, "RdYlGn", unit="%")
=======
            st.metric(t("Study-area median at KAKS {k}", k=num(k_, 2)), f"{num(np.median(new))} TL/m²",
                      t("{chg} vs KAKS {k}", chg=pct((np.median(new) / med - 1) * 100, 1, sign=True),
=======
            v = (np.median(new) / med - 1) * 100
            st.metric(t("Typical value at KAKS {k}", k=num(k_, 2)), f"{num(np.median(new))} TL/m²",
                      t("{chg} compared with today (KAKS {k})", chg=pct(v, 1, sign=True),
>>>>>>> ui/clearer-scenario-texts
                        k=num(C.REFERENCE_PARCEL["kaks"], 2)))
            vals = dict(k=num(k_, 2), chg=pct(abs(v), 0))
            if v > 0.5:
                explain(t("With KAKS {k} everywhere, a typical parcel would be worth about <b>{chg} more</b>.", **vals))
            elif v < -0.5:
                explain(t("With KAKS {k} everywhere, a typical parcel would be worth about <b>{chg} less</b>.", **vals))
            else:
                explain(t("With KAKS {k} everywhere, a typical parcel would keep about the same value.", **vals))
            m = M.base_map(map_center(), 11, basemap, S.boundary())
            chg_all = 100 * (new / pred - 1)
            mx = float(max(np.percentile(np.abs(chg_all), 98), 1))
            rgba, bnd = M.grid_image(g[C.COL_LON], g[C.COL_LAT], chg_all, cmap="RdYlGn", vmin=-mx, vmax=mx)
            M.add_overlay(m, rgba, bnd, t("Change (%)"))
<<<<<<< HEAD
            M.add_colorbar(m, t("Change in value"), -v, v, "RdYlGn", unit="%")
>>>>>>> feature/language-switch
=======
            M.add_colorbar(m, t("Change in value"), -mx, mx, "RdYlGn", unit="%")
>>>>>>> ui/clearer-scenario-texts
            st_folium(M.finish(m), height=U.MAP_HEIGHT, use_container_width=True, key="map_kaks", returned_objects=[])
            st.caption(t("Green = more valuable, red = less valuable.") + " " + note)


def page_index(basemap):
    g = S.grid(); pred, idx, med = S.grid_prediction()
    page_intro(
        t("Land price index map (study-area median = 100)"),
        t("Compares every 30 m cell with a typical location in Gölbaşı. 100 = the district median "
          "({med} TL/m² for the standard parcel), 150 = 50 % more expensive, 70 = 30 % cheaper.", med=num(med)),
        [t("Read the colours with the legend: blue = cheaper than typical, red = more expensive."),
         t("The bar chart under the map shows how much of the district falls in each class.")])
    hi = float((idx > 160).mean() * 100); lo = float((idx < 70).mean() * 100)
    U.cards([(t("District median (index 100)"), f"{num(med)} TL/m²", t("standard parcel"), "accent"),
             (t("Much more expensive"), pct(hi), t("of the area has an index over 160"), "bad"),
             (t("Much cheaper"), pct(lo), t("of the area has an index under 70"), "fair")])
    nb = S.neighbourhoods()
    unit = st.radio(t("Show by"), ["Grid cell (30 m)"] + (["Neighbourhood (mahalle)"] if nb is not None else []),
                    horizontal=True, format_func=t)
    m = M.base_map(map_center(), 12, basemap, S.boundary())
    if unit.startswith("Grid"):
        M.index_overlay(m, g[C.COL_LON], g[C.COL_LAT], idx)
    else:
        import folium
        from src.value_map import neighbourhood_index, INDEX_BREAKS, INDEX_COLORS
        gp = pd.DataFrame({C.COL_LON: g[C.COL_LON], C.COL_LAT: g[C.COL_LAT], "predicted_tl_m2": pred})
        nbi = neighbourhood_index(gp, nb, med)

        def color(v):
            if v is None or pd.isna(v):
                return "#cccccc"
            return INDEX_COLORS[np.searchsorted(INDEX_BREAKS, v, side="right") - 1]
        folium.GeoJson(nbi.__geo_interface__, name=t("Neighbourhood index"),
                       style_function=lambda f: {"fillColor": color(f["properties"].get("price_index")),
                                                 "color": "#333", "weight": 1, "fillOpacity": 0.7},
                       tooltip=folium.GeoJsonTooltip(["name", "price_index", "median_tl_m2"],
                                                     aliases=[t("Neighbourhood"), t("Index"), t("Median TL/m²")],
                                                     localize=True)).add_to(m)
        st.dataframe(nbi.drop(columns="geometry").sort_values("price_index", ascending=False).round(1)
                     .rename(columns={"name": t("Neighbourhood"), "price_index": t("Index"),
                                      "median_tl_m2": t("Median TL/m²")}),
                     width="stretch", hide_index=True)
    M.add_legend(m, t("Price index"), M.index_legend())
    st_folium(M.finish(m), height=U.MAP_HEIGHT, use_container_width=True, key="map_index", returned_objects=[])
    share = index_class(idx).value_counts(normalize=True).reindex(INDEX_LABELS) * 100
    U.section(t("How much of Gölbaşı falls in each price class"))
    st.caption(t("Share of the 30 m cells, in %."))
    chart = pd.DataFrame({t("Price class"): [t(lbl) for lbl in INDEX_LABELS],
                          t("Share of the study area (%)"): share.to_numpy()})
    st.bar_chart(chart, x=t("Price class"), y=t("Share of the study area (%)"), sort=False)
    explain(t("{high} of the district is more than 60 % above the typical location (index over 160) and {low} is "
              "more than 30 % below it (index under 70).", high=pct(share.iloc[-1]), low=pct(share.iloc[0])))


def page_upload(basemap):
    page_intro(
        t("Upload data & update the model"),
        t("Lets you add new listings or new facilities and retrain the model with them, then compare the old "
          "and the new model."),
        [t("Tab 1: download the template, fill in new listings and upload the file. Errors are listed by row."),
         t("Tab 2 (optional): upload new facilities such as a planned metro station or park."),
         t("Tab 3: retrain the model and compare its accuracy and maps before and after. You can switch back "
           "to an earlier model version at the bottom.")])
    tab1, tab2, tab3 = st.tabs([t("1 · New listings"), t("2 · New feature data"), t("3 · Update the model")])
    tmpl = pd.DataFrame([{C.COL_PRICE: 2_750_000, C.COL_AREA: 500, "zoning": "Residential", "kaks": 0.3,
                          "gabari": 6.5, "title_deed": "Separate Parcel", "from_whom": "Owner",
                          C.COL_LAT: 39.7881, C.COL_LON: 32.8062, C.COL_DATE: datetime.now().strftime("%Y-%m-%d")}])
    with tab1:
        st.markdown(t(
            "Upload new listings (labels) as **CSV** or **GeoJSON** (Point geometries, WGS84). Required columns: "
            "`{lat}`, `{lon}` (CSV only), `{price}`, `{area}`, `zoning`. Optional: `kaks`, `gabari`, `title_deed`, "
            "`from_whom`, `date_collected` and any feature column. Missing location features are computed from the "
            "local feature grid. Do not include seller names, phone numbers, listing numbers or URLs; such columns "
            "are removed.", lat=C.COL_LAT, lon=C.COL_LON, price=C.COL_PRICE, area=C.COL_AREA))
        c1, c2 = st.columns(2)
        c1.download_button(t("Download CSV template"), tmpl.to_csv(index=False), "listing_template.csv", "text/csv")
        import geopandas as gpd
        gj = gpd.GeoDataFrame(tmpl.drop(columns=[C.COL_LAT, C.COL_LON]),
                              geometry=gpd.points_from_xy(tmpl[C.COL_LON], tmpl[C.COL_LAT]), crs=C.CRS_GEOGRAPHIC)
        c2.download_button(t("Download GeoJSON template"), gj.to_json(), "listing_template.geojson",
                           "application/geo+json")
        f = st.file_uploader(t("Listing file"), type=["csv", "geojson", "json"], key="up_listings")
        if f is not None:
            try:
                raw = read_uploaded_table(f.name, f.getvalue())
                res = validate_listings(raw, S.boundary())
            except Exception as e:  # noqa: BLE001
                st.error(t("The file could not be read: {error}", error=e))
                res = None
            if res is not None:
                for e in res.errors:
                    st.error(tr_message(e))
                for w in res.warnings:
                    st.warning(tr_message(w))
                if res.ok:
                    data = S.store().fill_features(res.data)
                    st.success(t("{n} valid listing(s). Location features were added from the local grid.",
                                 n=len(data)))
                    st.dataframe(data.head(50), width="stretch")
                    if st.button(t("Add these listings to the dataset"), type="primary"):
                        C.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
                        old = pd.read_csv(S.UPLOADED_LISTINGS) if S.UPLOADED_LISTINGS.exists() else pd.DataFrame()
                        pd.concat([old, data.drop(columns=["inside_grid"], errors="ignore")], ignore_index=True)\
                            .to_csv(S.UPLOADED_LISTINGS, index=False)
                        st.session_state["pending_new"] = len(data)
                        st.cache_data.clear()
                        st.success(t("Saved. Go to '3 · Update the model' to retrain with the new listings."))
        if S.UPLOADED_LISTINGS.exists():
            n = len(pd.read_csv(S.UPLOADED_LISTINGS))
            st.info(t("{n} uploaded listing(s) are stored on the backend.", n=n))
            if st.button(t("Remove all uploaded listings")):
                S.UPLOADED_LISTINGS.unlink()
                S.clear_caches()
                st.rerun()

    with tab2:
        st.markdown(t(
            "Upload **new facilities** (for example a new metro station, park, school or hospital) as CSV "
            "(`lon`, `lat`, `type`) or GeoJSON points with a `type` property. The matching distance feature of "
            "every grid cell is recomputed locally, and all maps and predictions use the updated features."))
        cols = scenario_columns(S.grid().columns)
        st.caption(t("Allowed types:") + " " + ", ".join(f"`{k}` → {v}" for k, v in cols.items()))
        ft = pd.DataFrame([{C.COL_LON: 32.81, C.COL_LAT: 39.79, "type": "Metro / rail station"}])
        st.download_button(t("Download facility template (CSV)"), ft.to_csv(index=False), "facility_template.csv")
        f2 = st.file_uploader(t("Facility file"), type=["csv", "geojson", "json"], key="up_fac")
        if f2 is not None:
            try:
                fac = read_uploaded_table(f2.name, f2.getvalue())
                from src.data_io import harmonise_columns
                fac = harmonise_columns(fac)
                missing = [c for c in (C.COL_LON, C.COL_LAT, "type") if c not in fac.columns]
                if missing:
                    st.error(t("Missing column(s): {cols}", cols=", ".join(missing)))
                else:
                    x0, y0, x1, y1 = C.STUDY_AREA_BBOX
                    bad = ~(fac[C.COL_LON].between(x0, x1) & fac[C.COL_LAT].between(y0, y1))
                    if bad.any():
                        st.error(t("{n} point(s) are outside the study area and were skipped.", n=int(bad.sum())))
                    fac = fac[~bad]
                    st.dataframe(fac, width="stretch")
                    if len(fac) and st.button(t("Apply to the feature grid"), type="primary"):
                        g2, msgs = apply_facility_table(S.grid(), fac)
                        for msg in msgs:
                            st.warning(tr_message(msg))
                        C.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
                        g2.to_parquet(S.UPDATED_GRID, index=False)
                        S.clear_caches()
                        st.success(t("Feature grid updated. Maps and predictions now use the new distances."))
            except Exception as e:  # noqa: BLE001
                st.error(t("The file could not be read: {error}", error=e))
        if S.UPDATED_GRID.exists() and st.button(t("Restore the original feature grid")):
            S.UPDATED_GRID.unlink()
            S.clear_caches()
            st.rerun()

    with tab3:
        b = S.bundle()
        lf = S.listings_full()
        n_new = int((lf["source"] == "upload").sum())
        pending = max(len(lf) - b.n_train, 0)
        st.write(t("Current model: **{model}** trained {date} on {n} listings. Listings on the backend: {total} "
                   "({new} uploaded); not yet used by this model: **{pending}**.",
                   model=f"{b.label} {b.version}", date=b.trained_at, n=b.n_train, total=len(lf), new=n_new,
                   pending=pending))
        if st.button(t("Retrain the model with all listings"), type="primary", disabled=n_new == 0):
            base = lf[lf["source"] == "original"].drop(columns="source")
            new = S.store().fill_features(lf[lf["source"] == "upload"].drop(columns="source"))
            old_pred, old_idx, old_med = S.grid_prediction()
            with st.spinner(t("Retraining with spatial block CV ...")):
                nb_, report = retrain(b, base, new, S.grid().head(5))
            S.clear_caches()
            new_pred, new_idx, new_med = S.grid_prediction()
            report["median_before"], report["median_after"] = old_med, new_med
            report["trained_at"] = nb_.trained_at
            st.session_state["retrain_report"] = report
            st.session_state["retrain_maps"] = (old_pred, new_pred)
            st.rerun()
        rep = st.session_state.get("retrain_report")
        if rep:
            st.success(t("New model version **{new}** ({date}) replaces {old}. Listings: {before} → {after}.",
                         new=rep["new_version"], date=rep["trained_at"], old=rep["previous_version"],
                         before=rep["n_before"], after=rep["n_after"]))
            U.section(t("Model accuracy before and after the update"))
            ba = before_after_table(rep)
            if "evaluation" in ba.columns:
                ba["evaluation"] = ba["evaluation"].map(t)
            st.dataframe(ba.rename(columns=lambda c: t(c)), width="stretch", hide_index=True)
            c1, c2 = st.columns(2)
            c1.metric(t("Study-area median before"), f"{num(rep['median_before'])} TL/m²")
            c2.metric(t("Study-area median after"), f"{num(rep['median_after'])} TL/m²",
                      pct((rep["median_after"] / rep["median_before"] - 1) * 100, 1, sign=True))
            old_pred, new_pred = st.session_state["retrain_maps"]
            g = S.grid()
            mc1, mc2 = st.columns(2)
            vmin, vmax = np.percentile(old_pred, 2), np.percentile(old_pred, 98)
            for col, vals, title, key in ((mc1, old_pred, "Before", "m_before"), (mc2, new_pred, "After", "m_after")):
                with col:
                    U.section(t(title))
                    mm = M.base_map(map_center(), 11, basemap, S.boundary())
                    rgba, bnd = M.grid_image(g[C.COL_LON], g[C.COL_LAT], vals, vmin=vmin, vmax=vmax)
                    M.add_overlay(mm, rgba, bnd, t(title))
                    st_folium(M.finish(mm), height=U.MAP_HEIGHT_SMALL, use_container_width=True, key=key,
                              returned_objects=[])
        U.section(t("Model versions"))
        reg = pd.DataFrame(registry.list_versions())
        if len(reg):
            reg["spatial CV R²"] = reg["metrics"].map(lambda m: round(m.get("spatial_cv", {}).get("R2", np.nan), 3))
            reg["spatial CV RMSE"] = reg["metrics"].map(lambda m: round(m.get("spatial_cv", {}).get("RMSE_TL_m2", np.nan)))
            st.dataframe(reg[["version", "model", "trained_at", "n_train", "spatial CV R²", "spatial CV RMSE", "notes"]]
                         .rename(columns=lambda c: t(c)), width="stretch", hide_index=True)
            v = st.selectbox(t("Active model version"), reg["version"].tolist(),
                             index=reg["version"].tolist().index(registry.current_version()))
            if v != registry.current_version() and st.button(t("Use {version}", version=v)):
                registry.set_current(v)
                S.clear_caches()
                st.rerun()


def page_performance(_basemap):
    page_intro(
        t("Model development and evaluation"),
        t("Shows how the model was chosen and how accurate it is, for readers who want the technical details."),
        [t("The table compares four machine learning models; the one with the lowest error was selected."),
         t("The figures show the errors on a map and which features matter most (SHAP).")])
    out = C.OUTPUTS_DIR
    b = S.bundle()
    st.markdown(t("**Active model:** {model} · parameters: `{params}`", model=f"{b.label} {b.version}",
                  params=b.params or t("defaults")))
    if (out / "model_comparison.csv").exists():
        U.section(t("Comparison of the models"))
        st.caption(t("Spatial block cross-validation, TL/m²; Test = held-out spatial blocks."))
        mc = pd.read_csv(out / "model_comparison.csv").drop(columns="key").round(3)
        for c in ("parameters", "note"):
            if c in mc.columns:
                mc[c] = mc[c].map(lambda v: t(v) if isinstance(v, str) else v)
        st.dataframe(mc.rename(columns=lambda c: t(c)), width="stretch", hide_index=True)
        st.caption(t("CV = spatial cross-validation (tested on unseen 2 km blocks); Test = a separate set of "
                     "held-out blocks. R² closer to 1 is better; RMSE, MAE (TL/m²) and MAPE (%) are errors, so lower "
                     "is better. '_log' columns measure the error in relative (percentage) terms."))
    if (out / "training_summary.json").exists():
        s = json.loads((out / "training_summary.json").read_text())
        cv = s["spatial_cv"]
        explain(t("The selected model explains about <b>{log_pct}</b> of the differences in log price (R² {r2_log}) "
                  "and {pct_tl} in TL/m² when it is tested on areas it has never seen. Its typical error is large "
                  "for single parcels (mean absolute error {mae} TL/m²), so the app is best used to compare "
                  "locations and prices, not as an exact appraisal.",
                  log_pct=pct(cv["R2_log"] * 100), r2_log=num(cv["R2_log"], 2), pct_tl=pct(cv["R2"] * 100),
                  mae=num(cv["MAE_TL_m2"])))
        items = [(t("Spatial CV R² (best model)"), num(cv["R2"], 3), t("tested on unseen 2 km blocks"), "brand"),
                 (t("Spatial CV R², log price"), num(cv["R2_log"], 3), t("relative (percentage) error"), "brand"),
                 (t("Random K-fold R² (same model)"), num(s["random_cv_same_model"]["R2"], 3),
                  t("ignores space, usually optimistic"), "muted")]
        if s.get("residual_morans_i"):
            mi = s["residual_morans_i"]
            items.append((t("Moran's I of residuals"), num(mi["I"], 3),
                          t("p = {p}; near 0 = little spatial pattern left", p=num(mi["p_value"], 3)), "accent"))
        U.cards(items)
    figs = [("figures/model_comparison_rmse.png", "Default vs tuned parameters"),
            ("figures/observed_vs_predicted.png", "Observed vs predicted (out-of-fold)"),
            ("figures/spatial_cv_folds.png", "Spatial CV folds"), ("figures/residual_map.png", "Residual map"),
            ("shap/shap_summary_beeswarm.png", "SHAP summary"), ("shap/shap_importance_bar.png", "SHAP importance")]
    cols = st.columns(2)
    for k, (p, cap) in enumerate(figs):
        if (out / p).exists():
            cols[k % 2].image(str(out / p), caption=t(cap), width="stretch")
    dep = sorted((out / "shap").glob("shap_dependence_*.png")) if (out / "shap").exists() else []
    if dep:
        U.section(t("SHAP dependence plots (top features)"))
        cols = st.columns(len(dep[:4]))
        for c, p in zip(cols, dep[:4]):
            c.image(str(p), width="stretch")
    if (out / "tuning_trials.csv").exists():
        with st.expander(t("All hyper-parameter tuning trials")):
            st.dataframe(pd.read_csv(out / "tuning_trials.csv"), width="stretch")


def page_downloads(_basemap):
    page_intro(
        t("Download the valuation results"),
        t("Lets you download the results for use in Excel, QGIS or ArcGIS."),
        [t("CSV files open in Excel; GeoJSON and GeoTIFF files open in GIS software."),
         t("Press 'Prepare GeoTIFF files' first to create the raster maps.")])
    lp = S.listing_predictions()
    g = S.grid(); pred, idx, med = S.grid_prediction(); b = S.bundle()
    stamp = f"{b.version}_{datetime.now():%Y%m%d}"
    cols = [C.COL_LAT, C.COL_LON, "zoning", C.COL_AREA, C.COL_PRICE, C.COL_TARGET, "kaks", "gabari", "title_deed",
            C.COL_DATE, "predicted_tl_m2", "predicted_total_tl", "ratio_ask_to_pred", "value_class", "price_index"]
    pub = lp[[c for c in cols if c in lp.columns]]
    import geopandas as gpd
    gj = gpd.GeoDataFrame(pub.drop(columns=[C.COL_LAT, C.COL_LON]),
                          geometry=gpd.points_from_xy(pub[C.COL_LON], pub[C.COL_LAT]), crs=C.CRS_GEOGRAPHIC)
    gp = pd.DataFrame({C.COL_GRID_ID: g[C.COL_GRID_ID], C.COL_LON: g[C.COL_LON].round(6), C.COL_LAT: g[C.COL_LAT].round(6),
                       "predicted_tl_m2": pred.round(1), "price_index": idx.round(2)})
    left, right = st.columns(2)
    with left.container(border=True):
        U.section(t("Tables (open in Excel)"))
        st.download_button(t("Listings with predictions (CSV)"), pub.to_csv(index=False),
                           f"listing_valuation_{stamp}.csv", width="stretch")
        st.download_button(t("Value map and price index, all grid cells (CSV)"), gp.to_csv(index=False),
                           f"value_grid_{stamp}.csv", width="stretch")
        if (C.OUTPUTS_DIR / "model_comparison.csv").exists():
            st.download_button(t("Model comparison table (CSV)"),
                               (C.OUTPUTS_DIR / "model_comparison.csv").read_bytes(),
                               "model_comparison.csv", width="stretch")
    with right.container(border=True):
        U.section(t("GIS files (open in QGIS or ArcGIS)"))
        st.download_button(t("Listings with predictions (GeoJSON)"), gj.to_json(), f"listing_valuation_{stamp}.geojson",
                           width="stretch")
        if st.button(t("Prepare GeoTIFF files"), width="stretch"):
            from src.value_map import rasterize_points, write_geotiff
            tmp = C.OUTPUTS_DIR / "downloads"; tmp.mkdir(parents=True, exist_ok=True)
            for name, vals, desc in (("value_map_tl_m2", pred, "predicted unit value (TL/m2)"),
                                     ("price_index", idx, "price index (median = 100)")):
                arr, tr = rasterize_points(g[C.COL_X].to_numpy(), g[C.COL_Y].to_numpy(), vals, C.GRID_RESOLUTION_M)
                write_geotiff(tmp / f"{name}_{stamp}.tif", arr, tr, description=desc)
            st.session_state["tifs"] = [tmp / f"value_map_tl_m2_{stamp}.tif", tmp / f"price_index_{stamp}.tif"]
        for p in st.session_state.get("tifs", []):
            if Path(p).exists():
                st.download_button(t("Download {file}", file=Path(p).name), Path(p).read_bytes(), Path(p).name,
                                   "image/tiff", width="stretch")
    st.caption(t("Downloads contain only coordinates, parcel attributes, prices and predictions. Listing numbers, "
                 "URLs and seller information are never stored in the application."))


def page_about(_basemap):
    page_intro(
        t("About this system"),
        t("Explains the data, the method and the terms used in this application."))
    v = dict(title=t(C.PROJECT_TITLE), area=t(C.STUDY_AREA_NAME), res=C.GRID_RESOLUTION_M,
             band=pct(C.FAIR_PRICE_TOLERANCE * 100))
    st.markdown(t("**{title}** estimates the unit value of land (TL/m²) in **{area}** and turns it into maps and "
                  "decision-support tools for land buyers, appraisers, municipalities and planners.", **v))
    st.markdown(f"**{t('Data')}**\n"
                f"- {t(ABOUT_LISTINGS)}\n- {t(ABOUT_RS)}\n- {t(ABOUT_ACCESS)}")
    st.markdown(f"**{t('Method')}**\n"
                f"- {t(ABOUT_MODELS)}\n- {t(ABOUT_VALUE_MAP, **v)}\n- {t(ABOUT_FAIR, **v)}")
    st.markdown(t(ABOUT_BACKEND))
    st.markdown(f"**{t('Disclaimer')}**: {t(C.DISCLAIMER)}")
    U.section(t("Glossary"))
    st.markdown("\n".join(f"- **{t(term)}:** {t(text)}" for term, text in GLOSSARY.items()))


ABOUT_LISTINGS = ("*Listings*: \"Satılık Arsa\" listings collected manually from publicly visible real-estate "
                  "listings by the group members (price, m², zoning, KAKS/emsal, gabari, title deed, listed by, "
                  "parcel-centroid coordinates). Label: `unit_tl_m2 = price_tl / area_m2`. Listing numbers and URLs "
                  "are kept only in the private report appendix.")
ABOUT_RS = ("*Remote-sensing features*: Sentinel-2 (NDVI, NDBI, MNDWI), VIIRS night lights, elevation and slope, "
            "land cover / built-up share and change, prepared once in Google Earth Engine and stored on this backend.")
ABOUT_ACCESS = ("*Accessibility features*: distances to the city centre, main roads, public transport, schools, "
                "hospitals, parks and water from OpenStreetMap, computed once and stored on this backend.")
ABOUT_MODELS = ("Models: Random Forest, Extra Trees, XGBoost and LightGBM on log(TL/m²); random-search "
                "hyper-parameter tuning; evaluation with spatial block cross-validation (R², RMSE in TL/m²) and "
                "held-out spatial blocks; SHAP explanations.")
ABOUT_VALUE_MAP = ("Value map: the best model predicts a standard parcel in every ~{res} m grid cell; the price "
                   "index is 100 × value / study-area median.")
ABOUT_FAIR = "Fair-price check: asking price vs predicted value; within ±{band} = fair."
ABOUT_BACKEND = ("**Standalone backend**: the trained model, the data and all processing (upload, validation, "
                 "feature computation, retraining, prediction and map generation) run on this application's own "
                 "server. No Google Earth Engine, Google Maps or other data API is called while the application "
                 "runs. The background map is optional; choose \"None\" in the sidebar and the system still works.")


ROUTES = {
    "Map & valuation": page_map, "Fair-price check": page_fair_price, "Search listings": page_search,
    "Scenarios": page_scenarios, "Price index map": page_index, "Upload data & update model": page_upload,
    "Model performance": page_performance, "Downloads": page_downloads, "About & data sources": page_about,
}


def main():
    U.apply_style()
    S.ensure_ready()
    page, basemap = sidebar()
    header()
    ROUTES[page](basemap)
    footer()


main()
